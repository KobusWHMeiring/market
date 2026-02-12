from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST, require_http_methods
from django.db import transaction
from django.db.models import Min, Max, Prefetch
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from .models import (
    Product, Category, Variant, ProductImage,
    DeliveryZone, Order, OrderLine, CartReservation, StockAdjustment, OpsSettings
)
from .cart import CartManager
from .forms import CheckoutForm


def home(request):
    """Home page with product listing"""
    # Get active categories with products
    categories = Category.objects.filter(
        is_active=True,
        products__is_active=True
    ).distinct().order_by('sort_order', 'name')
    
    # Get featured products (first 6) - fresh queryset to avoid slicing issues
    featured_products = Product.objects.filter(
        is_active=True
    ).prefetch_related(
        Prefetch('variants', queryset=Variant.objects.filter(is_active=True, is_weight_based=False)),
        Prefetch('images')
    ).select_related('category')[:6]
    
    # Get all active products for the full list
    products = Product.objects.filter(
        is_active=True
    ).prefetch_related(
        Prefetch('variants', queryset=Variant.objects.filter(is_active=True, is_weight_based=False)),
        Prefetch('images')
    ).select_related('category')
    
    context = {
        'categories': categories,
        'products': products,
        'featured_products': featured_products,
    }
    return render(request, 'store/home.html', context)


def _get_ops_settings():
    return OpsSettings.get_solo()


def product_list(request):
    """Product list page with category filtering"""
    category_slug = request.GET.get('category')
    
    # Base queryset
    products = Product.objects.filter(
        is_active=True
    ).prefetch_related(
        Prefetch('variants', queryset=Variant.objects.filter(is_active=True, is_weight_based=False)),
        'images'
    ).select_related('category')
    
    # Filter by category if specified
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        products = products.filter(category=category)
    else:
        category = None
    
    # Get all active categories for filter
    categories = Category.objects.filter(
        is_active=True
    ).order_by('sort_order', 'name')
    
    context = {
        'products': products,
        'categories': categories,
        'current_category': category,
    }
    return render(request, 'store/product_list.html', context)


def product_detail(request, slug):
    """Product detail page"""
    product = get_object_or_404(
        Product.objects.prefetch_related(
            Prefetch('variants', queryset=Variant.objects.filter(is_active=True, is_weight_based=False)),
            'images'
        ).select_related('category'),
        slug=slug,
        is_active=True
    )
    
    # Get related products from same category
    related_products = Product.objects.filter(
        category=product.category,
        is_active=True
    ).exclude(id=product.id).prefetch_related(
        Prefetch('variants', queryset=Variant.objects.filter(is_active=True, is_weight_based=False)),
        'images'
    )[:4]
    
    context = {
        'product': product,
        'related_products': related_products,
    }
    return render(request, 'store/product_detail.html', context)


def category_products(request, slug):
    """Category filter page"""
    category = get_object_or_404(Category, slug=slug, is_active=True)
    
    products = Product.objects.filter(
        category=category,
        is_active=True
    ).prefetch_related(
        Prefetch('variants', queryset=Variant.objects.filter(is_active=True, is_weight_based=False)),
        'images'
    )
    
    # Get all categories for navigation
    categories = Category.objects.filter(
        is_active=True
    ).order_by('sort_order', 'name')
    
    context = {
        'category': category,
        'products': products,
        'categories': categories,
    }
    return render(request, 'store/category.html', context)


# Cart Views

def cart_view(request):
    """Full cart page"""
    cart_manager = CartManager(request)
    items, total = cart_manager.get_cart_items()
    
    context = {
        'cart_items': items,
        'cart_total': total,
    }
    return render(request, 'store/cart.html', context)


@require_POST
def cart_add(request):
    """Add item to cart via HTMX"""
    variant_id = request.POST.get('variant_id')
    quantity = int(request.POST.get('quantity', 1))
    
    cart_manager = CartManager(request)
    success, message = cart_manager.add_item(variant_id, quantity)
    
    if success:
        messages.success(request, message)
    else:
        messages.error(request, message)
    
    # Return cart count partial for HTMX
    return render(request, 'partials/cart_count.html', {
        'count': cart_manager.get_item_count()
    })


