"""
Move Bot — Reklama middleware
Har N-xabarda 1 marta reklama ko'rsatadi (premium emas bo'lsa)
"""
import random
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo


class AdsMiddleware(BaseMiddleware):
    """Har 5 ta xabarda 1 marta reklama ko'rsatadi (premium emas bo'lsa)"""
    
    def __init__(self, every_n_messages: int = 5):
        self.every_n = every_n_messages
    
    async def __call__(
        self,
        handler: Callable[[Any, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ):
        result = await handler(event, data)
        
        if not isinstance(event, Message) or not event.from_user:
            return result
        
        try:
            # Premium foydalanuvchi bo'lsa — reklama yo'q
            async with async_session() as db:
                if await repo.check_premium(db, event.from_user.id):
                    return result
                
                ads = await repo.get_active_ads(db)
            
            if not ads:
                return result
            
            # Har N-xabarda reklama (user_id % N == 0)
            if event.from_user.id % self.every_n != 0:
                return result
            
            ad = random.choice(ads)
            kb = None
            if ad.url:
                kb = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔗 Batafsil", url=ad.url)]
                ])
            
            if ad.photo_file_id:
                await event.answer_photo(
                    photo=ad.photo_file_id,
                    caption=f"<b>📢 Reklama:</b>\n{ad.text}",
                    reply_markup=kb,
                )
            else:
                await event.answer(
                    f"<b>📢 Reklama:</b>\n{ad.text}",
                    reply_markup=kb,
                )
        except Exception:
            # Reklama xatosi - boshqa xabarlarni to'xtatmaslik uchun
            pass
        
        return result