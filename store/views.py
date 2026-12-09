from decimal import Decimal, InvalidOperation
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.db import transaction
from django.db.models import Q, Avg, Count, Prefetch, Sum, F, DecimalField, ExpressionWrapper
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.http import require_POST
from cart.cart import Cart
from .models import Product, Category, Review, Order, OrderItem, WishlistItem, ReturnRequest
from .forms import ReviewForm
from .invoice import build_order_invoice_pdf


SORT_LABELS = {
    'name': 'Name (A–Z)',
    'price_low': 'Price: Low to High',
    'price_high': 'Price: High to Low',
    'newest': 'Newest First',
}


def _with_rating_stats(queryset):
    """Annotate product queryset with category and active review stats to avoid N+1 queries."""
    return queryset.select_related('category').annotate(
        avg_rating=Avg('reviews__rating', filter=Q(reviews__active=True)),
        active_review_count=Count('reviews', filter=Q(reviews__active=True), distinct=True),
    )


def _parse_decimal(value):
    if not value:
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None


def home(request):
    base_products = _with_rating_stats(Product.objects.filter(available=True))
    featured_products = base_products.filter(featured=True).order_by('-created', 'id')[:8]
    categories = Category.objects.annotate(
        product_count=Count('products', filter=Q(products__available=True))
    ).prefetch_related(
        Prefetch(
            'products',
            queryset=Product.objects.filter(available=True).exclude(image='').order_by('-featured', 'id'),
            to_attr='prefetched_products',
        )
    )
    recent_products = base_products.order_by('-created', 'id')[:4]

    context = {
        'featured_products': featured_products,
        'categories': categories,
        'recent_products': recent_products,
    }
    return render(request, 'store/home.html', context)


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = _with_rating_stats(Product.objects.filter(available=True))

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    query = (request.GET.get('q') or '').strip()
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

    min_price_raw = request.GET.get('min_price', '')
    max_price_raw = request.GET.get('max_price', '')
    min_price_val = _parse_decimal(min_price_raw)
    max_price_val = _parse_decimal(max_price_raw)
    if min_price_val is not None:
        products = products.filter(price__gte=min_price_val)
    if max_price_val is not None:
        products = products.filter(price__lte=max_price_val)

    sort = request.GET.get('sort') or ''
    if sort == 'price_low':
        products = products.order_by('price', 'id')
    elif sort == 'price_high':
        products = products.order_by('-price', 'id')
    elif sort == 'name':
        products = products.order_by('name', 'id')
    elif sort == 'newest':
        products = products.order_by('-created', 'id')
    else:
        products = products.order_by('-featured', '-created', 'id')

    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)

    context = {
        'category': category,
        'categories': categories,
        'products': products,
        'query': query,
        'min_price': min_price_raw,
        'max_price': max_price_raw,
        'sort': sort,
        'sort_label': SORT_LABELS.get(sort, ''),
        'has_active_filters': bool(category or query or min_price_raw or max_price_raw or sort),
    }
    return render(request, 'store/product_list.html', context)


