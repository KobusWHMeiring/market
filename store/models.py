from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify


class Category(models.Model):
    """Product categories for organizing the storefront"""
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name_plural = "categories"
        ordering = ['sort_order', 'name']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name


class Product(models.Model):
    """Master stock tracking at the product level"""
    UNIT_TYPES = [
        ('kg', 'Kilograms'),
        ('count', 'Count'),
    ]
    
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    unit_type = models.CharField(max_length=10, choices=UNIT_TYPES)
    category = models.ForeignKey(
        Category, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='products'
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Master stock tracking
    stock_quantity = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0,
        help_text="Total stock available (kg or count)"
    )
    reserved_quantity = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0,
        help_text="Stock reserved in active carts"
    )
    
    class Meta:
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @property
    def available_stock(self):
        """Calculate actual available stock"""
        return self.stock_quantity - self.reserved_quantity
    
    def __str__(self):
        return f"{self.name} ({self.available_stock} {self.unit_type} available)"


class ProductImage(models.Model):
    """Product images with primary image support"""
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE, 
        related_name='images'
    )
    image = models.ImageField(upload_to='products/%Y/%m/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['sort_order']
    
    def __str__(self):
        return f"{self.product.name} - Image {self.id}"
    
    def save(self, *args, **kwargs):
        # If this is set as primary, unset other primary images for this product
        if self.is_primary:
            ProductImage.objects.filter(
                product=self.product, 
                is_primary=True
            ).exclude(pk=self.pk).update(is_primary=False)
        super().save(*args, **kwargs)


class Variant(models.Model):
    """Sales formats that consume from master stock"""
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE, 
        related_name='variants'
    )
    name = models.CharField(max_length=100)
    sku = models.CharField(max_length=50, unique=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    # How much master stock this variant consumes
    stock_consumption = models.DecimalField(
        max_digits=10, 
        decimal_places=3,
        help_text="Amount of product stock consumed (e.g., 0.25 for 250g punnet)"
    )
    is_weight_based = models.BooleanField(
        default=False,
        help_text="Sell by weight using price per unit (kg/count)."
    )
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['product', 'name']
    
    def save(self, *args, **kwargs):
        if not self.sku:
            self.sku = f"{slugify(self.product.name)}-{slugify(self.name)}"
        super().save(*args, **kwargs)
    
    @property
    def is_in_stock(self):
        """Check if this variant is available based on master stock"""
        return self.product.available_stock >= self.stock_consumption
    
    @property
    def max_purchase_quantity(self):
        """Calculate max quantity that can be purchased"""
        if self.stock_consumption > 0:
            return int(self.product.available_stock // self.stock_consumption)
        return 0
    
    def __str__(self):
        return f"{self.product.name} - {self.name}"


class DeliveryZone(models.Model):
    """Delivery zones with postcode-based coverage"""
    name = models.CharField(max_length=100)
    postcodes = models.CharField(
        max_length=500, 
        help_text="Comma-separated postcodes (e.g., '6573, 6574, 6575')"
    )
    base_fee = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['name']
    
    def get_postcode_list(self):
        """Return list of postcodes"""
        return [p.strip() for p in self.postcodes.split(',')]
    
    def __str__(self):
        return f"{self.name} (R{self.base_fee})"


class StockAdjustment(models.Model):
    """Audit trail for all stock changes"""
    ADJUSTMENT_REASONS = [
        ('harvest', 'Harvest'),
        ('sale', 'Sale'),
        ('adjustment', 'Manual Adjustment'),
        ('damage', 'Damage/Loss'),
        ('return', 'Customer Return'),
    ]
    
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE, 
        related_name='stock_adjustments'
    )
    quantity_change = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Positive for stock added, negative for stock removed"
    )
    reason = models.CharField(max_length=20, choices=ADJUSTMENT_REASONS)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        sign = "+" if self.quantity_change > 0 else ""
        return f"{self.product.name}: {sign}{self.quantity_change} ({self.reason})"


class Order(models.Model):
    """Customer orders"""
    ORDER_STATUS = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('paid', 'Paid'),
        ('packed', 'Packed'),
        ('shipped', 'Out for Delivery'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    FULFILLMENT_METHODS = [
        ('pickup', 'Market Pickup'),
        ('delivery', 'Local Delivery'),
    ]

    SOURCE_TYPES = [
        ('online', 'Online'),
        ('pos', 'POS'),
    ]
    
    # Order status
    status = models.CharField(
        max_length=20, 
        choices=ORDER_STATUS, 
        default='pending'
    )
    source = models.CharField(
        max_length=20,
        choices=SOURCE_TYPES,
        default='online'
    )
    fulfillment_method = models.CharField(
        max_length=20, 
        choices=FULFILLMENT_METHODS
    )
    delivery_zone = models.ForeignKey(
        DeliveryZone, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # Guest checkout fields
    customer_email = models.EmailField()
    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=20, blank=True)
    
    # Optional user link
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # Financial fields
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0
    )
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Tracking
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.id} - {self.customer_name}"


class OpsSettings(models.Model):
    """Operational toggles for market and delivery"""
    is_market_open = models.BooleanField(default=True)
    delivery_active = models.BooleanField(default=True)
    next_delivery_date = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Ops Settings"
        verbose_name_plural = "Ops Settings"

    def __str__(self):
        return "Operations Switchboard"

    @classmethod
    def get_solo(cls):
        return cls.objects.get_or_create(id=1)[0]


class OrderLine(models.Model):
    """Individual items within an order"""
    order = models.ForeignKey(
        Order, 
        on_delete=models.CASCADE, 
        related_name='lines'
    )
    variant = models.ForeignKey(
        Variant, 
        on_delete=models.SET_NULL, 
        null=True
    )
    quantity = models.IntegerField()
    
    # Denormalized fields for historical record
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    product_name = models.CharField(max_length=200)
    variant_name = models.CharField(max_length=200)
    stock_consumed = models.DecimalField(
        max_digits=10, 
        decimal_places=3,
        help_text="Total master stock consumed by this line"
    )
    weight_sold = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Weight sold for weight-based POS lines"
    )
    
    class Meta:
        ordering = ['id']
    
    @property
    def line_total(self):
        unit_price = self.unit_price or Decimal('0.00')
        if self.weight_sold:
            return unit_price * self.weight_sold
        quantity = self.quantity or 0
        return unit_price * quantity
    
    def __str__(self):
        return f"{self.quantity}x {self.variant_name}"


class CartReservation(models.Model):
    """Temporary stock reservations for active carts"""
    session_key = models.CharField(max_length=40, db_index=True)
    variant = models.ForeignKey(
        Variant, 
        on_delete=models.CASCADE
    )
    quantity = models.IntegerField()
    reserved_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['session_key', 'expires_at']),
            models.Index(fields=['expires_at']),
        ]
        ordering = ['-reserved_at']
    
    def __str__(self):
        return f"{self.session_key[:8]}... - {self.variant} x{self.quantity}"
    
    @property
    def stock_reserved(self):
        """Total stock amount reserved"""
        return self.quantity * self.variant.stock_consumption
