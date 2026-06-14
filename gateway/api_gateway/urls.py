from django.urls import path, re_path
from gateway import views

urlpatterns = [
    path('health/', views.health_check, name='health'),
    path('api/health/', views.health_check, name='api_health'),
    re_path(r'^api/(?P<path>.*)$', views.proxy, name='proxy'),
]
