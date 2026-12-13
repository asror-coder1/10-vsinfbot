# Bilimdon Arena — security

## Telegram admin ruxsati

- Administratorlar faqat `admins.telegram_id` yoki `SUPER_ADMIN_TELEGRAM_IDS` orqali aniqlanadi.
- Username, ism yoki chat title autentifikatsiya belgisi emas.
- Rollar: `super_admin`, `admin`, `moderator`.
- Sensitive amallar uchun role check va audit log talab qilinadi.

## Server-authoritative scoring

- Correct answer database variantidan olinadi.
- Client ball yuborishi qabul qilinmaydi.
- Sessiya muddati va status server vaqti bilan tekshiriladi.
- `(session_id, question_id)` unique constraint duplicate javobni oldini oladi.
- Coin va user balancing database transaction ichida yangilanadi.

## Secrets

- Bot token va webhook secret `.env` yoki Cloud Run secrets ichida saqlanishi shart.
- `.env.example` secret qiymat bermaydi.
- Telegram secret header har webhook so‘rovda tekshiriladi.

## Audit

Coin adjustment, user suspension, reward va quiz delete kabi amallar `audit_logs`ga yozilishi kerak.

## Cheklovlar

- Productionda webhook secret token rotation
- Telegram update_id duplicate table
- IP/rate limit Cloud Run yoki Telegram boshqaruv qatlamida
- Encrypted Neon connection
