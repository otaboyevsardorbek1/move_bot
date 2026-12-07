"""
Move Bot — Majburiy obuna middleware
Foydalanuvchi kanallarga obuna bo'lmagan bo'lsa, handler chaqirilmaydi
"""
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup
from app.config import settings
from app.database.models import User
from app.utils.helpers import (
    ensure_user,
    is_admin,
    get_setting,
    get_missing_channels,
)


class SubscriptionMiddleware(BaseMiddleware):
    """Majburiy obuna tekshiruvi"""
    
    async def __call__(
        self,
        handler: Callable[[Any, dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: dict[str, Any],
    ):
        tg_user = data.get("event_from_user")
        bot: Bot = data["bot"]
        
        # Foydalanuvchini bazada yaratish/yangilash
        user, created = await ensure_user(tg_user)
        if not user:
            return await handler(event, data)
        
        # Bloklangan foydalanuvchi
        if user.is_blocked:
            return
        
        # Yangi foydalanuvchi — ownerga xabar
        if created and tg_user.id != settings.OWNER_ID:
            try:
                username = f"@{tg_user.username}" if tg_user.username else "yo'q"
                await bot.send_message(
                    settings.OWNER_ID,
                    f"<b>👤 Yangi obunachi qo'shildi!</b>\n"
                    f"👤 Ism: {tg_user.full_name}\n"
                    f"🆔 ID: <code>{tg_user.id}</code>\n"
                    f"🔗 Telegram: {username}",
                    reply_markup=InlineKeyboardMarkup(
                        inline_keyboard=[
                            [
                                InlineKeyboardButton(
                                    text="👀 Ko'rish",
                                    url=f"tg://user?id={tg_user.id}",
                                )
                            ]
                        ]
                    ) if tg_user.id else None,
                )
            except Exception as e:
                # Subscription oqibatlari - xabarga javob bermaslik
                pass
        
        # Admin bo'lsa — to'g'ridan-to'g'ri o'tkazish
        admin = await is_admin(tg_user.id)
        
        # Bot holati tekshiruvi
        bot_status = await get_setting("bot_enabled", "on")
        if bot_status == "off" and not admin:
            txt = (
                "⛔️ <b>Bot vaqtinchalik o'chirilgan!</b>\n"
                "<i>Botda ta'mirlash ishlari olib borilayotgan bo'lishi mumkin.</i>"
            )
            if isinstance(event, CallbackQuery):
                await event.answer(txt, show_alert=True)
            else:
                await event.answer(txt)
            return
        
        if admin:
            return await handler(event, data)
        
        # "checksuv" callback — tekshirish tugmasi
        if isinstance(event, CallbackQuery) and event.data == "checksuv":
            return await handler(event, data)
        
        # Guruh chatlari uchun tekshirmaymiz
        if isinstance(event, Message) and event.chat.type != "private":
            return await handler(event, data)
        
        # Majburiy kanallarni tekshirish
        missing, kb = await get_missing_channels(bot, tg_user.id)
        if missing:
            if isinstance(event, Message):
                # /start {movie_id} bo'lsa, keyinroq yuborish uchun saqlash
                text = event.text or ""
                if text.startswith("/start "):
                    arg = text.split(maxsplit=1)[1].strip()
                    if arg.isdigit() and data.get("state"):
                        await data["state"].update_data(pending_movie_id=int(arg))
                
                await event.answer(
                    "⚠️ <b>Botdan foydalanish uchun majburiy kanallarga obuna bo'ling!</b>",
                    reply_markup=kb,
                )
            else:
                await event.answer(
                    "⚠️ Kinoni olish uchun kanallarga obuna bo'ling!",
                    show_alert=True,
                )
            return
        
        return await handler(event, data)