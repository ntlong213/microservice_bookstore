from django.urls import path
from .views import HealthCheck, CartView, CartAddView, CartUpdateView, CartRemoveView

urlpatterns = [
    path('health/', HealthCheck.as_view()),
    path('cart/health/', HealthCheck.as_view()),
    path('cart/', CartView.as_view()),
    path('cart/add/', CartAddView.as_view()),
    path('cart/update/', CartUpdateView.as_view()),
    path('cart/remove/', CartRemoveView.as_view()),
]
