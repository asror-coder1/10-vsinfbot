from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models.entities import Admin, AdminRole


async def get_admin_role(db: AsyncSession, telegram_id: int) -> str | None:
    if telegram_id in get_settings().super_admin_telegram_ids:
        return "super_admin"
    result = await db.execute(
        select(AdminRole.name)
        .join(Admin, Admin.role_id == AdminRole.id)
        .where(Admin.telegram_id == telegram_id, Admin.is_active == True)
    )
    return result.scalar_one_or_none()


def role_allows(role: str | None, action: str) -> bool:
    if role == "super_admin":
        return True
    if role == "admin":
        if action in {"coin_adjustment", "user_suspend", "broadcast", "delete_quiz", "settings"}:
            return True
    if role == "moderator":
        if action in {"create_quiz", "edit_quiz", "create_question", "edit_question", "view_dashboard", "view_audit"}:
            return True
    return False
