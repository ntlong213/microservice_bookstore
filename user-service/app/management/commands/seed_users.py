import hashlib
from django.core.management.base import BaseCommand
from app.models import User


def _hash(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


SEED_USERS = [
    # (username, email, password, role, phone_number)
    ('admin',      'admin@ecom.com',      'admin123',   'admin',    '0900000001'),
    ('manager1',   'manager1@ecom.com',   'manager123', 'admin',    '0900000002'),
    ('staff1',     'staff1@ecom.com',     'staff123',   'staff',    '0900000003'),
    ('staff2',     'staff2@ecom.com',     'staff456',   'staff',    '0900000004'),
    ('customer1',  'customer1@ecom.com',  'pass123',    'customer', '0900000005'),
]


class Command(BaseCommand):
    help = 'Seed default users (admin, staff, customer)'

    def handle(self, *args, **options):
        created, skipped = 0, 0
        for username, email, password, role, phone_number in SEED_USERS:
            if User.objects.filter(username=username).exists():
                self.stdout.write(f'  skip  {username} (already exists)')
                skipped += 1
                continue
            u = User.objects.create(
                username=username,
                email=email,
                phone_number=phone_number,
                role=role,
                is_active=True,
            )
            u.set_password(password)
            u.save()
            self.stdout.write(self.style.SUCCESS(f'  create {role:10} {username}'))
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nDone: {created} created, {skipped} skipped.'
        ))
