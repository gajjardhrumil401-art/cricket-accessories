from decimal import Decimal
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from store.models import Product
from .cart import Cart
from .forms import CartAddProductForm


def _is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def _cart_summary_payload(cart, include_items=False):
    promo_code = cart.get_promo_code()
    promo_info = cart.get_promo_info()
    payload = {
        'success': True,
        'cart_count': len(cart),
        'subtotal': f'{cart.get_total_price():.2f}',
        'discount': f'{cart.get_discount():.2f}',
        'shipping': f'{cart.get_shipping_cost():.2f}',
        'tax': f'{cart.get_tax_amount():.2f}',
        'cart_total': f'{cart.get_grand_total():.2f}',
        'promo_code': promo_code,
        'promo_label': promo_info['label'] if promo_info else None,
        'promo_progress': cart.get_promo_progress(),
    }
    if include_items:
        items = []
        for item in cart:
            product = item['product']
            items.append({
                'id': product.id,
                'cart_key': item['cart_key'],
                'size': item['size'],
                'name': product.name,
                'category': product.category.name,
                'price': f'{item["price"]:.2f}',
                'quantity': item['quantity'],
                'total_price': f'{item["total_price"]:.2f}',
                'max_stock': min(product.stock, 20),
                'image_url': product.image.url if product.image else None,
                'url': reverse('store:product_detail', args=[product.id, product.slug]),
                'update_url': reverse('cart:cart_add', args=[product.id]),
                'remove_url': reverse('cart:cart_remove', args=[product.id]),
            })
        payload['items'] = items
    return payload


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, available=True)

    if product.stock <= 0:
        if _is_ajax(request):
            return JsonResponse({'success': False, 'error': 'This product is out of stock.'}, status=400)
        messages.error(request, f'{product.name} is currently out of stock.')
        return redirect('cart:cart_detail')

    form = CartAddProductForm(request.POST)
    if form.is_valid():
        cd = form.cleaned_data
        requested_qty = cd['quantity']
        selected_size = (cd.get('size') or '').strip()
        sizes = product.get_sizes_list()
        if sizes and not selected_size:
            selected_size = sizes[0]

        current_qty = cart.get_item_quantity(product.id, selected_size)
        other_sizes_qty = cart.get_product_total_quantity(product.id) - current_qty
        max_for_this_item = max(0, product.stock - other_sizes_qty)
        target_qty = requested_qty if cd['override'] else current_qty + requested_qty

        if target_qty > max_for_this_item:
            clamped_qty = max_for_this_item
            if clamped_qty <= 0:
                if _is_ajax(request):
                    return JsonResponse({'success': False, 'error': 'Maximum available stock already in cart.'}, status=400)
                messages.warning(request, f'Maximum available stock for {product.name} is already in your cart.')
                return redirect('cart:cart_detail')
            cart.add(product=product, quantity=clamped_qty, override_quantity=True, size=selected_size)
        else:
            cart.add(product=product, quantity=requested_qty, override_quantity=cd['override'], size=selected_size)

        if _is_ajax(request):
            final_qty = cart.get_item_quantity(product.id, selected_size)
            item_total = Decimal(str(product.price)) * final_qty
            payload = _cart_summary_payload(cart)
            payload.update({
                'product_id': product.id,
                'product_name': product.name,
                'size': selected_size,
                'item_total': f'{item_total:.2f}',
                'override': bool(cd['override']),
            })
            return JsonResponse(payload)
        messages.success(request, f'{product.name} updated in your cart.')
    elif _is_ajax(request):
        return JsonResponse({'success': False, 'error': 'Invalid quantity.'}, status=400)
    return redirect('cart:cart_detail')


def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    size = request.POST.get('size', '') or request.GET.get('size', '')
    cart.remove(product, size=size)
    if _is_ajax(request):
        payload = _cart_summary_payload(cart)
        payload.update({
            'product_id': product.id,
            'product_name': product.name,
            'size': size,
        })
        return JsonResponse(payload)
    return redirect('cart:cart_detail')


def cart_mini(request):
    cart = Cart(request)
    return JsonResponse(_cart_summary_payload(cart, include_items=True))


@require_POST
def cart_apply_promo(request):
    cart = Cart(request)
    list(cart)
    code = request.POST.get('promo_code', '')
    ok, msg = cart.apply_promo(code)
    if _is_ajax(request):
        payload = _cart_summary_payload(cart)
        payload['success'] = ok
        payload['message'] = msg
        return JsonResponse(payload, status=200 if ok else 400)
    if ok:
        messages.success(request, msg)
    else:
        messages.error(request, msg)
    return redirect('cart:cart_detail')


@require_POST
def cart_remove_promo(request):
    cart = Cart(request)
    cart.remove_promo()
    if _is_ajax(request):
        payload = _cart_summary_payload(cart)
        payload['message'] = 'Promo code removed.'
        return JsonResponse(payload)
    messages.info(request, 'Promo code removed.')
    return redirect('cart:cart_detail')


def cart_detail(request):
    cart = Cart(request)
    for item in cart:
        item['update_quantity_form'] = CartAddProductForm(
            initial={'quantity': item['quantity'], 'override': True, 'size': item['size']}
        )
    return render(request, 'cart/detail.html', {'cart': cart})
