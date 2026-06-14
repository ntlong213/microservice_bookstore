from django.urls import path
from .views import (
    HealthView,
    CommentListCreateView,
    CommentDetailView,
    CommentReplyView,
    ProductRatingView,
    ProductRatingBatchView,
)

urlpatterns = [
    path('health/', HealthView.as_view()),
    path('comments/', CommentListCreateView.as_view()),
    path('comments/<int:pk>/', CommentDetailView.as_view()),
    path('comments/<int:pk>/reply/', CommentReplyView.as_view()),
    path('products/<uuid:product_id>/rating/', ProductRatingView.as_view()),
    path('ratings/', ProductRatingBatchView.as_view()),
]
