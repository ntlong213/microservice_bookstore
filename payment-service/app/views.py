import os
import requests
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Payment, PaymentMethod, PaymentStatus
from .serializers import PaymentSerializer, CreatePaymentSerializer, PaymentWebhookSerializer

ORDER_SERVICE_URL = os.environ.get('ORDER_SERVICE_URL', 'http://order-service:8004')

PAYMENT_METHODS = [
    {"id": "COD", "name": "Thanh toán khi nhận hàng", "description": "Trả tiền mặt khi nhận hàng"},
    {"id": "VNPAY", "name": "VNPay", "description": "Thanh toán qua cổng VNPay"},
    {"id": "MOMO", "name": "MoMo", "description": "Thanh toán qua ví MoMo"},
    {"id": "BANK_TRANSFER", "name": "Chuyển khoản ngân hàng", "description": "Chuyển khoản trực tiếp"},
]


# ── Health ────────────────────────────────────────────────────────────────────

class HealthCheck(APIView):
    def get(self, request):
        return Response({"status": "ok", "service": "payment-service"})


# ── Payment Methods ───────────────────────────────────────────────────────────

class PaymentMethodsView(APIView):
    """GET /api/payments/methods/ — liệt kê phương thức thanh toán."""
    def get(self, request):
        return Response(PAYMENT_METHODS)


# ── Create Payment ────────────────────────────────────────────────────────────

class PaymentCreateView(APIView):
    """POST /api/payments/create/ — tạo giao dịch thanh toán."""
    def post(self, request):
        s = CreatePaymentSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data

        payment = Payment.objects.create(
            order_id=data['order_id'],
            user_id=data['user_id'],
            amount=data['amount'],
            currency=data.get('currency', 'VND'),
            method=data['method'],
            status=PaymentStatus.PENDING,
        )

        response_data = PaymentSerializer(payment).data
        response_data['payment_id'] = str(payment.id)
        response_data['reference_number'] = payment.reference_number

        # Simulate payment URL for non-COD methods
        if data['method'] == PaymentMethod.VNPAY:
            response_data['payment_url'] = f"https://vnpay.vn/pay?ref={payment.reference_number}"
        elif data['method'] == PaymentMethod.MOMO:
            response_data['payment_url'] = f"https://momo.vn/pay?ref={payment.reference_number}"
        elif data['method'] == PaymentMethod.COD:
            payment.status = PaymentStatus.PENDING
            payment.save(update_fields=['status'])

        return Response(response_data, status=201)


# ── Webhook ───────────────────────────────────────────────────────────────────

class PaymentWebhookView(APIView):
    """POST /api/payments/webhook/ — nhận callback từ cổng thanh toán."""
    def post(self, request):
        s = PaymentWebhookSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data

        try:
            payment = Payment.objects.get(reference_number=data['reference_number'])
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=404)

        new_status = (
            PaymentStatus.SUCCESS
            if data['status'] == 'SUCCESS'
            else PaymentStatus.FAILED
        )
        payment.status = new_status
        payment.external_transaction_id = data.get('external_transaction_id', '')
        if new_status == PaymentStatus.SUCCESS:
            payment.paid_at = timezone.now()
        payment.save()

        # Notify order-service
        try:
            requests.post(
                f"{ORDER_SERVICE_URL}/api/orders/{payment.order_id}/payment-callback/",
                json={
                    'status': data['status'],
                    'transaction_id': data.get('external_transaction_id', ''),
                },
                timeout=5,
            )
        except Exception:
            pass

        return Response(PaymentSerializer(payment).data)


# ── Payment Query ─────────────────────────────────────────────────────────────

class PaymentListView(APIView):
    """GET /api/payments/ — danh sách thanh toán theo order_id."""
    def get(self, request):
        order_id = request.GET.get('order_id')
        user_id = request.GET.get('user_id')
        qs = Payment.objects.all()
        if order_id:
            qs = qs.filter(order_id=order_id)
        if user_id:
            qs = qs.filter(user_id=user_id)
        return Response(PaymentSerializer(qs, many=True).data)


class PaymentDetailView(APIView):
    """GET /api/payments/<pk>/"""
    def get(self, request, pk):
        try:
            payment = Payment.objects.get(pk=pk)
            return Response(PaymentSerializer(payment).data)
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=404)
