import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('app', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('user_id', models.UUIDField(db_index=True, verbose_name='ID khach hang')),
                ('total_price', models.DecimalField(decimal_places=2, max_digits=15, verbose_name='Tong tien don hang')),
                ('shipping_fee', models.DecimalField(decimal_places=2, default=0.0, max_digits=12, verbose_name='Phi ship')),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('PENDING', 'Pending'),
                            ('CONFIRMED', 'Confirmed'),
                            ('PAID', 'Paid'),
                            ('FAILED', 'Failed'),
                            ('SHIPPING', 'Shipping'),
                            ('DELIVERED', 'Delivered'),
                            ('CANCELLED', 'Cancelled'),
                        ],
                        db_index=True,
                        default='PENDING',
                        max_length=20,
                    ),
                ),
                (
                    'shipping_method',
                    models.CharField(
                        choices=[
                            ('STANDARD', 'Standard'),
                            ('EXPRESS', 'Express'),
                            ('SAME_DAY', 'Same Day'),
                        ],
                        default='STANDARD',
                        max_length=30,
                    ),
                ),
                ('tracking_number', models.CharField(blank=True, max_length=100, null=True, verbose_name='Ma van don')),
                ('shipping_address', models.JSONField(verbose_name='Dia chi giao hang snapshot')),
                ('note', models.TextField(blank=True, null=True, verbose_name='Ghi chu cua khach hang')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('confirmed_by', models.UUIDField(blank=True, null=True, verbose_name='ID nhan vien xac nhan')),
                ('confirmed_at', models.DateTimeField(blank=True, null=True)),
                ('is_paid', models.BooleanField(default=False)),
            ],
            options={
                'verbose_name': 'Don hang',
                'db_table': 'orders',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='OrderItem',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('product_id', models.UUIDField(db_index=True, verbose_name='ID san pham')),
                ('quantity', models.PositiveIntegerField(default=1, verbose_name='So luong')),
                ('sales_price', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Gia tai thoi diem dat')),
                (
                    'order',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='items',
                        to='app.order',
                    ),
                ),
            ],
            options={
                'db_table': 'order_items',
            },
        ),
        migrations.CreateModel(
            name='OrderTimeline',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('previous_status', models.CharField(max_length=20)),
                ('current_status', models.CharField(max_length=20)),
                ('changed_by', models.UUIDField(verbose_name='ID nguoi thuc hien')),
                ('note', models.TextField(blank=True, null=True, verbose_name='Ly do thay doi')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                (
                    'order',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='timeline',
                        to='app.order',
                    ),
                ),
            ],
            options={
                'db_table': 'order_timeline',
            },
        ),
        migrations.CreateModel(
            name='OrderPayment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    'payment_method',
                    models.CharField(
                        choices=[
                            ('COD', 'Cash on Delivery'),
                            ('VNPAY', 'VNPay'),
                            ('MOMO', 'MoMo'),
                            ('BANK_TRANSFER', 'Bank Transfer'),
                        ],
                        max_length=30,
                    ),
                ),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('PENDING', 'Pending'),
                            ('SUCCESS', 'Success'),
                            ('FAILED', 'Failed'),
                        ],
                        default='PENDING',
                        max_length=20,
                    ),
                ),
                ('transaction_id', models.CharField(blank=True, max_length=255, null=True)),
                ('gateway_response', models.JSONField(blank=True, null=True)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('paid_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                (
                    'order',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='payments',
                        to='app.order',
                    ),
                ),
            ],
            options={
                'db_table': 'order_payments',
            },
        ),
    ]
