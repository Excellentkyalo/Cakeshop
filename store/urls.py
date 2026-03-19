# store/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Public Pages
    path('', views.home, name='home'),
    path('shop/', views.shop, name='shop'),
    path('cart/', views.cart_view, name='cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-success/<int:order_id>/', views.order_success, name='order_success'),
    
    # Cart API
    path('api/add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('api/update-cart/', views.update_cart, name='update_cart'),
    path('api/remove-from-cart/', views.remove_from_cart, name='remove_from_cart'),
    
    # M-Pesa
    path('callback/', views.mpesa_callback, name='mpesa_callback'),
    
    # User Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('order/<int:order_id>/', views.order_detail_view, name='order_detail'),
    
    # Admin Dashboard
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-orders/', views.admin_orders, name='admin_orders'),
    path('admin-products/', views.admin_products, name='admin_products'),
    path('admin-order/<int:order_id>/update/', views.update_order_status, name='update_order_status'),

    # Inventory Management ✅ (FIXED)
    path('admin-inventory/', views.admin_inventory, name='admin_inventory'),
    path('admin-stock/<int:product_id>/update/', views.update_stock, name='update_stock'),
    path('admin-stock/<int:product_id>/toggle/', views.toggle_availability, name='toggle_availability'),
]