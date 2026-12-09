"""
Move Bot — Asosiy entry point (5-bosqich to'liq)
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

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
    # Admin kengaytmalari (3-bosqich)
    admin_search, admin_edit, admin_block, admin_export,
    admin_top, admin_log, admin_scheduled, admin_referral,
    admin_ads, admin_premium,
    # Admin ilg'or (5-bosqich)
    admin_stats_chart, admin_2fa, admin_import, admin_import_file, channel_import,
    admin_premium_movies,
    # User kengaytmalari (4-bosqich)
    user_search, user_favorites, user_history, user_rating,
    user_notifications, user_profile, user_inline, user_trending,
    # User ilg'or (5-bosqich)
    user_quiz, user_daily,
)

logging.basicConfig(level=logging.INFO)


async def main():
    """Botni ishga tushirish"""
    await init_db()
    
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=DatabaseStorage())
    
    # ============ MIDDLEWARES ============
    # Anti-flood (eng birinchi — spamdan himoya)
    dp.message.middleware(AntiFloodMiddleware())
    
    # Majburiy obuna
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())
    
    # Admin log
    dp.message.middleware(AdminLogMiddleware())
    dp.callback_query.middleware(AdminLogMiddleware())
    
    # Reklama
    dp.message.middleware(AdsMiddleware(every_n_messages=settings.ADS_EVERY_N_MESSAGES))
    
    # ============ ROUTERS ============
    # Admin 2FA (boshqa admin routerlaridan oldin)
    dp.include_router(admin_2fa.router)
    
    # Asosiy admin
    dp.include_router(admin.router)
    dp.include_router(channels.router)
    dp.include_router(movies.router)
    dp.include_router(stats.router)
    dp.include_router(broadcast.router)
    
    # Admin kengaytmalari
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
    
    # Admin ilg'or
    dp.include_router(admin_stats_chart.router)
    dp.include_router(admin_import.router)
    dp.include_router(admin_premium_movies.router)
    dp.include_router(import_router)
    dp.include_router(channel_import.router)
    
    # User kengaytmalari
    dp.include_router(user_search.router)
    dp.include_router(user_favorites.router)
    dp.include_router(user_history.router)
    dp.include_router(user_rating.router)
    dp.include_router(user_notifications.router)
    dp.include_router(user_profile.router)
    dp.include_router(user_trending.router)
    
    # User ilg'or
    dp.include_router(user_quiz.router)
    dp.include_router(user_daily.router)
    
    # Inline (oxirida)
    dp.include_router(user_inline.router)
    
    # Start (eng oxirida — raqamli kodlarni ushlashi uchun)
    dp.include_router(start.router)
    
    # Webhookni o'chirish (polling rejimi uchun)
    await bot.delete_webhook(drop_pending_updates=True)
    
    print("🚀 Bot ishga tushdi!")
    print(f"📊 2FA: {'✅ Yoqilgan' if settings.is_2fa_enabled else '❌ O\'chirilgan'}")
    print(f"🛡 Anti-flood: {settings.ANTIFLOOD_LIMIT} xabar / {settings.ANTIFLOOD_WINDOW} soniya")
    print(f"📢 Reklama: har {settings.ADS_EVERY_N_MESSAGES}-xabarda")
    print(f"🎁 Kunlik mukofot: {settings.DAILY_REWARD_COINS} tanga")
    
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())