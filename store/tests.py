from decimal import Decimal
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, Variant, DeliveryZone, Order


class CheckoutFlowTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Fresh Produce', slug='fresh-produce')
        self.product = Product.objects.create(
            name='Blueberries',
            slug='blueberries',
            unit_type='kg',
            category=self.category,
            stock_quantity=Decimal('5.00'),
            reserved_quantity=Decimal('0.00'),
        )
        self.variant = Variant.objects.create(
            product=self.product,
            name='Punnet',
            price=Decimal('25.00'),
            stock_consumption=Decimal('0.25'),
            is_active=True,
        )
        self.delivery_zone = DeliveryZone.objects.create(
            name='Sedgefield',
            postcodes='6573',
            base_fee=Decimal('35.00'),
            is_active=True,
        )

    def _add_to_cart(self, quantity=2):
        return self.client.post(
            reverse('store:cart_add'),
            {'variant_id': self.variant.id, 'quantity': quantity},
            follow=True
        )

    def test_checkout_creates_order_and_deducts_stock(self):
        self._add_to_cart(quantity=2)

        response = self.client.post(
            reverse('store:checkout'),
            {
                'customer_name': 'Jane Doe',
                'customer_email': 'jane@example.com',
                'customer_phone': '0712345678',
                'fulfillment_method': 'pickup',
            },
            follow=True
        )

        order = Order.objects.latest('id')
        self.assertRedirects(response, reverse('store:order_confirmation', args=[order.id]))

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, Decimal('4.50'))
        self.assertEqual(self.product.reserved_quantity, Decimal('0.00'))
        self.assertEqual(order.total, Decimal('50.00'))

    def test_delivery_requires_zone(self):
        self._add_to_cart(quantity=1)

        response = self.client.post(
            reverse('store:checkout'),
            {
                'customer_name': 'Jane Doe',
                'customer_email': 'jane@example.com',
                'customer_phone': '0712345678',
                'fulfillment_method': 'delivery',
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please select a delivery zone.')
