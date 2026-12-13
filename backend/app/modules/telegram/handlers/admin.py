from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select, func

from app.db.session import SessionLocal
from app.db.models.entities import (
    Admin, AuditLog, Category, CoinTransaction, Question, Quiz, QuizStatus,
    Team, User,
)
from app.core.config import get_settings

router = Router(name="admin")


def authorized(telegram_id: int) -> bool:
    return telegram_id in get_settings().super_admin_telegram_ids


class CreateQuiz(StatesGroup):
    title = State()
    question_count = State()
    time_limit = State()
    rewards = State()


class AddQuestion(StatesGroup):
    quiz_id = State()
    text = State()
    options = State()
    correct = State()


class AdjustCoins(StatesGroup):
    telegram_id = State()
    amount = State()
    reason = State()


class Broadcast(StatesGroup):
    message = State()


async def require_admin(callback: CallbackQuery) -> bool:
    from app.modules.admin.authorization import get_admin_role
    async with SessionLocal() as db:
        role = await get_admin_role(db, callback.from_user.id)
    if role is None:
        await callback.answer("Ruxsat yo‘q", show_alert=True)
        return False
    await callback.answer()
    return True


@router.callback_query(F.data.startswith("admin:"))
async def admin_menu(callback: CallbackQuery, state: FSMContext) -> None:
    if not await require_admin(callback):
        return
    action = callback.data.split(":", 1)[1]

    if action == "dashboard":
        async with SessionLocal() as db:
            users = await db.scalar(select(func.count()).select_from(User))
            quizzes = await db.scalar(select(func.count()).select_from(Quiz))
            questions = await db.scalar(select(func.count()).select_from(Question))
            points = await db.scalar(select(func.coalesce(func.sum(User.total_points), 0)))
            coins = await db.scalar(select(func.coalesce(func.sum(User.coins), 0)))
        await callback.message.edit_text(
            "<b>📊 Bilimdon Arena dashboard</b>\n\n"
            f"👥 Ishtirokchilar: {users}\n"
            f"🎯 Viktorinalar: {quizzes}\n"
            f"❓ Savollar: {questions}\n"
            f"🏆 Tarqatilgan ball: {points}\n"
            f"🪙 Jami coin: {coins}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="◀️ Admin menyusi", callback_data="admin:menu")
            ]]),
        )
        return

    if action == "menu":
        from app.modules.telegram.keyboards.menu import admin_menu
        await callback.message.edit_text("<b>Administrator menyusi</b>", reply_markup=admin_menu())
        return

    if action == "quizzes":
        async with SessionLocal() as db:
            quizzes = (await db.execute(select(Quiz).order_by(Quiz.created_at.desc()).limit(10))).scalars().all()
        rows = [[InlineKeyboardButton(text=f"🎯 {quiz.title} ({quiz.status.value})", callback_data=f"admin:quiz_detail:{quiz.id}")] for quiz in quizzes]
        rows.append([InlineKeyboardButton(text="➕ Viktorina yaratish", callback_data="admin:quiz_create")])
        rows.append([InlineKeyboardButton(text="◀️ Admin menyusi", callback_data="admin:menu")])
        await callback.message.edit_text("<b>🎯 Viktorinalar</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        return

    if action.startswith("quiz_detail:"):
        from uuid import UUID
        quiz_id = UUID(action.split(":", 1)[1])
        async with SessionLocal() as db:
            quiz = await db.get(Quiz, quiz_id)
        if quiz is None:
            await callback.answer("Viktorina topilmadi", show_alert=True)
            return
        rows = []
        if quiz.status != QuizStatus.PUBLISHED:
            rows.append([InlineKeyboardButton(text="✅ Publish", callback_data=f"admin:quiz_publish:{quiz.id}")])
        else:
            rows.append([InlineKeyboardButton(text="⏸ Deactivate", callback_data=f"admin:quiz_deactivate:{quiz.id}")])
        rows.append([InlineKeyboardButton(text="🗑 O‘chirish", callback_data=f"admin:quiz_delete:{quiz.id}")])
        rows.append([InlineKeyboardButton(text="◀️ Viktorinalar", callback_data="admin:quizzes")])
        await callback.message.edit_text(
            f"<b>{quiz.title}</b>\nHolati: {quiz.status.value}\n"
            f"Savollar: {quiz.question_count}\nLimit: {quiz.time_limit_seconds}s\n"
            f"Mukofot: {quiz.coin_reward} coin / {quiz.point_reward} ball",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        return

    if action.startswith("quiz_publish:") or action.startswith("quiz_deactivate:"):
        from uuid import UUID
        _, operation, raw_id = action.split(":", 2)
        async with SessionLocal() as db:
            quiz = await db.get(Quiz, UUID(raw_id))
            if quiz:
                quiz.status = QuizStatus.PUBLISHED if operation == "quiz_publish" else QuizStatus.ARCHIVED
                await db.commit()
        await callback.answer("Holat yangilandi", show_alert=True)
        await callback.message.edit_text("Holat yangilandi.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Viktorinalar", callback_data="admin:quizzes")]]))
        return

    if action.startswith("quiz_delete:"):
        from uuid import UUID
        raw_id = action.rsplit(":", 1)[1]
        async with SessionLocal() as db:
            quiz = await db.get(Quiz, UUID(raw_id))
            if quiz:
                await db.delete(quiz)
                await db.commit()
        await callback.answer("Viktorina o‘chirildi", show_alert=True)
        await callback.message.edit_text("Viktorina o‘chirildi.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Viktorinalar", callback_data="admin:quizzes")]]))
        return

    if action == "quiz_create":
        await callback.message.edit_text("Viktorina nomini yuboring:")
        await state.set_state(CreateQuiz.title)
        return

    if action == "questions":
        await callback.message.edit_text(
            "<b>❓ Savollar</b>\nSavol qo‘shish uchun avval viktorina tanlanadi.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="🎯 Viktorina tanlash", callback_data="admin:question_quizzes")
            ], [InlineKeyboardButton(text="◀️ Admin menyusi", callback_data="admin:menu")]]),
        )
        return

    if action == "question_quizzes":
        async with SessionLocal() as db:
            quizzes = (await db.execute(select(Quiz).order_by(Quiz.created_at.desc()).limit(20))).scalars().all()
        rows = [[InlineKeyboardButton(text=quiz.title, callback_data=f"admin:add_question:{quiz.id}")] for quiz in quizzes]
        rows.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="admin:questions")])
        await callback.message.edit_text("Savol qo‘shiladigan viktorinani tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        return

    if action.startswith("add_question:"):
        quiz_id = action.split(":", 1)[1]
        await state.update_data(quiz_id=quiz_id)
        await callback.message.edit_text("Savol matnini yuboring:")
        await state.set_state(AddQuestion.text)
        return

    if action == "users":
        async with SessionLocal() as db:
            users = (await db.execute(select(User).order_by(User.total_points.desc()).limit(10))).scalars().all()
        rows = [[InlineKeyboardButton(text=f"{u.first_name} — {u.total_points} ball", callback_data=f"admin:user:{u.telegram_id}")] for u in users]
        rows.append([InlineKeyboardButton(text="◀️ Admin menyusi", callback_data="admin:menu")])
        await callback.message.edit_text("<b>👥 Eng faol ishtirokchilar</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        return

    if action.startswith("user:"):
        telegram_id = int(action.split(":", 1)[1])
        await state.update_data(target_telegram_id=telegram_id)
        await callback.message.edit_text(
            f"Telegram ID: <code>{telegram_id}</code>\nCoinni qanday o‘zgartirmoqchisiz? Masalan: <b>+100</b> yoki <b>-50</b>",
        )
        await state.set_state(AdjustCoins.amount)
        return

    if action == "teams":
        async with SessionLocal() as db:
            teams = (await db.execute(select(Team).order_by(Team.name))).scalars().all()
        text = "<b>🔴🔵 Jamoalar</b>\n\n" + "\n".join(f"{team.emoji} {team.name}" for team in teams) if teams else "<b>Jamoalar</b>\nHozircha jamoa yo‘q."
        await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="◀️ Admin menyusi", callback_data="admin:menu")
        ]]))
        return

    if action == "leaderboards":
        async with SessionLocal() as db:
            users = (await db.execute(select(User).order_by(User.total_points.desc()).limit(10))).scalars().all()
        text = "<b>🏆 Top 10</b>\n" + "\n".join(f"{i}. {u.first_name} — {u.total_points}" for i, u in enumerate(users, 1))
        await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Admin menyusi", callback_data="admin:menu")]]))
        return

    if action == "broadcast":
        await callback.message.edit_text("📢 Yuboriladigan xabar matnini kiriting:")
        await state.set_state(Broadcast.message)
        return

    labels = {
        "rewards": "🪙 Coin va mukofotlar",
        "duels": "⚔️ Duellar",
        "statistics": "📈 Statistika",
        "settings": "⚙️ Sozlamalar",
        "audit": "📝 Audit log",
        "categories": "📚 Kategoriyalar",
    }
    await callback.message.edit_text(
        f"<b>{labels.get(action, action)}</b>\nDatabasega ulangan operatsion bo‘lim.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Admin menyusi", callback_data="admin:menu")]]),
    )


