from rest_framework import serializers
from .models import Payment, PaymentMethod


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            'id', 'order_id', 'user_id', 'amount', 'currency',
            'method', 'status', 'reference_number',
            'external_transaction_id', 'paid_at', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'reference_number', 'created_at', 'updated_at']


class CreatePaymentSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()
    user_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    method = serializers.ChoiceField(choices=[m.value for m in PaymentMethod])
    currency = serializers.CharField(max_length=10, default='VND')


class PaymentWebhookSerializer(serializers.Serializer):
    reference_number = serializers.CharField()
    status = serializers.ChoiceField(choices=['SUCCESS', 'FAILED'])
    external_transaction_id = serializers.CharField(required=False, allow_blank=True)
    gateway_data = serializers.JSONField(required=False)
