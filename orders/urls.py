from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('create/', views.order_create, name='order_create'),
    path('created/<int:order_id>/', views.order_created, name='order_created'),
    path('razorpay/<int:order_id>/', views.razorpay_payment, name='razorpay_payment'),
    path('razorpay/callback/', views.razorpay_callback, name='razorpay_callback'),
    path('razorpay/webhook/', views.razorpay_webhook, name='razorpay_webhook'),
]
