#!/bin/sh
set -e

python - <<'PY'
import os, sys
try:
    import MySQLdb
    conn = MySQLdb.connect(
        host=os.environ.get('DB_HOST', 'mysql'),
        user=os.environ.get('DB_USER', 'root'),
        passwd=os.environ.get('DB_PASSWORD', ''),
        port=int(os.environ.get('DB_PORT', '3306')),
    )
    db = os.environ.get('DB_NAME', 'user_db')
    c = conn.cursor()
    c.execute(f'CREATE DATABASE IF NOT EXISTS `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
    conn.close()
    print(f'[start] Ensured database exists: {db}')
except Exception as e:
    print(f'[start] DB ensure failed: {e}', file=sys.stderr)
    sys.exit(1)
PY

python manage.py migrate --noinput

# Seed demo users
python manage.py shell -c "
from django.contrib.auth.hashers import make_password
from app.models import User, Admin, Staff, Customer

def seed(model, username, password, role, email, **kw):
    if not User.objects.filter(username=username).exists():
        model.objects.create(
            username=username,
            email=email,
            password=make_password(password),
            role=role,
            is_active=True,
            **kw
        )
        print(f'  created {role}: {username}')

seed(Admin,    'admin',     'admin123', 'admin',    'admin@quickmall.vn')
seed(Staff,    'staff1',    'staff123', 'staff',    'staff1@quickmall.vn', employment_type='full-time')
seed(Customer, 'customer1', 'pass123',  'customer', 'c1@quickmall.vn')
seed(Customer, 'customer2', 'pass123',  'customer', 'c2@quickmall.vn')
print('Demo users seeded.')
"

exec python manage.py runserver 0.0.0.0:8000
