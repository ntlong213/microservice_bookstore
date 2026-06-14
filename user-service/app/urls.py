from django.urls import path
from .views import (
    HealthCheck,
    CustomerRegisterView, CustomerLoginView, LogoutView,
    CustomerMeView,
    AddressListView, AddressDeleteView,
    FavoriteListView, FavoriteDeleteView,
    AdminLoginView, StaffLoginView, ManagementLogoutView,
    StaffMeView, AdminMeView,
    StaffListView, StaffDetailView,
    CustomerListView, CustomerDetailView,
    ValidateTokenView,
)

urlpatterns = [
    # Health
    path('health/', HealthCheck.as_view()),

    # Customer Auth
    path('auth/register/', CustomerRegisterView.as_view()),
    path('auth/login/customer/', CustomerLoginView.as_view()),
    path('auth/logout/', LogoutView.as_view()),
    path('auth/validate/', ValidateTokenView.as_view()),

    # Customer Profile
    path('me/customer/', CustomerMeView.as_view()),

    # Addresses
    path('addresses/', AddressListView.as_view()),
    path('addresses/<uuid:pk>/', AddressDeleteView.as_view()),

    # Favorites
    path('favorites/', FavoriteListView.as_view()),
    path('favorites/<uuid:product_id>/', FavoriteDeleteView.as_view()),
]
