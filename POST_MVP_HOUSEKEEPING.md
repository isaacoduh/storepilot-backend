# StorePilot Commerce Post-MVP Housekeeping

Track items that are intentionally deferred during MVP delivery but should be revisited after the core purchase/payment flow is stable.

## Backend

### Stripe Checkout session reuse

Current behavior:
- `POST /api/v1/checkout/stripe-session` rejects creating a second Stripe Checkout Session when an unpaid pending order already has `stripe_checkout_session_id`.

Why acceptable for MVP:
- Orders are canonical locally.
- Payment is finalized only by webhook.
- Expired sessions cancel the order and restore stock.
- Duplicate session creation is guarded.

Post-MVP improvement:
- If `stripe_checkout_session_id` exists, retrieve the Stripe session.
- If it is still open, return the existing Checkout URL.
- If it is expired, guide the customer to create a fresh order/cart checkout.

Priority:
- Low

### Webhook event retention

Current behavior:
- All Stripe webhook payloads are stored indefinitely.

Post-MVP improvement:
- Add retention policy or archival plan.
- Keep enough history for payment audit/debugging.

Priority:
- Low

### Payment error observability

Current behavior:
- Logs are useful but minimal.

Post-MVP improvement:
- Add structured payment logs around session creation, webhook finalization, and stock restoration.
- Avoid logging sensitive payload details.

Priority:
- Medium

## Frontend

### Checkout return state

Current behavior:
- Stripe returns to the order page.
- The order page re-fetches backend status.

Post-MVP improvement:
- Add clearer pending payment UI if webhook finalization is delayed.
- Consider short polling for a few seconds after Stripe return.

Priority:
- Medium
