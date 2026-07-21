from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from apps.views import (
    ProductListView, search_view, search_api,
    CartDetailView, add_to_cart, remove_from_cart, update_cart_item,
    checkout_view, admin_dashboard_view, add_review,
    register_view, seller_dashboard, become_seller,
    profile_view, change_password,
    toggle_wishlist, wishlist_view,
    product_detail_page,
    chat_list, chat_room, start_chat,
    seller_chat_list, seller_chat_room,
    notifications_view, apply_promo,
    logout_view,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('login/', auth_views.LoginView.as_view(template_name='auth/login.html'), name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register_view, name='register'),
    path('profile/', profile_view, name='profile'),
    path('profile/password/', change_password, name='change_password'),

    # Products
    path('', ProductListView.as_view(), name='products'),
    path('search/', search_view, name='search'),
    path('search/api/', search_api, name='search_api'),
    path('product/<int:pk>/', product_detail_page, name='product_detail'),
    path('product/<int:product_id>/review/', add_review, name='add_review'),
    path('product/<int:product_id>/wish/', toggle_wishlist, name='toggle_wishlist'),
    path('product/<int:product_id>/chat/', start_chat, name='start_chat'),
    path('wishlist/', wishlist_view, name='wishlist'),

    # Cart
    path('cart/', CartDetailView.as_view(), name='cart_detail'),
    path('cart/add/<int:product_id>/', add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', remove_from_cart, name='remove_from_cart'),
    path('cart/update/<int:item_id>/', update_cart_item, name='update_cart_item'),
    path('cart/promo/', apply_promo, name='apply_promo'),

    # Checkout
    path('checkout/', checkout_view, name='checkout'),

    # Seller
    path('seller/', seller_dashboard, name='seller_dashboard'),
    path('seller/become/', become_seller, name='become_seller'),
    path('seller/chats/', seller_chat_list, name='seller_chat_list'),
    path('seller/chats/<int:room_id>/', seller_chat_room, name='seller_chat_room'),

    # Chat
    path('chats/', chat_list, name='chat_list'),
    path('chats/<int:room_id>/', chat_room, name='chat_room'),

    # Notifications
    path('notifications/', notifications_view, name='notifications'),

    # Admin dashboard
    path('dashboard/', admin_dashboard_view, name='admin_dashboard'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
