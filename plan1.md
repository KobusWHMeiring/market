PRD: Sedgefield Farm Core E-Commerce & POS System
File Location: /Refinements/core-ecommerce-pos.md
Status: Approved for Implementation
Date: 2026-02-12
Owner: Founder / Lead TPM

1. Executive Summary
Problem: Managing inventory for a farm requires syncing "Raw Harvest" (e.g., 50kg of Blueberries) against multiple "Sales Formats" (Punnets vs. Buckets) across two distinct channels: a physical Saturday market (Sedgefield) and an online store.
Goal: Build a "Master Stock" inventory system where online sales and physical POS sales draw from the same bulk inventory pool in real-time.
Key Constraint: Must run on a low-cost VPS (Hetzner/DigitalOcean) using Django/PostgreSQL/Vanilla JS (HTMX) to minimize complexity.

2. User Roles
The Farmer (Admin/Ops):
Needs to input harvest data quickly (bulk kg/count).
Needs a high-contrast mobile interface for recording sales at the market stall.
Needs to toggle delivery availability based on logistics (rain, vehicle issues).
The Local Customer (Sedgefield/Knysna):
Needs to know if stock is actually available (no fake stock).
Needs clear "Pickup" vs. "Delivery" options based on their location.

3. Functional Requirements

A. Inventory Management (The "Master Stock" Logic)
Concept: Inventory is tracked at the Product level (Raw Material), not the Variant level.
Stock Reservation System:
Add reserved_quantity field to Product model to track items in active carts
Cart items reserve stock for 15 minutes (configurable)
When cart expires or checks out, reserved_quantity is released or converted to sale
Maximum order volume: ~100 orders/day

Logic:
Blueberries: Defined as StockPool (Unit: kg).
Variant A (Punnet): Consumes 0.25kg.
Variant B (Bucket): Consumes 1.0kg.
Duck Eggs: Defined as StockPool (Unit: Count).
Variant A (Half-Dozen): Consumes 6 units.
Variant B (Tray): Consumes 30 units.
Validation: If (StockPool - Reserved) < Variant.consumption, the Variant is marked "Sold Out" automatically.

Audit Trail:
StockAdjustment model tracks all stock changes with reason (harvest, sale, adjustment, damage)
Fields: product, quantity_change, reason, notes, timestamp, user

B. Operations Dashboard
Harvest Mode (Bulk Input):
A simplified form to add stock.
UI: "Add 50kg to Blueberries" | "Add 120 units to Duck Eggs".
Auto-creates StockAdjustment record with reason="harvest".
Product Photos: Image upload interface for product photos.
Logistics Switchboard:
Toggle is_market_open (enables POS view).
Toggle delivery_active (enables shipping options in checkout).
Set next_delivery_date.

C. The Market POS (Point of Sale)
Access: Internal URL (e.g., /staff/pos/). Protected by is_staff decorator.
UI: Grid of large buttons representing Variants.
Action: Tapping "Blueberry Punnet" -> Creates Order (Status: Completed, Source: POS) -> Decrements 0.25kg from Blueberry StockPool -> Updates DOM via HTMX.
Connectivity: Online-only for Phase 1. No offline support (deferred to future phase).

D. Storefront & Checkout
Catalog: Displays Variants. "Add to Cart" checks (StockPool - Reserved) calculation.
Categories: Products organized by Category (e.g., "Fresh Produce", "Eggs & Dairy").
Cart: Session-based with 15-minute stock reservation.
Cart expiration: Celery task or cron job runs every minute to release expired reservations.
Checkout:
Guest Checkout: Email + Name required (no forced profile creation for Phase 1).
Optional account creation post-checkout.
Shipping:
Option 1: Market Pickup (Free).
Option 2: Local Delivery (Zone-based fee via DeliveryZone model).
Payment:
Phase 1: EFT / Cash on Delivery (manually marked as paid in admin).
Phase 2: Yoco Integration.
Email: Sends confirmation via TurboSMTP (Mocked to console in Dev).

4. Technical Architecture
Stack (The H.D.T. Stack)
Backend: Django 5.x + PostgreSQL.
Frontend: Django Templates + HTMX (for cart/stock interactions) + Alpine.js (for mobile menus).
Styling: Tailwind CSS.
Hosting: VPS (Ubuntu + Nginx + Gunicorn).
Media: Local Disk Storage (/media/) with rsync backup script.

Data Model Schema (Critical)

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    sort_order = models.IntegerField(default=0)

class Product(models.Model):
    name = models.CharField(max_length=100)  # e.g., "Blueberries"
    slug = models.SlugField(unique=True)
    unit_type = models.CharField(choices=[('kg', 'Kilograms'), ('count', 'Count')])
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # The "Master Stock"
    stock_quantity = models.DecimalField(max_digits=10, decimal_places=2)
    reserved_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    @property
    def available_stock(self):
        return self.stock_quantity - self.reserved_quantity

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/%Y/%m/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)

