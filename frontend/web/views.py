"""
Frontend Views
Render HTML templates. Gọi API Gateway để lấy dữ liệu (không gọi
thẳng microservice). JWT token được lưu trong cookie session.
"""
import os, json, logging
import requests, jwt
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

logger = logging.getLogger(__name__)

GW = os.environ.get('API_GATEWAY_URL', 'http://api-gateway:8000')
JWT_SECRET = os.environ.get('JWT_SECRET', 'bookstore-secret-2024')


# ── Session helpers ───────────────────────────────────────────────

def _payload(request):
    return request.session.get('user_payload', {})

def _role(request):
    return _payload(request).get('role', '')

def _token(request):
    return request.session.get('token', '')

def _headers(request):
    h = {'Content-Type': 'application/json'}
    t = _token(request)
    if t:
        h['Authorization'] = f'Bearer {t}'
    return h

def _gw(path, method='GET', token=None, data=None, params=None, timeout=5):
    """Call the API Gateway."""
    h = {'Content-Type': 'application/json'}
    if token:
        h['Authorization'] = f'Bearer {token}'
    url = f"{GW}{path}"
    try:
        r = requests.request(method, url, json=data, params=params, headers=h, timeout=timeout)
        try:
            body = r.json()
        except Exception:
            body = {}
        return body, r.status_code
    except Exception as exc:
        logger.warning("GW call failed %s %s: %s", method, path, exc)
        return {}, 503


def _normalize_product_type(value):
    val = (value or 'book').strip().lower()
    return {
        'electronics': 'electronic',
        'electronic': 'electronic',
        'book': 'book',
        'fashion': 'fashion',
    }.get(val, 'book')


def _relation_name(value):
    if isinstance(value, dict):
        return value.get('name', '')
    return value or ''


def _ensure_catalog_ref(path, name, token=None):
    name = (name or '').strip()
    if not name:
        return None

    items, status = _gw(path, token=token)
    if status == 200 and isinstance(items, list):
        for item in items:
            if str(item.get('name', '')).strip().lower() == name.lower():
                return item.get('id')

    created, status = _gw(path, method='POST', token=token, data={'name': name})
    if status in (200, 201) and isinstance(created, dict):
        return created.get('id')
    return None


def _relation_id(value):
    if isinstance(value, dict):
        return str(value.get('id') or '')
    return str(value or '')


def _product_type_label(value):
    raw_type = (value or '').strip().lower()
    return {
        'electronic': 'Điện tử',
        'fashion': 'Thời trang',
        'book': 'Sách',
    }.get(raw_type, 'Sản phẩm')


def _text_tokens(value):
    text = (value or '').lower()
    cleaned = ''.join(ch if ch.isalnum() else ' ' for ch in text)
    return {token for token in cleaned.split() if len(token) > 1}


def _decorate_product_display(product):
    if not isinstance(product, dict):
        return {}
    raw_type = product.get('discriminator') or product.get('product_type') or ''
    product['category_display'] = _product_type_label(raw_type)
    product['author_display'] = _relation_name(product.get('author'))
    product['publisher_display'] = _relation_name(product.get('publisher'))
    product['brand_display'] = _relation_name(product.get('brand'))
    return product


def _similar_products_for(product, token=None):
    if not isinstance(product, dict) or not product.get('id'):
        return []

    products, _ = _gw('/api/v1/catalog/products/', token=token)
    if not isinstance(products, list):
        return []

    current_id = str(product.get('id'))
    current_type = (product.get('discriminator') or product.get('product_type') or '').strip().lower()
    current_category = _relation_id(product.get('category')) or str(product.get('category_id') or '')
    current_brand = _relation_id(product.get('brand')) or str(product.get('brand_id') or '')
    current_author = _relation_id(product.get('author')) or str(product.get('author_id') or '')
    current_publisher = _relation_id(product.get('publisher')) or str(product.get('publisher_id') or '')
    current_tokens = _text_tokens(product.get('name')) | _text_tokens(product.get('tags'))

    scored = []
    for candidate in products:
        if not isinstance(candidate, dict) or str(candidate.get('id')) == current_id:
            continue
        cand_type = (candidate.get('discriminator') or candidate.get('product_type') or '').strip().lower()
        cand_category = _relation_id(candidate.get('category')) or str(candidate.get('category_id') or '')
        cand_brand = _relation_id(candidate.get('brand')) or str(candidate.get('brand_id') or '')
        cand_tokens = _text_tokens(candidate.get('name')) | _text_tokens(candidate.get('tags'))

        score = 0
        if current_type and cand_type == current_type:
            score += 6
        if current_category and cand_category == current_category:
            score += 5
        if current_brand and cand_brand == current_brand:
            score += 5

        overlap = current_tokens & cand_tokens
        if overlap:
            score += min(len(overlap), 4) * 2

        if score > 0:
            scored.append([score, candidate])

    scored.sort(key=lambda item: (item[0], item[1].get('sold_count', 0)), reverse=True)

    # Product list does not include author/publisher for books, so enrich the best book candidates.
    if current_type == 'book' and (current_author or current_publisher):
        for item in scored[:18]:
            candidate = item[1]
            if (candidate.get('discriminator') or '').strip().lower() != 'book':
                continue
            detail, status = _gw(f"/api/v1/catalog/products/{candidate.get('id')}/", token=token)
            if status == 200 and isinstance(detail, dict):
                if current_author and _relation_id(detail.get('author')) == current_author:
                    item[0] += 7
                if current_publisher and _relation_id(detail.get('publisher')) == current_publisher:
                    item[0] += 3
                candidate.update(detail)
        scored.sort(key=lambda item: (item[0], item[1].get('sold_count', 0)), reverse=True)

    return [_decorate_product_display(item[1]) for item in scored[:5]]


