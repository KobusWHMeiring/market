# Current State Summary

**Date:** 2026-02-12
**Status:** Updated through Phase 4 (POS & Ops Switchboard)

## Overview
The core farm e-commerce and POS system is implemented through Phase 4. The platform includes master-stock inventory, storefront browsing, cart reservations, guest checkout, order processing with stock audit trails, and a staff-only POS that draws from the same stock pool. Operational toggles now control POS availability and delivery options.

## What Is Live in the Codebase
- Master stock tracking at Product level with reservations and stock adjustments.
- Storefront with categories, product listings, product detail pages, and HTMX cart interactions.
- Session-based cart reservations with expiration support.
- Guest checkout, delivery zone fee calculation, and order confirmation email (console backend).
- Order processing with stock deductions and StockAdjustment audit trail.
- Admin order management actions and Harvest Mode for fast stock additions.
- Ops switchboard (market open, delivery active, next delivery date).
- Staff-only POS interface with HTMX stock badge updates and POS order creation.

## Phase 4 (POS & Ops Switchboard) Delivered
- Ops settings singleton model with admin control.
- Delivery toggle gates checkout delivery options.
- Market toggle gates POS access and sales.
- POS UI: mobile-first, high-contrast variant grid with live stock badges.
- POS sale flow: creates completed order, records order line, deducts stock, writes audit trail.

## Weight-Based POS Sales (Added)
- Variants can be marked as weight-based with price per unit set in admin.
- POS allows staff to enter an exact weight and records a completed POS order.
- Order lines store `weight_sold`, and totals are calculated from price per unit.
- Stock is deducted by the exact weight and logged in StockAdjustment.
- Weight-based variants are excluded from the online storefront (POS-only).

## Key Files Added/Updated (Phase 4)
- `store/models.py` (Order.source, OpsSettings)
- `store/admin.py` (Ops settings admin, Order source display)
- `store/views.py` (POS views, delivery gating)
- `store/urls.py` (POS routes)
- `store/templates/store/pos.html`
- `store/templates/partials/pos_stock_badge.html`
- `store/templates/partials/pos_variant_button.html`
- `store/templates/partials/pos_sale_response.html`
- `store/migrations/0002_ops_settings_and_order_source.py`

## Key Files Added/Updated (Weight-Based POS)
- `store/models.py` (Variant.is_weight_based, OrderLine.weight_sold)
- `store/views.py` (POS weight handler, storefront variant filter)
- `store/urls.py` (POS weight route)
- `store/admin.py` (admin fields, list filters, order line display)
- `store/templates/store/pos.html`
- `store/templates/partials/pos_weight_form.html`
- `store/templates/partials/pos_weight_response.html`
- `store/templates/store/order_confirmation.html`
- `store/templates/emails/order_confirmation.html`
- `store/migrations/0003_weight_based_sales.py`

## Operational Notes
- POS uses `Product.stock_quantity` directly and ignores reservations.
- Market closed disables POS sales.
- Delivery paused disables delivery selection in checkout.
- POS orders are stored with `source='pos'` and `status='completed'`.

## Suggested Verification
- Run migrations.
- Set Ops Settings in admin.
- Load `/staff/pos/` as staff and complete a test sale.
- Confirm stock and audit trail update correctly.