def product_detail(request, id, slug):
    product = get_object_or_404(
        _with_rating_stats(Product.objects.filter(available=True)).prefetch_related('gallery_images'),
        id=id,
        slug=slug,
    )
    related_products = _with_rating_stats(
        Product.objects.filter(category=product.category, available=True).exclude(id=product.id)
    ).order_by('-created', 'id')[:4]

    # Track recently viewed products in session
    recent_ids = [int(pid) for pid in request.session.get('recently_viewed', []) if str(pid).isdigit()]
    display_recent_ids = [pid for pid in recent_ids if pid != product.id][:4]
    updated_recent = [product.id] + [pid for pid in recent_ids if pid != product.id]
    request.session['recently_viewed'] = updated_recent[:6]

    recently_viewed_products = []
    if display_recent_ids:
        recent_qs = _with_rating_stats(Product.objects.filter(id__in=display_recent_ids, available=True))
        recent_map = {p.id: p for p in recent_qs}
        recently_viewed_products = [recent_map[pid] for pid in display_recent_ids if pid in recent_map]

    reviews = list(product.reviews.filter(active=True).select_related('user'))

    # Verified buyer lookup + star rating breakdown
    reviewer_ids = [r.user_id for r in reviews]
    verified_buyer_ids = set()
    if reviewer_ids:
        verified_buyer_ids = set(
            OrderItem.objects.filter(product=product, order__user_id__in=reviewer_ids)
            .exclude(order__status='cancelled')
            .values_list('order__user_id', flat=True)
        )

    total_reviews = len(reviews)
    star_counts = {i: 0 for i in range(1, 6)}
    for r in reviews:
        if r.rating in star_counts:
            star_counts[r.rating] += 1
    rating_breakdown = [
        {
            'star': s,
            'count': star_counts[s],
            'percent': int(round((star_counts[s] / total_reviews) * 100)) if total_reviews else 0,
        }
        for s in range(5, 0, -1)
    ]

    if request.method == 'POST':
        if request.user.is_authenticated:
            review_form = ReviewForm(request.POST)
            if review_form.is_valid():
                if Review.objects.filter(product=product, user=request.user).exists():
                    messages.error(request, 'You have already reviewed this product.')
                else:
                    review = review_form.save(commit=False)
                    review.product = product
                    review.user = request.user
                    review.save()
                    messages.success(request, 'Your review has been submitted successfully!')
                return redirect('store:product_detail', id=product.id, slug=product.slug)
        else:
            messages.error(request, 'Please login to submit a review.')
            return redirect('store:product_detail', id=product.id, slug=product.slug)
    else:
        review_form = ReviewForm()

    context = {
        'product': product,
        'related_products': related_products,
        'recently_viewed_products': recently_viewed_products,
        'reviews': reviews,
        'verified_buyer_ids': verified_buyer_ids,
        'rating_breakdown': rating_breakdown,
        'review_form': review_form,
    }
    return render(request, 'store/product_detail.html', context)


def wishlist_view(request):
    if request.user.is_authenticated:
        product_ids = list(
            WishlistItem.objects.filter(user=request.user).values_list('product_id', flat=True)
        )
    else:
        product_ids = [int(pid) for pid in request.session.get('wishlist', []) if str(pid).isdigit()]

    products_qs = _with_rating_stats(Product.objects.filter(id__in=product_ids, available=True))
    product_map = {p.id: p for p in products_qs}
    products = [product_map[pid] for pid in product_ids if pid in product_map]

    return render(request, 'store/wishlist.html', {'products': products})


@require_POST
def wishlist_toggle(request, product_id):
    product = get_object_or_404(Product, id=product_id, available=True)
    in_wishlist = False

    if request.user.is_authenticated:
        item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
        if created:
            in_wishlist = True
        else:
            item.delete()
            in_wishlist = False
        count = WishlistItem.objects.filter(user=request.user).count()
    else:
        wishlist = [int(pid) for pid in request.session.get('wishlist', []) if str(pid).isdigit()]
        if product.id in wishlist:
            wishlist.remove(product.id)
            in_wishlist = False
        else:
            wishlist.insert(0, product.id)
            in_wishlist = True
        request.session['wishlist'] = wishlist
        request.session.modified = True
        count = len(wishlist)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'product_id': product.id,
            'product_name': product.name,
            'in_wishlist': in_wishlist,
            'wishlist_count': count,
        })

    msg = f'{product.name} added to your wishlist.' if in_wishlist else f'{product.name} removed from your wishlist.'
    messages.success(request, msg)
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    return redirect(next_url or 'store:wishlist')


@login_required
def order_history(request):
    orders = (
        Order.objects.filter(user=request.user)
        .select_related('payment')
        .prefetch_related('items__product')
        .order_by('-created')
    )
    return render(request, 'store/order_history.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related('payment', 'return_request').prefetch_related('items__product'),
        id=order_id,
        user=request.user,
    )
    return render(request, 'store/order_detail.html', {'order': order})


@login_required
def order_invoice_pdf(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related('payment').prefetch_related('items__product'),
        id=order_id,
        user=request.user,
    )
    pdf_bytes = build_order_invoice_pdf(order)
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="PitchCraft_Invoice_{order.id}.pdf"'
    return response


