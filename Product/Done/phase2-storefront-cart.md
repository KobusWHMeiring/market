# Phase 2 Implementation Plan: Storefront & Cart

**Date:** 2026-02-12
**Status:** Ready for Development
**Estimated Time:** Days 3-5

## Overview
Build the customer-facing storefront with product browsing, cart management, and HTMX-powered interactions. Set up Playwright for E2E testing.

## Deliverables

### 1. Storefront Views

**Product List Page (`/`):**
- [ ] Display categories with product counts
- [ ] Product grid with images (primary image only)
- [ ] Real-time stock status (in stock / out of stock)
- [ ] Price display per variant
- [ ] Quick "Add to Cart" with HTMX
- [ ] Category filtering

**Product Detail Page (`/product/<slug>/`):**
- [ ] Image gallery (all product images)
- [ ] Product description
- [ ] Variant selector (dropdown or buttons)
- [ ] Price updates on variant change
- [ ] Stock availability per variant
- [ ] "Add to Cart" button with HTMX
- [ ] Breadcrumb navigation

**Category Page (`/category/<slug>/`):**
- [ ] Products filtered by category
- [ ] Sort options (name, price)

### 2. Cart System

**Session-Based Cart:**
- [ ] Add to cart with quantity validation
- [ ] Cart icon with item count in header
- [ ] Cart page (`/cart/`):
  - Product image, name, variant
  - Quantity selector (with min/max based on stock)
  - Line item totals
  - Remove item button
  - Cart total
  - Continue shopping / Checkout buttons

**HTMX Interactions:**
- [ ] Add to cart → updates cart icon count
- [ ] Quantity change → updates line total and cart total
- [ ] Remove item → removes row and updates totals
- [ ] All without page reload

**Stock Reservation Logic:**
- [ ] When adding to cart:
  1. Check available_stock >= quantity * consumption
  2. Create CartReservation with 15-min expiry
  3. Update Product.reserved_quantity
  4. Return updated cart count
- [ ] When updating quantity:
  1. Adjust reservation quantity
  2. Update reserved_quantity
- [ ] When removing from cart:
  1. Delete reservation
  2. Release reserved stock

### 3. Templates

**Base Template:**
- [ ] Tailwind CSS setup
- [ ] Navigation with cart icon
- [ ] Mobile responsive
- [ ] HTMX CDN

**Product Templates:**
- [ ] Product card component
- [ ] Product detail layout
- [ ] Image gallery with thumbnails
- [ ] Variant selector

**Cart Templates:**
- [ ] Cart page layout
- [ ] Cart item component
- [ ] Empty cart state
- [ ] Cart summary sidebar

### 4. Testing with Playwright

**Setup:**
- [ ] Install Playwright: `npm init -y && npm install @playwright/test`
- [ ] Install browsers: `npx playwright install`
- [ ] Create `e2e/` directory structure

**Test Cases:**

*Product Browsing:*
- [ ] User can view product list
- [ ] User can view product details
- [ ] User can filter by category

*Cart Functionality:*
- [ ] User can add product to cart
- [ ] Cart count updates in header
- [ ] User can view cart
- [ ] User can update quantity
- [ ] User can remove item
- [ ] Cart totals calculate correctly

*Stock Validation:*
- [ ] Cannot add more than available stock
- [ ] Out of stock products show as unavailable
- [ ] Cart quantity cannot exceed available stock

### 5. Static Files Setup

- [ ] Configure Tailwind CSS
- [ ] Create base CSS file
- [ ] Set up static file collection

## Technical Details

### URL Structure
```
/                           → Product list (homepage)
/product/<slug>/            → Product detail
/category/<slug>/           → Category products
/cart/                      → Cart page
/cart/add/                  → HTMX endpoint (POST)
/cart/update/               → HTMX endpoint (POST)
/cart/remove/               → HTMX endpoint (POST)
/cart/count/                → HTMX endpoint (GET) - returns cart count
```

### HTMX Patterns
```html
<!-- Add to cart button -->
<button hx-post="/cart/add/" 
        hx-vals='{"variant_id": 1, "quantity": 1}'
        hx-target="#cart-count"
        hx-swap="innerHTML">
    Add to Cart
</button>

<!-- Cart count indicator -->
<span id="cart-count">{{ cart_count }}</span>
```

### Models to Use
- `Product` - for display
- `Variant` - for pricing and stock consumption
- `ProductImage` - for galleries
- `Category` - for filtering
- `CartReservation` - for cart stock management

### Celery Beat Schedule
```python
# settings.py
CELERY_BEAT_SCHEDULE = {
    'cleanup-expired-reservations': {
        'task': 'store.tasks.cleanup_expired_cart_reservations',
        'schedule': 60.0,  # Run every minute
    },
}
```

## Success Criteria

- [ ] All product pages load correctly
- [ ] Cart works with HTMX (no page reloads)
- [ ] Stock reservations work correctly
- [ ] Cart cleanup task releases expired reservations
- [ ] Playwright tests pass
- [ ] Mobile responsive design

## Files to Create/Modify

```
store/
├── views.py              # Add storefront views
├── urls.py               # Add storefront URLs
├── templates/
│   ├── store/
│   │   ├── base.html     # Base template with HTMX
│   │   ├── home.html     # Product list
│   │   ├── product_detail.html
│   │   ├── category.html
│   │   └── cart.html
│   └── partials/
│       ├── cart_item.html
│       ├── cart_count.html
│       └── product_card.html
static/
├── css/
│   └── styles.css
└── js/
    └── main.js
e2e/
├── playwright.config.js
└── tests/
    ├── product.spec.js
    └── cart.spec.js
```

## Dependencies to Add

```bash
# Playwright
npm install --save-dev @playwright/test
npx playwright install

# Tailwind CSS (optional - can use CDN for MVP)
# Or just use Tailwind CDN in templates for speed
```

## Notes

- Using Tailwind CSS CDN for MVP (no build step needed)
- HTMX from CDN for simplicity
- Focus on functionality over design polish
- All cart operations must validate stock availability
- Show clear "Out of Stock" messaging
- Cart reservations expire after 15 minutes
