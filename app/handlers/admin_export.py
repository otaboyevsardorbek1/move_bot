"""
Move Bot — CSV eksport
Barcha yoki bloklangan foydalanuvchilarni CSV faylga yuklab olish
"""
import csv
import io
from datetime import datetime
from aiogram import Router, F
from aiogram.types import CallbackQuery, BufferedInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select

from app.database.engine import async_session
from app.database.models import User
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_export")
async def export_menu(call: CallbackQuery):
    """Eksport menyusi"""
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text(
        "<b>💾 Eksport formatini tanlang:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📄 CSV (barcha)", callback_data="export_csv_all")],
            [InlineKeyboardButton(text="🚫 CSV (bloklangan)", callback_data="export_csv_blocked")],
            [InlineKeyboardButton(text="💎 CSV (premium)", callback_data="export_csv_premium")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")],
        ])
    )
    await call.answer()


@router.callback_query(F.data.startswith("export_csv_"))
async def export_csv(call: CallbackQuery):
    """CSV eksport qilish"""
    if not await is_admin(call.from_user.id):
        return
    await call.answer("⏳ Yuklanmoqda...")
    
    mode = call.data.replace("export_csv_", "")
    
    async with async_session() as db:
        q = select(User)
        if mode == "blocked":
            q = q.where(User.is_blocked == True)
        elif mode == "premium":
            q = q.where(User.is_premium_bot == True)
        r = await db.execute(q.order_by(User.joined_at))
        users = r.scalars().all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Username", "Ism", "Familiya", "Til",
        "Premium", "Bloklangan", "Qo'shilgan", "Oxirgi faollik"
    ])
    for u in users:
        writer.writerow([
            u.id, u.username or "", u.first_name or "", u.last_name or "",
            u.language, "✅" if u.is_premium_bot else "❌",
            "✅" if u.is_blocked else "❌",
            u.joined_at.strftime("%Y-%m-%d %H:%M") if u.joined_at else "",
            u.last_activity.strftime("%Y-%m-%d %H:%M") if u.last_activity else "",
        ])
    output.seek(0)
    
    filename = f"users_{mode}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    file = BufferedInputFile(output.getvalue().encode("utf-8"), filename=filename)
    await call.message.answer_document(
        document=file,
        caption=f"📄 Jami: {len(users)} ta foydalanuvchi"
    )