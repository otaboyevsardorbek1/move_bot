"""
Move Bot — Admin log ko'rish
Kim, qachon, nima qildi (audit)
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_logs")
async def logs_view(call: CallbackQuery):
    """Admin loglarini ko'rish"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        logs = await repo.get_admin_logs(db, limit=20)
    
    if not logs:
        text = "❌ Hali hech qanday harakat qayd etilmagan."
    else:
        text = "<b>📝 So'nggi admin harakatlari:</b>\n\n"
        for log in logs:
            text += f"👤 <code>{log.admin_id}</code>\n"
            text += f"🔹 {log.action}"
            if log.target:
                text += f" → {log.target}"
            if log.details:
                text += f"\n   <i>{log.details[:80]}</i>"
            text += f"\n   🕐 {log.created_at.strftime('%d.%m %H:%M')}\n\n"
    
    await call.message.edit_text(
        text[:4000],
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Yangilash", callback_data="admin_logs")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")],
        ])
    )
    await call.answer()