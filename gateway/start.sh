#!/bin/bash
# Apply Django migrations if any, and start gunicorn/runserver
python manage.py runserver 127.0.0.1:8000 &

# Start Nginx
nginx -g "daemon off;"