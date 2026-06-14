from django.urls import path
from .views import (
    HealthCheck,
    OrderListCreateView, OrderDetailView,
    OrderTimelineView, OrderConfirmView,
    OrderPaymentCallbackView,
    OrderBehaviorExportView,
)

urlpatterns = [
    path('health/', HealthCheck.as_view()),
    path('orders/health/', HealthCheck.as_view()),
    path('orders/', OrderListCreateView.as_view()),
    path('orders/<uuid:pk>/', OrderDetailView.as_view()),
    path('orders/<uuid:pk>/timeline/', OrderTimelineView.as_view()),
    path('orders/<uuid:pk>/confirm/', OrderConfirmView.as_view()),
    path('orders/<uuid:pk>/payment-callback/', OrderPaymentCallbackView.as_view()),
    path('orders/export/behaviors/', OrderBehaviorExportView.as_view()),
]
