from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.db import transaction
from .models import CartReservation, Variant, Product


class CartManager:
    """Manages cart operations and stock reservations"""
    
    def __init__(self, request):
        self.request = request
        self.session = request.session
        self.session_key = request.session.session_key or self._ensure_session()
    
    def _ensure_session(self):
        """Ensure session exists and return session key"""
        if not self.request.session.session_key:
            self.request.session.create()
        return self.request.session.session_key
    
    def get_cart(self):
        """Get cart data from session"""
        return self.session.get('cart', {})
    
    def save_cart(self, cart):
        """Save cart data to session"""
        self.session['cart'] = cart
        self.session.modified = True
    
    def get_cart_items(self):
        """Get cart items with variant details"""
        cart = self.get_cart()
        items = []
        total = Decimal('0.00')
        
        for variant_id, data in cart.items():
            try:
                variant = Variant.objects.select_related('product').get(
                    id=int(variant_id), 
                    is_active=True
                )
                quantity = data.get('quantity', 0)
                line_total = variant.price * quantity
                total += line_total
                
                items.append({
                    'variant': variant,
                    'quantity': quantity,
                    'line_total': line_total,
                    'added_at': data.get('added_at'),
                })
            except Variant.DoesNotExist:
                continue
        
        return items, total
    
    def get_item_count(self):
        """Get total number of items in cart"""
        cart = self.get_cart()
        return sum(item.get('quantity', 0) for item in cart.values())
    
    @transaction.atomic
    def add_item(self, variant_id, quantity=1):
        """Add item to cart with stock reservation"""
        try:
            variant = Variant.objects.select_related('product').get(
                id=variant_id,
                is_active=True
            )
        except Variant.DoesNotExist:
            return False, "Product not found"
        
        # Check stock availability
        cart = self.get_cart()
        current_qty = cart.get(str(variant_id), {}).get('quantity', 0)
        new_total = current_qty + quantity
        
        stock_needed = Decimal(str(new_total)) * variant.stock_consumption
        
        if variant.product.available_stock < stock_needed:
            max_add = int(variant.max_purchase_quantity - current_qty)
            if max_add <= 0:
                return False, "Not enough stock available"
            return False, f"Only {max_add} more can be added"
        
        # Update or create reservation
        self._update_reservation(variant, new_total)
        
        # Update session cart
        cart[str(variant_id)] = {
            'quantity': new_total,
            'added_at': cart.get(str(variant_id), {}).get('added_at') or timezone.now().isoformat(),
        }
        self.save_cart(cart)
        
        return True, "Added to cart"
    
    @transaction.atomic
    def update_quantity(self, variant_id, quantity):
        """Update item quantity with stock validation"""
        if quantity < 0:
            return False, "Invalid quantity"
        
        if quantity == 0:
            return self.remove_item(variant_id)
        
        try:
            variant = Variant.objects.select_related('product').get(
                id=variant_id,
                is_active=True
            )
        except Variant.DoesNotExist:
            return False, "Product not found"
        
        stock_needed = Decimal(str(quantity)) * variant.stock_consumption
        
        if variant.product.available_stock < stock_needed:
            return False, f"Only {variant.max_purchase_quantity} available"
        
        # Update reservation
        self._update_reservation(variant, quantity)
        
        # Update session cart
        cart = self.get_cart()
        cart[str(variant_id)] = {
            'quantity': quantity,
            'added_at': cart.get(str(variant_id), {}).get('added_at') or timezone.now().isoformat(),
        }
        self.save_cart(cart)
        
        return True, "Cart updated"
    
    @transaction.atomic
    def remove_item(self, variant_id):
        """Remove item from cart and release reservation"""
        try:
            variant = Variant.objects.get(id=variant_id)
        except Variant.DoesNotExist:
            return False, "Product not found"
        
        # Delete reservation
        CartReservation.objects.filter(
            session_key=self.session_key,
            variant=variant
        ).delete()
        
        # Recalculate product reserved quantity
        self._recalculate_product_reservation(variant.product)
        
        # Remove from session cart
        cart = self.get_cart()
        if str(variant_id) in cart:
            del cart[str(variant_id)]
            self.save_cart(cart)
        
        return True, "Item removed"
    
    def _update_reservation(self, variant, quantity):
        """Create or update cart reservation"""
        from django.conf import settings
        
        expiry_minutes = getattr(settings, 'CART_RESERVATION_MINUTES', 15)
        expires_at = timezone.now() + timedelta(minutes=expiry_minutes)
        
        reservation, created = CartReservation.objects.update_or_create(
            session_key=self.session_key,
            variant=variant,
            defaults={
                'quantity': quantity,
                'expires_at': expires_at,
            }
        )
        
        # Recalculate product reserved quantity
        self._recalculate_product_reservation(variant.product)
        
        return reservation
    
    def _recalculate_product_reservation(self, product):
        """Recalculate total reserved quantity for a product"""
        total_reserved = CartReservation.objects.filter(
            variant__product=product,
            expires_at__gt=timezone.now()
        ).select_related('variant').aggregate(
            total=models.Sum(models.F('quantity') * models.F('variant__stock_consumption'))
        )['total'] or Decimal('0')
        
        product.reserved_quantity = total_reserved
        product.save(update_fields=['reserved_quantity'])
    
    def clear_cart(self):
        """Clear entire cart and release all reservations"""
        CartReservation.objects.filter(session_key=self.session_key).delete()
        
        # Recalculate reservations for all affected products
        cart = self.get_cart()
        variant_ids = [int(vid) for vid in cart.keys()]
        products = Product.objects.filter(variants__id__in=variant_ids).distinct()
        
        for product in products:
            self._recalculate_product_reservation(product)
        
        self.session['cart'] = {}
        self.session.modified = True


# Import models at the end to avoid circular import
from django.db import models
