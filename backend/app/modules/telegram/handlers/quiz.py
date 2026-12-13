from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select

from app.db.session import SessionLocal
from app.db.models.entities import AnswerOption, Question, QuizSession
from app.modules.quizzes.service import complete_quiz, list_published_quizzes, start_quiz, submit_answer
from app.modules.users.service import get_user_by_telegram_id

router = Router(name="quiz")


def options_keyboard(session_id, question_id, options: list[AnswerOption]) -> InlineKeyboardMarkup:
    letters = ["A", "B", "C", "D", "E", "F"]
    rows = []
    ordered = sorted(options, key=lambda item: item.position)
    for index, option in enumerate(ordered):
        label = f"{letters[index] if index < len(letters) else index + 1}. {option.text}"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"answer:{session_id}:{question_id}:{option.id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_question(callback: CallbackQuery, session_id, question: Question) -> None:
    async with SessionLocal() as db:
        result = await db.execute(select(AnswerOption).where(AnswerOption.question_id == question.id).order_by(AnswerOption.position))
        options = list(result.scalars().all())
    await callback.message.edit_text(
        f"<b>Savol</b>\n\n{question.text}",
        reply_markup=options_keyboard(session_id, question.id, options),
    )


@router.callback_query(F.data == "quiz:list")
async def quiz_list(callback: CallbackQuery) -> None:
    async with SessionLocal() as db:
        quizzes = await list_published_quizzes(db)
    if not quizzes:
        await callback.answer("Faol viktorina yo‘q", show_alert=True)
        await callback.message.edit_text("Hozirda faol viktorina yo‘q.")
        return
    await callback.answer()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🎯 {quiz.title}", callback_data=f"quiz:start:{quiz.id}")]
        for quiz in quizzes
    ])
    await callback.message.edit_text("<b>Faol viktorinalar</b>", reply_markup=keyboard)


@router.callback_query(F.data.startswith("quiz:start:"))
async def quiz_start(callback: CallbackQuery) -> None:
    quiz_id = callback.data.split(":", 2)[2]
    async with SessionLocal() as db:
        user = await get_user_by_telegram_id(db, callback.from_user.id)
        if user is None:
            await callback.answer("Avval /start buyrug‘ini yuboring", show_alert=True)
            return
        from uuid import UUID
        quiz_session, questions = await start_quiz(db, UUID(quiz_id), user.id)
        await db.commit()
        session_id = quiz_session.id

    if not questions:
        await callback.answer("Viktorinada savol yo‘q", show_alert=True)
        return
    await callback.answer()
    await callback.message.edit_text(
        f"<b>{len(questions)} ta savol</b>\nJavobni inline tugmalar orqali tanlang.",
    )
    await send_question(callback, session_id, questions[0])


@router.callback_query(F.data.startswith("answer:"))
async def answer(callback: CallbackQuery) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Noto‘g‘ri javob", show_alert=True)
        return
    from uuid import UUID
    session_id, question_id, option_id = map(UUID, parts[1:])

    async with SessionLocal() as db:
        try:
            is_correct, points = await submit_answer(db, session_id, question_id, option_id)
            await db.commit()
        except ValueError as exc:
            await db.rollback()
            await callback.answer(str(exc), show_alert=True)
            return

        quiz_session = await db.get(QuizSession, session_id)
        selected_ids = [UUID(value) for value in (quiz_session.question_ids or [])]
        answered = await db.execute(
            select(Question)
            .where(Question.id.in_(selected_ids))
            .order_by(Question.position)
        )
        questions = list(answered.scalars().all())

        answered_ids = set()
        from sqlalchemy import select as sa_select
        from app.db.models.entities import QuizAnswer
        result = await db.execute(sa_select(QuizAnswer.question_id).where(QuizAnswer.session_id == session_id))
        answered_ids = set(result.scalars().all())

    await callback.answer("✅ To‘g‘ri!" if is_correct else "❌ Noto‘g‘ri", show_alert=True)
    remaining = [question for question in questions if question.id not in answered_ids]
    if remaining:
        await send_question(callback, session_id, remaining[0])
        return

    async with SessionLocal() as db:
        try:
            completed, quiz = await complete_quiz(db, session_id)
            await db.commit()
        except ValueError as exc:
            await db.rollback()
            await callback.message.edit_text(f"Viktorina yakunlanmadi: {exc}")
            return
    await callback.message.edit_text(
        f"<b>Viktorina yakunlandi</b>\n\n"
        f"Ball: {completed.score}\n"
        f"Coin: {completed.coins_earned}\n"
        f"Mukofot qoidasi: {quiz.coin_reward} coin"
    )
