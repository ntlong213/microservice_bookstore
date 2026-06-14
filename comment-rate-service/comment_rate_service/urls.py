from django.urls import include, path
from app import views as app_views

urlpatterns = [
    # Backward-compatible root routes
    path('', include('app.urls')),

    # Legacy gateway namespace
    path('api/comment-rate/', include('app.urls')),

    # Standard API v1 namespace
    path('api/v1/reviews/health/', app_views.HealthView.as_view()),
    path('api/v1/reviews/', app_views.CommentListCreateView.as_view()),
    path('api/v1/reviews/ratings/', app_views.ProductRatingBatchView.as_view()),
    path('api/v1/reviews/products/<uuid:product_id>/rating/', app_views.ProductRatingView.as_view()),
    path('api/v1/reviews/<int:pk>/', app_views.CommentDetailView.as_view()),
    path('api/v1/reviews/<int:pk>/reply/', app_views.CommentReplyView.as_view()),
]
