from django.urls import path
from .views import (
    HealthCheck,
    CategoryListView, CategoryAllView, CategoryDetailView,
    HomepageView,
    ProductListView, ProductSearchView,
    ProductDetailByIdView, ProductDetailBySlugView,
    ReservationCreateView, ReservationListView,
    ReservationDetailView, ReservationConfirmView,
    AdminProductListView, AdminProductDetailView,
    BrandListView, AuthorListView, PublisherListView,
)

urlpatterns = [
    # Health
    path('health/', HealthCheck.as_view()),
    path('products/health/', HealthCheck.as_view()),

    # Categories
    path('categories/', CategoryListView.as_view()),
    path('categories/all/', CategoryAllView.as_view()),
    path('categories/<uuid:pk>/', CategoryDetailView.as_view()),

    # Homepage
    path('products/homepage/', HomepageView.as_view()),

    # Stock Reservations — must come BEFORE slug route to avoid match conflict
    path('products/reservations/', ReservationCreateView.as_view()),
    path('products/reservations/list/', ReservationListView.as_view()),
    path('products/reservations/<uuid:reservation_id>/', ReservationDetailView.as_view()),
    path('products/reservations/<uuid:reservation_id>/confirm/', ReservationConfirmView.as_view()),

    # Products — search before UUID/slug to avoid conflict
    path('products/', ProductListView.as_view()),
    path('products/search/', ProductSearchView.as_view()),
    path('products/<uuid:pk>/', ProductDetailByIdView.as_view()),
    path('products/<slug:slug>/', ProductDetailBySlugView.as_view()),

    # Admin
    path('admin/products/', AdminProductListView.as_view()),
    path('admin/products/<uuid:pk>/', AdminProductDetailView.as_view()),

    # Supporting entities
    path('brands/', BrandListView.as_view()),
    path('authors/', AuthorListView.as_view()),
    path('publishers/', PublisherListView.as_view()),
]