def _similar_products_for_cart(cart_items, token=None):
    if not cart_items:
        return []

    cart_ids = {str(item.get('product_id') or '') for item in cart_items}
    ranked = {}

    for item in cart_items:
        product = item.get('product')
        if not isinstance(product, dict):
            product_id = str(item.get('product_id') or '')
            if not product_id:
                continue
            product, status = _gw(f'/api/v1/catalog/products/{product_id}/', token=token)
            if status != 200 or not isinstance(product, dict):
                continue

        for rank, candidate in enumerate(_similar_products_for(product, token=token)):
            candidate_id = str(candidate.get('id') or '')
            if not candidate_id or candidate_id in cart_ids:
                continue

            score = max(1, 10 - rank)
            if candidate_id in ranked:
                ranked[candidate_id][0] += score
            else:
                ranked[candidate_id] = [score, candidate]

    suggestions = sorted(
        ranked.values(),
        key=lambda entry: (entry[0], entry[1].get('sold_count', 0)),
        reverse=True,
    )
    return [entry[1] for entry in suggestions[:5]]


def _payment_method_value(value):
    val = (value or 'COD').strip().upper()
    return {
        'CASH': 'COD',
        'COD': 'COD',
        'BANK_TRANSFER': 'BANK_TRANSFER',
        'BANK-TRANSFER': 'BANK_TRANSFER',
        'VNPAY': 'VNPAY',
        'MOMO': 'MOMO',
    }.get(val, 'COD')


def _build_shipping_snapshot(request, raw_address):
    p = _payload(request)
    return {
        'full_name': p.get('username', ''),
        'phone_number': p.get('phone_number', ''),
        'address_line': raw_address,
    }


def _refresh_session_cart_from_service(request):
    cart_data, status = _gw('/api/v1/cart/', token=_token(request))
    session_cart = {}
    if status == 200 and isinstance(cart_data, dict):
        for item in cart_data.get('items', []):
            pid = str(item.get('product_id', ''))
            qty = int(item.get('quantity', 1) or 1)
            if pid:
                session_cart[pid] = qty
    request.session['cart'] = session_cart
    return cart_data, status


def _build_cart_items_from_service(request):
    cart_data, status = _refresh_session_cart_from_service(request)
    if status != 200 or not isinstance(cart_data, dict):
        return [], 0.0

    cart_items = []
    total = 0.0
    for item in cart_data.get('items', []):
        product_id = str(item.get('product_id', ''))
        qty = int(item.get('quantity', 1) or 1)
        product, p_status = _gw(f'/api/v1/catalog/products/{product_id}/')
        if p_status != 200 or not isinstance(product, dict):
            continue

        base_price = item.get('sales_price', product.get('price', 0))
        price = float(base_price or 0)
        subtotal = price * qty
        total += subtotal
        display_product = _decorate_product_display(dict(product))
        cart_items.append({
            'product_id': product_id,
            'name': product.get('name', ''),
            'price': price,
            'quantity': qty,
            'subtotal': subtotal,
            'image_url': product.get('image_url', ''),
            'product': display_product,
        })
    return cart_items, total

def _require_login(request):
    if not _token(request):
        return redirect('login')
    return None

def _require_role(request, roles):
    check = _require_login(request)
    if check:
        return check
    if _role(request) not in roles:
        return redirect('home')
    return None

def _redirect_by_role(request):
    r = _role(request)
    if r == 'admin':
        return redirect('dashboard')
    if r == 'staff':
        return redirect('staff_dashboard')
    return redirect('home')


# ── Auth ──────────────────────────────────────────────────────────

