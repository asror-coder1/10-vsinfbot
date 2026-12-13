from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entities import CoinTransaction, QuizSession, User


async def apply_session_rewards(session: AsyncSession, quiz_session: QuizSession, coin_reward: int) -> None:
    result = await session.get(User, quiz_session.user_id)
    if result is None:
        raise ValueError("Session user not found")
    result.total_points += quiz_session.score
    result.completed_quizzes += 1
    result.correct_answers += sum(1 for answer in getattr(quiz_session, "_answers", []) if answer.is_correct)
    if coin_reward:
        result.coins += coin_reward
        quiz_session.coins_earned = coin_reward
        session.add(CoinTransaction(
            user_id=result.id,
            amount=coin_reward,
            reason="Quiz completion reward",
            reference_type="quiz_session",
            reference_id=quiz_session.id,
        ))
