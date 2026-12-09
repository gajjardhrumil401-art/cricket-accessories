from django.urls import path
from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.cart_detail, name='cart_detail'),
    path('mini/', views.cart_mini, name='cart_mini'),
    path('add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('promo/apply/', views.cart_apply_promo, name='cart_apply_promo'),
    path('promo/remove/', views.cart_remove_promo, name='cart_remove_promo'),
]