def login_view(request):
    if _token(request):
        return _redirect_by_role(request)

    message = ''
    if request.method == 'POST':
        data = {
            'username': request.POST.get('username'),
            'password': request.POST.get('password'),
        }
        
        # Try all roles
        endpoints = [
            '/api/v1/auth/login/customer/',
            '/api/v1/auth/login/admin/',
            '/api/v1/auth/login/staff/',
        ]
        
        status = 400
        body = {}
        for ep in endpoints:
            body, status = _gw(ep, method='POST', data=data)
            if status == 200:
                token = body.get('token')
                request.session['token'] = token
                try:
                    payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
                    request.session['user_payload'] = payload
                except Exception:
                    pass
                return _redirect_by_role(request)

        message = body.get('error', 'Sai tên đăng nhập hoặc mật khẩu')
    return render(request, 'login.html', {'message': message})


def logout_view(request):
    request.session.flush()
    return redirect('login')


def create_user(request):
    message = ''
    if request.method == 'POST':
        password = request.POST.get('password', '')
        confirm  = request.POST.get('confirm_password', '')
        if password != confirm:
            message = 'Mật khẩu xác nhận không khớp'
        else:
            data = {
                'username': request.POST.get('username'),
                'email':    request.POST.get('email'),
                'password': password,
            }
            body, status = _gw('/api/v1/auth/register/customer/', method='POST', data=data)
            if status == 201:
                return redirect('login')
            message = body.get('error', 'Đăng ký thất bại')
    return render(request, 'register.html', {'message': message})


# ── Customer pages ────────────────────────────────────────────────

def home(request):
    token = _token(request)
    role  = _role(request)

    if token and role == 'admin':
        return redirect('dashboard')
    if token and role == 'staff':
        return redirect('staff_dashboard')

    if token:
        _refresh_session_cart_from_service(request)

    products, categories = [], []
    products, _ = _gw('/api/v1/catalog/products/')
    if not isinstance(products, list):
        products = []
    cats, _ = _gw('/api/v1/catalog/categories/')
    categories = cats if isinstance(cats, list) else []

    return render(request, 'home.html', {
        'products':   products,
        'categories': categories,
        'user':       _payload(request),
        'role':       role,
        'cart_count': len(request.session.get('cart', {})),
    })


def product_detail(request, product_id):
    if _token(request):
        _refresh_session_cart_from_service(request)

    product, _ = _gw(f'/api/v1/catalog/products/{product_id}/', token=_token(request))
    if not isinstance(product, dict):
        product = {}

    raw_type = (product.get('discriminator') or product.get('product_type') or '').strip().lower()
    type_map = {
        'electronic': 'Điện tử',
        'fashion': 'Thời trang',
        'book': 'Sách',
    }
    product['category_display'] = type_map.get(raw_type, 'Sản phẩm')

    author = product.get('author')
    if isinstance(author, dict):
        product['author_display'] = author.get('name') or ''
    else:
        product['author_display'] = author or ''

    publisher = product.get('publisher')
    if isinstance(publisher, dict):
        product['publisher_display'] = publisher.get('name') or ''
    else:
        product['publisher_display'] = publisher or ''

    brand = product.get('brand')
    if isinstance(brand, dict):
        product['brand_display'] = brand.get('name') or ''
    else:
        product['brand_display'] = brand or ''

    _decorate_product_display(product)
    similar_products = _similar_products_for(product, token=_token(request))

    comments, _ = _gw('/api/v1/reviews/', params={'product_id': product_id})
    if not isinstance(comments, list):
        comments = []

    rating_data, _ = _gw(f'/api/v1/reviews/products/{product_id}/rating/')
    if not isinstance(rating_data, dict):
        rating_data = {'avg_rating': 0, 'review_count': 0, 'rating_breakdown': {}}

    # Chuyển breakdown thành list để dễ dùng trong template
    breakdown = rating_data.get('rating_breakdown', {})
    total     = rating_data.get('review_count', 0)
    rating_bars = [
        {
            'star':    star,
            'count':   breakdown.get(str(star), 0),
            'percent': round(breakdown.get(str(star), 0) / total * 100) if total else 0,
        }
        for star in range(5, 0, -1)
    ]
    rating_data['bars'] = rating_bars

    comment_message = request.session.pop('comment_message', '')
    comment_error   = request.session.pop('comment_error', '')

    return render(request, 'product_details.html', {
        'product':         product,
        'comments':        comments,
        'rating_data':     rating_data,
        'similar_products': similar_products,
        'comment_message': comment_message,
        'comment_error':   comment_error,
        'user':            _payload(request),
        'role':            _role(request),
        'cart_count':      len(request.session.get('cart', {})),
    })


