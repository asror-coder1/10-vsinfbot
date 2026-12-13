# Bilimdon Arena — deployment

## Google Cloud Run

1. Docker image build.
2. Cloud Run service yaratish.
3. Neon PostgreSQL connection URL ni secret/environment qilib ulash.
4. `TELEGRAM_BOT_TOKEN` va `TELEGRAM_WEBHOOK_SECRET` ni secret sifatida berish.
5. Migration: deploy/job ichida `alembic upgrade head`.
6. Telegram webhook sozlash:

```text
https://API_HOST/api/v1/telegram/webhook
```

Telegram `setWebhook` so‘roviga exact secret token qo‘yiladi.

## Cloud Run sozlamalari

- `min-instances=0` free/scalable foydalanish uchun
- Request timeout bot webhook uchun 30+ sekund
- Concurrency 20-40
- Connection pool PostgreSQL uchun 5-10
- Productionda polling ishlatilmasin

## Neon PostgreSQL

Neon free plan da connection soni cheklangan. SQLAlchemy async pool `DATABASE_POOL_SIZE=5`, `DATABASE_MAX_OVERFLOW=10` bilan cheklanadi. Neon pooled connection URL ishlatiladi.

## Docker Compose lokal

`docker compose up -d postgres backend` bilan database va API ishlaydi. Bot pollingni localda `TELEGRAM_POLLING=true` orqali alohida development script qo‘shib yoqish mumkin.

## Hech qanday pull web frontend

Deploymentda Cloudflare Pages yoki React build talab qilinmaydi.
