# Phase 2 Implementation: Storefront & Cart

**Date:** 2026-02-12  
**Status:** Ready for Implementation  
**Estimated Duration:** Days 3-5

## Overview
Build the customer-facing storefront with product browsing, HTMX-powered cart system, and Playwright E2E tests.

## Implementation Steps

### Step 1: Static Files & Base Template Setup

**Files to Create:**
- `static/css/styles.css` - Custom styles
- `store/templates/store/base.html` - Base template with HTMX

**Base Template Features:**
- Tailwind CSS CDN
- HTMX CDN
- Navigation with cart icon
- Mobile responsive
- Flash messages support

### Step 2: Storefront Views

**Product List View (`/`):**
- Display active categories
- Product grid with primary images
- Price range display (min/max variants)
- Stock status indicator
- Quick add-to-cart buttons
- Category filtering

**Product Detail View (`/product/<slug>/`):**
- Image gallery (all product images)
- Product description
- Variant selector with price updates
- Stock availability per variant
- Quantity selector
- Add to cart with HTMX

**Category View (`/category/<slug>/`):**
- Filter products by category
- Same grid layout as homepage
- Breadcrumb navigation

### Step 3: Cart System

**Cart Session Structure:**
```python
# Session data structure
{
    'cart': {
        'variant_id': {
            'quantity': 2,
            'added_at': '2026-02-12T10:00:00'
        }
    }
}
```

**Cart Views:**
1. **Add to Cart** - POST endpoint with HTMX
2. **Update Quantity** - POST endpoint with HTMX  
3. **Remove Item** - POST endpoint with HTMX
4. **View Cart** - Full cart page
5. **Cart Count** - HTMX endpoint for header badge

**Stock Reservation Flow:**
```
1. User clicks "Add to Cart"
2. Validate: available_stock >= quantity * consumption
3. Create CartReservation (15-min expiry)
4. Update Product.reserved_quantity
5. Add to session cart
6. Return updated cart count (HTMX)
```

### Step 4: HTMX Integration

**Patterns to Implement:**

```html
<!-- Add to cart button -->
<button hx-post="{% url 'store:cart_add' %}"
        hx-vals='{"variant_id": {{ variant.id }}, "quantity": 1}'
        hx-target="#cart-count"
        hx-swap="innerHTML"
        class="btn-primary">
    Add to Cart
</button>

<!-- Quantity update in cart -->
<input type="number" 
       hx-post="{% url 'store:cart_update' line.variant.id %}"
       hx-trigger="change"
       hx-target="#cart-total"
       name="quantity"
       value="{{ line.quantity }}">

<!-- Remove item -->
<button hx-delete="{% url 'store:cart_remove' line.variant.id %}"
        hx-target="#cart-item-{{ line.variant.id }}"
        hx-swap="outerHTML">
    Remove
</button>
```

### Step 5: Templates

**Template Structure:**
```
store/templates/
├── store/
│   ├── base.html              # Base template
│   ├── home.html              # Product list
│   ├── product_detail.html    # Product page
│   ├── category.html          # Category filter
│   └── cart.html              # Cart page
└── partials/
    ├── cart_count.html        # Cart badge
    ├── cart_item.html         # Cart line item
    ├── product_card.html      # Product grid item
    └── cart_total.html        # Cart summary
```

### Step 6: URL Configuration

```python
# store/urls.py additions
path('', views.product_list, name='home'),
path('product/<slug:slug>/', views.product_detail, name='product_detail'),
path('category/<slug:slug>/', views.category_products, name='category'),
path('cart/', views.cart_view, name='cart'),
path('cart/add/', views.cart_add, name='cart_add'),
path('cart/update/<int:variant_id>/', views.cart_update, name='cart_update'),
path('cart/remove/<int:variant_id>/', views.cart_remove, name='cart_remove'),
path('cart/count/', views.cart_count, name='cart_count'),
```

### Step 7: Playwright Tests

**Test Structure:**
```
e2e/
├── setup.js                   # Test setup/fixtures
├── pages/
│   ├── HomePage.js            # Home page POM
│   ├── ProductPage.js         # Product page POM
│   └── CartPage.js            # Cart page POM
└── tests/
    ├── storefront.spec.js     # Browse products
    ├── cart.spec.js           # Cart operations
    └── stock.spec.js          # Stock validation
```

**Test Cases:**

1. **Product Browsing:**
   - View homepage with products
   - Navigate to product detail
   - Filter by category
   - View out-of-stock products

2. **Cart Operations:**
   - Add product to cart
   - Update quantity
   - Remove item from cart
   - Verify cart persistence

3. **Stock Validation:**
   - Cannot add more than available
   - Cart respects stock limits
   - Reserved stock affects availability

### Step 8: Celery Beat Configuration

**Update settings.py:**
```python
CELERY_BEAT_SCHEDULE = {
    'cleanup-expired-reservations': {
        'task': 'store.tasks.cleanup_expired_cart_reservations',
        'schedule': 60.0,  # Every minute
    },
}
```

**Test the task:**
```bash
celery -A sedgefield_farm beat -l info  # Scheduler
celery -A sedgefield_farm worker -l info  # Worker
```

## Implementation Order

1. **Setup (Day 3 Morning)**
   - Base template with HTMX/Tailwind
   - Static files configuration
   - URL routing

2. **Storefront Views (Day 3 Afternoon)**
   - Product list view
   - Product detail view
   - Category view
   - Basic templates

3. **Cart System (Day 4)**
   - Cart utility functions
   - Add to cart with HTMX
   - Cart page
   - Quantity updates

4. **Stock Integration (Day 5 Morning)**
   - Reservation logic
   - Validation on add/update
   - Celery cleanup task

5. **Playwright Tests (Day 5 Afternoon)**
   - Test setup
   - Storefront tests
   - Cart tests
   - Stock tests

## Key Considerations

### Stock Validation Rules
- Check `available_stock` before adding to cart
- Cart quantity cannot exceed `max_purchase_quantity`
- On quantity increase, validate new total
- On quantity decrease, release reservation
- On remove, delete reservation and release stock

### HTMX Response Patterns
- **Success:** Return HTML fragment to swap
- **Error:** Return error message or toast
- **Cart updates:** Return cart count or item HTML
- **Always:** Include CSRF token in headers

### Mobile Responsiveness
- Product grid: 1 col mobile, 2 col tablet, 3-4 col desktop
- Cart: Stacked layout on mobile
- Images: Responsive with object-cover
- Touch-friendly buttons (min 44px)

## Success Criteria

- [ ] All storefront pages load correctly
- [ ] Cart works without page reloads (HTMX)
- [ ] Stock validation prevents overselling
- [ ] Cart reservations expire correctly
- [ ] Playwright tests pass
- [ ] Mobile responsive design
- [ ] Images display correctly
- [ ] Category filtering works

## Dependencies

**Already installed:**
- Django, HTMX (via CDN), Tailwind (via CDN)
- Playwright

**To add if needed:**
- No additional Python packages needed for MVP
- Consider django-htmx for helpers (optional)

## Testing Commands

```bash
# Run Django server
python manage.py runserver

# Run Playwright tests
npm test

# Run with UI
npm run test:ui

# Run Celery for cart cleanup
celery -A sedgefield_farm worker -l info --beat
```

## Next Phase (Phase 3)

After completing Phase 2:
- Checkout flow
- Guest customer forms
- Delivery zone selection
- Order confirmation
- Email integration (console backend)
