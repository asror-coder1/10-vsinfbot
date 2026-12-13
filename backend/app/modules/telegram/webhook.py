from fastapi import APIRouter, Header, HTTPException, Request, status
from aiogram.types import Update

from app.core.config import get_settings

router = APIRouter(prefix="/telegram", tags=["telegram"])


@router.post("/webhook")
async def telegram_webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(default=None)):
    settings = get_settings()
    if settings.telegram_webhook_secret is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Webhook is not configured")

    expected = settings.telegram_webhook_secret.get_secret_value()
    if not x_telegram_bot_api_secret_token or x_telegram_bot_api_secret_token != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook secret")

    payload = await request.json()
    update = Update.model_validate(payload)
    dispatcher = request.app.state.telegram_dispatcher
    bot = request.app.state.telegram_bot
    await dispatcher.feed_update(bot, update)
    return {"ok": True}
