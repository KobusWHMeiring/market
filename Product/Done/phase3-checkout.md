# Phase 3 Implementation Plan: Checkout & Orders

**Date:** 2026-02-12  
**Status:** Ready for Implementation  
**Estimated Duration:** Days 6-7

## Overview
Build the checkout flow with guest customer forms, delivery zone selection, order confirmation, and email integration. Enable order management in the admin.

## Implementation Steps

### Step 1: Checkout Views

**Checkout Page (`/checkout/`):**
- Display cart items with final review
- Show order summary (subtotal, delivery fee, total)
- Guest checkout form (name, email, phone)
- Delivery method selection:
  - Market Pickup (Free)
  - Local Delivery (Zone-based fee)
- Delivery zone dropdown (if delivery selected)
- Fee calculation based on zone
- Submit order button

**Order Confirmation Page (`/order/confirmation/<order_id>/`):**
- Thank you message
- Order details summary
- Order number
- Delivery/pickup instructions
- Continue shopping button

### Step 2: Order Creation Logic

**Order Processing:**
1. Validate cart not empty
2. Validate stock still available
3. Convert cart reservations to order
4. Create Order with status='pending'
5. Create OrderLine for each cart item
6. Update Product.stock_quantity (reduce by consumed amount)
7. Clear cart and cart reservations
8. Send confirmation email
9. Redirect to confirmation page

**Stock Flow:**
```
Cart Reservation → Order Confirmed → Stock Deducted → Reservation Cleared
```

### Step 3: Templates

**Checkout Template:**
- Form layout with sections:
  - Contact Information
  - Delivery Method
  - Order Summary (sidebar)
- HTMX for dynamic delivery fee update
- Validation error display

**Order Confirmation Template:**
- Success message styling
- Order details card
- Delivery/pickup instructions
- Contact information

### Step 4: Email Integration

**Console Backend (Dev):**
- Configure Django console email backend
- Print emails to terminal for testing
- Order confirmation email template

**Production Email Settings (Phase 3b):**
- TurboSMTP integration
- EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
- Template: HTML + plain text

**Email Template:**
- Order confirmation subject
- Order summary
- Customer details
- Delivery/pickup instructions
- Contact info for questions

### Step 5: Admin Order Management

**Order Admin Enhancements:**
- List view with filters (status, date, customer)
- Status change actions (dropdown)
- Mark as paid button
- View order details inline
- Export orders to CSV

**Order Actions:**
- pending → confirmed
- confirmed → paid
- paid → packed
- packed → shipped
- Any status → cancelled

### Step 6: Testing

**Unit Tests:**
- Order creation with valid cart
- Stock deduction on order
- Order status transitions
- Email sending

**Integration Tests (Playwright):**
- Complete checkout flow
- Guest checkout submission
- Delivery zone selection
- Order confirmation page
- Email received (check console)

**Stock Tests:**
- Order deducts correct stock amount
- Multiple orders don't oversell
- Cancelled order returns stock

## Implementation Order

### Day 6 Morning
- Create checkout view and form
- Checkout template with order summary
- Delivery zone selection

### Day 6 Afternoon
- Order creation logic
- Stock deduction on checkout
- Order confirmation page

### Day 7 Morning
- Email integration (console backend)
- Email templates
- Admin order management

### Day 7 Afternoon
- Testing
- Playwright tests for checkout
- Bug fixes

## Key Features

### Guest Checkout
- No forced account creation
- Email + Name + Phone required
- Optional account creation post-checkout (Phase 4)

### Delivery Zones
- Zone-based fees (DeliveryZone model)
- Postcode validation
- Fee calculation in real-time

### Order Status Flow
```
pending → confirmed → paid → packed → shipped → completed
        ↳ cancelled (from any status)
```

### Manual Payment (Phase 1)
- EFT / Cash on Delivery
- Admin marks orders as paid
- Payment instructions in confirmation email

## Files to Create/Modify

```
store/
├── views.py                  # Add checkout views
├── urls.py                   # Add checkout URLs
├── forms.py                  # Checkout form
├── templates/
│   ├── store/
│   │   ├── checkout.html     # Checkout page
│   │   └── order_confirmation.html
│   └── emails/
│       └── order_confirmation.html
├── admin.py                  # Order admin enhancements
└── models.py                 # Add methods if needed

sedgefield_farm/
└── settings.py               # Email configuration
```

## URL Configuration

```python
# store/urls.py additions
path('checkout/', views.checkout, name='checkout'),
path('order/confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
```

## Templates Structure

```
store/templates/
├── store/
│   ├── checkout.html
│   └── order_confirmation.html
└── emails/
    └── order_confirmation.html
```

## Success Criteria

- [ ] Guest can complete checkout
- [ ] Delivery zone selection works
- [ ] Fees calculate correctly
- [ ] Order created with correct totals
- [ ] Stock deducted on order
- [ ] Confirmation email sent
- [ ] Order confirmation page displays
- [ ] Admin can manage orders
- [ ] Playwright tests pass

## Dependencies

**Already installed:**
- Django, HTMX, Tailwind
- Playwright

**To configure:**
- Email backend (console for dev)

## Testing Commands

```bash
# Run Django server
python manage.py runserver

# Run Playwright tests
npm test

# Check console for emails
# (Emails print to terminal with console backend)
```

## Notes

- Use console email backend for development
- Manual payment marking in admin
- Clear cart after successful order
- Handle stock validation carefully
- Show clear error messages for out-of-stock items

## Next Phase (Phase 4)

After completing Phase 3:
- POS System (staff interface)
- Market sales recording
- Mobile POS view
- Sync POS with online orders
