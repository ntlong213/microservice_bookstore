"""
API Gateway - JSON proxy.
Routes incoming API paths to microservices and supports
both legacy (/api/*) and standard v1 (/api/v1/*) contracts.
"""
import json
import logging
import requests
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt

logger = logging.getLogger(__name__)

USER_SERVICE_URL = getattr(settings, 'USER_SERVICE_URL', 'http://user-service:8001')
PRODUCT_SERVICE_URL = getattr(settings, 'PRODUCT_SERVICE_URL', 'http://product-service:8002')
CART_SERVICE_URL = getattr(settings, 'CART_SERVICE_URL', 'http://cart-service:8003')
ORDER_SERVICE_URL = getattr(settings, 'ORDER_SERVICE_URL', 'http://order-service:8004')
PAYMENT_SERVICE_URL = getattr(settings, 'PAYMENT_SERVICE_URL', 'http://payment-service:8005')
SHIPPING_SERVICE_URL = getattr(settings, 'SHIPPING_SERVICE_URL', 'http://shipping-service:8006')
AI_SERVICE_URL = getattr(settings, 'AI_SERVICE_URL', 'http://ai-service:8007')
COMMENT_RATE_SERVICE_URL = getattr(settings, 'COMMENT_RATE_SERVICE_URL', 'http://comment-rate-service:8008')

# Legacy route prefix -> service URL (kept for backward compatibility)
LEGACY_ROUTE_MAP = [
    ('/api/management/', USER_SERVICE_URL),
    ('/api/users/', USER_SERVICE_URL),
    ('/api/admin/products/', PRODUCT_SERVICE_URL),
    ('/api/products/', PRODUCT_SERVICE_URL),
    ('/api/categories/', PRODUCT_SERVICE_URL),
    ('/api/brands/', PRODUCT_SERVICE_URL),
    ('/api/authors/', PRODUCT_SERVICE_URL),
    ('/api/publishers/', PRODUCT_SERVICE_URL),
    ('/api/cart/', CART_SERVICE_URL),
    ('/api/orders/', ORDER_SERVICE_URL),
    ('/api/payments/', PAYMENT_SERVICE_URL),
    ('/api/shipping/', SHIPPING_SERVICE_URL),
    ('/api/ai/', AI_SERVICE_URL),
    ('/api/comment-rate/', COMMENT_RATE_SERVICE_URL),
]


def _ensure_trailing_slash(path: str) -> str:
    if not path.endswith('/'):
        return f'{path}/'
    return path


def _merge_json_body(raw_body: bytes, extra: dict | None) -> bytes:
    if not extra:
        return raw_body

    payload = {}
    if raw_body:
        try:
            payload = json.loads(raw_body.decode('utf-8'))
        except Exception:
            payload = {}

    if not isinstance(payload, dict):
        payload = {}

    payload.update(extra)
    return json.dumps(payload).encode('utf-8')


def _resolve_ai_compat(normalized: str) -> tuple[str, dict | None]:
    """
    Map AI v1/legacy gateway paths to endpoints that are compatible with both
    old and new ai-service versions.
    """
    suffix = ""
    if normalized.startswith('/api/v1/ai/'):
        suffix = normalized[len('/api/v1/ai/'):]
    elif normalized.startswith('/api/ai/'):
        suffix = normalized[len('/api/ai/'):]

    if not suffix or suffix == '/':
        return '/docs', None

    if suffix.startswith('health'):
        return '/docs', None
    if suffix.startswith('chatbot'):
        return '/chatbot', None
    if suffix.startswith('behavior'):
        return '/behavior', None
    if suffix.startswith('recommendations'):
        return '/ai/recommend/', None
    if suffix.startswith('recommend'):
        return '/recommend', None
    if suffix.startswith('search/vector'):
        return '/ai/search/vector/', None
    if suffix.startswith('lstm/train/status'):
        return '/ai/lstm/train/status/', None
    if suffix.startswith('lstm/train'):
        return '/ai/lstm/train/', None
    if suffix.startswith('stats/funnel'):
        return '/ai/stats/funnel/', None
    if suffix.startswith('graph/similar/'):
        product_id = suffix[len('graph/similar/'):].strip('/')
        return f'/graph/similar/{product_id}', None
    if suffix.startswith('graph/interests/'):
        user_id = suffix[len('graph/interests/'):].strip('/')
        return f'/graph/interests/{user_id}', None
    if suffix.startswith('graph/funnel'):
        return '/graph/funnel', None
    if suffix.startswith('graph/stats'):
        return '/graph/stats', None
    if suffix.startswith('graph/categories'):
        return '/graph/categories', None
    if suffix.startswith('rag/chat'):
        return '/rag/chat', None
    if suffix.startswith('vector/search'):
        return '/vector/search', None
    if suffix.startswith('vector/sync'):
        return '/vector/sync', None
    if suffix.startswith('recommend/sequential/'):
        user_id = suffix[len('recommend/sequential/'):].strip('/')
        return f'/recommend/sequential/{user_id}', None

    # Fall back to direct v1 route for unknown endpoints.
    return normalized, None


