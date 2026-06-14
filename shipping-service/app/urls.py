from django.urls import path
from .views import (
    HealthCheck,
    ShippingMethodsView, CarrierListView,
    ShipmentCreateView, ShipmentListView,
    ShipmentDetailView, ShipmentTrackingView,
)

urlpatterns = [
    path('shipping/health/', HealthCheck.as_view()),
    path('shipping/methods/', ShippingMethodsView.as_view()),
    path('shipping/carriers/', CarrierListView.as_view()),
    path('shipping/create/', ShipmentCreateView.as_view()),
    path('shipping/shipments/', ShipmentListView.as_view()),
    path('shipping/shipments/<uuid:pk>/', ShipmentDetailView.as_view()),
    path('shipping/track/<str:tracking_number>/', ShipmentTrackingView.as_view()),
]
