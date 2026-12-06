"""
Move Bot — Webhookni Telegram'da ro'yxatdan o'tkazish
"""
import asyncio
import logging
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import settings

logging.basicConfig(level=logging.INFO)


async def main():
    """Webhookni o'rnatish"""
    if not settings.WEBHOOK_URL:
        print("❌ WEBHOOK_URL .env da ko'rsatilmagan!")
        return
    
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    
    try:
        # Eski webhookni o'chirish
        await bot.delete_webhook(drop_pending_updates=True)
        print("🗑️ Eski webhook o'chirildi")
        
        # Yangi webhookni o'rnatish
        ok = await bot.set_webhook(
            url=settings.WEBHOOK_URL,
            secret_token=settings.WEBHOOK_SECRET if settings.WEBHOOK_SECRET else None,
            drop_pending_updates=True,
            allowed_updates=[
                "message",
                "edited_message",
                "callback_query",
                "my_chat_member",
                "chat_member",
                "chat_join_request",
                "inline_query",
            ],
        )
        
        if ok:
            print(f"✅ Webhook muvaffaqiyatli o'rnatildi!")
            print(f"🔗 URL: {settings.WEBHOOK_URL}")
        else:
            print("❌ Webhook o'rnatishda xatolik!")
        
        # Webhook ma'lumotlarini ko'rish
        info = await bot.get_webhook_info()
        print(f"\n📊 Webhook ma'lumotlari:")
        print(f"   URL: {info.url}")
        print(f"   Pending updates: {info.pending_update_count}")
        print(f"   Last error: {info.last_error_message or 'yo\'q'}")
        
    except Exception as e:
        print(f"❌ Xatolik: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())