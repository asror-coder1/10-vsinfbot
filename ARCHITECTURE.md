# Bilimdon Arena — arxitektura

## 1. Platforma ko‘rinishi

Bilimdon Arena modul monolitli FastAPI va Aiogram ilovasi. Student va administrator interfeyslari bitta Telegram bot ichida bir xil PostgreSQL ma’lumotlar bazasi va service/repository qatlamlarini ishlatadi.

```mermaid
flowchart LR
    STUDENT[Studentlar] -->|Telegram Update| API[FastAPI webhook + Aiogram]
    ADMIN[Adminlar] -->|Telegram Update| API
    API --> SERVICES[Domain services]
    SERVICES --> REPOS[SQLAlchemy repositories]
    REPOS --> PG[(PostgreSQL)]
    API --> BOT[Aiogram dispatchers]
    API --> HEALTH[/health + ready/]
```

## 2. Backend modullar

- `auth`: admin JWT autentifikatsiya, parollar, role/permission
- `users`: Telegram va admin ko‘rinishidagi foydalanuvchilar
- `telegram`: webhook, menyular, callback va bot state
- `quizzes`: viktorina CRUD va nashr
- `questions`: savollar, variantlar, CSV import
- `sessions`: server-side quiz sessiyalari
- `scoring`: ball va coin hisoblash
- `leaderboards`: global/daily/weekly/monthly reyting
- `teams`: jamoalar va jamoaviy ball
- `duels`: ikki ishtirokchi duel oqimi
- `rewards`: coin transaction va mukofotlar
- `achievements`: yutuqlar va streak
- `notifications`: bot/admin bildirishnomalar
- `analytics`: dashboard va grafiklar
- `admin`: administrator boshqaruvi
- `audit`: muhim admin amallarini yozish

## 3. Backend folder structure

```text
backend/
  app/
    api/v1/
      dependencies.py
      router.py
      routes/
    core/
      config.py security.py logging.py exceptions.py redis.py
    db/
      base.py session.py models/
    modules/
      auth/ users/ telegram/ quizzes/ questions/ sessions/
      scoring/ leaderboards/ teams/ duels/ rewards/ achievements/
      notifications/ analytics/ admin/ audit/
    schemas/
    services/
    repositories/
  alembic/
  tests/
  main.py
```

## 4. Asosiy texnik tamoyillar

- API: `/api/v1`
- UUID: entity primary key sifatida
- Async SQLAlchemy + async pg driver
- Pydantic v2 barcha kirish/chiqish schema uchun
- Argon2 parol hashing
- Telegram ID hech qachon client tomonidan session/user ID sifatida qabul qilinmasligi mumkin emas
- Ball, coin va duel natijasi faqat backend sessiya/quiz javoblari asosida hisoblanadi
- Duplicate javob submission database unique constraint bilan bloklanadi
- Muddat va to‘xtatilgan sessiyalar server time orqali tekshiriladi
- HTTP requestlarda per-request DB session, background/periodic ishlar uchun alohida tekshirilgan session

## 5. Database munosabatlari

```mermaid
erDiagram
    USERS ||--o{ QUIZ_SESSIONS : participates
    QUIZZES ||--o{ QUESTIONS : contains
    QUIZZES ||--o{ QUIZ_SESSIONS : generates
    QUESTIONS ||--o{ ANSWER_OPTIONS : has
    QUIZ_SESSIONS ||--o{ QUIZ_ANSWERS : records
    QUESTIONS ||--o{ QUIZ_ANSWERS : answered_by
    ANSWER_OPTIONS ||--o{ QUIZ_ANSWERS : selected_as
    USERS ||--o{ TEAM_MEMBERS : belongs
    TEAMS ||--o{ TEAM_MEMBERS : contains
    TEAMS ||--o{ TEAM_SCORES : has
    DUELS ||--o{ DUEL_PARTICIPANTS : has
    USERS ||--o{ DUEL_PARTICIPANTS : participates
    USERS ||--o{ COIN_TRANSACTIONS : owns
    USERS ||--o{ USER_ACHIEVEMENTS : earns
    ACHIEVEMENTS ||--o{ USER_ACHIEVEMENTS : awarded
    USERS ||--o{ DAILY_PARTICIPATION : has
```

## 6. Deployment

- Backend: Google Cloud Run, container, scaling-to-zero
- Database: Neon PostgreSQL pooled connection URL
- Frontend: yo‘q — Telegram bot yagona UI
- Secrets: Cloud Run secret env/secret manager
- Telegram: webhook secret header bilan FastAPI endpoint; productionda polling yo‘q
- Migrations: deploy oldidan o‘qish/yozish ruxsatiga ega migration job yoki operator command
- Redis: ixtiyoriy. MVP Redis-siz transaction/DB state bilan ishlaydi; free tierda Redis talab qilinmasa qo‘shilmaydi.

## 7. Lokal ishga tushirish

```text
Docker Compose -> postgres + backend
Backend polling -> faqat local development
Telegram webhook -> production Cloud Run
```

## 8. Xavfsizlik chegaralari

- Bot webhook secret token
- Telegram user ID va `admins` jadvali orqali RBAC
- Rollar: super_admin/admin/moderator
- Admin mutationlar audit logga yoziladi
- Web origin/CORS yo‘q; webhook secret Telegram header orqali tekshiriladi
- `/health/live` va `/health/ready`
- Limit: global va auth endpointlar uchun app-local rate limit; production reverse proxy bilan kuchaytiriladi
