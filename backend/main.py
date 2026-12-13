from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import get_settings
from app.modules.telegram.bot import create_bot, create_dispatcher
from app.modules.telegram.webhook import router as telegram_router
from app.db.session import SessionLocal

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    dispatcher = create_dispatcher()
    app.state.telegram_dispatcher = dispatcher
    app.state.telegram_bot = None
    try:
        app.state.telegram_bot = create_bot()
    except RuntimeError:
        pass
    yield
    if app.state.telegram_bot is not None:
        await app.state.telegram_bot.session.close()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.include_router(telegram_router, prefix=settings.api_v1_prefix)


@app.get("/health/live", tags=["health"])
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
async def readiness() -> dict[str, object]:
    bot_configured = settings.telegram_bot_token is not None
    webhook_configured = settings.telegram_webhook_secret is not None
    database_configured = bool(settings.database_url)
    database_connected = False

    if database_configured and SessionLocal is not None:
        try:
            async with SessionLocal() as db:
                await db.execute(text("SELECT 1"))
            database_connected = True
        except Exception:
            database_connected = False

    ready = bot_configured and webhook_configured and database_connected
    return {
        "status": "ready" if ready else "degraded",
        "database": "ok" if database_connected else "unavailable",
        "telegram_bot_configured": bot_configured,
        "telegram_webhook_configured": webhook_configured,
    }
