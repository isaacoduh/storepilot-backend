# StorePilot Commerce Deployment

This is the MVP production runbook for the FastAPI backend, PostgreSQL database, Next.js frontend, and Stripe Checkout webhook.

## Assumptions

- One VPS or small VM runs Docker and Docker Compose.
- PostgreSQL runs as a Compose service with a persistent named volume.
- Backend is public at `https://api.example.com`.
- Frontend is public at `https://store.example.com`.
- HTTPS terminates at Caddy, Nginx, or a managed platform proxy.
- Stripe Checkout is the only payment processor for MVP.

## Backend Environment

Required production values:

```env
APP_NAME=StorePilot Backend
APP_ENV=production
APP_HOST=0.0.0.0
APP_PORT=8000
APP_DEBUG=false
LOG_LEVEL=INFO

POSTGRES_USER=storepilot
POSTGRES_PASSWORD=replace-with-strong-password
POSTGRES_DB=storepilot

DATABASE_URL=postgresql+asyncpg://storepilot:replace-with-strong-password@db:5432/storepilot
ALEMBIC_DATABASE_URL=postgresql+psycopg://storepilot:replace-with-strong-password@db:5432/storepilot

CORS_ALLOWED_ORIGINS=["https://store.example.com"]

AUTH_SECRET_KEY=replace-with-long-random-secret
AUTH_ALGORITHM=HS256
AUTH_ACCESS_TOKEN_EXPIRE_MINUTES=60

STRIPE_SECRET_KEY=sk_live_or_test_key
STRIPE_WEBHOOK_SECRET=whsec_from_stripe_dashboard
STRIPE_SUCCESS_URL=https://store.example.com/orders/{order_number}?email={customer_email}
STRIPE_CANCEL_URL=https://store.example.com/cart
STRIPE_CHECKOUT_EXPIRES_MINUTES=30
```

Notes:

- The app uses `AUTH_SECRET_KEY`, not `JWT_SECRET_KEY`.
- Do not deploy with `AUTH_SECRET_KEY=dev-change-me`.
- Keep `APP_DEBUG=false` in production.
- Restrict `CORS_ALLOWED_ORIGINS` to the deployed frontend origin.

## Frontend Environment

Required production value:

```env
NEXT_PUBLIC_API_BASE_URL=https://api.example.com/api/v1
```

For local development:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

## Docker Compose Shape

The current `docker-compose.yml` is development-oriented because it mounts the source tree and runs Uvicorn with `--reload`.

For production, use the same service boundaries but remove:

- source bind mount on `api`
- `--reload`
- public database port unless remote DB access is intentionally required

Keep a persistent PostgreSQL volume:

```yaml
volumes:
  postgres_data:
```

## Migrations

Run migrations after deploying the backend image:

```bash
docker compose exec api alembic upgrade head
```

Confirm the database is at the expected head:

```bash
docker compose exec api alembic current
docker compose exec api alembic heads
```

Current MVP head is `20260603_0004`.

## Seed Data and Admin

For an initial MVP demo environment:

```bash
docker compose exec api python scripts/seed.py
```

The seed script creates:

- sample categories
- sample products
- store settings
- admin user `admin@storepilot.dev / changeme123`

Production warning:

- Do not leave the seeded admin password active.
- Change the password immediately or create a production admin through a controlled process.

## Reverse Proxy and HTTPS

Example Caddy shape:

```text
api.example.com {
  reverse_proxy localhost:8000
}

store.example.com {
  reverse_proxy localhost:3000
}
```

Equivalent Nginx is fine. The important production properties are:

- HTTPS enabled.
- Backend origin matches frontend `NEXT_PUBLIC_API_BASE_URL`.
- Frontend origin is present in backend `CORS_ALLOWED_ORIGINS`.

## Stripe Webhook

Production webhook endpoint:

```text
https://api.example.com/api/v1/webhooks/stripe
```

Subscribe to these events:

- `checkout.session.completed`
- `checkout.session.expired`

Set `STRIPE_WEBHOOK_SECRET` from the Stripe Dashboard webhook endpoint. Do not use the Stripe CLI `whsec_...` value in production.

Local webhook testing:

```bash
stripe listen --forward-to localhost:8000/api/v1/webhooks/stripe
```

Then set local `STRIPE_WEBHOOK_SECRET` to the secret printed by the Stripe CLI.

## Backups

Create a backup directory outside the container lifecycle:

```bash
mkdir -p backups
```

Backup:

```bash
docker compose exec db pg_dump -U storepilot storepilot > backups/storepilot-$(date +%Y%m%d-%H%M%S).sql
```

Restore:

```bash
cat backups/storepilot.sql | docker compose exec -T db psql -U storepilot storepilot
```

Run a restore drill before relying on backups.

## Logs

Backend logs:

```bash
docker compose logs -f api
```

Database logs:

```bash
docker compose logs -f db
```

Stripe webhook behavior is logged from the backend payment service. Email sending is currently console/log based and intentionally does not block payment finalization if it fails.

## Manual Deploy Steps

```bash
git pull
docker compose build api
docker compose up -d db api
docker compose exec api alembic upgrade head
docker compose logs -f api
```

Deploy the frontend with the correct `NEXT_PUBLIC_API_BASE_URL`, then run the smoke test below.

## Health Check

```bash
curl https://api.example.com/api/v1/health
```

Expected result is a successful JSON health response.

## Production Smoke Test

Run this after every deploy:

- Open `https://store.example.com`.
- Confirm products and categories load.
- Open a product detail page.
- Add a product to cart.
- Update quantity and remove an item.
- Enter guest checkout details.
- Preview checkout totals.
- Start Stripe Checkout.
- Complete payment with a Stripe test card in test mode.
- Confirm return to `/orders/{order_number}?email=...`.
- Confirm order number, payment status, order status, items, and total display.
- Log in as admin.
- Check admin dashboard, products, categories, orders, inventory, and settings pages.

## Operational Checks

- `APP_DEBUG=false`
- strong `AUTH_SECRET_KEY`
- no default admin password
- production CORS origin only
- Stripe webhook secret configured
- database volume present
- latest Alembic migration applied
- backups scheduled and restorable
- API health check monitored

