# PRD: Minimal Account Flow (Guest-First)

**Date:** 2026-02-12  
**Status:** Ready for Refinement  
**Owner:** Founder / Lead TPM

## 1. Summary
Provide a guest-first checkout with an optional account creation flow after purchase. Customers can complete orders without creating profiles, while repeat buyers can create accounts to view history and prefill details.

## 2. Goals
- Preserve low-friction checkout for local customers.
- Offer optional account creation post-purchase.
- Enable order history and saved delivery details for repeat buyers.
- Allow linking existing guest orders to a new account by email.

## 3. Non-Goals
- No loyalty points, subscriptions, or referrals.
- No social login providers in Phase 1.
- No multi-address management in Phase 1.

## 4. User Journeys

### A. Guest Checkout (Default)
1. Customer adds items and checks out as guest.
2. Order created with guest details (name/email/phone).
3. Confirmation page includes an option to create an account.

### B. Post-Purchase Account Creation
1. Customer clicks “Create an account” on confirmation page.
2. System pre-fills email from order.
3. Customer sets password.
4. Account is created and past orders with matching email are linked.

### C. Returning Customer
1. Customer logs in.
2. Checkout form prefilled with saved details.
3. Order automatically linked to user.

## 5. Data Model (Minimal)
- **User**: Django auth user.
- **CustomerProfile** (optional model):
  - user (OneToOne)
  - phone
  - default_fulfillment_method
  - default_delivery_zone
- **Order**: already supports `user` nullable; link via email when account is created.

## 6. UI Touchpoints
- Checkout page: “Continue as guest” default.
- Order confirmation page: CTA “Create an account to save your details.”
- Account creation page: email prefilled, password input.
- Login page: standard Django auth or custom template.

## 7. Security & Privacy
- Email verification required for account activation.
- Password reset via email.
- Only link past orders matching verified email.
- Privacy note on checkout page for guest data retention.

## 8. Rollout Plan
- Phase 1: Guest checkout only (current state).
- Phase 2: Add post-purchase account creation.
- Phase 3: Prefill checkout details for logged-in users.

## 9. Acceptance Criteria
- Guest checkout remains one-step with no forced login.
- Users can create account after purchase with prefilled email.
- Existing guest orders are linked to new account by email.
- Logged-in users see saved details and order history.

## 10. Ready-for-Implementation Checklist
- [ ] Decide whether to use Django auth templates or custom UI.
- [ ] Add CustomerProfile model and migrations (if needed).
- [ ] Build account creation flow with email verification.
- [ ] Add order linking logic by verified email.
- [ ] Update confirmation page with CTA.
