import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from store.models import Category, Product, Order, Payment, ReturnRequest


class PitchCraftEcommerceTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST='localhost')
        self.user = User.objects.create_user(username='player1', email='player1@pitchcraft.in', password='StrongPass123!')
        self.staff = User.objects.create_user(username='admin1', email='admin@pitchcraft.in', password='StrongPass123!', is_staff=True)
        self.category = Category.objects.create(name='Cricket Bats', slug='cricket-bats')
        self.bat = Product.objects.create(
            category=self.category,
            name='Pro Willow Bat',
            slug='pro-willow-bat',
            description='Grade A English Willow bat',
            price=Decimal('6000.00'),
            available_sizes='SH,LH',
            stock=10,
            available=True,
            featured=True,
        )
        self.grip = Product.objects.create(
            category=self.category,
            name='Bat Grip',
            slug='bat-grip',
            description='Tacky rubber grip',
            price=Decimal('200.00'),
            stock=20,
            available=True,
        )

    def test_public_and_policy_pages(self):
        for name in [
            'store:home',
            'store:product_list',
            'store:wishlist',
            'store:about',
            'store:contact',
            'store:privacy_policy',
            'store:terms_conditions',
            'store:refund_policy',
            'store:shipping_policy',
        ]:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, msg=f'{name} failed')

    def test_cart_sizes_shipping_gst_and_promos(self):
        # Below 999 -> shipping ₹79.00 + 12% GST
        resp = self.client.post(
            reverse('cart:cart_add', args=[self.grip.id]),
            {'quantity': 1, 'override': False},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        data = resp.json()
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(data['subtotal'], '200.00')
        self.assertEqual(data['shipping'], '79.00')
        self.assertEqual(data['tax'], '24.00')
        self.assertEqual(data['cart_total'], '303.00')

        # Add bat with size SH (total >= 999 -> free shipping)
        resp_sh = self.client.post(
            reverse('cart:cart_add', args=[self.bat.id]),
            {'quantity': 1, 'override': False, 'size': 'SH'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_sh.json()['shipping'], '0.00')

        # Apply PRO20 (20% off 6200 = 1240 -> discounted 4960 -> 12% GST = 595.20 -> total 5555.20)
        promo = self.client.post(
            reverse('cart:cart_apply_promo'),
            {'promo_code': 'PRO20'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        pdata = promo.json()
        self.assertEqual(promo.status_code, 200)
        self.assertEqual(pdata['discount'], '1240.00')
        self.assertEqual(pdata['tax'], '595.20')
        self.assertEqual(pdata['cart_total'], '5555.20')

    def test_wishlist_toggle_authenticated(self):
        self.client.force_login(self.user)
        r1 = self.client.post(reverse('store:wishlist_toggle', args=[self.bat.id]), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertTrue(r1.json()['in_wishlist'])
        self.assertEqual(r1.json()['wishlist_count'], 1)
        r2 = self.client.post(reverse('store:wishlist_toggle', args=[self.bat.id]), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertFalse(r2.json()['in_wishlist'])
        self.assertEqual(r2.json()['wishlist_count'], 0)

    def test_order_checkout_cancel_reorder_invoice_and_return(self):
        self.client.force_login(self.user)
        self.client.post(reverse('cart:cart_add', args=[self.bat.id]), {'quantity': 2, 'override': False, 'size': 'LH'})

        resp = self.client.post(reverse('orders:order_create'), {
            'full_name': 'Player One',
            'email': 'player1@pitchcraft.in',
            'phone': '9876543210',
            'address': '10 Pitch Road',
            'city': 'Surat',
            'postal_code': '395007',
            'payment_method': 'cod',
        })
        self.assertEqual(resp.status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.subtotal_amount, Decimal('12000.00'))
        self.assertEqual(order.tax_amount, Decimal('1440.00'))
        self.assertEqual(order.shipping_amount, Decimal('0.00'))
        self.assertEqual(order.total_amount, Decimal('13440.00'))
        self.assertEqual(order.items.first().selected_size, 'LH')

        self.bat.refresh_from_db()
        self.assertEqual(self.bat.stock, 8)

        # PDF Invoice download
        inv = self.client.get(reverse('store:order_invoice_pdf', args=[order.id]))
        self.assertEqual(inv.status_code, 200)
        self.assertEqual(inv['Content-Type'], 'application/pdf')
        self.assertTrue(inv.content.startswith(b'%PDF-1.4'))

        # Cancel pending order -> stock restored
        self.client.post(reverse('store:order_cancel', args=[order.id]))
        order.refresh_from_db()
        self.bat.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.assertEqual(self.bat.stock, 10)

        # Reorder puts items back in cart
        reord = self.client.post(reverse('store:order_reorder', args=[order.id]))
        self.assertEqual(reord.status_code, 302)
        mini = self.client.get(reverse('cart:cart_mini')).json()
        self.assertEqual(mini['cart_count'], 2)
        self.assertEqual(mini['items'][0]['size'], 'LH')

        # Mark delivered and submit ReturnRequest
        order.status = 'delivered'
        order.save()
        ret = self.client.post(reverse('store:order_return_request', args=[order.id]), {
            'request_type': 'exchange',
            'reason': 'Need SH handle instead of LH',
        })
        self.assertEqual(ret.status_code, 302)
        self.assertTrue(ReturnRequest.objects.filter(order=order, request_type='exchange').exists())

    def test_razorpay_webhook_captures_payment(self):
        order = Order.objects.create(
            user=self.user,
            full_name='Player One',
            email='player1@pitchcraft.in',
            phone='9876543210',
            address='10 Pitch Road',
            city='Surat',
            postal_code='395007',
            total_amount=Decimal('6720.00'),
        )
        payment = Payment.objects.create(
            order=order,
            payment_method='razorpay',
            amount=Decimal('6720.00'),
            status='pending',
            razorpay_order_id='order_test_123',
        )
        resp = self.client.post(
            reverse('orders:razorpay_webhook'),
            data=json.dumps({
                'event': 'payment.captured',
                'payload': {'payment': {'entity': {'id': 'pay_test_999', 'order_id': 'order_test_123'}}},
            }),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        payment.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(payment.status, 'completed')
        self.assertEqual(order.status, 'processing')

    def test_staff_dashboard_permissions_and_apis(self):
        self.client.force_login(self.user)
        r_non_staff = self.client.get(reverse('store:staff_dashboard'))
        self.assertEqual(r_non_staff.status_code, 302)

        self.client.force_login(self.staff)
        r_staff = self.client.get(reverse('store:staff_dashboard'))
        self.assertEqual(r_staff.status_code, 200)

        r_search = self.client.get(reverse('store:search_suggestions') + '?q=Willow')
        self.assertEqual(len(r_search.json()['results']), 1)

        r_qv = self.client.get(reverse('store:product_quick_view', args=[self.bat.id]))
        self.assertEqual(r_qv.json()['sizes'], ['SH', 'LH'])
