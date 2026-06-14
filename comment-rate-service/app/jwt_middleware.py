import os
import jwt
from django.http import JsonResponse

SECRET_KEY = os.environ.get('JWT_SECRET', 'bookstore-secret-2024')

PUBLIC_PATHS = [
    '/health/',
    '/comments/',
    '/products/',
    '/ratings/',
    '/api/comment-rate/',
    '/api/v1/reviews/',
]


class JWTAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == 'GET' and any(request.path.startswith(p) for p in PUBLIC_PATHS):
            return self.get_response(request)

        if request.path in ('/health/', '/api/v1/reviews/health/', '/api/comment-rate/health/'):
            return self.get_response(request)

        token = request.headers.get('Authorization', '').replace('Bearer ', '').strip()
        if not token:
            return JsonResponse({'error': 'Authentication required'}, status=401)

        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            request.user_payload = payload
        except jwt.ExpiredSignatureError:
            return JsonResponse({'error': 'Token expired'}, status=401)
        except jwt.InvalidTokenError:
            return JsonResponse({'error': 'Invalid token'}, status=401)

        return self.get_response(request)
