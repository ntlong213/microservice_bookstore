from django.urls import path
from .views import (
    HealthCheck,
    PaymentMethodsView, PaymentCreateView,
    PaymentWebhookView, PaymentListView, PaymentDetailView,
)

urlpatterns = [
    path('payments/health/', HealthCheck.as_view()),
    path('payments/methods/', PaymentMethodsView.as_view()),
    path('payments/create/', PaymentCreateView.as_view()),
    path('payments/webhook/', PaymentWebhookView.as_view()),
    path('payments/', PaymentListView.as_view()),
    path('payments/<uuid:pk>/', PaymentDetailView.as_view()),
]
