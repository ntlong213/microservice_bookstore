from django.contrib import admin
from django.urls import path, include
from app.views import (
    AdminLoginView, StaffLoginView, ManagementLogoutView,
    AdminMeView, StaffMeView,
    StaffListView, StaffDetailView,
    CustomerListView, CustomerDetailView,
)

management_urlpatterns = [
    path('auth/login/admin/', AdminLoginView.as_view()),
    path('auth/login/staff/', StaffLoginView.as_view()),
    path('auth/logout/', ManagementLogoutView.as_view()),
    path('me/admin/', AdminMeView.as_view()),
    path('me/staff/', StaffMeView.as_view()),
    path('staffs/', StaffListView.as_view()),
    path('staffs/<uuid:pk>/', StaffDetailView.as_view()),
    path('customers/', CustomerListView.as_view()),
    path('customers/<uuid:pk>/', CustomerDetailView.as_view()),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('app.urls')),
    path('api/management/', include(management_urlpatterns)),
]
