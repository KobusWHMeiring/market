# Phase 4 Implementation Plan: POS & Ops Switchboard

**Date:** 2026-02-12
**Status:** Ready for Implementation
**Estimated Duration:** Day 8

## Overview
Build the staff-only market POS for rapid sales capture and add operational toggles that control market/ delivery availability. Ensure POS and online orders share the same master stock pool.

## Implementation Steps

### Step 1: Ops Switchboard (Admin + Settings)
- Add fields for operational toggles:
  - `is_market_open`
  - `delivery_active`
  - `next_delivery_date`
- Expose controls in admin (simple singleton model or settings model).
- Use toggles to gate POS availability and delivery option in checkout.

### Step 2: POS Views + URLs
- Create staff-only URL: `/staff/pos/`.
- Add access control using `@staff_member_required` or `user.is_staff` check.
- Use HTMX or JS to update stock badges after a sale.

### Step 3: POS UI
- Mobile-first, high-contrast grid of Variant buttons.
- Buttons show product name, variant name, and price.
- Stock badge per product showing available stock.
- Disabled state when stock is insufficient for a variant.

### Step 4: POS Sale Flow
- Tap variant → create Order with:
  - `status='completed'`
  - `fulfillment_method='pickup'`
  - optional `source='POS'` (if added)
- Create OrderLine entries.
- Deduct product stock based on `stock_consumption`.
- Create StockAdjustment with reason `sale` and POS note.

### Step 5: Stock Sync & Audit
- Ensure POS writes update `Product.stock_quantity` immediately.
- Verify `Product.reserved_quantity` does not interfere with POS (POS should ignore reservations and draw directly from stock).

### Step 6: Testing
- POS button click returns 200 and updates stock badge (HTMX/UI test).
- Verify stock decrement logic for multiple rapid taps.
- Audit trail shows POS-origin sales.

## Files to Create/Modify

```
store/
├── models.py                  # Optional: POS source field or ops settings model
├── views.py                   # POS view + sale handler
├── urls.py                    # POS routes
├── templates/
│   ├── store/
│   │   └── pos.html            # POS UI
│   └── partials/
│       └── pos_stock_badge.html
└── admin.py                   # Ops switchboard admin

sedgefield_farm/
└── settings.py                # Optional: toggle defaults if not modeled
```

## Success Criteria
- Staff-only POS loads on mobile and is fast to use.
- Tapping a variant creates a completed order and decrements stock.
- Stock badge updates without full reload.
- Delivery toggle disables delivery option in checkout.
- Market toggle can hide/disable POS access when closed.

## Notes
- Keep Phase 1 online-only POS (no offline support).
- If adding `Order.source`, default to `online` and set `POS` for staff sales.
- Use `select_for_update()` to prevent race conditions on rapid sales.