@csrf_exempt
def submit_comment(request, product_id):
    guard = _require_login(request)
    if guard:
        return guard

    if request.method != 'POST':
        return redirect('product_detail', product_id=product_id)

    role = _role(request)
    if role not in ('customer', 'admin'):
        request.session['comment_error'] = 'Chỉ customer mới có thể viết đánh giá.'
        return redirect('product_detail', product_id=product_id)

    rating  = request.POST.get('rating', '').strip()
    content = request.POST.get('content', '').strip()

    if not content:
        request.session['comment_error'] = 'Nội dung nhận xét không được để trống.'
        return redirect('product_detail', product_id=product_id)

    data = {'product_id': product_id, 'content': content}
    if rating:
        data['rating'] = int(rating)

    _, status = _gw('/api/v1/reviews/', method='POST',
                    token=_token(request), data=data)

    if status == 201:
        request.session['comment_message'] = 'Đánh giá của bạn đã được gửi thành công!'
    else:
        request.session['comment_error'] = 'Gửi đánh giá thất bại, vui lòng thử lại.'

    return redirect('product_detail', product_id=product_id)


def add_to_cart(request):
    guard = _require_login(request)
    if guard:
        return guard

    product_id = request.POST.get('product_id')
    try:
        quantity = int(request.POST.get('quantity', 1) or 1)
    except (TypeError, ValueError):
        quantity = 1

    body, status = _gw(
        '/api/v1/cart/items/',
        method='POST',
        token=_token(request),
        data={'product_id': product_id, 'quantity': quantity},
    )
    if status not in (200, 201):
        request.session['cart_error'] = body.get('error') or f'Loi them vao gio hang ({status})'
        return redirect('my_cart')

    _refresh_session_cart_from_service(request)
    return redirect('my_cart')


