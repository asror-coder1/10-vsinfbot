from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from app.core.config import get_settings
from app.modules.telegram.keyboards.menu import admin_menu, student_menu
from app.db.session import SessionLocal
from app.modules.users.service import upsert_telegram_user, get_user_by_telegram_id

router = Router(name="common")


def is_authorized_admin(telegram_id: int) -> bool:
    settings = get_settings()
    return telegram_id in settings.super_admin_telegram_ids


@router.message(CommandStart())
async def start(message: Message) -> None:
    first_name = message.from_user.first_name if message.from_user else "Ishtirokchi"
    async with SessionLocal() as db:
        await upsert_telegram_user(
            db,
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
            message.from_user.last_name,
        )
        await db.commit()
    await message.answer(
        f"Assalomu alaykum, {first_name}!\n\n"
        "<b>Bilimdon Arena</b>ga xush kelibsiz."
        "\nPastdagi menyu orqali viktorina va reytinglarga kiring.",
        reply_markup=student_menu(),
    )


@router.message(F.text == "🎯 Viktorina boshlash")
async def quiz_entry(message: Message) -> None:
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    await message.answer(
        "<b>Faol viktorinalar</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="🎯 Viktorinalarni ko‘rish", callback_data="quiz:list")
        ]]),
    )


@router.message(F.text == "📅 Kunlik viktorina")
async def daily_quiz(message: Message) -> None:
    from sqlalchemy import select
    from app.db.models.entities import Quiz, QuizStatus, DailyParticipation
    from datetime import datetime
    from zoneinfo import ZoneInfo
    async with SessionLocal() as db:
        user = await get_user_by_telegram_id(db, message.from_user.id)
        quiz = (await db.execute(select(Quiz).where(Quiz.is_daily == True, Quiz.status == QuizStatus.PUBLISHED).order_by(Quiz.created_at.desc()))).scalars().first()
        if user and quiz:
            participation_date = datetime.now(ZoneInfo("Asia/Tashkent")).date()
            participated = await db.scalar(select(DailyParticipation).where(DailyParticipation.user_id == user.id, DailyParticipation.participation_date == participation_date))
        else:
            participated = None
    if quiz is None:
        await message.answer("Bugungi kunlik viktorina hali e’lon qilinmagan.")
    elif participated:
        await message.answer("Bugungi kunlik viktorinada ishtirok qilgansiz. Ertaga yana ko‘ring.")
    else:
        await message.answer("<b>📅 Kunlik viktorina</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎯 Boshlash", callback_data=f"quiz:start:{quiz.id}")]]))


@router.message(F.text == "🏆 Reyting")
async def leaderboard(message: Message) -> None:
    from sqlalchemy import select
    from app.db.models.entities import User
    async with SessionLocal() as db:
        users = (await db.execute(select(User).order_by(User.total_points.desc()).limit(10))).scalars().all()
        await get_user_by_telegram_id(db, message.from_user.id)
    lines = [f"{index}. {user.first_name} — {user.total_points} ball" for index, user in enumerate(users, 1)]
    await message.answer("<b>🏆 Umumiy Top 10</b>\n\n" + ("\n".join(lines) if lines else "Hozircha natija yo‘q."))


@router.message(F.text == "👥 Jamoalar")
async def teams(message: Message) -> None:
    from sqlalchemy import select
    from app.db.models.entities import Team
    async with SessionLocal() as db:
        team_rows = (await db.execute(select(Team).where(Team.is_active == True).order_by(Team.name))).scalars().all()
    if not team_rows:
        await message.answer("Jamoalar administrator tomonidan yaratilmagan.")
        return
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{team.emoji} {team.name}", callback_data=f"team:join:{team.id}")]
        for team in team_rows
    ])
    await message.answer("<b>Jamoani tanlang</b>", reply_markup=keyboard)


@router.message(F.text == "⚔️ Duel")
async def duel(message: Message) -> None:
    from sqlalchemy import select
    from app.db.models.entities import User
    async with SessionLocal() as db:
        users = (await db.execute(select(User).where(User.telegram_id != message.from_user.id).order_by(User.total_points.desc()).limit(10))).scalars().all()
    if not users:
        await message.answer("Hozircha raqib sifatida cho‘qish mumkin bo‘lgan ishtirokchi yo‘q.")
        return
    await message.answer(
        "<b>⚔️ Duel raqibini tanlang</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{user.first_name} — {user.total_points}", callback_data=f"duel:challenge:{user.telegram_id}")]
            for user in users
        ]),
    )


@router.message(F.text == "🪙 Coin do‘koni")
async def shop(message: Message) -> None:
    await message.answer("Coin do‘koni tayyorlanmoqda.")


