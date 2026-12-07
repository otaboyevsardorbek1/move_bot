"""
Move Bot — Anti-flood middleware
Spam yuborayotgan foydalanuvchilarni to'xtatadi
"""
import time
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import Message

from app.config import settings
from app.database.engine import async_session
from app.database.models import FloodRecord
from app.utils.helpers import is_admin


class AntiFloodMiddleware(BaseMiddleware):
    """Har N soniyada M ta xabardan ko'p yuborsa — to'xtatadi"""
    
    def __init__(self, limit: int = None, window: int = None):
        self.limit = limit or settings.ANTIFLOOD_LIMIT
        self.window = window or settings.ANTIFLOOD_WINDOW
    
    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ):
        if not isinstance(event, Message) or not event.from_user or event.from_user.is_bot:
            return await handler(event, data)
        
        # Adminlar uchun flood tekshiruvi yo'q
        if await is_admin(event.from_user.id):
            return await handler(event, data)
        
        uid = event.from_user.id
        now = time.time()
        
        async with async_session() as db:
            record = await db.get(FloodRecord, uid)
            
            if not record:
                db.add(FloodRecord(user_id=uid, message_count=1))
                await db.commit()
                return await handler(event, data)
            
            # Vaqt oynasi o'tgan bo'lsa — reset
            last_reset_ts = record.last_reset.timestamp() if record.last_reset else 0
            if now - last_reset_ts > self.window:
                record.message_count = 1
                record.last_reset = record.last_reset  # SQLAlchemy uchun
                # last_reset ni yangilash
                from datetime import datetime
                record.last_reset = datetime.utcnow()
                await db.commit()
                return await handler(event, data)
            
            # Limitdan oshib ketdi
            record.message_count += 1
            await db.commit()
            
            if record.message_count > self.limit:
                try:
                    await event.answer(
                        "⚠️ <b>Spam taqiqlangan!</b>\n"
                        "<i>Iltimos, sekinroq yuboring.</i>"
                    )
                except Exception as e:
                    # Log silently - user may have blocked the bot
                    pass
                return  # Handler chaqirilmaydi
        
        return await handler(event, data)