@router.message(CreateQuiz.title)
async def create_quiz_title(message: Message, state: FSMContext) -> None:
    await state.update_data(title=message.text)
    await message.answer("Savollar sonini yuboring:")
    await state.set_state(CreateQuiz.question_count)


@router.message(CreateQuiz.question_count)
async def create_quiz_count(message: Message, state: FSMContext) -> None:
    try:
        count = int(message.text)
        if count < 1:
            raise ValueError
    except ValueError:
        await message.answer("Butun son kiriting, masalan 10:")
        return
    await state.update_data(question_count=count)
    await message.answer("Vaqt limitini sekundlarda yuboring (masalan 600):")
    await state.set_state(CreateQuiz.time_limit)


@router.message(CreateQuiz.time_limit)
async def create_quiz_time(message: Message, state: FSMContext) -> None:
    try:
        seconds = int(message.text)
        if seconds < 30:
            raise ValueError
    except ValueError:
        await message.answer("30 dan katta sekund qiymatini kiriting:")
        return
    await state.update_data(time_limit=seconds)
    await message.answer("Coin va ball mukofotini `coin ball` formatida yuboring (masalan 50 100):")
    await state.set_state(CreateQuiz.rewards)


@router.message(CreateQuiz.rewards)
async def create_quiz_finish(message: Message, state: FSMContext) -> None:
    try:
        coin, points = map(int, message.text.split())
    except (AttributeError, ValueError):
        await message.answer("Masalan: `50 100` formatida yuboring")
        return
    data = await state.get_data()
    async with SessionLocal() as db:
        quiz = Quiz(
            title=data["title"],
            question_count=data["question_count"],
            time_limit_seconds=data["time_limit"],
            coin_reward=max(coin, 0),
            point_reward=max(points, 0),
            status=QuizStatus.DRAFT,
        )
        db.add(quiz)
        await db.commit()
    await message.answer("✅ Viktorina yaratildi va DRAFT holatida saqlandi.")
    await state.clear()