@csrf_exempt
def update_cart_quantity(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    product_id = str(data.get('product_id', ''))
    quantity   = int(data.get('quantity', 1))
    if not product_id:
        return JsonResponse({'error': 'product_id is required'}, status=400)

    if quantity <= 0:
        _gw(f'/api/v1/cart/items/{product_id}/', method='DELETE', token=_token(request), data={})
    else:
        _gw(
            f'/api/v1/cart/items/{product_id}/',
            method='PATCH',
            token=_token(request),
            data={'quantity': quantity},
        )

    _refresh_session_cart_from_service(request)
    return JsonResponse({'cart': request.session.get('cart', {})})


@csrf_exempt
def remove_from_cart(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    product_id = str(data.get('product_id', ''))
    if product_id:
        _gw(f'/api/v1/cart/items/{product_id}/', method='DELETE', token=_token(request), data={})

    _refresh_session_cart_from_service(request)
    return JsonResponse({'cart': request.session.get('cart', {})})


def my_cart(request):
    guard = _require_login(request)
    if guard:
        return guard

    cart_items, total = _build_cart_items_from_service(request)
    similar_products = _similar_products_for_cart(cart_items, token=_token(request))

    return render(request, 'cart.html', {
        'cart_items': cart_items,
        'total':      total,
        'similar_products': similar_products,
        'user':       _payload(request),
        'role':       _role(request),
        'cart_count': len(cart_items),
        'cart_error': request.session.pop('cart_error', ''),
    })


def _normalize_selected_ids(raw_values):
    selected = []
    for raw in raw_values:
        if not raw:
            continue
        parts = [p.strip() for p in str(raw).split(',')]
        for p in parts:
            if p and p not in selected:
                selected.append(p)
    return selected


def _filter_cart_items(cart_items, selected_ids):
    if not selected_ids:
        return cart_items
    selected_set = set(selected_ids)
    return [i for i in cart_items if i.get('product_id') in selected_set]


def _saved_addresses(request):
    addresses, _ = _gw('/api/v1/users/addresses/', token=_token(request))
    return addresses if isinstance(addresses, list) else []


def _checkout_address_from_post(request, addresses):
    mode = (request.POST.get('address_mode') or ('saved' if addresses else 'new')).strip()
    selected_id = request.POST.get('saved_address_id', '').strip()

    if mode == 'saved' and addresses:
        selected = None
        if selected_id:
            selected = next((item for item in addresses if str(item.get('id')) == selected_id), None)
        if selected is None:
            selected = addresses[0]
            selected_id = str(selected.get('id', ''))
        return (selected.get('address') or '').strip(), 'saved', selected_id

    raw_address = (
        request.POST.get('new_shipping_address')
        or request.POST.get('shipping_address')
        or ''
    ).strip()
    return raw_address, 'new', selected_id


def checkout(request):
    guard = _require_login(request)
    if guard:
        return guard

    message = ''
    addresses = _saved_addresses(request)
    selected_address_id = ''
    address_mode = 'saved' if addresses else 'new'
    new_shipping_address = ''
    selected_ids = _normalize_selected_ids(
        request.POST.getlist('selected_product_ids') if request.method == 'POST'
        else request.GET.getlist('selected')
    )

    if request.method == 'POST':
        cart_items_all, _ = _build_cart_items_from_service(request)
        selected_items = _filter_cart_items(cart_items_all, selected_ids)
        if not selected_items:
            message = 'Vui lòng chọn ít nhất 1 sản phẩm để checkout.'
            return render(request, 'checkout.html', {
                'cart_items': [],
                'total':      0.0,
                'user':       _payload(request),
                'role':       _role(request),
                'message':    message,
                'selected_ids': selected_ids,
                'addresses': addresses,
                'address_mode': address_mode,
                'selected_address_id': selected_address_id,
                'new_shipping_address': new_shipping_address,
            })

        raw_address, address_mode, selected_address_id = _checkout_address_from_post(request, addresses)
        new_shipping_address = request.POST.get('new_shipping_address', '').strip()
        if not raw_address:
            message = 'Vui lòng chọn địa chỉ đã lưu hoặc nhập địa chỉ nhận hàng mới.'
            total = sum(float(i.get('subtotal', 0) or 0) for i in selected_items)
            return render(request, 'checkout.html', {
                'cart_items': selected_items,
                'total': total,
                'user': _payload(request),
                'role': _role(request),
                'message': message,
                'selected_ids': selected_ids,
                'addresses': addresses,
                'address_mode': address_mode,
                'selected_address_id': selected_address_id,
                'new_shipping_address': new_shipping_address,
            })

        payload = {
            'shipping_address': _build_shipping_snapshot(request, raw_address),
            'shipping_method': (request.POST.get('shipping_method', 'STANDARD') or 'STANDARD').strip().upper(),
            'payment_method': _payment_method_value(request.POST.get('payment_method', 'COD')),
        }
        selected_set = set([i.get('product_id') for i in selected_items])
        removed_items = [i for i in cart_items_all if i.get('product_id') not in selected_set]

        for item in removed_items:
            _gw(
                f"/api/v1/cart/items/{item.get('product_id')}/",
                method='DELETE',
                token=_token(request),
                data={},
            )

        body, status = _gw('/api/v1/orders/', method='POST', token=_token(request), data=payload, timeout=10)

        for item in removed_items:
            _gw(
                '/api/v1/cart/items/',
                method='POST',
                token=_token(request),
                data={
                    'product_id': item.get('product_id'),
                    'quantity': int(item.get('quantity', 1) or 1),
                },
            )
        if status in (200, 201):
            _refresh_session_cart_from_service(request)
            return redirect('my_orders')
        message = body.get('error', 'Lỗi khi tạo đơn hàng')

    cart_items_all, _ = _build_cart_items_from_service(request)
    cart_items = _filter_cart_items(cart_items_all, selected_ids)
    total = sum(float(i.get('subtotal', 0) or 0) for i in cart_items)

    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'total':      total,
        'user':       _payload(request),
        'role':       _role(request),
        'message':    message,
        'selected_ids': selected_ids,
        'addresses': addresses,
        'address_mode': address_mode,
        'selected_address_id': selected_address_id,
        'new_shipping_address': new_shipping_address,
    })


def my_orders(request):
    guard = _require_login(request)
    if guard:
        return guard

    user_id = _payload(request).get('user_id')
    orders, _ = _gw('/api/v1/orders/', token=_token(request), params={'user_id': user_id})
    if not isinstance(orders, list):
        orders = orders.get('results', []) if isinstance(orders, dict) else []

    product_cache = {}
    for order in orders:
        items = order.get('items', []) if isinstance(order, dict) else []
        for item in items:
            product_id = str(item.get('product_id', ''))
            if not product_id:
                continue
            if product_id not in product_cache:
                product, status = _gw(f'/api/v1/catalog/products/{product_id}/', token=_token(request))
                product_cache[product_id] = product if status == 200 and isinstance(product, dict) else {}
            p = product_cache.get(product_id, {})
            item['product_name'] = p.get('name') or f"Product {product_id[:8]}"
            item['product_image_url'] = p.get('image_url', '')

    return render(request, 'orders.html', {
        'orders': orders,
        'user':   _payload(request),
        'role':   _role(request),
        'cart_count': len(request.session.get('cart', {})),
    })


# ── Staff pages ───────────────────────────────────────────────────

