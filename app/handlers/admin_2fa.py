"""
Move Bot — Admin 2FA (parol himoyasi)
Admin panelga kirishda qo'shimcha parol so'raydi
"""
from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from app.config import settings
from app.database.engine import async_session
from app.database.models import Admin2FASession
from app.utils.helpers import is_admin
from app.utils.states import Admin2FAState

router = Router()

# 24 soatlik sessiya muddati
SESSION_DURATION = timedelta(hours=24)


async def is_verified(user_id: int) -> bool:
    """Admin 2FA tekshiruvi o'tganmi?"""
    async with async_session() as db:
        session = await db.get(Admin2FASession, user_id)
        if not session or not session.is_verified or not session.verified_at:
            return False
        return datetime.utcnow() - session.verified_at < SESSION_DURATION


async def mark_verified(user_id: int):
    """Adminni tasdiqlangan deb belgilash"""
    async with async_session() as db:
        session = await db.get(Admin2FASession, user_id)
        now = datetime.utcnow()
        if not session:
            db.add(Admin2FASession(user_id=user_id, is_verified=True, verified_at=now))
        else:
            session.is_verified = True
            session.verified_at = now
        await db.commit()


@router.message(StateFilter(Admin2FAState.waiting_password))
async def check_2fa_password(message: Message, state: FSMContext):
    """2FA parolni tekshirish"""
    if not await is_admin(message.from_user.id):
        return
    
    if not settings.is_2fa_enabled:
        await state.clear()
        await message.answer("✅ <b>2FA o'chirilgan.</b>")
        return
    
    if (message.text or "").strip() == settings.ADMIN_2FA_PASSWORD:
        await mark_verified(message.from_user.id)
        await state.clear()
        await message.answer(
            "✅ <b>Ruxsat berildi!</b>\n"
            "Boshqaruv paneliga xush kelibsiz.\n"
            "<i>(24 soat davomida parol so'ralmaydi)</i>"
        )
    else:
        await message.answer(
            "❌ <b>Noto'g'ri parol!</b>\n"
            "Qayta urinib ko'ring yoki /cancel bosing."
        )