"""
Move Bot — Admin log middleware
Admin harakatlarini avtomatik log qiladi
"""
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.helpers import is_admin


class AdminLogMiddleware(BaseMiddleware):
    """Admin harakatlarini log qiladi"""
    
    async def __call__(
        self,
        handler: Callable[[Any, dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: dict[str, Any],
    ):
        result = await handler(event, data)
        try:
            if isinstance(event, Message) and event.text:
                user_id = event.from_user.id
                if await is_admin(user_id):
                    async with async_session() as db:
                        await repo.log_admin_action(
                            db, user_id, "message",
                            target=None, details=event.text[:200]
                        )
            elif isinstance(event, CallbackQuery):
                user_id = event.from_user.id
                if await is_admin(user_id):
                    async with async_session() as db:
                        await repo.log_admin_action(
                            db, user_id, "callback",
                            target=None, details=event.data[:200] if event.data else ""
                        )
        except Exception as e:
            # Admin log xatosi - o`ziga xos logging kerak
            pass
        return result