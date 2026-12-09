from .models import Category, WishlistItem


def nav_categories(request):
    """Provide navigation categories and wishlist state across all templates."""
    if request.user.is_authenticated:
        wishlist_ids = set(
            WishlistItem.objects.filter(user=request.user).values_list('product_id', flat=True)
        )
    else:
        raw_ids = request.session.get('wishlist', [])
        wishlist_ids = {int(pid) for pid in raw_ids if str(pid).isdigit()}

    return {
        'nav_categories': Category.objects.all(),
        'wishlist_ids': wishlist_ids,
        'wishlist_count': len(wishlist_ids),
    }