def _resolve_v1_target(method: str, path: str):
    """
    Resolve API v1 path to target service + legacy internal path.
    Returns: (service_url, target_path, body_extra_dict_or_none)
    """
    normalized = _ensure_trailing_slash(path)

    # Auth/User
    exact_auth = {
        '/api/v1/auth/register/customer/': '/api/users/auth/register/',
        '/api/v1/auth/login/customer/': '/api/users/auth/login/customer/',
        '/api/v1/auth/login/staff/': '/api/management/auth/login/staff/',
        '/api/v1/auth/login/admin/': '/api/management/auth/login/admin/',
        '/api/v1/auth/logout/': '/api/users/auth/logout/',
        '/api/v1/auth/validate/': '/api/users/auth/validate/',
        '/api/v1/users/me/': '/api/users/me/customer/',
    }
    if normalized in exact_auth:
        return USER_SERVICE_URL, exact_auth[normalized], None

    if normalized.startswith('/api/v1/users/addresses/'):
        suffix = normalized[len('/api/v1/users/addresses/'):]
        return USER_SERVICE_URL, f'/api/users/addresses/{suffix}', None

    if normalized.startswith('/api/v1/users/favorites/'):
        suffix = normalized[len('/api/v1/users/favorites/'):]
        return USER_SERVICE_URL, f'/api/users/favorites/{suffix}', None

    if normalized.startswith('/api/v1/management/'):
        suffix = normalized[len('/api/v1/management/'):]
        return USER_SERVICE_URL, f'/api/management/{suffix}', None

    # Catalog
    if normalized == '/api/v1/catalog/homepage/':
        return PRODUCT_SERVICE_URL, '/api/products/homepage/', None
    if normalized == '/api/v1/catalog/categories/tree/':
        return PRODUCT_SERVICE_URL, '/api/categories/all/', None

    catalog_prefixes = [
        ('/api/v1/catalog/products/', '/api/products/'),
        ('/api/v1/catalog/categories/', '/api/categories/'),
        ('/api/v1/catalog/brands/', '/api/brands/'),
        ('/api/v1/catalog/authors/', '/api/authors/'),
        ('/api/v1/catalog/publishers/', '/api/publishers/'),
        ('/api/v1/admin/catalog/products/', '/api/admin/products/'),
    ]
    for src, dst in catalog_prefixes:
        if normalized.startswith(src):
            suffix = normalized[len(src):]
            return PRODUCT_SERVICE_URL, f'{dst}{suffix}', None

    # Cart
    if normalized == '/api/v1/cart/':
        return CART_SERVICE_URL, '/api/cart/', None

    if normalized == '/api/v1/cart/items/':
        if method.upper() == 'POST':
            return CART_SERVICE_URL, '/api/cart/add/', None
        return CART_SERVICE_URL, '/api/cart/', None

    if normalized.startswith('/api/v1/cart/items/'):
        suffix = normalized[len('/api/v1/cart/items/'):].strip('/')
        if not suffix:
            return CART_SERVICE_URL, '/api/cart/', None

        if method.upper() == 'PATCH':
            return CART_SERVICE_URL, '/api/cart/update/', {'product_id': suffix}

        if method.upper() == 'DELETE':
            return CART_SERVICE_URL, '/api/cart/remove/', {'product_id': suffix}

    # Orders
    if normalized.startswith('/api/v1/orders/'):
        suffix = normalized[len('/api/v1/orders/'):]
        return ORDER_SERVICE_URL, f'/api/orders/{suffix}', None

    # Payments
    if normalized == '/api/v1/payments/':
        if method.upper() == 'POST':
            return PAYMENT_SERVICE_URL, '/api/payments/create/', None
        return PAYMENT_SERVICE_URL, '/api/payments/', None

    if normalized.startswith('/api/v1/payments/'):
        suffix = normalized[len('/api/v1/payments/'):]
        return PAYMENT_SERVICE_URL, f'/api/payments/{suffix}', None

    # Shipping
    if normalized == '/api/v1/shipping/shipments/':
        if method.upper() == 'POST':
            return SHIPPING_SERVICE_URL, '/api/shipping/create/', None
        return SHIPPING_SERVICE_URL, '/api/shipping/shipments/', None

    if normalized.startswith('/api/v1/shipping/tracking/'):
        suffix = normalized[len('/api/v1/shipping/tracking/'):]
        return SHIPPING_SERVICE_URL, f'/api/shipping/track/{suffix}', None

    if normalized.startswith('/api/v1/shipping/'):
        suffix = normalized[len('/api/v1/shipping/'):]
        return SHIPPING_SERVICE_URL, f'/api/shipping/{suffix}', None

    # Reviews (service provides direct /api/v1/reviews/* endpoints)
    if normalized.startswith('/api/v1/reviews/'):
        return COMMENT_RATE_SERVICE_URL, normalized, None

    # AI (compatible mapping for old and new ai-service versions)
    if normalized.startswith('/api/v1/ai/'):
        target_path, extra = _resolve_ai_compat(normalized)
        return AI_SERVICE_URL, target_path, extra

    return None, None, None


