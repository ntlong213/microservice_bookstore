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
    db = os.environ.get('DB_NAME', 'product_db')
    c = conn.cursor()
    c.execute(f'CREATE DATABASE IF NOT EXISTS `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
    conn.close()
    print(f'[start] Ensured database exists: {db}')
except Exception as e:
    print(f'[start] DB ensure failed: {e}', file=sys.stderr)
    sys.exit(1)
PY

python manage.py migrate --noinput

python manage.py shell -c "
from app.models import ProductModel
import subprocess, sys
if ProductModel.objects.exists():
    print('[seed] Products already exist - skip seeding.')
else:
    print('[seed] No products found - run seed_data.py')
    subprocess.run([sys.executable, 'manage.py', 'shell'], stdin=open('seed_data.py', 'rb'), check=True)
"

exec python manage.py runserver 0.0.0.0:8000
