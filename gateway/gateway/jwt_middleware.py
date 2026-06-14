import os
import jwt
from django.conf import settings
from django.http import JsonResponse

JWT_SECRET = getattr(settings, 'JWT_SECRET', os.environ.get('JWT_SECRET', 'jwt-secret-key-2024'))
JWT_ALGORITHM = 'HS256'

# Public paths (no token required)
PUBLIC_PATHS = [
    '/health/',
    '/api/health/',

    # Legacy auth + public catalog
    '/api/users/health/',
    '/api/users/auth/register/',
    '/api/users/auth/login/',
    '/api/users/auth/login/customer/',
    '/api/management/auth/login/admin/',
    '/api/management/auth/login/staff/',
    '/api/products/health/',
    '/api/products/',
    '/api/products/homepage/',
    '/api/products/search/',
    '/api/categories/',
    '/api/categories/all/',
    '/api/brands/',
    '/api/authors/',
    '/api/publishers/',
    '/api/cart/health/',
    '/api/orders/health/',
    '/api/shipping/health/',
    '/api/shipping/methods/',
    '/api/payments/health/',
    '/api/payments/methods/',
    '/api/payments/webhook/',
    '/api/ai/',
    '/api/comment-rate/',

    # v1 public
    '/api/v1/auth/register/customer/',
    '/api/v1/auth/login/customer/',
    '/api/v1/auth/login/staff/',
    '/api/v1/auth/login/admin/',
    '/api/v1/catalog/',
    '/api/v1/reviews/',
    '/api/v1/shipping/methods/',
    '/api/v1/payments/methods/',
    '/api/v1/payments/webhook/',
    '/api/v1/ai/',
]

ADMIN_ONLY_PREFIXES = [
    '/api/admin/',
    '/api/management/staffs/',
    '/api/management/customers/',
    '/api/v1/admin/',
    '/api/v1/management/staffs/',
    '/api/v1/management/customers/',
]

STAFF_PRODUCT_PREFIXES = [
    '/api/admin/products/',
    '/api/v1/admin/catalog/products/',
]

STAFF_AND_ADMIN_PREFIXES = [
    '/api/management/',
    '/api/v1/management/',
]


class JWTAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Allow public paths without auth
        if any(request.path.startswith(p) for p in PUBLIC_PATHS):
            return self.get_response(request)

        token = request.headers.get('Authorization', '').replace('Bearer ', '').strip()
        if not token:
            return JsonResponse({'error': 'Authentication required'}, status=401)

        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            request.user_payload = payload
        except jwt.ExpiredSignatureError:
            return JsonResponse({'error': 'Token expired'}, status=401)
        except jwt.InvalidTokenError:
            return JsonResponse({'error': 'Invalid token'}, status=401)

        role = payload.get('role', 'customer')

        # Staff can manage catalog products, but other admin APIs stay admin-only.
        if any(request.path.startswith(p) for p in STAFF_PRODUCT_PREFIXES):
            if role not in ('admin', 'staff'):
                return JsonResponse({'error': 'Staff or Admin access required'}, status=403)

        # Admin-only routes
        elif any(request.path.startswith(p) for p in ADMIN_ONLY_PREFIXES):
            if role != 'admin':
                return JsonResponse({'error': 'Admin access required'}, status=403)

        # Staff + Admin routes
        elif any(request.path.startswith(p) for p in STAFF_AND_ADMIN_PREFIXES):
            if role not in ('admin', 'staff'):
                return JsonResponse({'error': 'Staff or Admin access required'}, status=403)

        return self.get_response(request)
