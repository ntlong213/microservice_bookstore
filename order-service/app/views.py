import jwt
import os
import requests
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Order, OrderItem, OrderTimeline, OrderPayment, OrderStatus, PaymentStatus
from .serializers import OrderSerializer, CreateOrderSerializer, OrderTimelineSerializer

JWT_SECRET = os.environ.get('JWT_SECRET', 'jwt-secret-key-2024')
CART_SERVICE_URL = os.environ.get('CART_SERVICE_URL', 'http://cart-service:8003')
PRODUCT_SERVICE_URL = os.environ.get('PRODUCT_SERVICE_URL', 'http://product-service:8002')
PAYMENT_SERVICE_URL = os.environ.get('PAYMENT_SERVICE_URL', 'http://payment-service:8005')
SHIPPING_SERVICE_URL = os.environ.get('SHIPPING_SERVICE_URL', 'http://shipping-service:8006')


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


# ── Health ────────────────────────────────────────────────────────────────────

class HealthCheck(APIView):
    def get(self, request):
        return Response({"status": "ok", "service": "order-service"})


# ── Order List / Create ───────────────────────────────────────────────────────

class OrderListCreateView(APIView):
    def get(self, request):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)
        orders = Order.objects.filter(user_id=user_id)
        return Response(OrderSerializer(orders, many=True).data)

    def post(self, request):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)

        s = CreateOrderSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data

        # 1. Lấy giỏ hàng
        try:
            headers = {'Authorization': request.headers.get('Authorization', '')}
            cart_r = requests.get(f"{CART_SERVICE_URL}/api/cart/", headers=headers, timeout=5)
            if cart_r.status_code != 200:
                return Response({"error": "Cart not found or empty"}, status=400)
            cart_data = cart_r.json()
            cart_items = cart_data.get('items', [])
        except Exception:
            return Response({"error": "Cart service unavailable"}, status=503)

        if not cart_items:
            return Response({"error": "Cart is empty"}, status=400)

        # 2. Tính tổng tiền
        total_price = sum(
            float(item.get('sales_price', 0)) * int(item.get('quantity', 1))
            for item in cart_items
        )

        shipping_fee_map = {'STANDARD': 30000, 'EXPRESS': 60000, 'SAME_DAY': 100000}
        shipping_fee = shipping_fee_map.get(data['shipping_method'], 30000)

        # 3. Tạo Order
        order = Order.objects.create(
            user_id=user_id,
            total_price=total_price,
            shipping_fee=shipping_fee,
            status=OrderStatus.PENDING,
            shipping_method=data['shipping_method'],
            shipping_address=data['shipping_address'],
            note=data.get('note', ''),
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product_id=item['product_id'],
                quantity=item['quantity'],
                sales_price=item['sales_price'],
            )

        # 4. Tạo stock reservation cho từng sản phẩm
        for item in cart_items:
            try:
                requests.post(
                    f"{PRODUCT_SERVICE_URL}/api/products/reservations/",
                    json={
                        'product': str(item['product_id']),
                        'order_id': str(order.id),
                        'quantity': item['quantity'],
                        'status': 'NEW',
                        'expires_at': (timezone.now() + timezone.timedelta(minutes=30)).isoformat(),
                    },
                    timeout=5,
                )
            except Exception:
                pass

        # 5. Tạo payment record
        payment_method = data.get('payment_method', 'COD')
        order_payment = OrderPayment.objects.create(
            order=order,
            payment_method=payment_method,
            status=PaymentStatus.PENDING,
            amount=total_price + shipping_fee,
        )

        # 6. Gọi payment-service nếu COD → tự confirm
        if payment_method == 'COD':
            order.status = OrderStatus.CONFIRMED
            order.is_paid = False
            order.save(update_fields=['status', 'is_paid'])
            order_payment.status = PaymentStatus.PENDING
            order_payment.save(update_fields=['status'])

            OrderTimeline.objects.create(
                order=order,
                previous_status=OrderStatus.PENDING,
                current_status=OrderStatus.CONFIRMED,
                changed_by=user_id,
                note="COD order auto-confirmed",
            )
        else:
            try:
                pay_r = requests.post(
                    f"{PAYMENT_SERVICE_URL}/api/payments/create/",
                    json={
                        'order_id': str(order.id),
                        'user_id': str(user_id),
                        'amount': str(total_price + shipping_fee),
                        'method': payment_method,
                    },
                    timeout=5,
                )
                pay_data = pay_r.json() if pay_r.content else {}
                if pay_r.status_code == 201:
                    order_payment.transaction_id = pay_data.get('payment_id')
                    order_payment.save(update_fields=['transaction_id'])
            except Exception:
                pass

        # 7. Clear cart after order created
        try:
            requests.delete(f"{CART_SERVICE_URL}/api/cart/", headers=headers, timeout=5)
        except Exception:
            pass

        return Response(OrderSerializer(order).data, status=201)