class Variant(models.Model):
    product = models.ForeignKey(Product, related_name='variants', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)  # e.g., "Punnet (250g)"
    sku = models.CharField(max_length=50, unique=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    # How much of the master stock does this consume?
    stock_consumption = models.DecimalField(max_digits=10, decimal_places=3)
    is_active = models.BooleanField(default=True)
    
    @property
    def is_in_stock(self):
        return self.product.available_stock >= self.stock_consumption

class DeliveryZone(models.Model):
    name = models.CharField(max_length=100)  # e.g., "Sedgefield", "Knysna Central"
    postcodes = models.CharField(max_length=500, help_text="Comma-separated postcodes")  # Or use JSONField
    base_fee = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

class StockAdjustment(models.Model):
    ADJUSTMENT_REASONS = [
        ('harvest', 'Harvest'),
        ('sale', 'Sale'),
        ('adjustment', 'Manual Adjustment'),
        ('damage', 'Damage/Loss'),
        ('return', 'Customer Return'),
    ]
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_adjustments')
    quantity_change = models.DecimalField(max_digits=10, decimal_places=2)  # Positive or negative
    reason = models.CharField(max_length=20, choices=ADJUSTMENT_REASONS)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Order(models.Model):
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
    
    status = models.CharField(max_length=20, choices=ORDER_STATUS, default='pending')
    fulfillment_method = models.CharField(max_length=20, choices=FULFILLMENT_METHODS)
    delivery_zone = models.ForeignKey(DeliveryZone, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Guest checkout fields
    customer_email = models.EmailField()
    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=20, blank=True)
    
    # Optional user link if they create account later
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='lines')
    variant = models.ForeignKey(Variant, on_delete=models.SET_NULL, null=True)
    quantity = models.IntegerField()
    
    # Denormalized fields to freeze values at time of sale
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    product_name = models.CharField(max_length=200)  # Snapshot of product name
    variant_name = models.CharField(max_length=200)  # Snapshot of variant name
    stock_consumed = models.DecimalField(max_digits=10, decimal_places=3)  # Total stock consumed

class CartReservation(models.Model):
    """Tracks temporary stock reservations for active carts"""
    session_key = models.CharField(max_length=40, db_index=True)
    variant = models.ForeignKey(Variant, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    reserved_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['session_key', 'expires_at']),
        ]

5. Testing Strategy
Unit Tests (Django)
The "Consumption" Test:
Setup: Create Blueberries (Stock: 1.0kg). Create Punnet (Consumption: 0.25kg).
Action: Process order for 4 Punnets.
Assert: Blueberries.stock_quantity equals 0.0kg.
Assert: Punnet.is_in_stock returns False.
The "Reservation" Test:
Setup: Create Blueberries (Stock: 1.0kg, Reserved: 0).
Action: Add 3 Punnets to cart (reserves 0.75kg).
Assert: Blueberries.reserved_quantity equals 0.75kg.
Assert: available_stock equals 0.25kg.
Assert: Can only add 1 more Punnet to another cart.
The "Expiration" Test:
Setup: Create cart reservation expiring in the past.
Action: Run cleanup task.
Assert: Reservation deleted, stock released.
Concurrency Test:
Simulate 2 requests trying to buy the last unit simultaneously using select_for_update().

Integration Tests (HTMX/UI)
POS Response:
Verify that clicking the POS button returns a 200 OK and updates the "Stock Remaining" badge on the POS dashboard without a full page reload.
Cart Stock Check:
Verify "Add to Cart" shows "Out of Stock" when available_stock < consumption.

6. Implementation Phases
Phase 1: Core Models & Admin (Days 1-2)
Setup Django project.
Implement Category, Product, ProductImage, Variant, DeliveryZone, StockAdjustment models.
Build the "Harvest Mode" custom admin view with StockAdjustment creation.
Add product image upload to admin.

Phase 2: Storefront & Cart (Days 3-5)
Product listing page with categories.
Product detail pages with image gallery.
Session-based cart logic (htmx add-to-cart).
Cart reservation system with expiration.
Celery/cron setup for cart cleanup.

Phase 3: Checkout & Mock Email (Days 6-7)
Guest checkout form (name, email, phone).
Delivery zone selection with fee calculation.
Simple checkout form.
Order confirmation page.
Integrate TurboSMTP (Console backend for now).
Manual payment marking in admin.

Phase 4: POS System (Day 8)
Build the mobile-only POS view.
Staff authentication and access control.
Test "Master Stock" sync with online orders.
Test stock adjustment audit trail.

Phase 5: Deployment (Day 9)
Provision VPS.
Setup Nginx/Gunicorn.
Configure Backups.

7. Future Considerations (Post-MVP)
User account creation and profile management
Offline POS support (PWA with service workers)
Inventory forecasting based on historical sales
Multi-location support (if expanding to other markets)
Bulk order discounts
Subscription/recurring orders
SMS notifications for delivery updates