def _optional_float(value):
    value = (value or '').strip()
    if not value:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _profile_payload_from_post(request):
    data = {
        'first_name': request.POST.get('first_name', '').strip(),
        'last_name': request.POST.get('last_name', '').strip(),
        'email': request.POST.get('email', '').strip(),
        'date_of_birth': request.POST.get('date_of_birth') or None,
        'gender': request.POST.get('gender', '').strip(),
        'avatar_url': request.POST.get('avatar_url', '').strip(),
        'height': _optional_float(request.POST.get('height')),
        'weight': _optional_float(request.POST.get('weight')),
        'foot_length': _optional_float(request.POST.get('foot_length')),
    }
    phone = request.POST.get('phone_number', '').strip()
    if phone:
        data['phone_number'] = phone
    return data


def _address_lines_from_post(request):
    raw = request.POST.get('addresses', '')
    lines = []
    for line in raw.replace('\r\n', '\n').split('\n'):
        address = line.strip()
        if address:
            lines.append(address)
    return lines


def profile(request):
    guard = _require_login(request)
    if guard:
        return guard

    if _role(request) != 'customer':
        return _redirect_by_role(request)

    message = ''
    message_type = ''
    token = _token(request)

    if request.method == 'POST':
        profile_data = _profile_payload_from_post(request)
        body, status = _gw('/api/v1/users/me/', method='PUT', token=token, data=profile_data, timeout=10)
        if status == 200:
            old_addresses, _ = _gw('/api/v1/users/addresses/', token=token)
            if not isinstance(old_addresses, list):
                old_addresses = []
            for item in old_addresses:
                address_id = item.get('id')
                if address_id:
                    _gw(f'/api/v1/users/addresses/{address_id}/', method='DELETE', token=token, data={})

            for address in _address_lines_from_post(request):
                _gw('/api/v1/users/addresses/', method='POST', token=token, data={'address': address})

            message = 'Cập nhật thông tin tài khoản thành công.'
            message_type = 'success'
        else:
            message = body.get('error') or 'Cập nhật thông tin thất bại. Vui lòng kiểm tra lại dữ liệu.'
            if isinstance(body, dict) and not body.get('error'):
                message = '; '.join(f'{k}: {v}' for k, v in body.items()) or message
            message_type = 'error'

    user_profile, status = _gw('/api/v1/users/me/', token=token)
    if status != 200 or not isinstance(user_profile, dict):
        user_profile = {}

    addresses, _ = _gw('/api/v1/users/addresses/', token=token)
    if not isinstance(addresses, list):
        addresses = []

    favorites, _ = _gw('/api/v1/users/favorites/', token=token)
    if not isinstance(favorites, list):
        favorites = []

    _refresh_session_cart_from_service(request)

    return render(request, 'profile.html', {
        'profile': user_profile,
        'addresses': addresses,
        'addresses_text': '\n'.join(item.get('address', '') for item in addresses),
        'favorites': favorites,
        'favorite_count': len(favorites),
        'message': message,
        'message_type': message_type,
        'user': _payload(request),
        'role': _role(request),
        'cart_count': len(request.session.get('cart', {})),
    })


def staff_dashboard(request):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard

    products, _ = _gw('/api/v1/catalog/products/', token=_token(request))
    products = products if isinstance(products, list) else []
    stats = {
        'total_products': len(products),
        'total_stock':    sum(p.get('stock', 0) for p in products),
        'total_sold':     sum(p.get('sold_count', 0) for p in products),
        'low_stock':      [p for p in products if p.get('stock', 0) < 5],
    }
    return render(request, 'staff_dashboard.html', {
        'stats': stats,
        'user':  _payload(request),
        'role':  _role(request),
    })


def product_list(request):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard

    message = ''
    if request.method == 'POST':
        product_type = request.POST.get('product_type', 'book')
        data = {
            'name':         request.POST.get('name'),
            'price':        request.POST.get('price'),
            'stock':        request.POST.get('stock', 0),
            'description':  request.POST.get('description', ''),
            'image_url':    request.POST.get('image_url', ''),
            'tags':         request.POST.get('tags', ''),
            'category':     request.POST.get('category') or None,
            # book
            'author':       request.POST.get('author', ''),
            'publisher':    request.POST.get('publisher', ''),
            'isbn':         request.POST.get('isbn', ''),
            'pages':        request.POST.get('pages') or None,
            'language':     request.POST.get('language', ''),
            'publish_year': request.POST.get('publish_year') or None,
            # electronics
            'brand':        request.POST.get('brand', ''),
            'model_number': request.POST.get('model_number', ''),
            'specs':        request.POST.get('specs', ''),
            # fashion
            'sizes':        request.POST.get('sizes', ''),
            'colors':       request.POST.get('colors', ''),
            'material':     request.POST.get('material', ''),
        }
        data['discriminator'] = product_type
        _, status = _gw('/api/v1/admin/catalog/products/', method='POST', token=_token(request), data=data)
        message = 'Thêm sản phẩm thành công' if status == 201 else f'Lỗi {status}'

    products, _ = _gw('/api/v1/catalog/products/', token=_token(request))
    products = products if isinstance(products, list) else []
    categories, _ = _gw('/api/v1/catalog/categories/')
    categories = categories if isinstance(categories, list) else []

    return render(request, 'products.html', {
        'products':   products,
        'categories': categories,
        'message':    message,
        'user':       _payload(request),
        'role':       _role(request),
    })