@require_POST
def cart_update(request, variant_id):
    """Update cart item quantity via HTMX"""
    quantity = int(request.POST.get('quantity', 1))
    
    cart_manager = CartManager(request)
    success, message = cart_manager.update_quantity(variant_id, quantity)
    
    if success:
        messages.success(request, message)
    else:
        messages.error(request, message)
    
    # Return updated cart content
    items, total = cart_manager.get_cart_items()
    return render(request, 'partials/cart_content.html', {
        'cart_items': items,
        'cart_total': total,
    })


@require_http_methods(["DELETE", "POST"])
def cart_remove(request, variant_id):
    """Remove item from cart via HTMX"""
    cart_manager = CartManager(request)
    success, message = cart_manager.remove_item(variant_id)
    
    if success:
        messages.success(request, message)
    else:
        messages.error(request, message)
    
    # Return updated cart content
    items, total = cart_manager.get_cart_items()
    return render(request, 'partials/cart_content.html', {
        'cart_items': items,
        'cart_total': total,
    })


def cart_count(request):
    """Get cart count for header badge"""
    cart_manager = CartManager(request)
    return render(request, 'partials/cart_count.html', {
        'count': cart_manager.get_item_count()
    })


def checkout(request):
    """Checkout page and order creation"""
    cart_manager = CartManager(request)
    cart_items, subtotal = cart_manager.get_cart_items()

    ops_settings = _get_ops_settings()

    if not cart_items:
        messages.info(request, "Your cart is empty.")
        return redirect('store:cart')

    delivery_zones = DeliveryZone.objects.filter(is_active=True).order_by('name') if ops_settings.delivery_active else DeliveryZone.objects.none()

    if request.method == 'POST':
        form = CheckoutForm(request.POST, delivery_zones=delivery_zones, delivery_active=ops_settings.delivery_active)
        if form.is_valid():
            fulfillment_method = form.cleaned_data['fulfillment_method']
            delivery_zone = form.cleaned_data.get('delivery_zone')
            delivery_fee = delivery_zone.base_fee if fulfillment_method == 'delivery' else Decimal('0.00')
            total = subtotal + delivery_fee

            variant_ids = [item['variant'].id for item in cart_items]
            now = timezone.now()

            try:
                with transaction.atomic():
                    variants = Variant.objects.select_related('product').select_for_update().filter(
                        id__in=variant_ids,
                        is_active=True
                    )
                    variant_map = {variant.id: variant for variant in variants}

                    reservations = CartReservation.objects.select_for_update().filter(
                        session_key=cart_manager.session_key,
                        variant_id__in=variant_ids,
                        expires_at__gt=now
                    )
                    reservation_map = {reservation.variant_id: reservation for reservation in reservations}

                    if len(reservation_map) != len(variant_ids):
                        messages.error(request, "Your cart reservation expired. Please review your cart.")
                        return redirect('store:cart')

                    for item in cart_items:
                        variant = variant_map.get(item['variant'].id)
                        if not variant:
                            messages.error(request, "A product in your cart is no longer available.")
                            return redirect('store:cart')

                        reservation = reservation_map.get(variant.id)
                        if not reservation or reservation.quantity < item['quantity']:
                            messages.error(request, "Your cart reservation expired. Please review your cart.")
                            return redirect('store:cart')

                        stock_needed = Decimal(str(item['quantity'])) * variant.stock_consumption
                        if variant.product.stock_quantity < stock_needed:
                            messages.error(request, "One or more items are no longer in stock.")
                            return redirect('store:cart')

                    order = Order.objects.create(
                        status='pending',
                        fulfillment_method=fulfillment_method,
                        delivery_zone=delivery_zone if fulfillment_method == 'delivery' else None,
                        customer_name=form.cleaned_data['customer_name'],
                        customer_email=form.cleaned_data['customer_email'],
                        customer_phone=form.cleaned_data['customer_phone'],
                        user=request.user if request.user.is_authenticated else None,
                        subtotal=subtotal,
                        delivery_fee=delivery_fee,
                        total=total,
                    )

                    for item in cart_items:
                        variant = variant_map[item['variant'].id]
                        stock_consumed = Decimal(str(item['quantity'])) * variant.stock_consumption

                        OrderLine.objects.create(
                            order=order,
                            variant=variant,
                            quantity=item['quantity'],
                            unit_price=variant.price,
                            product_name=variant.product.name,
                            variant_name=variant.name,
                            stock_consumed=stock_consumed,
                        )

                        variant.product.stock_quantity -= stock_consumed
                        variant.product.save(update_fields=['stock_quantity'])

                        StockAdjustment.objects.create(
                            product=variant.product,
                            quantity_change=-stock_consumed,
                            reason='sale',
                            notes=f'Order #{order.id}',
                            created_by=request.user if request.user.is_authenticated else None,
                        )

                    cart_manager.clear_cart()

                transaction.on_commit(lambda: _send_order_confirmation(order))

                return redirect('store:order_confirmation', order_id=order.id)
            except Exception:
                messages.error(request, "We couldn't place your order. Please try again.")
                return redirect('store:cart')
    else:
        form = CheckoutForm(delivery_zones=delivery_zones, delivery_active=ops_settings.delivery_active, initial={'fulfillment_method': 'pickup'})

    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'delivery_zones': delivery_zones,
        'form': form,
        'ops_settings': ops_settings,
    }
    return render(request, 'store/checkout.html', context)


