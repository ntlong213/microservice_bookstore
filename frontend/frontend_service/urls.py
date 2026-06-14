from django.urls import path
from web import views

urlpatterns = [
    # ── Public ────────────────────────────────────────────────────
    path('',           views.home,        name='home'),
    path('login/',     views.login_view,  name='login'),
    path('logout/',    views.logout_view, name='logout'),
    path('register/',  views.create_user, name='create_user'),

    # ── Customer ──────────────────────────────────────────────────
    path('products/<str:product_id>/',          views.product_detail,  name='product_detail'),
    path('products/<str:product_id>/comment/',  views.submit_comment,  name='submit_comment'),
    path('cart/',                      views.my_cart,              name='my_cart'),
    path('cart/add/',                  views.add_to_cart,          name='add_to_cart'),
    path('cart/update/',               views.update_cart_quantity, name='update_cart_quantity'),
    path('cart/remove/',               views.remove_from_cart,     name='remove_from_cart'),
    path('checkout/',                  views.checkout,             name='checkout'),
    path('orders/',                    views.my_orders,            name='my_orders'),
    path('profile/',                   views.profile,              name='profile'),

    # ── Staff ─────────────────────────────────────────────────────
    path('staff/',                                     views.staff_dashboard, name='staff_dashboard'),
    path('staff/products/',                            views.product_list,    name='product_list'),
    path('staff/products/new/',                        views.product_create,  name='product_create'),
    path('staff/products/<str:product_id>/edit/',      views.product_edit,    name='product_edit'),
    path('staff/products/<str:product_id>/delete/',    views.product_delete,  name='product_delete'),

    # ── Admin ─────────────────────────────────────────────────────
    path('api/comment-rate/ratings/', views.product_ratings_batch, name='product_ratings_batch'),
    path('api/v1/reviews/ratings/', views.product_ratings_batch, name='product_ratings_batch_v1'),
    path('ai/chat/',     views.ai_chat,      name='ai_chat'),
    path('dashboard/',   views.dashboard,    name='dashboard'),
    path('admin/users/', views.admin_users,  name='admin_users'),
    path('orders/new/',  views.create_order, name='create_order'),
]
