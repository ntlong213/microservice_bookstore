from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Carrier, Shipment, ShipmentLog, ShipmentStatus, ShippingMethod
from .serializers import (
    CarrierSerializer, ShipmentSerializer,
    ShipmentLogSerializer, CreateShipmentSerializer,
)

SHIPPING_METHODS_INFO = [
    {
        "id": "GHN",
        "name": "Giao Hàng Nhanh",
        "code": "GHN",
        "estimated_days": "1-2",
        "fee_standard": 30000,
        "fee_express": 60000,
    },
    {
        "id": "GHTK",
        "name": "Giao Hàng Tiết Kiệm",
        "code": "GHTK",
        "estimated_days": "3-5",
        "fee_standard": 25000,
        "fee_express": 50000,
    },
    {
        "id": "VIETTELPOST",
        "name": "Viettel Post",
        "code": "VIETTELPOST",
        "estimated_days": "2-3",
        "fee_standard": 28000,
        "fee_express": 55000,
    },
    {
        "id": "VNPOST",
        "name": "VN Post",
        "code": "VNPOST",
        "estimated_days": "4-7",
        "fee_standard": 20000,
        "fee_express": 45000,
    },
]


# ── Health ────────────────────────────────────────────────────────────────────

class HealthCheck(APIView):
    def get(self, request):
        return Response({"status": "ok", "service": "shipping-service"})


# ── Shipping Methods ──────────────────────────────────────────────────────────

class ShippingMethodsView(APIView):
    """GET /api/shipping/methods/ — liệt kê phương thức vận chuyển với phí mẫu."""
    def get(self, request):
        return Response(SHIPPING_METHODS_INFO)


# ── Carriers ──────────────────────────────────────────────────────────────────

class CarrierListView(APIView):
    def get(self, request):
        carriers = Carrier.objects.filter(is_active=True)
        return Response(CarrierSerializer(carriers, many=True).data)

    def post(self, request):
        s = CarrierSerializer(data=request.data)
        if s.is_valid():
            s.save()
            return Response(s.data, status=201)
        return Response(s.errors, status=400)


# ── Shipment Create ───────────────────────────────────────────────────────────

class ShipmentCreateView(APIView):
    """POST /api/shipping/create/ — tạo shipment từ order."""
    def post(self, request):
        s = CreateShipmentSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data

        carrier = None
        if data.get('carrier_id'):
            try:
                carrier = Carrier.objects.get(pk=data['carrier_id'], is_active=True)
            except Carrier.DoesNotExist:
                pass

        # Auto-select carrier if not specified
        if not carrier:
            carrier = Carrier.objects.filter(is_active=True).first()

        import datetime
        est_days = {'STANDARD': 3, 'EXPRESS': 1, 'SAME_DAY': 0}
        estimated = timezone.now() + datetime.timedelta(
            days=est_days.get(data['method'], 3)
        )

        shipment = Shipment.objects.create(
            order_id=data['order_id'],
            user_id=data['user_id'],
            address_id=data.get('address_id'),
            carrier=carrier,
            method=data['method'],
            shipping_address_snapshot=data['shipping_address'],
            weight=data.get('weight', 0.0),
            length=data.get('length', 0.0),
            width=data.get('width', 0.0),
            height=data.get('height', 0.0),
            estimated_delivery_at=estimated,
        )

        ShipmentLog.objects.create(
            shipment=shipment,
            status=ShipmentStatus.PREPARING,
            description="Đơn hàng đang được chuẩn bị",
            created_at=timezone.now().isoformat(),
        )

        return Response(ShipmentSerializer(shipment).data, status=201)


# ── Shipment List / Detail ────────────────────────────────────────────────────

class ShipmentListView(APIView):
    """GET /api/shipping/shipments/ — danh sách shipments."""
    def get(self, request):
        qs = Shipment.objects.all()
        order_id = request.GET.get('order_id')
        user_id = request.GET.get('user_id')
        if order_id:
            qs = qs.filter(order_id=order_id)
        if user_id:
            qs = qs.filter(user_id=user_id)
        return Response(ShipmentSerializer(qs, many=True).data)


class ShipmentDetailView(APIView):
    def _get(self, pk):
        try:
            return Shipment.objects.get(pk=pk)
        except Shipment.DoesNotExist:
            return None

    def get(self, request, pk):
        shipment = self._get(pk)
        if not shipment:
            return Response({"error": "Shipment not found"}, status=404)
        return Response(ShipmentSerializer(shipment).data)

    def put(self, request, pk):
        shipment = self._get(pk)
        if not shipment:
            return Response({"error": "Shipment not found"}, status=404)

        new_status = request.data.get('status')
        if new_status and new_status in [s.value for s in ShipmentStatus]:
            old_status = shipment.status
            shipment.status = new_status
            if new_status == ShipmentStatus.DELIVERED:
                shipment.delivered_at = timezone.now()
            elif new_status == ShipmentStatus.PICKED_UP:
                shipment.shipped_at = timezone.now()
            shipment.save()
            ShipmentLog.objects.create(
                shipment=shipment,
                status=new_status,
                location=request.data.get('location', ''),
                description=request.data.get('description', f"Cập nhật trạng thái: {old_status} → {new_status}"),
                created_at=timezone.now().isoformat(),
            )

        return Response(ShipmentSerializer(shipment).data)


class ShipmentTrackingView(APIView):
    """GET /api/shipping/track/<tracking_number>/"""
    def get(self, request, tracking_number):
        try:
            shipment = Shipment.objects.get(tracking_number=tracking_number)
        except Shipment.DoesNotExist:
            return Response({"error": "Tracking number not found"}, status=404)
        return Response({
            "tracking_number": tracking_number,
            "status": shipment.status,
            "estimated_delivery_at": shipment.estimated_delivery_at,
            "shipped_at": shipment.shipped_at,
            "delivered_at": shipment.delivered_at,
            "logs": ShipmentLogSerializer(shipment.logs.all(), many=True).data,
        })