def _resolve_target(method: str, path: str):
    # v1 first
    if path.startswith('/api/v1/'):
        service, target_path, extra = _resolve_v1_target(method, path)
        if service:
            return service, target_path, extra

    normalized = _ensure_trailing_slash(path)

    # Legacy AI compatibility mapping
    if normalized.startswith('/api/ai/'):
        target_path, extra = _resolve_ai_compat(normalized)
        return AI_SERVICE_URL, target_path, extra

    # Legacy map
    for prefix, base_url in LEGACY_ROUTE_MAP:
        if path.startswith(prefix):
            return base_url, path, None

    return None, None, None


def health_check(request):
    return JsonResponse({'status': 'ok', 'service': 'api-gateway'})


@csrf_exempt
def proxy(request, path):
    """Proxy /api/<path> -> microservice."""
    full_path = f'/api/{path}'
    service_url, target_path, body_extra = _resolve_target(request.method, full_path)
    if not service_url:
        return JsonResponse({'error': f'No service for path: {full_path}'}, status=404)

    target_url = f'{service_url}{target_path}'
    if request.GET:
        target_url += '?' + request.GET.urlencode()

    headers = {
        k: v for k, v in request.headers.items()
        if k.lower() not in ('host', 'content-length')
    }
    outgoing_body = _merge_json_body(request.body, body_extra)

    try:
        resp = requests.request(
            method=request.method,
            url=target_url,
            headers=headers,
            data=outgoing_body,
            timeout=10,
        )
        content_type = resp.headers.get('Content-Type', 'application/json')
        if 'application/json' in content_type:
            try:
                return JsonResponse(resp.json(), status=resp.status_code, safe=False)
            except Exception:
                pass
        return HttpResponse(resp.content, status=resp.status_code, content_type=content_type)
    except requests.Timeout:
        return JsonResponse({'error': 'Service timeout'}, status=504)
    except Exception as exc:
        logger.error(f"Proxy error for {target_url}: {exc}")
        return JsonResponse({'error': 'Service unavailable'}, status=503)
