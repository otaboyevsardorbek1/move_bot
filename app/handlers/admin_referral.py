"""
Move Bot — Referral tizimi
Top referrerlar va havola
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select, desc

from app.database.engine import async_session
from app.database.models import User
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_referral")
async def referral_menu(call: CallbackQuery):
    """Referral statistikalar"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        r = await db.execute(
            select(User).where(User.referral_count > 0).order_by(desc(User.referral_count)).limit(10)
        )
        top = r.scalars().all()
    
    text = "<b>🎁 Referral top 10:</b>\n\n"
    if not top:
        text += "❌ Hali taklif qiluvchilar yo'q."
    else:
        for i, u in enumerate(top, 1):
            name = u.first_name or "user"
            text += f"{i}. {name} — <b>{u.referral_count}</b> ta\n"
    
    me = await call.bot.get_me()
    text += f"\n<b>Sizning havolangiz:</b>\n<code>https://t.me/{me.username}?start=ref_{call.from_user.id}</code>"
    
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")]
    ]))
    await call.answer()