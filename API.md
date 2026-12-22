# PizzaBot API and deployment

## Components

- Mini App: static site in `miniapp/`.
- HTTP API and Telegram webhook: FastAPI ASGI app, local entrypoint `api_main.py`, Vercel entrypoint `api/index.py`.
- Telegram bot: same Aiogram dispatcher. Local development uses long polling via `main.py`; production can use the HTTPS webhook endpoint `/telegram/webhook`.
- Database: Neon PostgreSQL via `DATABASE_URL`.

## Local development

Install requirements, configure `.env`, then run the bot and API separately:

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe api_main.py
```

The API binds to `127.0.0.1:8000`. `GET /healthz` checks database connectivity and tenant schema readiness.

## Vercel API deployment

Deploy the repository root as a Python project. `vercel.json` routes `/api/*`, `/admin/*`, `/healthz`, and `/telegram/webhook` to the FastAPI function. Static/admin assets are included in the function bundle.

Set these encrypted Vercel Production environment variables:

- `BOT_TOKEN`
- `ADMIN_ID`
- `DATABASE_URL`
- `MINI_APP_URL`
- `TELEGRAM_WEBHOOK_SECRET`

Optional public configuration:
- `ADMIN_APP_URL` if the admin UI is hosted on a separate HTTPS origin.

Never commit `.env`, bot tokens, database URLs, webhook secrets, or payment credentials.

After the API is deployed and `/healthz` is healthy, set `PIZZABOT_API_URL` in the local `.env` to the API HTTPS origin, then run:

```powershell
.\.venv\Scripts\python.exe scripts\configure_webhook.py
```

This switches the primary Telegram bot from long polling to a signed Telegram webhook. Do not run `main.py` polling simultaneously with the webhook in production.

## Important production gaps

- Multi-bot onboarding and per-tenant polling/webhook provisioning are not implemented; the webhook serves the configured primary bot.
- Checkout idempotency and the rolling 60-second attempt counter are stored in the PostgreSQL api_idempotency table, so retries are coordinated across serverless instances. The table must exist (tenant-foundation migration); the API fails closed with HTTP 503 if it is unavailable. A request left in processing after a process crash is deliberately not replayed automatically; reconcile the order before clearing that reservation. Rate-limit enforcement uses a durable count but can briefly overshoot under simultaneous requests.
- Online Click payments require an approved merchant account and credentials. Cash/card-on-delivery are not online payment processing.
- Configure backups, monitoring, and restore drills before accepting real customer orders.
