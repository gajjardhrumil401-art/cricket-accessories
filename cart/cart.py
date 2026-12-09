from decimal import Decimal
from django.conf import settings
from store.models import Product
from .forms import CartAddProductForm


PROMO_CODES = {
    'CRICKET10': {
        'type': 'percent',
        'value': Decimal('10'),
        'min_total': Decimal('0'),
        'label': '10% OFF',
    },
    'PRO20': {
        'type': 'percent',
        'value': Decimal('20'),
        'min_total': Decimal('5000'),
        'label': '20% OFF (₹5,000+)',
    },
    'WELCOME15': {
        'type': 'flat',
        'value': Decimal('300'),
        'min_total': Decimal('2000'),
        'label': '₹300 OFF (₹2,000+)',
    },
}


FREE_SHIPPING_THRESHOLD = Decimal('999.00')
SHIPPING_FEE = Decimal('79.00')
GST_RATE = Decimal('0.12')


def make_cart_key(product_id, size=''):
    clean_size = (size or '').strip()
    return f'{product_id}:{clean_size}' if clean_size else str(product_id)


class Cart:
    PROMO_SESSION_KEY = 'cart_promo_code'

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if not cart:
            cart = self.session[settings.CART_SESSION_ID] = {}
        self.cart = cart

    def add(self, product, quantity=1, override_quantity=False, size=''):
        clean_size = (size or '').strip()
        key = make_cart_key(product.id, clean_size)
        if key not in self.cart:
            self.cart[key] = {
                'product_id': product.id,
                'size': clean_size,
                'quantity': 0,
                'price': str(product.price),
            }
        else:
            self.cart[key]['price'] = str(product.price)

        if override_quantity:
            self.cart[key]['quantity'] = quantity
        else:
            self.cart[key]['quantity'] += quantity
        self.save()

    def get_item_quantity(self, product_id, size=''):
        key = make_cart_key(product_id, size)
        return self.cart.get(key, {}).get('quantity', 0)

    def get_product_total_quantity(self, product_id):
        pid_str = str(product_id)
        return sum(
            item['quantity']
            for key, item in self.cart.items()
            if str(item.get('product_id') or key.split(':')[0]) == pid_str
        )

    def save(self):
        self.session.modified = True

    def remove(self, product, size=''):
        clean_size = (size or '').strip()
        key = make_cart_key(product.id, clean_size)
        if key in self.cart:
            del self.cart[key]
            self.save()
        elif not clean_size:
            pid_str = str(product.id)
            keys_to_del = [
                k for k, v in self.cart.items()
                if str(v.get('product_id') or k.split(':')[0]) == pid_str
            ]
            if keys_to_del:
                for k in keys_to_del:
                    del self.cart[k]
                self.save()

    def __iter__(self):
        product_ids = []
        for key, raw_item in self.cart.items():
            pid = raw_item.get('product_id') or key.split(':')[0]
            try:
                product_ids.append(int(pid))
            except (TypeError, ValueError):
                pass
        products = Product.objects.filter(id__in=product_ids).select_related('category')
        products_by_id = {str(product.id): product for product in products}

        for key, raw_item in list(self.cart.items()):
            pid = str(raw_item.get('product_id') or key.split(':')[0])
            product = products_by_id.get(pid)
            if not product:
                del self.cart[key]
                self.save()
                continue
            if str(product.price) != raw_item.get('price'):
                self.cart[key]['price'] = str(product.price)
                raw_item['price'] = str(product.price)
                self.save()
            size = raw_item.get('size', '')
            if not size and ':' in key:
                size = key.split(':', 1)[1]
            item = raw_item.copy()
            item['cart_key'] = key
            item['size'] = size
            item['product'] = product
            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']
            item['update_quantity_form'] = CartAddProductForm(
                initial={'quantity': item['quantity'], 'override': True, 'size': size}
            )
            yield item

    def __len__(self):
        return sum(item['quantity'] for item in self.cart.values())

    def get_total_price(self):
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    def get_promo_code(self):
        code = self.session.get(self.PROMO_SESSION_KEY)
        if code and code in PROMO_CODES:
            return code
        return None

    def get_promo_info(self):
        code = self.get_promo_code()
        return PROMO_CODES.get(code) if code else None

    def apply_promo(self, raw_code):
        code = (raw_code or '').strip().upper()
        if not code:
            return False, 'Please enter a promo code.'
        promo = PROMO_CODES.get(code)
        if not promo:
            return False, f'Invalid promo code "{code}". Try CRICKET10, PRO20, or WELCOME15.'
        subtotal = self.get_total_price()
        if subtotal < promo['min_total']:
            return False, f'{code} requires a minimum subtotal of ₹{promo["min_total"]:.2f}.'
        self.session[self.PROMO_SESSION_KEY] = code
        self.save()
        return True, f'Promo code {code} ({promo["label"]}) applied!'

    def remove_promo(self):
        if self.PROMO_SESSION_KEY in self.session:
            del self.session[self.PROMO_SESSION_KEY]
            self.save()

    def get_discount(self):
        code = self.get_promo_code()
        if not code:
            return Decimal('0.00')
        promo = PROMO_CODES[code]
        subtotal = self.get_total_price()
        if subtotal <= Decimal('0') or subtotal < promo['min_total']:
            return Decimal('0.00')
        if promo['type'] == 'percent':
            discount = (subtotal * promo['value'] / Decimal('100')).quantize(Decimal('0.01'))
        else:
            discount = promo['value']
        return min(discount, subtotal)

    def get_total_price_after_discount(self):
        total = self.get_total_price() - self.get_discount()
        return max(total, Decimal('0.00')).quantize(Decimal('0.01'))

    def get_shipping_cost(self):
        discounted = self.get_total_price_after_discount()
        if discounted <= Decimal('0.00') or discounted >= FREE_SHIPPING_THRESHOLD:
            return Decimal('0.00')
        return SHIPPING_FEE

    def get_tax_amount(self):
        discounted = self.get_total_price_after_discount()
        if discounted <= Decimal('0.00'):
            return Decimal('0.00')
        return (discounted * GST_RATE).quantize(Decimal('0.01'))

    def get_grand_total(self):
        discounted = self.get_total_price_after_discount()
        if discounted <= Decimal('0.00'):
            return Decimal('0.00')
        return (discounted + self.get_shipping_cost() + self.get_tax_amount()).quantize(Decimal('0.01'))

    def get_promo_progress(self):
        subtotal = self.get_total_price()
        tier1 = Decimal('2000')
        tier2 = Decimal('5000')
        if subtotal < tier1:
            remaining = (tier1 - subtotal).quantize(Decimal('0.01'))
            pct = int(min(100, (subtotal / tier1) * 100)) if tier1 > 0 else 0
            return {
                'percent': pct,
                'remaining': f'{remaining:.2f}',
                'message': f'Add ₹{remaining:.2f} more to unlock ₹300 OFF (WELCOME15)',
                'unlocked_all': False,
            }
        if subtotal < tier2:
            remaining = (tier2 - subtotal).quantize(Decimal('0.01'))
            pct = int(min(100, (subtotal / tier2) * 100))
            return {
                'percent': pct,
                'remaining': f'{remaining:.2f}',
                'message': f'Add ₹{remaining:.2f} more to unlock 20% OFF (PRO20)',
                'unlocked_all': False,
            }
        return {
            'percent': 100,
            'remaining': '0.00',
            'message': 'Top reward unlocked! Use code PRO20 for 20% OFF',
            'unlocked_all': True,
        }

    def clear(self):
        if settings.CART_SESSION_ID in self.session:
            del self.session[settings.CART_SESSION_ID]
        if self.PROMO_SESSION_KEY in self.session:
            del self.session[self.PROMO_SESSION_KEY]
        self.session.modified = True
