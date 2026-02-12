from celery import shared_task
from django.utils import timezone
from django.db import transaction, models
from decimal import Decimal

from .models import CartReservation, Product


@shared_task
def cleanup_expired_cart_reservations():
    """
    Clean up expired cart reservations and update product reserved quantities.
    This task should be run every minute via Celery Beat.
    """
    expired_reservations = CartReservation.objects.filter(
        expires_at__lt=timezone.now()
    )
    
    # Get unique products affected
    affected_products = set()
    
    for reservation in expired_reservations.select_related('variant__product'):
        affected_products.add(reservation.variant.product)
    
    # Delete expired reservations
    count = expired_reservations.count()
    expired_reservations.delete()
    
    # Recalculate reserved quantities for affected products
    for product in affected_products:
        total_reserved = CartReservation.objects.filter(
            variant__product=product,
            expires_at__gt=timezone.now()
        ).select_related('variant').aggregate(
            total=models.Sum(models.F('quantity') * models.F('variant__stock_consumption'))
        )['total'] or Decimal('0')
        
        product.reserved_quantity = total_reserved
        product.save(update_fields=['reserved_quantity'])
    
    return f"Cleaned up {count} expired reservations, updated {len(affected_products)} products"