@router.message(AddQuestion.text)
async def add_question_text(message: Message, state: FSMContext) -> None:
    await state.update_data(text=message.text)
    await message.answer("4 ta variantni har birini yangi qatorda yuboring:")
    await state.set_state(AddQuestion.options)


@router.message(AddQuestion.options)
async def add_question_options(message: Message, state: FSMContext) -> None:
    options = [line.strip() for line in (message.text or "").splitlines() if line.strip()]
    if len(options) < 2:
        await message.answer("Kamida 2 ta variant yuboring.")
        return
    await state.update_data(options=options)
    await message.answer("To‘g‘ri variant raqamini yuboring (1, 2, ...):")
    await state.set_state(AddQuestion.correct)


@router.message(AddQuestion.correct)
async def add_question_finish(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    try:
        correct = int(message.text)
        if correct < 1 or correct > len(data["options"]):
            raise ValueError
    except ValueError:
        await message.answer("Variant raqamini qayta kiriting:")
        return

    from app.db.models.entities import AnswerOption
    from uuid import UUID
    async with SessionLocal() as db:
        question = Question(quiz_id=UUID(data["quiz_id"]), text=data["text"])
        db.add(question)
        await db.flush()
        for index, text in enumerate(data["options"], start=1):
            db.add(AnswerOption(question_id=question.id, text=text, is_correct=index == correct, position=index))
        await db.commit()
    await message.answer("✅ Savol va variantlar saqlandi.")
    await state.clear()


@router.message(AdjustCoins.amount)
async def adjust_coins_amount(message: Message, state: FSMContext) -> None:
    try:
        amount = int(message.text)
    except ValueError:
        await message.answer("Masalan +100 yoki -50 kiriting:")
        return
    await state.update_data(amount=amount)
    await message.answer("Adjustment sababini yuboring:")
    await state.set_state(AdjustCoins.reason)


@router.message(AdjustCoins.reason)
async def adjust_coins_finish(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    async with SessionLocal() as db:
        user = (await db.execute(select(User).where(User.telegram_id == data["target_telegram_id"]))).scalar_one_or_none()
        if user is None:
            await message.answer("Foydalanuvchi topilmadi.")
            await state.clear()
            return
        if user.coins + data["amount"] < 0:
            await message.answer("Coin salbiy bo‘lishi mumkin emas.")
            await state.clear()
            return
        user.coins += data["amount"]
        db.add(CoinTransaction(
            user_id=user.id,
            amount=data["amount"],
            reason=message.text,
            reference_type="admin_adjustment",
        ))
        await db.flush()
        admin = (await db.execute(select(Admin).where(Admin.telegram_id == message.from_user.id))).scalar_one_or_none()
        if admin is not None:
            db.add(AuditLog(admin_id=admin.id, action="adjust_coins", entity_type="user", entity_id=user.id, details=message.text))
        await db.commit()
    await message.answer("✅ Coin balansi yangilandi.")
    await state.clear()


@router.message(Broadcast.message)
async def broadcast_finish(message: Message, state: FSMContext) -> None:
    async with SessionLocal() as db:
        users = (await db.execute(select(User))).scalars().all()
    count = 0
    bot = message.bot
    for user in users:
        try:
            await bot.send_message(user.telegram_id, f"<b>📢 E’lon</b>\n\n{message.text}")
            count += 1
        except Exception:
            continue
    await message.answer(f"Xabar {count} ta faol Telegram chatga yuborildi.")
    await state.clear()
