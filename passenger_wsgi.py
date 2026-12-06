"""
Move Bot — cPanel Passenger entrypoint
Webhook rejimida ishlaydi.
"""
import asyncio
import sys
import os
from pathlib import Path

# Loyiha papkasini sys.path ga qo'shish
BASE_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(BASE_DIR))

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from app.config import settings
from app.database.engine import init_db
from app.database.fsm_storage import DatabaseStorage

# Middlewares
from app.middlewares.subscription import SubscriptionMiddleware
from app.middlewares.logging import AdminLogMiddleware
from app.middlewares.ads import AdsMiddleware
from app.middlewares.antiflood import AntiFloodMiddleware

# Handlers
from app.handlers import (
    start, admin, channels, movies, stats, broadcast,
    admin_search, admin_edit, admin_block, admin_export,
    admin_top, admin_log, admin_scheduled, admin_referral,
    admin_ads, admin_premium,
    admin_stats_chart, admin_2fa, admin_import,
    user_search, user_favorites, user_history, user_rating,
    user_notifications, user_profile, user_inline, user_trending,
    user_quiz, user_daily,
)


# Global bot va dispatcher (Passenger uchun singleton)
bot = Bot(
    token=settings.BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher(storage=DatabaseStorage())

# Middlewares
dp.message.middleware(AntiFloodMiddleware())
dp.message.middleware(SubscriptionMiddleware())
dp.callback_query.middleware(SubscriptionMiddleware())
dp.message.middleware(AdminLogMiddleware())
dp.callback_query.middleware(AdminLogMiddleware())
dp.message.middleware(AdsMiddleware(every_n_messages=settings.ADS_EVERY_N_MESSAGES))

# Routerlar
dp.include_router(admin_2fa.router)
dp.include_router(admin.router)
dp.include_router(channels.router)
dp.include_router(movies.router)
dp.include_router(stats.router)
dp.include_router(broadcast.router)

dp.include_router(admin_search.router)
dp.include_router(admin_edit.router)
dp.include_router(admin_block.router)
dp.include_router(admin_export.router)
dp.include_router(admin_top.router)
dp.include_router(admin_log.router)
dp.include_router(admin_scheduled.router)
dp.include_router(admin_referral.router)
dp.include_router(admin_ads.router)
dp.include_router(admin_premium.router)
dp.include_router(admin_stats_chart.router)
dp.include_router(admin_import.router)

dp.include_router(user_search.router)
dp.include_router(user_favorites.router)
dp.include_router(user_history.router)
dp.include_router(user_rating.router)
dp.include_router(user_notifications.router)
dp.include_router(user_profile.router)
dp.include_router(user_trending.router)
dp.include_router(user_quiz.router)
dp.include_router(user_daily.router)

dp.include_router(user_inline.router)
dp.include_router(start.router)


async def on_startup():
    """Server ishga tushganda"""
    await init_db()
    print(f"✅ Bot tayyor! Webhook: {settings.WEBHOOK_URL}")


async def on_shutdown():
    """Server to'xtaganda"""
    await bot.session.close()


def create_app() -> web.Application:
    """aiohttp web ilovasini yaratish"""
    app = web.Application()
    
    # Webhook handler
    webhook_requests_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=settings.WEBHOOK_SECRET if settings.WEBHOOK_SECRET else None,
    )
    webhook_requests_handler.register(app, path="/bot/webhook")
    
    # Startup/Shutdown
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    
    # Health check
    async def health_check(request):
        return web.Response(text="OK")
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    
    setup_application(app, dp, bot=bot)
    return app


# Passenger uchun WSGI application
application = create_app()


# Mahalliy test uchun
if __name__ == "__main__":
    web.run_app(application, host="0.0.0.0", port=8000)