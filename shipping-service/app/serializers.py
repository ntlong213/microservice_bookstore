from rest_framework import serializers
from .models import Carrier, Shipment, ShipmentLog


class CarrierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Carrier
        fields = ['id', 'name', 'code', 'contact_number', 'is_active']
        read_only_fields = ['id']


class ShipmentLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShipmentLog
        fields = ['id', 'status', 'location', 'description', 'created_at']
        read_only_fields = ['id']


class ShipmentSerializer(serializers.ModelSerializer):
    carrier = CarrierSerializer(read_only=True)
    carrier_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    logs = ShipmentLogSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = [
            'id', 'order_id', 'user_id', 'address_id', 'carrier', 'carrier_id',
            'carrier_shipment_id', 'method', 'status',
            'shipping_address_snapshot', 'weight', 'length', 'width', 'height',
            'shipping_fee', 'tracking_number',
            'estimated_delivery_at', 'shipped_at', 'delivered_at',
            'created_at', 'updated_at', 'logs',
        ]
        read_only_fields = ['id', 'shipping_fee', 'tracking_number', 'created_at', 'updated_at']


class CreateShipmentSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()
    user_id = serializers.UUIDField()
    address_id = serializers.UUIDField(required=False, allow_null=True)
    shipping_address = serializers.JSONField()
    method = serializers.ChoiceField(
        choices=['STANDARD', 'EXPRESS', 'SAME_DAY'],
        default='STANDARD',
    )
    carrier_id = serializers.UUIDField(required=False, allow_null=True)
    weight = serializers.FloatField(required=False, default=0.0)
    length = serializers.FloatField(required=False, default=0.0)
    width = serializers.FloatField(required=False, default=0.0)
    height = serializers.FloatField(required=False, default=0.0)
