from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('app', '0002_create_order_tables'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='order',
            options={'ordering': ['-created_at'], 'verbose_name': 'Đơn hàng'},
        ),
        migrations.AlterField(
            model_name='order',
            name='confirmed_by',
            field=models.UUIDField(blank=True, null=True, verbose_name='ID nhân viên xác nhận'),
        ),
        migrations.AlterField(
            model_name='order',
            name='note',
            field=models.TextField(blank=True, null=True, verbose_name='Ghi chú của khách hàng'),
        ),
        migrations.AlterField(
            model_name='order',
            name='shipping_address',
            field=models.JSONField(verbose_name='Địa chỉ giao hàng snapshot'),
        ),
        migrations.AlterField(
            model_name='order',
            name='shipping_fee',
            field=models.DecimalField(decimal_places=2, default=0.0, max_digits=12, verbose_name='Phí ship'),
        ),
        migrations.AlterField(
            model_name='order',
            name='total_price',
            field=models.DecimalField(decimal_places=2, max_digits=15, verbose_name='Tổng tiền đơn hàng'),
        ),
        migrations.AlterField(
            model_name='order',
            name='tracking_number',
            field=models.CharField(blank=True, max_length=100, null=True, verbose_name='Mã vận đơn'),
        ),
        migrations.AlterField(
            model_name='order',
            name='user_id',
            field=models.UUIDField(db_index=True, verbose_name='ID khách hàng'),
        ),
        migrations.AlterField(
            model_name='orderitem',
            name='product_id',
            field=models.UUIDField(db_index=True, verbose_name='ID sản phẩm'),
        ),
        migrations.AlterField(
            model_name='orderitem',
            name='quantity',
            field=models.PositiveIntegerField(default=1, verbose_name='Số lượng'),
        ),
        migrations.AlterField(
            model_name='orderitem',
            name='sales_price',
            field=models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Giá tại thời điểm đặt'),
        ),
        migrations.AlterField(
            model_name='ordertimeline',
            name='changed_by',
            field=models.UUIDField(verbose_name='ID người thực hiện (User/Staff)'),
        ),
        migrations.AlterField(
            model_name='ordertimeline',
            name='note',
            field=models.TextField(blank=True, null=True, verbose_name='Lý do thay đổi/Ghi chú của nhân viên'),
        ),
    ]