@login_required
@require_POST
def order_return_request(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status != 'delivered':
        messages.error(request, 'Returns or exchanges can only be requested after delivery.')
        return redirect('store:order_detail', order_id=order.id)

    if hasattr(order, 'return_request'):
        messages.info(request, f'A return/exchange request already exists for Order #{order.id}.')
        return redirect('store:order_detail', order_id=order.id)

    req_type = request.POST.get('request_type', 'return')
    if req_type not in ('return', 'exchange'):
        req_type = 'return'
    reason = (request.POST.get('reason') or '').strip()
    if len(reason) < 5:
        messages.error(request, 'Please provide a brief reason (at least 5 characters).')
        return redirect('store:order_detail', order_id=order.id)

    ReturnRequest.objects.create(
        order=order,
        user=request.user,
        request_type=req_type,
        reason=reason,
    )
    messages.success(request, f'{req_type.title()} request submitted for Order #{order.id}. Our team will review it shortly.')
    return redirect('store:order_detail', order_id=order.id)


@login_required
@require_POST
def order_cancel(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status != 'pending':
        messages.error(request, f'Order #{order.id} cannot be cancelled because it is already {order.get_status_display()}.')
        return redirect('store:order_detail', order_id=order.id)

    with transaction.atomic():
        for item in order.items.all():
            Product.objects.filter(id=item.product_id).update(stock=F('stock') + item.quantity)
        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated'])

    messages.success(request, f'Order #{order.id} has been cancelled and stock has been restored.')
    next_url = request.POST.get('next')
    if next_url == 'history':
        return redirect('store:order_history')
    return redirect('store:order_detail', order_id=order.id)


@login_required
@require_POST
def order_reorder(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        id=order_id,
        user=request.user,
    )
    cart = Cart(request)
    added_count = 0
    skipped = []

    for item in order.items.all():
        product = item.product
        if not product.available or product.stock <= 0:
            skipped.append(product.name)
            continue
        current_total = cart.get_product_total_quantity(product.id)
        remaining_stock = max(0, product.stock - current_total)
        if remaining_stock <= 0:
            skipped.append(product.name)
            continue
        qty_to_add = min(item.quantity, remaining_stock)
        cart.add(product=product, quantity=qty_to_add, override_quantity=False, size=item.selected_size)
        added_count += 1

    if added_count:
        messages.success(request, f'Added {added_count} item(s) from Order #{order.id} to your cart!')
    if skipped:
        messages.warning(request, f'Unavailable / out of stock: {", ".join(skipped)}')
    return redirect('cart:cart_detail')


@staff_member_required(login_url='accounts:login')
def staff_dashboard(request):
    active_orders = Order.objects.exclude(status='cancelled')
    total_revenue = active_orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    delivered_orders = Order.objects.filter(status='delivered').count()
    total_customers = User.objects.filter(is_staff=False).count()
    total_products = Product.objects.filter(available=True).count()

    low_stock_products = (
        Product.objects.filter(available=True, stock__lte=5)
        .select_related('category')
        .order_by('stock', 'name')
    )

    revenue_expr = ExpressionWrapper(F('price') * F('quantity'), output_field=DecimalField(max_digits=12, decimal_places=2))
    top_products = (
        OrderItem.objects.exclude(order__status='cancelled')
        .values('product__id', 'product__name', 'product__slug')
        .annotate(units_sold=Sum('quantity'), revenue=Sum(revenue_expr))
        .order_by('-units_sold')[:5]
    )

    recent_orders = Order.objects.select_related('user', 'payment').order_by('-created')[:8]
    recent_returns = ReturnRequest.objects.select_related('order', 'user').order_by('-created')[:5]
    pending_returns_count = ReturnRequest.objects.filter(status='requested').count()

    status_counts = {row['status']: row['cnt'] for row in Order.objects.values('status').annotate(cnt=Count('id'))}
    status_breakdown = [
        {
            'label': label,
            'code': code,
            'count': status_counts.get(code, 0),
            'percent': int(round((status_counts.get(code, 0) / total_orders) * 100)) if total_orders else 0,
        }
        for code, label in Order.STATUS_CHOICES
    ]

    context = {
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'total_customers': total_customers,
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'top_products': top_products,
        'recent_orders': recent_orders,
        'recent_returns': recent_returns,
        'pending_returns_count': pending_returns_count,
        'status_breakdown': status_breakdown,
    }
    return render(request, 'store/staff_dashboard.html', context)


def contact(request):
    if request.method == 'POST':
        messages.success(request, 'Your message has been sent successfully!')
        return redirect('store:contact')

    return render(request, 'store/contact.html')


POLICY_PAGES = {
    'privacy': {
        'title': 'Privacy Policy',
        'subtitle': 'How PitchCraft protects your personal and payment information',
        'sections': [
            ('Information We Collect', 'We collect only the details required to fulfill your cricket gear orders, such as your name, email address, phone number, and shipping address.'),
            ('Payment Security', 'All online payments are processed securely through Razorpay with industry-standard encryption. PitchCraft never stores your card CVV or netbanking credentials.'),
            ('Order Updates & Support', 'We use your email and phone strictly for order confirmations, shipping updates, and customer support inquiries.'),
        ],
    },
    'terms': {
        'title': 'Terms & Conditions',
        'subtitle': 'Guidelines for shopping with PitchCraft Cricket Gear',
        'sections': [
            ('Product Availability & Pricing', 'All listed prices are in Indian Rupees (INR) and exclude applicable 12% GST unless stated at checkout. Stock levels are updated in real time.'),
            ('Order Acceptance', 'Once placed, orders are confirmed via email. PitchCraft reserves the right to cancel orders in case of pricing errors or stock unavailability with full refund.'),
            ('Equipment Warranty', 'Bats, helmets, and protective gear carry manufacturer quality assurance against manufacturing defects.'),
        ],
    },
    'refund': {
        'title': 'Refund & Cancellation Policy',
        'subtitle': '30-day hassle-free returns, exchanges, and instant cancellations',
        'sections': [
            ('Order Cancellation', 'Pending orders can be cancelled immediately from your Order History or Order Detail page. Stock is restored automatically.'),
            ('30-Day Return & Exchange', 'Unused gear with original tags and packaging can be returned or exchanged within 30 days of delivery via your Order Detail page.'),
            ('Refund Timeline', 'Approved refunds for prepaid orders are processed within 5–7 business days back to the original payment source.'),
        ],
    },
    'shipping': {
        'title': 'Shipping & Delivery Policy',
        'subtitle': 'Fast nationwide dispatch for match-day readiness',
        'sections': [
            ('Shipping Charges', 'Orders of ₹999.00 or above qualify for FREE standard shipping nationwide. Orders below ₹999.00 carry a flat ₹79.00 shipping fee.'),
            ('Dispatch & Transit Time', 'In-stock items are dispatched within 24–48 business hours and typically delivered in 3–5 working days across India.'),
            ('Order Tracking', 'Track live order status from Placed → Processing → Shipped → Delivered directly inside your PitchCraft account.'),
        ],
    },
}


def policy_page(request, policy_key):
    policy = POLICY_PAGES[policy_key]
    return render(request, 'store/policy.html', {'policy': policy})


def about(request):
    showcase_products = Product.objects.filter(available=True).exclude(image='').order_by('-featured', 'id')[:4]
    return render(request, 'store/about.html', {'showcase_products': showcase_products})


def search_suggestions(request):
    query = (request.GET.get('q') or '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})
    products = (
        Product.objects.filter(available=True)
        .filter(Q(name__icontains=query) | Q(category__name__icontains=query))
        .select_related('category')
        .order_by('-featured', 'name')[:6]
    )
    results = [
        {
            'id': p.id,
            'name': p.name,
            'category': p.category.name,
            'price': f'{p.price:.2f}',
            'stock': p.stock,
            'image_url': p.image.url if p.image else None,
            'url': reverse('store:product_detail', args=[p.id, p.slug]),
        }
        for p in products
    ]
    return JsonResponse({'results': results})


def product_quick_view(request, id):
    product = get_object_or_404(
        _with_rating_stats(Product.objects.filter(available=True)),
        id=id,
    )
    return JsonResponse({
        'id': product.id,
        'name': product.name,
        'category': product.category.name,
        'price': f'{product.price:.2f}',
        'description': product.description,
        'stock': product.stock,
        'sizes': product.get_sizes_list(),
        'avg_rating': round(float(product.get_average_rating()), 1),
        'review_count': product.get_review_count(),
        'image_url': product.image.url if product.image else None,
        'url': reverse('store:product_detail', args=[product.id, product.slug]),
        'add_to_cart_url': reverse('cart:cart_add', args=[product.id]),
    })
