# Bilimdon Arena — API

Bu Telegram-only platformada REST API public admin/student CRUD uchun ishlatilmaydi. Barcha foydalanuvchi va admin amallar bitta Aiogram bot va FastAPI webhook orqali amalga oshiriladi.

## Telegram webhook

`POST /api/v1/telegram/webhook`

- Header: `X-Telegram-Bot-Api-Secret-Token`
- Body: Telegram `Update` JSON
- Idempotency: Telegram update_id ni databasega saqlash production integratsiyasida tavsiya qilinadi
- Xatolik: noto‘g‘ri yoki yetishmayotgan secret uchun `401/503`

## Health

- `GET /health/live`: process liveness
- `GET /health/ready`: Telegram bot va webhook secret konfiguratsiyasi holati

## Bot interface

- `/start`: student registration va student keyboard
- `/admin`: role-based protected admin inline menu

REST webhookdan tashqari `/docs` faqat deployment vaqtida health/operator tasdig‘i uchun qo‘llaniladi.
