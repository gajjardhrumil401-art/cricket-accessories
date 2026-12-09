from django.urls import path
from . import views

app_name = 'store'

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('category/<slug:category_slug>/', views.product_list, name='product_list_by_category'),
    path('product/<int:id>/<slug:slug>/', views.product_detail, name='product_detail'),
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('wishlist/toggle/<int:product_id>/', views.wishlist_toggle, name='wishlist_toggle'),
    path('api/search/', views.search_suggestions, name='search_suggestions'),
    path('api/product/<int:id>/', views.product_quick_view, name='product_quick_view'),
    path('orders/', views.order_history, name='order_history'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
    path('order/<int:order_id>/invoice/', views.order_invoice_pdf, name='order_invoice_pdf'),
    path('order/<int:order_id>/return/', views.order_return_request, name='order_return_request'),
    path('order/<int:order_id>/cancel/', views.order_cancel, name='order_cancel'),
    path('order/<int:order_id>/reorder/', views.order_reorder, name='order_reorder'),
    path('dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('privacy-policy/', views.policy_page, {'policy_key': 'privacy'}, name='privacy_policy'),
    path('terms/', views.policy_page, {'policy_key': 'terms'}, name='terms_conditions'),
    path('refund-policy/', views.policy_page, {'policy_key': 'refund'}, name='refund_policy'),
    path('shipping-policy/', views.policy_page, {'policy_key': 'shipping'}, name='shipping_policy'),
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),
]
