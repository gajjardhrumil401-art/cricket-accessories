from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
import razorpay
from cart.cart import Cart
from store.models import Product, Order, OrderItem, Payment
from .forms import OrderCreateForm


@login_required
def order_create(request):
    cart = Cart(request)
    if not cart:
        messages.error(request, 'Your cart is empty!')
        return redirect('cart:cart_detail')
    
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            cart_items = list(cart)
            with transaction.atomic():
                for item in cart_items:
                    product = Product.objects.select_for_update().get(id=item['product'].id)
                    if product.stock < item['quantity']:
                        messages.error(request, f'Insufficient stock for {product.name}. Available: {product.stock}')
                        return redirect('cart:cart_detail')

                order = form.save(commit=False)
                order.user = request.user
                order.subtotal_amount = cart.get_total_price()
                order.discount_amount = cart.get_discount()
                order.shipping_amount = cart.get_shipping_cost()
                order.tax_amount = cart.get_tax_amount()
                order.promo_code = cart.get_promo_code() or ''
                order.total_amount = cart.get_grand_total()
                order.save()

                for item in cart_items:
                    OrderItem.objects.create(
                        order=order,
                        product=item['product'],
                        price=item['price'],
                        quantity=item['quantity'],
                        selected_size=item.get('size', ''),
                    )
                    Product.objects.filter(id=item['product'].id).update(
                        stock=F('stock') - item['quantity']
                    )

                # Clear cart
                cart.clear()

                # Create payment record
                payment_method = form.cleaned_data.get('payment_method', 'cod')
                payment_status = 'completed' if payment_method == 'cod' else 'pending'

                payment = Payment.objects.create(
                    order=order,
                    payment_method=payment_method,
                    amount=order.total_amount,
                    status=payment_status
                )
            
            # Send confirmation email
            subject = f'Order Confirmation - Order #{order.id}'
            message = f'''
            Dear {order.full_name},
            
            Thank you for your order! Your order #{order.id} has been received.
            
            Order Details:
            Total Amount: ₹{order.total_amount}
            Payment Method: {order.payment.payment_method}
            
            We will process your order soon.
            
            Best regards,
            PitchCraft Cricket Gear
            '''
            
            try:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [order.email],
                    fail_silently=False,
                )
            except:
                pass  # Continue even if email fails
            
            messages.success(request, f'Order placed successfully! Order ID: {order.id}')
            
            # Redirect based on payment method
            if payment_method == 'razorpay':
                return redirect('orders:razorpay_payment', order_id=order.id)
            else:
                return redirect('orders:order_created', order_id=order.id)
    else:
        # Pre-fill form with user profile data
        initial_data = {
            'full_name': f"{request.user.first_name} {request.user.last_name}".strip(),
            'email': request.user.email,
        }
        
        try:
            profile = request.user.userprofile
            initial_data.update({
                'phone': profile.phone,
                'address': profile.address,
                'city': profile.city,
                'postal_code': profile.postal_code,
            })
        except:
            pass
        
        form = OrderCreateForm(initial=initial_data)
    
    return render(request, 'orders/create.html', {'cart': cart, 'form': form})


@login_required
def order_created(request, order_id):
    order = Order.objects.get(id=order_id, user=request.user)
    return render(request, 'orders/created.html', {'order': order})


@login_required
def razorpay_payment(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if hasattr(order, 'payment') and order.payment.status == 'completed':
        messages.info(request, f'Order #{order.id} is already paid.')
        return redirect('orders:order_created', order_id=order.id)
    
    # Initialize Razorpay client
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    
    # Create Razorpay order
    razorpay_order = client.order.create({
        'amount': int(order.total_amount * 100),  # Amount in paise
        'currency': 'INR',
        'payment_capture': '1'
    })
    
    # Update payment record with Razorpay order ID
    payment = order.payment
    payment.razorpay_order_id = razorpay_order['id']
    payment.save()
    
    context = {
        'order': order,
        'razorpay_order_id': razorpay_order['id'],
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'amount': int(order.total_amount * 100),
        'currency': 'INR',
        'name': 'PitchCraft Cricket Gear',
        'description': f'Payment for Order #{order.id}',
        'email': order.email,
        'contact': order.phone,
    }
    
    return render(request, 'orders/razorpay_payment.html', context)


@csrf_exempt
@require_POST
def razorpay_callback(request):
    if request.method == 'POST':
        try:
            # Get payment details from request
            razorpay_order_id = request.POST.get('razorpay_order_id')
            razorpay_payment_id = request.POST.get('razorpay_payment_id')
            razorpay_signature = request.POST.get('razorpay_signature')
            
            # Find the payment record
            payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
            order = payment.order
            
            # Verify payment signature
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            params_dict = {
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature': razorpay_signature
            }
            
            try:
                client.utility.verify_payment_signature(params_dict)
                
                # Payment successful - update payment record
                payment.razorpay_payment_id = razorpay_payment_id
                payment.razorpay_signature = razorpay_signature
                payment.status = 'completed'
                payment.transaction_id = razorpay_payment_id
                payment.save()
                
                # Update order status
                order.status = 'processing'
                order.save()
                
                return JsonResponse({'status': 'success', 'order_id': order.id})
                
            except Exception as e:
                # Payment verification failed
                payment.status = 'failed'
                payment.save()
                return JsonResponse({'status': 'failed', 'message': 'Payment verification failed'})
                
        except Exception as e:
            return JsonResponse({'status': 'failed', 'message': str(e)})
    
    return JsonResponse({'status': 'failed', 'message': 'Invalid request'})


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    """Server-side Razorpay webhook handler for capture/failure events."""
    webhook_secret = getattr(settings, 'RAZORPAY_WEBHOOK_SECRET', '')
    signature = request.headers.get('X-Razorpay-Signature', '')
    body_str = request.body.decode('utf-8')

    if webhook_secret:
        try:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            client.utility.verify_webhook_signature(body_str, signature, webhook_secret)
        except Exception:
            return JsonResponse({'status': 'invalid signature'}, status=400)

    try:
        payload = json.loads(body_str or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'status': 'invalid json'}, status=400)

    event = payload.get('event')
    entity = payload.get('payload', {}).get('payment', {}).get('entity', {})
    rzp_order_id = entity.get('order_id')
    rzp_payment_id = entity.get('id')

    if rzp_order_id:
        payment = Payment.objects.filter(razorpay_order_id=rzp_order_id).select_related('order').first()
        if payment:
            if event == 'payment.captured':
                payment.status = 'completed'
                if rzp_payment_id:
                    payment.razorpay_payment_id = rzp_payment_id
                    payment.transaction_id = rzp_payment_id
                payment.save()
                if payment.order.status == 'pending':
                    payment.order.status = 'processing'
                    payment.order.save(update_fields=['status', 'updated'])
            elif event == 'payment.failed' and payment.status != 'completed':
                payment.status = 'failed'
                payment.save(update_fields=['status'])

    return JsonResponse({'status': 'ok'})
