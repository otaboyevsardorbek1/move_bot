"""
Move Bot — Mahalliy test uchun Polling rejimi
Bu fayl faqat local development yoki VPS da test qilish uchun mo'ljallangan.
cPanel uchun passenger_wsgi.py ishlatiladi.
"""
import asyncio
import logging
import sys
from pathlib import Path

# Loyiha root papkasini sys.path ga qo'shish (Import xatoliklarini oldini olish uchun)
BASE_DIR = Path(__file__).parent.resolve()
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Sozlamalar va Database
from app.config import settings
from app.database.engine import init_db, close_db
from app.database.fsm_storage import DatabaseStorage

# Middlewares
from app.middlewares.subscription import SubscriptionMiddleware
from app.middlewares.logging import AdminLogMiddleware
from app.middlewares.ads import AdsMiddleware
from app.middlewares.antiflood import AntiFloodMiddleware

# Handlers (Barcha modullar)
from app.handlers import (
    start, admin, channels, movies, stats, broadcast,
    admin_search, admin_edit, admin_block, admin_export,
    admin_top, admin_log, admin_scheduled, admin_referral,
    admin_ads, admin_premium, admin_stats_chart, admin_2fa, admin_import,
    user_search, user_favorites, user_history, user_rating,
    user_notifications, user_profile, user_inline, user_trending,
    user_quiz, user_daily,
)

# Logging sozlamalari
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


async def main():
    """Asosiy bot funksiyasi"""
    logger.info("🚀 Move Bot ishga tushmoqda (Polling rejimi)...")

    # 1. Ma'lumotlar bazasini ishga tushirish
    try:
        await init_db()
        logger.info("✅ Ma'lumotlar bazasi muvaffaqiyatli ulandi.")
    except Exception as e:
        logger.error(f"❌ Bazani ishga tushirishda xatolik: {e}")
        return

    # 2. Bot va Dispatcher yaratish
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=DatabaseStorage())

    # 3. Webhookni o'chirish (Polling ishlashi uchun JUDA MUHIM!)
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("🗑️ Eski webhook o'chirildi. Polling uchun tayyor.")
    except Exception as e:
        logger.warning(f"⚠️ Webhookni o'chirishda ogohlantirish: {e}")

    # 4. Middlewares ni ulash
    # AntiFlood eng birinchi tekshirilishi kerak
    dp.message.middleware(AntiFloodMiddleware(limit=settings.ANTIFLOOD_LIMIT, window=settings.ANTIFLOOD_WINDOW))
    
    # Majburiy obuna
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())
    
    # Admin log
    dp.message.middleware(AdminLogMiddleware())
    dp.callback_query.middleware(AdminLogMiddleware())
    
    # Reklama
    dp.message.middleware(AdsMiddleware(every_n_messages=settings.ADS_EVERY_N_MESSAGES))

    # 5. Routerlarni ulash (TARTIB JUDA MUHIM!)
    
    # Admin 2FA eng birinchi tekshirilishi kerak (boshqa admin handlerlardan oldin)
    dp.include_router(admin_2fa.router)

    # Asosiy modullar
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
    dp.include_router(admin_stats_chart.router)
    dp.include_router(admin_import.router)

    # User kengaytmalari
    dp.include_router(user_search.router)
    dp.include_router(user_favorites.router)
    dp.include_router(user_history.router)
    dp.include_router(user_rating.router)
    dp.include_router(user_notifications.router)
    dp.include_router(user_profile.router)
    dp.include_router(user_trending.router)
    dp.include_router(user_quiz.router)
    dp.include_router(user_daily.router)

    # Inline va Start (Start router HAR DOIM eng oxirida bo'lishi shart, 
    # chunki u barcha raqamli xabarlarni ushlaydi)
    dp.include_router(user_inline.router)
    dp.include_router(start.router)

    logger.info("✅ Barcha routerlar va middlewares muvaffaqiyatli ulandi.")
    logger.info(f"👑 Owner ID: {settings.OWNER_ID}")
    logger.info(f"🛡 2FA holati: {'✅ Yoqilgan' if settings.is_2fa_enabled else '❌ O\'chirilgan'}")
    logger.info(f"🛡 Anti-flood: {settings.ANTIFLOOD_LIMIT} xabar / {settings.ANTIFLOOD_WINDOW} soniya")
    logger.info("⏳ Bot xabarlarni kutmoqda... (To'xtatish uchun Ctrl+C bosing)")

    # 6. Polling ni boshlash
    try:
        await dp.start_polling(bot)
    except asyncio.CancelledError:
        logger.info("🛑 Bot to'xtatish buyrug'i olindi.")
    except Exception as e:
        logger.error(f"❌ Polling jarayonida kutilmagan xatolik: {e}")
    finally:
        logger.info("🔌 Bot session va database yopilmoqda...")
        await bot.session.close()
        await close_db()
        logger.info("✅ Bot to'liq va xavfsiz to'xtatildi.")


if __name__ == "__main__":
    # Windows tizimida asyncio xatoliklarini (ProactorEventLoop) oldini olish
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n👋 Dastur foydalanuvchi tomonidan to'xtatildi.")