def product_edit(request, product_id):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard

    message = ''
    if request.method == 'POST':
        data = {k: v for k, v in request.POST.items() if k != 'csrfmiddlewaretoken'}
        _, status = _gw(f'/api/v1/admin/catalog/products/{product_id}/',
                        method='PUT', token=_token(request), data=data)
        if status in (200, 201):
            return redirect('product_list')
        message = f'Lỗi {status}'

    product, _ = _gw(f'/api/v1/catalog/products/{product_id}/', token=_token(request))
    return render(request, 'edit_product.html', {
        'product': product,
        'message': message,
        'user':    _payload(request),
        'role':    _role(request),
    })


def product_delete(request, product_id):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard
    if request.method == 'POST':
        _gw(f'/api/v1/admin/catalog/products/{product_id}/', method='DELETE', token=_token(request))
    return redirect('product_list')


# Staff product overrides. These keep the old routes but send payloads matching
# product-service serializers: relation fields must be *_id, not display text.
def _build_product_create_payload(request, token):
    product_type = _normalize_product_type(request.POST.get('product_type', 'book'))
    data = {
        'name': request.POST.get('name'),
        'price': request.POST.get('price'),
        'stock': request.POST.get('stock', 0),
        'description': request.POST.get('description', ''),
        'image_url': request.POST.get('image_url', ''),
        'tags': request.POST.get('tags', ''),
        'status': 'SELLING',
        'origin': 'Vietnam',
        'discriminator': product_type,
    }

    category = request.POST.get('category')
    if category:
        data['category_id'] = category

    if product_type == 'book':
        author_id = _ensure_catalog_ref('/api/v1/catalog/authors/', request.POST.get('author'), token=token)
        publisher_id = _ensure_catalog_ref('/api/v1/catalog/publishers/', request.POST.get('publisher'), token=token)
        if author_id:
            data['author_id'] = author_id
        if publisher_id:
            data['publisher_id'] = publisher_id
        data.update({
            'isbn': request.POST.get('isbn', ''),
            'pages': request.POST.get('pages') or None,
            'language': request.POST.get('language') or 'Vietnamese',
            'publish_year': request.POST.get('publish_year') or None,
        })
    elif product_type == 'electronic':
        brand_id = _ensure_catalog_ref('/api/v1/catalog/brands/', request.POST.get('brand'), token=token)
        if brand_id:
            data['brand_id'] = brand_id
        data.update({
            'model': request.POST.get('model_number', ''),
            'model_number': request.POST.get('model_number', ''),
            'specs': request.POST.get('specs', ''),
            'condition': 'New',
        })
    elif product_type == 'fashion':
        brand_id = _ensure_catalog_ref('/api/v1/catalog/brands/', request.POST.get('brand'), token=token)
        if brand_id:
            data['brand_id'] = brand_id
        data.update({
            'sizes': request.POST.get('sizes', ''),
            'colors': request.POST.get('colors', ''),
            'material': request.POST.get('material') or 'Other',
            'gender': 'Unisex',
            'season': 'All',
        })

    return data, product_type


def product_list(request):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard

    if request.method == 'POST':
        return redirect('product_create')

    products, _ = _gw('/api/v1/catalog/products/', token=_token(request))
    products = products if isinstance(products, list) else []
    message = request.session.pop('product_message', '')

    return render(request, 'products.html', {
        'products': products,
        'message': message,
        'user': _payload(request),
        'role': _role(request),
    })


def product_create(request):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard

    message = ''
    selected_type = _normalize_product_type(request.POST.get('product_type', 'book'))
    token = _token(request)

    categories, _ = _gw('/api/v1/catalog/categories/')
    categories = categories if isinstance(categories, list) else []

    if request.method == 'POST':
        data, selected_type = _build_product_create_payload(request, token)
        body, status = _gw('/api/v1/admin/catalog/products/', method='POST', token=token, data=data)
        if status == 201:
            request.session['product_message'] = 'Thêm sản phẩm thành công'
            return redirect('product_list')
        message = f'Lỗi {status}: {body}'

    return render(request, 'product_create.html', {
        'categories': categories,
        'message': message,
        'form': request.POST if request.method == 'POST' else {},
        'selected_type': selected_type,
        'user': _payload(request),
        'role': _role(request),
    })


