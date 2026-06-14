import uuid
from decimal import Decimal
from django.core.management.base import BaseCommand
from app.models import Order, OrderItem, OrderStatus, ShippingMethod

USER_IDS = [
    uuid.UUID('11111111-1111-1111-1111-111111111111'),
    uuid.UUID('22222222-2222-2222-2222-222222222222'),
    uuid.UUID('33333333-3333-3333-3333-333333333333'),
]

PRODUCT_IDS = [
    uuid.UUID('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'),
    uuid.UUID('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'),
    uuid.UUID('cccccccc-cccc-cccc-cccc-cccccccccccc'),
    uuid.UUID('dddddddd-dddd-dddd-dddd-dddddddddddd'),
    uuid.UUID('eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee'),
    uuid.UUID('ffffffff-ffff-ffff-ffff-ffffffffffff'),
]

SAMPLE_ORDERS = [
    {
        "user_id": USER_IDS[0],
        "status": OrderStatus.DELIVERED,
        "shipping_method": ShippingMethod.STANDARD,
        "shipping_address": {
            "full_name": "Nguyen Van A",
            "phone": "0900000005",
            "address": "123 Nguyen Hue",
            "city": "Ho Chi Minh",
        },
        "items": [(PRODUCT_IDS[0], 1, Decimal('18.99')), (PRODUCT_IDS[1], 2, Decimal('9.99'))],
    },
    {
        "user_id": USER_IDS[0],
        "status": OrderStatus.PAID,
        "shipping_method": ShippingMethod.EXPRESS,
        "shipping_address": {
            "full_name": "Nguyen Van A",
            "phone": "0900000005",
            "address": "45 Tran Hung Dao",
            "city": "Ha Noi",
        },
        "items": [(PRODUCT_IDS[2], 1, Decimal('1149.00'))],
    },
    {
        "user_id": USER_IDS[1],
        "status": OrderStatus.SHIPPING,
        "shipping_method": ShippingMethod.SAME_DAY,
        "shipping_address": {
            "full_name": "Tran Thi B",
            "phone": "0900000004",
            "address": "78 Le Loi",
            "city": "Da Nang",
        },
        "items": [(PRODUCT_IDS[3], 1, Decimal('7.50')), (PRODUCT_IDS[4], 1, Decimal('8.99'))],
    },
    {
        "user_id": USER_IDS[2],
        "status": OrderStatus.PENDING,
        "shipping_method": ShippingMethod.STANDARD,
        "shipping_address": {
            "full_name": "Le Van C",
            "phone": "0900000003",
            "address": "12 Dien Bien Phu",
            "city": "Ho Chi Minh",
        },
        "items": [(PRODUCT_IDS[5], 1, Decimal('329.00'))],
    },
]


class Command(BaseCommand):
    help = 'Seed sample orders for demo'

    def handle(self, *args, **options):
        if Order.objects.exists():
            self.stdout.write('  Orders already exist — skipping.')
            return

        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Orders ──────────────────────'))
        for data in SAMPLE_ORDERS:
            total = sum(price * qty for _, qty, price in data['items'])
            shipping_fee_map = {
                ShippingMethod.STANDARD: Decimal('30000'),
                ShippingMethod.EXPRESS: Decimal('60000'),
                ShippingMethod.SAME_DAY: Decimal('100000'),
            }
            shipping_fee = shipping_fee_map.get(data['shipping_method'], Decimal('30000'))
            order = Order.objects.create(
                user_id=data['user_id'],
                status=data['status'],
                shipping_method=data['shipping_method'],
                shipping_address=data['shipping_address'],
                total_price=total,
                shipping_fee=shipping_fee,
            )
            for product_id, qty, price in data['items']:
                OrderItem.objects.create(
                    order=order,
                    product_id=product_id,
                    quantity=qty,
                    sales_price=price,
                )
            self.stdout.write(
                self.style.SUCCESS(f'  create  Order #{order.id}')
                + f'  user={data["user_id"]}  ${total:.2f}  [{data["status"]}]'
            )

        self.stdout.write(self.style.SUCCESS(
            f'\nDone! {Order.objects.count()} orders seeded.\n'
        ))
