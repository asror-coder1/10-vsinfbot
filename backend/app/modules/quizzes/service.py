from datetime import datetime, timedelta, timezone
from random import sample

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entities import (
    AnswerOption,
    Question,
    Quiz,
    QuizAnswer,
    QuizSession,
    QuizStatus,
    SessionStatus,
    User,
)


async def list_published_quizzes(session: AsyncSession) -> list[Quiz]:
    now = datetime.now(timezone.utc)
    result = await session.execute(
        select(Quiz)
        .where(Quiz.status == QuizStatus.PUBLISHED)
        .where((Quiz.start_at.is_(None)) | (Quiz.start_at <= now))
        .where((Quiz.end_at.is_(None)) | (Quiz.end_at >= now))
        .order_by(Quiz.created_at.desc())
    )
    return list(result.scalars().all())


async def start_quiz(session: AsyncSession, quiz_id, user_id) -> tuple[QuizSession, list[Question]]:
    quiz = await session.get(Quiz, quiz_id)
    if quiz is None or quiz.status != QuizStatus.PUBLISHED:
        raise ValueError("Viktorina mavjud emas yoki faol emas")

    user = await session.get(User, user_id)
    if user is None:
        raise ValueError("Foydalanuvchi topilmadi")

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=quiz.time_limit_seconds)
    quiz_session = QuizSession(
        quiz_id=quiz.id,
        user_id=user.id,
        status=SessionStatus.IN_PROGRESS,
        expires_at=expires_at,
    )
    session.add(quiz_session)
    await session.flush()

    result = await session.execute(select(Question).where(Question.quiz_id == quiz.id).order_by(Question.position))
    questions = list(result.scalars().all())
    if quiz.question_count > 0:
        questions = sample(questions, k=min(quiz.question_count, len(questions)))
    quiz_session.question_ids = [str(question.id) for question in questions]
    await session.flush()
    return quiz_session, questions


async def submit_answer(
    session: AsyncSession,
    quiz_session_id,
    question_id,
    option_id,
) -> tuple[bool, int]:
    quiz_session = await session.get(QuizSession, quiz_session_id)
    if quiz_session is None:
        raise ValueError("Sessiya topilmadi")
    if quiz_session.status != SessionStatus.IN_PROGRESS:
        raise ValueError("Sessiya allaqachon yakunlangan")
    if quiz_session.expires_at <= datetime.now(timezone.utc):
        quiz_session.status = SessionStatus.EXPIRED
        await session.flush()
        raise ValueError("Sessiya muddati tugagan")

    option = await session.get(AnswerOption, option_id)
    if option is None or option.question_id != question_id:
        raise ValueError("Noto‘g‘ri javob varianti")

    result = await session.execute(
        select(QuizAnswer).where(
            QuizAnswer.session_id == quiz_session_id,
            QuizAnswer.question_id == question_id,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise ValueError("Bu savol uchun javob allaqachon qabul qilingan")

    is_correct = option.is_correct
    points = 10 if is_correct else 0
    answer = QuizAnswer(
        session_id=quiz_session_id,
        question_id=question_id,
        option_id=option_id,
        is_correct=is_correct,
        points=points,
    )
    session.add(answer)
    if is_correct:
        quiz_session.score += points

    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise ValueError("Javob takrorlanmasligi uchun qayta qabul qilinmadi") from exc
    return is_correct, points


async def complete_quiz(session: AsyncSession, quiz_session_id) -> tuple[QuizSession, Quiz]:
    quiz_session = await session.get(QuizSession, quiz_session_id)
    if quiz_session is None:
        raise ValueError("Sessiya topilmadi")
    quiz = await session.get(Quiz, quiz_session.quiz_id)
    if quiz is None:
        raise ValueError("Viktorina topilmadi")

    if quiz_session.status == SessionStatus.COMPLETED:
        return quiz_session, quiz
    if quiz_session.expires_at <= datetime.now(timezone.utc):
        quiz_session.status = SessionStatus.EXPIRED
        await session.flush()
        raise ValueError("Sessiya muddati tugagan")

    quiz_session.status = SessionStatus.COMPLETED
    quiz_session.completed_at = datetime.now(timezone.utc)

    user = await session.get(User, quiz_session.user_id)
    if user is None:
        raise ValueError("Foydalanuvchi topilmadi")

    result = await session.execute(select(QuizAnswer).where(QuizAnswer.session_id == quiz_session.id))
    answers = list(result.scalars().all())
    user.completed_quizzes += 1
    user.correct_answers += sum(answer.is_correct for answer in answers)
    user.total_answers += len(answers)
    user.total_points += quiz_session.score

    if quiz.point_reward:
        user.total_points += quiz.point_reward
    if quiz.coin_reward:
        user.coins += quiz.coin_reward
        quiz_session.coins_earned = quiz.coin_reward

    from sqlalchemy import select as sa_select
    from app.db.models.entities import DailyParticipation, TeamMember, TeamScore
    if quiz.is_daily:
        from datetime import date as date_type
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo("Asia/Tashkent")).date()
        existing = await session.scalar(
            sa_select(DailyParticipation).where(
                DailyParticipation.user_id == user.id,
                DailyParticipation.participation_date == today,
            )
        )
        if existing is None:
            session.add(DailyParticipation(
                user_id=user.id,
                participation_date=today,
                quiz_id=quiz.id,
                session_id=quiz_session.id,
            ))

    membership = await session.scalar(sa_select(TeamMember).where(TeamMember.user_id == user.id))
    if membership:
        team_score = await session.scalar(
            sa_select(TeamScore).where(
                TeamScore.team_id == membership.team_id,
                TeamScore.period == "all_time",
            )
        )
        if team_score is None:
            team_score = TeamScore(
                team_id=membership.team_id,
                period="all_time",
                period_start=datetime.now(ZoneInfo("Asia/Tashkent")).date(),
                points=0,
            )
            session.add(team_score)
        team_score.points += quiz_session.score

    await session.flush()
    return quiz_session, quiz
