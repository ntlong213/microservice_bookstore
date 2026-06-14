import uuid
from django.db import models


class PaymentMethod(models.TextChoices):
    COD = 'COD', 'Cash on Delivery'
    VNPAY = 'VNPAY', 'VNPay'
    MOMO = 'MOMO', 'MoMo'
    BANK_TRANSFER = 'BANK_TRANSFER', 'Bank Transfer'


class PaymentStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    SUCCESS = 'SUCCESS', 'Success'
    FAILED = 'FAILED', 'Failed'
    REFUNDED = 'REFUNDED', 'Refunded'


class Payment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_id = models.UUIDField(db_index=True)
    user_id = models.UUIDField(db_index=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=10, default='VND')
    method = models.CharField(
        max_length=30,
        choices=PaymentMethod.choices,
        default=PaymentMethod.COD,
    )
    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    # Mã để làm việc với các cổng thanh toán (Momo, VNPay...)
    reference_number = models.CharField(
        max_length=100, unique=True, db_index=True
    )
    external_transaction_id = models.CharField(
        max_length=100, blank=True, null=True, db_index=True
    )
    paid_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments'
    def __str__(self):
        return f"Payment {self.id} - {self.method} - {self.status}"
    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"PAY-{str(self.id).replace('-', '').upper()[:16]}"
        super().save(*args, **kwargs)
