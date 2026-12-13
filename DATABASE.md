# Bilimdon Arena — ma’lumotlar modeli

## Birlamchi entitylar

| Jadval | Maqsad |
|---|---|
| `users` | Telegram foydalanuvchi + umumiy profil |
| `admins` | Web panel administratorlari |
| `admin_roles` | super_admin/admin/moderator rollari |
| `categories` | viktorina va savol kategoriyalari |
| `teams` | Qizillar va Ko‘klar kabi jamoalar |
| `team_members` | bir foydalanuvchining jamoa a’zoligi |
| `team_scores` | jamoa davri va umumiy ballari |
| `quizzes` | viktorina metama’lumotlari va jadvali |
| `questions` | viktorina savollari |
| `answer_options` | savol variantlari |
| `quiz_sessions` | foydalanuvchi viktorina urinishlari |
| `quiz_answers` | sessiyadagi server-side javoblar |
| `duels` | duel konfiguratsiyasi/natijasi |
| `duel_participants` | duel ishtirokchilari |
| `coin_transactions` | coin oqimi va sababi |
| `rewards` | admin tomonidan mukofot qoidalari |
| `achievements` | yutuq ta’rifi |
| `user_achievements` | foydalanuvchiga berilgan yutuq |
| `daily_participation` | kunlik ishtirok va repeat cheklovi |
| `notifications` | kelajak bildirishnoma yozuvlari |
| `audit_logs` | administrator amallari |
| `system_settings` | key/value sozlamalar |

## Muhim constraint va indexlar

- `users.telegram_id` unique.
- `admins.email` unique.
- `questions` va `answer_options` foreign key cascade policy controlled.
- `quiz_answers(session_id, question_id)` unique, duplicate javobni oldini oladi.
- `team_members(team_id, user_id)` unique.
- `daily_participation(user_id, participation_date)` unique.
- `user_achievements(user_id, achievement_id)` unique.
- `duel_participants(duel_id, user_id)` unique.
- Reyting uchun `users.total_points`, `users.coins`, session completion va date indexlari.
- Audit/admin va coin transaction uchun date indexlari.

## Barcha entitylarda

`id UUID`, `created_at timestamptz`, `updated_at timestamptz` (admin va immutable loglar uchun `updated_at` ixtiyoriy).

## Tranzaksiya xavfsizligi

Javob yuborilganda:

1. Sessiya, quiz va token muddati database ichida tekshiriladi.
2. Savol va to‘g‘ri variant serverdan o‘qiladi.
3. `quiz_answers` unique constraint bilan bir marta yoziladi.
4. Ball atomic update yoki session aggregate bilan qayta hisoblanadi.
5. Session completed bo‘lsa coin reward one-time emit qilinadi.

## TZ

Dastur vaqtlari UTC `timestamptz`da saqlanadi. Asia/Tashkent (`Europe/Samara` emas) barcha daily/weekly grouping va bot ko‘rinishi uchun `Asia/Tashkent` py zone bilan conversion qilinadi.