@router.message(F.text == "👤 Mening profilim")
async def profile(message: Message) -> None:
    async with SessionLocal() as db:
        user = await get_user_by_telegram_id(db, message.from_user.id)
    if user is None:
        await message.answer("Avval /start buyrug‘ini yuboring.")
        return
    accuracy = round(user.correct_answers * 100 / user.total_answers, 1) if user.total_answers else 0
    await message.answer(
        f"<b>👤 Mening profilim</b>\n\n"
        f"Nomi: {user.first_name} {user.last_name or ''}\n"
        f"Username: @{user.username or 'yo\'q'}\n"
        f"🏆 Ball: {user.total_points}\n"
        f"🪙 Coin: {user.coins}\n"
        f"🎯 Viktorinalar: {user.completed_quizzes}\n"
        f"✅ Aniqlik: {accuracy}%"
    )


@router.message(F.text == "📊 Statistikam")
async def statistics(message: Message) -> None:
    async with SessionLocal() as db:
        user = await get_user_by_telegram_id(db, message.from_user.id)
    if user is None:
        await message.answer("Avval /start buyrug‘ini yuboring.")
        return
    await message.answer(
        "<b>📊 Statistika</b>\n\n"
        f"Yakunlangan viktorinalar: {user.completed_quizzes}\n"
        f"To‘g‘ri javoblar: {user.correct_answers}\n"
        f"Jami ball: {user.total_points}\n"
        f"Jami coin: {user.coins}"
    )


@router.message(F.text == "❓ Yordam")
async def help_text(message: Message) -> None:
    await message.answer(
        "<b>Yordam</b>\n\n"
        "🎯 Viktorina boshlash — faol viktorinalardan birini tanlash\n"
        "📅 Kunlik viktorina — kunlik challenge\n"
        "🏆 Reyting — eng yaxshi ishtirokchilar\n"
        "⚔️ Duel — boshqa o‘yinchi bilan bellashish"
    )


@router.callback_query(F.data.startswith("duel:challenge:"))
async def challenge_player(callback: CallbackQuery) -> None:
    from sqlalchemy import select
    from app.db.models.entities import Duel, DuelParticipant, DuelStatus, Quiz, QuizStatus
    opponent_telegram_id = int(callback.data.split(":", 2)[2])
    async with SessionLocal() as db:
        challenger = await get_user_by_telegram_id(db, callback.from_user.id)
        opponent = await get_user_by_telegram_id(db, opponent_telegram_id)
        quiz = (await db.execute(select(Quiz).where(Quiz.status == QuizStatus.PUBLISHED).order_by(Quiz.created_at.desc()))).scalars().first()
        if challenger is None or opponent is None or quiz is None:
            await callback.answer("Duel uchun viktorina yoki ishtirokchi topilmadi", show_alert=True)
            return
        duel = Duel(quiz_id=quiz.id, challenger_id=challenger.id, opponent_id=opponent.id, status=DuelStatus.PENDING)
        db.add(duel)
        await db.flush()
        db.add(DuelParticipant(duel_id=duel.id, user_id=challenger.id))
        db.add(DuelParticipant(duel_id=duel.id, user_id=opponent.id))
        await db.commit()
    await callback.answer("Duel so‘rovi yaratildi", show_alert=True)
    await callback.message.edit_text(
        f"<b>⚔️ Duel yaratildi</b>\nRaqib: {opponent.first_name}\nHolat: Kutilmoqda",
    )


@router.callback_query(F.data.startswith("team:join:"))
async def join_team(callback: CallbackQuery) -> None:
    from sqlalchemy import select, delete
    from app.db.models.entities import Team, TeamMember
    team_id = callback.data.split(":", 2)[2]
    from uuid import UUID
    async with SessionLocal() as db:
        user = await get_user_by_telegram_id(db, callback.from_user.id)
        team = await db.get(Team, UUID(team_id))
        if user is None or team is None:
            await callback.answer("Jamoa yoki foydalanuvchi topilmadi", show_alert=True)
            return
        await db.execute(delete(TeamMember).where(TeamMember.user_id == user.id))
        db.add(TeamMember(team_id=team.id, user_id=user.id))
        await db.commit()
    await callback.answer(f"{team.emoji} {team.name} jamoasiga qo‘shildingiz", show_alert=True)


@router.message(Command("admin"))
async def open_admin(message: Message) -> None:
    user_id = message.from_user.id if message.from_user else 0
    async with SessionLocal() as db:
        from app.modules.admin.authorization import get_admin_role
        role = await get_admin_role(db, user_id)
    if role is None:
        await message.answer("⛔ Bu bo‘lim uchun administrator ruxsati kerak.")
        return
    await message.answer("<b>Administrator menyusi</b>", reply_markup=admin_menu())