def order_confirmation(request, order_id):
    """Order confirmation page"""
    order = get_object_or_404(Order.objects.prefetch_related('lines'), id=order_id)
    return render(request, 'store/order_confirmation.html', {
        'order': order,
    })


def _send_order_confirmation(order):
    """Send order confirmation email"""
    subject = f"Homtini Farm Order #{order.id} Confirmation"
    html_message = render_to_string('emails/order_confirmation.html', {'order': order})
    plain_message = strip_tags(html_message)

    send_mail(
        subject=subject,
        message=plain_message,
        from_email=None,
        recipient_list=[order.customer_email],
        html_message=html_message,
    )


@staff_member_required
def pos(request):
    """Market POS dashboard"""
    ops_settings = _get_ops_settings()

    products = Product.objects.filter(
        is_active=True,
        variants__is_active=True
    ).prefetch_related(
        Prefetch('variants', queryset=Variant.objects.filter(is_active=True).order_by('name'))
    ).distinct().order_by('name')

    for product in products:
        for variant in product.variants.all():
            if variant.is_weight_based:
                variant.pos_can_sell = product.stock_quantity > 0
            else:
                variant.pos_in_stock = product.stock_quantity >= variant.stock_consumption

    context = {
        'products': products,
        'ops_settings': ops_settings,
        'market_closed': not ops_settings.is_market_open,
    }
    return render(request, 'store/pos.html', context)


@staff_member_required
@require_POST
def pos_sell(request, variant_id):
    """Process a POS sale for a single variant"""
    ops_settings = _get_ops_settings()
    if not ops_settings.is_market_open:
        return render(request, 'partials/pos_sale_response.html', {
            'variant_id': variant_id,
            'status_message': 'Market is closed. POS sales are disabled.',
            'status_level': 'error',
            'product': None,
            'variant': None,
        })

    try:
        with transaction.atomic():
            variant = Variant.objects.select_related('product').select_for_update().get(
                id=variant_id,
                is_active=True,
                is_weight_based=False
            )
            product = Product.objects.select_for_update().get(id=variant.product_id)
            variant.product = product

            stock_needed = variant.stock_consumption
            if product.stock_quantity < stock_needed:
                variant.pos_in_stock = product.stock_quantity >= variant.stock_consumption
                return render(request, 'partials/pos_sale_response.html', {
                    'variant_id': variant_id,
                    'status_message': f'Insufficient stock for {variant.product.name}.',
                    'status_level': 'error',
                    'product': product,
                    'variant': variant,
                })

            order = Order.objects.create(
                status='completed',
                source='pos',
                fulfillment_method='pickup',
                delivery_zone=None,
                customer_name='POS Sale',
                customer_email='pos@homtinifarm.local',
                customer_phone='',
                user=request.user,
                subtotal=variant.price,
                delivery_fee=Decimal('0.00'),
                total=variant.price,
            )

            OrderLine.objects.create(
                order=order,
                variant=variant,
                quantity=1,
                unit_price=variant.price,
                product_name=variant.product.name,
                variant_name=variant.name,
                stock_consumed=stock_needed,
            )

            product.stock_quantity -= stock_needed
            product.save(update_fields=['stock_quantity'])

            variant.pos_in_stock = product.stock_quantity >= variant.stock_consumption

            StockAdjustment.objects.create(
                product=product,
                quantity_change=-stock_needed,
                reason='sale',
                notes=f'POS sale Order #{order.id}',
                created_by=request.user,
            )

        return render(request, 'partials/pos_sale_response.html', {
            'variant_id': variant_id,
            'status_message': f'Sale recorded: {variant.product.name} - {variant.name}.',
            'status_level': 'success',
            'product': product,
            'variant': variant,
        })
    except Variant.DoesNotExist:
        return render(request, 'partials/pos_sale_response.html', {
            'variant_id': variant_id,
            'status_message': 'Variant not found or inactive.',
            'status_level': 'error',
            'product': None,
            'variant': None,
        })