def product_edit(request, product_id):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard

    message = ''
    token = _token(request)
    product, _ = _gw(f'/api/v1/catalog/products/{product_id}/', token=token)

    if request.method == 'POST':
        product_type = _normalize_product_type(product.get('discriminator') if isinstance(product, dict) else '')
        data = {
            k: v for k, v in request.POST.items()
            if k not in ('csrfmiddlewaretoken', 'author', 'publisher', 'brand')
        }
        if product_type == 'book':
            author_id = _ensure_catalog_ref('/api/v1/catalog/authors/', request.POST.get('author'), token=token)
            publisher_id = _ensure_catalog_ref('/api/v1/catalog/publishers/', request.POST.get('publisher'), token=token)
            if author_id:
                data['author_id'] = author_id
            if publisher_id:
                data['publisher_id'] = publisher_id
        elif product_type in ('electronic', 'fashion'):
            brand_id = _ensure_catalog_ref('/api/v1/catalog/brands/', request.POST.get('brand'), token=token)
            if brand_id:
                data['brand_id'] = brand_id

        body, status = _gw(f'/api/v1/admin/catalog/products/{product_id}/', method='PUT', token=token, data=data)
        if status in (200, 201):
            return redirect('product_list')
        message = f'Lỗi {status}: {body}'
        product, _ = _gw(f'/api/v1/catalog/products/{product_id}/', token=token)

    if isinstance(product, dict):
        product['author_name'] = _relation_name(product.get('author'))
        product['publisher_name'] = _relation_name(product.get('publisher'))
        product['brand_name'] = _relation_name(product.get('brand'))

    return render(request, 'edit_product.html', {
        'product': product,
        'message': message,
        'user': _payload(request),
        'role': _role(request),
    })


def product_delete(request, product_id):
    guard = _require_role(request, ['staff', 'admin'])
    if guard:
        return guard
    if request.method == 'POST':
        _gw(f'/api/v1/admin/catalog/products/{product_id}/', method='DELETE', token=_token(request))
    return redirect('product_list')


# ── Admin pages ───────────────────────────────────────────────────

def dashboard(request):
    guard = _require_role(request, ['admin'])
    if guard:
        return guard

    health_paths = {
        'users': '/api/users/health/',
        'products': '/api/products/health/',
        'cart': '/api/cart/health/',
        'orders': '/api/orders/health/',
        'payments': '/api/payments/health/',
        'shipping': '/api/shipping/health/',
        'ai': '/api/v1/ai/health/',
    }
    service_health = {}
    for name, path in health_paths.items():
        _, status = _gw(path, timeout=3)
        service_health[name] = 'OK' if status < 400 else 'ERROR'

    users, _ = _gw('/api/v1/management/customers/', token=_token(request))
    users = users if isinstance(users, list) else []

    return render(request, 'dashboard.html', {
        'service_health': service_health,
        'users':          users,
        'user':           _payload(request),
        'role':           _role(request),
    })


def admin_users(request):
    guard = _require_role(request, ['admin'])
    if guard:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    users, status = _gw('/api/v1/management/customers/', token=_token(request))
    return JsonResponse(users, safe=False, status=status)


def product_ratings_batch(request):
    """GET /api/comment-rate/ratings/?product_ids=1,2,3 — proxy to comment-rate-service."""
    ids = request.GET.get('product_ids', '')
    body, status = _gw('/api/v1/reviews/ratings/', params={'product_ids': ids})
    return JsonResponse(body, safe=False, status=status)


@csrf_exempt
def ai_chat(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    body, status = _gw('/api/v1/ai/chatbot/', method='POST', token=_token(request), data={
        'message': data.get('message', ''),
        'user_id': data.get('user_id'),
        'top_k':   data.get('top_k', 5),
    }, timeout=15)
    if status == 503:
        return JsonResponse({
            'answer': 'Dịch vụ AI tạm thời không khả dụng.',
            'recommendations': [], 'details': [],
        })
    return JsonResponse(body, status=status, safe=False)


def create_order(request):
    guard = _require_role(request, ['admin', 'staff'])
    if guard:
        return guard

    message = ''
    if request.method == 'POST':
        body, status = _gw('/api/v1/orders/', method='POST', token=_token(request), data={
            'shipping_address': _build_shipping_snapshot(request, request.POST.get('shipping_address', '').strip()),
            'shipping_method':  (request.POST.get('shipping_method', 'STANDARD') or 'STANDARD').strip().upper(),
            'payment_method':   _payment_method_value(request.POST.get('payment_method', 'COD')),
        }, timeout=10)
        message = 'Tạo đơn thành công' if status in (200, 201) else f'Lỗi: {body.get("error", status)}'

    return render(request, 'create_order.html', {
        'message': message,
        'user':    _payload(request),
        'role':    _role(request),
    })
