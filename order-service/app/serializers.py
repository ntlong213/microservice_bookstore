from rest_framework import serializers
from .models import Order, OrderItem, OrderTimeline, OrderPayment


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.ReadOnlyField()

    class Meta:
        model = OrderItem
        fields = ['id', 'product_id', 'quantity', 'sales_price', 'subtotal']
        read_only_fields = ['id']


class OrderTimelineSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderTimeline
        fields = [
            'id', 'previous_status', 'current_status',
            'changed_by', 'note', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class OrderPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderPayment
        fields = [
            'id', 'payment_method', 'status', 'transaction_id',
            'gateway_response', 'amount', 'paid_at', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    timeline = OrderTimelineSerializer(many=True, read_only=True)
    payments = OrderPaymentSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'user_id', 'total_price', 'shipping_fee',
            'status', 'shipping_method', 'tracking_number',
            'shipping_address', 'note', 'created_at', 'updated_at',
            'confirmed_by', 'confirmed_at', 'is_paid',
            'items', 'timeline', 'payments',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CreateOrderSerializer(serializers.Serializer):
    shipping_address = serializers.JSONField()
    shipping_method = serializers.ChoiceField(
        choices=['STANDARD', 'EXPRESS', 'SAME_DAY'],
        default='STANDARD',
    )
    payment_method = serializers.ChoiceField(
        choices=['COD', 'VNPAY', 'MOMO', 'BANK_TRANSFER'],
        default='COD',
    )
    note = serializers.CharField(required=False, allow_blank=True)