# ── Order Detail ──────────────────────────────────────────────────────────────

class OrderDetailView(APIView):
    def _get(self, pk):
        try:
            return Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return None

    def get(self, request, pk):
        order = self._get(pk)
        if not order:
            return Response({"error": "Order not found"}, status=404)
        return Response(OrderSerializer(order).data)

    def put(self, request, pk):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)
        order = self._get(pk)
        if not order:
            return Response({"error": "Order not found"}, status=404)
        new_status = request.data.get('status')
        if new_status and new_status in [s.value for s in OrderStatus]:
            old_status = order.status
            order.status = new_status
            if new_status == OrderStatus.DELIVERED:
                order.is_paid = True
            order.save()
            OrderTimeline.objects.create(
                order=order,
                previous_status=old_status,
                current_status=new_status,
                changed_by=user_id,
                note=request.data.get('note', ''),
            )
        return Response(OrderSerializer(order).data)

    def delete(self, request, pk):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)
        order = self._get(pk)
        if not order:
            return Response({"error": "Order not found"}, status=404)
        if order.status not in [OrderStatus.PENDING, OrderStatus.CONFIRMED]:
            return Response({"error": "Cannot cancel order in current status"}, status=400)
        old_status = order.status
        order.status = OrderStatus.CANCELLED
        order.save()
        OrderTimeline.objects.create(
            order=order,
            previous_status=old_status,
            current_status=OrderStatus.CANCELLED,
            changed_by=user_id,
            note="Order cancelled by user",
        )
        return Response({"message": "Order cancelled"})


# ── Order Timeline ────────────────────────────────────────────────────────────

class OrderTimelineView(APIView):
    def get(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"error": "Order not found"}, status=404)
        return Response(OrderTimelineSerializer(order.timeline.all(), many=True).data)


# ── Staff: confirm order ──────────────────────────────────────────────────────

class OrderConfirmView(APIView):
    """POST /api/orders/<pk>/confirm/ — nhân viên xác nhận đơn."""
    def post(self, request, pk):
        user_id, err = _get_user_id(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"error": "Order not found"}, status=404)
        if order.status != OrderStatus.PENDING:
            return Response({"error": "Order is not in PENDING status"}, status=400)
        old_status = order.status
        order.status = OrderStatus.CONFIRMED
        order.confirmed_by = user_id
        order.confirmed_at = timezone.now()
        order.save()
        OrderTimeline.objects.create(
            order=order,
            previous_status=old_status,
            current_status=OrderStatus.CONFIRMED,
            changed_by=user_id,
            note=request.data.get('note', 'Order confirmed by staff'),
        )
        return Response(OrderSerializer(order).data)


# ── Payment webhook callback ──────────────────────────────────────────────────

class OrderPaymentCallbackView(APIView):
    """POST /api/orders/<pk>/payment-callback/ — payment-service gọi lại."""
    def post(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"error": "Order not found"}, status=404)

        status = request.data.get('status')
        transaction_id = request.data.get('transaction_id', '')

        payment = order.payments.first()
        if payment:
            payment.status = PaymentStatus.SUCCESS if status == 'SUCCESS' else PaymentStatus.FAILED
            payment.transaction_id = transaction_id
            if status == 'SUCCESS':
                payment.paid_at = timezone.now()
            payment.save()

        if status == 'SUCCESS':
            order.status = OrderStatus.PAID
            order.is_paid = True
            order.save()
            # Trigger shipping creation
            try:
                requests.post(
                    f"{SHIPPING_SERVICE_URL}/api/shipping/create/",
                    json={
                        'order_id': str(order.id),
                        'user_id': str(order.user_id),
                        'shipping_address': order.shipping_address,
                        'method': order.shipping_method,
                    },
                    timeout=5,
                )
            except Exception:
                pass
        else:
            order.status = OrderStatus.FAILED
            order.save()

        return Response(OrderSerializer(order).data)


class OrderBehaviorExportView(APIView):
    """GET /api/orders/export/behaviors/ - internal AI export of purchase events."""

    def get(self, request):
        valid_statuses = [
            OrderStatus.CONFIRMED,
            OrderStatus.PAID,
            OrderStatus.SHIPPING,
            OrderStatus.DELIVERED,
        ]
        items = (
            OrderItem.objects
            .select_related('order')
            .filter(order__status__in=valid_statuses)
            .order_by('order__created_at', 'id')
        )

        events = []
        for item in items:
            created_at = item.order.created_at
            timestamp = int(created_at.timestamp()) if created_at else 0
            events.append({
                'user_id': str(item.order.user_id),
                'product_id': str(item.product_id),
                'action': 'purchase',
                'timestamp': timestamp,
                'session_id': str(item.order_id),
                'quantity': item.quantity,
                'order_id': str(item.order_id),
            })
        return Response({
            'source': 'order-service',
            'count': len(events),
            'events': events,
        })
