# Bilimdon Arena

Bitta Telegram bot orqali ishlaydigan, o‘zbek tilidagi viktorina platformasi. Ishtirokchilar viktorinalar o‘ynaydi, ball va coin yig‘adi, jamoalar va duellarda bellashadi. Super Admin, Admin va Moderatorlar aynan shu bot ichidagi himoyalangan inline menyu orqali boshqaradi.

## Arxitektura

- Python 3.12+
- Aiogram 3
- FastAPI webhook
- SQLAlchemy 2 async
- Alembic
- PostgreSQL / Neon
- Google Cloud Run
- Modular monolith
- Alohida web frontend yo‘q

## Lokal ishga tushirish

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e './backend[test]'
cp .env.example backend/.env
cd backend
../.venv/bin/alembic upgrade head
../.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8080
```

## URLlar

- Health: `http://localhost:8080/health/live`
- Ready: `http://localhost:8080/health/ready`
- Telegram webhook: `POST /api/v1/telegram/webhook`

## Bot buyruqlari

- `/start` — student menyusi
- `/admin` — ruxsatga ega admin menyusi

## Hujjatlar

- [ARCHITECTURE.md](ARCHITECTURE.md)
- [DATABASE.md](DATABASE.md)
- [API.md](API.md)
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [SECURITY.md](SECURITY.md)
- [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md)