@staff_member_required
@require_POST
def pos_weight_sell(request, variant_id):
    """Process a POS weight-based sale"""
    ops_settings = _get_ops_settings()
    if not ops_settings.is_market_open:
        return render(request, 'partials/pos_weight_response.html', {
            'status_message': 'Market is closed. POS sales are disabled.',
            'status_level': 'error',
            'product': None,
        })

    try:
        weight = Decimal(request.POST.get('weight', '0'))
    except Exception:
        weight = Decimal('0')

    if weight <= 0:
        return render(request, 'partials/pos_weight_response.html', {
            'status_message': 'Enter a valid weight to record the sale.',
            'status_level': 'error',
            'product': None,
        })

    try:
        with transaction.atomic():
            variant = Variant.objects.select_related('product').select_for_update().get(
                id=variant_id,
                is_active=True,
                is_weight_based=True
            )
            product = Product.objects.select_for_update().get(id=variant.product_id)
            variant.product = product

            if product.stock_quantity < weight:
                return render(request, 'partials/pos_weight_response.html', {
                    'status_message': f'Insufficient stock for {variant.product.name}.',
                    'status_level': 'error',
                    'product': product,
                })

            line_total = variant.price * weight

            order = Order.objects.create(
                status='completed',
                source='pos',
                fulfillment_method='pickup',
                delivery_zone=None,
                customer_name='POS Sale',
                customer_email='pos@homtinifarm.local',
                customer_phone='',
                user=request.user,
                subtotal=line_total,
                delivery_fee=Decimal('0.00'),
                total=line_total,
            )

            OrderLine.objects.create(
                order=order,
                variant=variant,
                quantity=1,
                unit_price=variant.price,
                product_name=variant.product.name,
                variant_name=variant.name,
                stock_consumed=weight,
                weight_sold=weight,
            )

            product.stock_quantity -= weight
            product.save(update_fields=['stock_quantity'])

            StockAdjustment.objects.create(
                product=product,
                quantity_change=-weight,
                reason='sale',
                notes=f'POS weight sale Order #{order.id}',
                created_by=request.user,
            )

        return render(request, 'partials/pos_weight_response.html', {
            'status_message': f'Sale recorded: {variant.product.name} {weight} {variant.product.unit_type}.',
            'status_level': 'success',
            'product': product,
        })
    except Variant.DoesNotExist:
        return render(request, 'partials/pos_weight_response.html', {
            'status_message': 'Weight-based variant not found.',
            'status_level': 'error',
            'product': None,
        })


# HTMX Partial Views

def cart_item_partial(request, variant_id):
    """Return single cart item partial"""
    cart_manager = CartManager(request)
    items, _ = cart_manager.get_cart_items()
    
    item = next((i for i in items if i['variant'].id == int(variant_id)), None)
    
    if item:
        return render(request, 'partials/cart_item.html', {
            'item': item
        })
    
    return HttpResponse('')
