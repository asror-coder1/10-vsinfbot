from aiogram import Bot, Dispatcher

from app.core.config import get_settings
from app.modules.telegram.handlers.common import router
from app.modules.telegram.handlers.quiz import router as quiz_router
from app.modules.telegram.handlers.admin import router as admin_router

_dispatcher: Dispatcher | None = None


def create_dispatcher() -> Dispatcher:
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = Dispatcher()
        _dispatcher.include_router(router)
        _dispatcher.include_router(quiz_router)
        _dispatcher.include_router(admin_router)
    return _dispatcher


def create_bot() -> Bot:
    settings = get_settings()
    if settings.telegram_bot_token is None:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    return Bot(token=settings.telegram_bot_token.get_secret_value())
