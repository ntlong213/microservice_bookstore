import jwt
import os
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer

JWT_SECRET = os.environ.get('JWT_SECRET', 'jwt-secret-key-2024')
PRODUCT_SERVICE_URL = os.environ.get('PRODUCT_SERVICE_URL', 'http://product-service:8000')


def _get_user_id(request):
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if not token:
        return None, "No token provided"
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        return payload.get('user_id'), None
    except jwt.ExpiredSignatureError:
        return None, "Token expired"
    except jwt.InvalidTokenError:
        return None, "Invalid token"


def _get_product(product_id):
    try:
        r = requests.get(
            f"{PRODUCT_SERVICE_URL}/api/products/{product_id}/", timeout=5
        )
        if r.status_code == 200:
            return r.json(), None
        return None, "Product not found"
    except Exception:
        return None, "Product service unavailable"


# ── Health ────────────────────────────────────────────────────────────────────

class HealthCheck(APIView):
    def get(self, request):
        return Response({"status": "ok", "service": "cart-service"})


# ── Cart ──────────────────────────────────────────────────────────────────────

class CartView(APIView):
    """GET /api/cart/ — lấy thông tin giỏ hàng hiện tại.
    DELETE /api/cart/ — xóa toàn bộ giỏ hàng (dùng sau khi tạo đơn)."""
    def get(self, request):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            cart = Cart.objects.get(user_id=user_id)
        except Cart.DoesNotExist:
            cart = Cart.objects.create(user_id=user_id)
        return Response(CartSerializer(cart).data)

    def delete(self, request):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            cart = Cart.objects.get(user_id=user_id)
            CartItem.objects.filter(cart=cart).delete()
        except Cart.DoesNotExist:
            pass
        return Response({"message": "Cart cleared"})


class CartAddView(APIView):
    """POST /api/cart/add/ — thêm sản phẩm vào giỏ hoặc tăng số lượng."""
    def post(self, request):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)

        product_id = request.data.get('product_id')
        try:
            quantity = int(request.data.get('quantity', 1) or 1)
        except (TypeError, ValueError):
            return Response({"error": "quantity must be an integer"}, status=400)

        if not product_id:
            return Response({"error": "product_id is required"}, status=400)
        if quantity <= 0:
            return Response({"error": "quantity must be positive"}, status=400)

        product, err = _get_product(product_id)
        if err:
            return Response({"error": err}, status=400)

        cart, _ = Cart.objects.get_or_create(user_id=user_id)
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product_id=product_id,
            defaults={
                'quantity': quantity,
                'sales_price': product.get('price', 0),
            }
        )
        if not created:
            item.quantity += quantity
            item.save(update_fields=['quantity'])

        return Response(CartSerializer(cart).data, status=201 if created else 200)


class CartUpdateView(APIView):
    """PATCH /api/cart/update/ — cập nhật số lượng sản phẩm."""
    def patch(self, request):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)

        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity')

        if not product_id or quantity is None:
            return Response({"error": "product_id and quantity are required"}, status=400)

        quantity = int(quantity)
        try:
            cart = Cart.objects.get(user_id=user_id)
            item = CartItem.objects.get(cart=cart, product_id=product_id)
        except (Cart.DoesNotExist, CartItem.DoesNotExist):
            return Response({"error": "Item not found in cart"}, status=404)

        if quantity <= 0:
            item.delete()
            return Response({"message": "Item removed from cart"})

        item.quantity = quantity
        item.save(update_fields=['quantity'])
        return Response(CartSerializer(cart).data)


class CartRemoveView(APIView):
    """DELETE /api/cart/remove/ — xóa một hoặc nhiều sản phẩm khỏi giỏ."""
    def delete(self, request):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)

        product_ids = request.data.get('product_ids', [])
        product_id = request.data.get('product_id')

        if product_id and not product_ids:
            product_ids = [product_id]

        if not product_ids:
            return Response({"error": "product_id or product_ids is required"}, status=400)

        try:
            cart = Cart.objects.get(user_id=user_id)
        except Cart.DoesNotExist:
            return Response({"error": "Cart not found"}, status=404)

        CartItem.objects.filter(cart=cart, product_id__in=product_ids).delete()
        return Response(CartSerializer(cart).data)
