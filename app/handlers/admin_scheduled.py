"""
Move Bot — Kechiktirilgan broadcast
Vaqt belgilab xabar yuborish
"""
from datetime import datetime
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import AdminScheduled
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_scheduled")
async def scheduled_menu(call: CallbackQuery):
    """Rejalashtirilgan xabarlar menyusi"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        scheduled = await repo.list_scheduled_broadcasts(db)
    
    text = "<b>⏰ Rejalashtirilgan xabarlar:</b>\n\n"
    if not scheduled:
        text += "❌ Hech narsa rejalashtirilmagan."
    else:
        for sb in scheduled[:10]:
            status = "✅" if sb.sent else "⏳"
            text += f"{status} {sb.scheduled_at.strftime('%d.%m.%Y %H:%M')}\n"
    
    text += "\n\n<b>Yangi qo'shish uchun vaqtni yuboring:</b>\n"
    text += "Format: <code>2026-12-07 10:00</code>"
    
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Qo'shish", callback_data="sched_add")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")],
    ]))
    await call.answer()


@router.callback_query(F.data == "sched_add")
async def sched_add(call: CallbackQuery, state: FSMContext):
    """Yangi rejalashtirish boshlash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminScheduled.waiting_time)
    await call.message.answer("⏰ Qachon yuborilsin?\nFormat: <code>2026-12-07 10:00</code>")
    await call.answer()


@router.message(StateFilter(AdminScheduled.waiting_time))
async def sched_time(message: Message, state: FSMContext):
    """Vaqtni qabul qilish"""
    if not await is_admin(message.from_user.id):
        return
    try:
        scheduled_at = datetime.strptime((message.text or "").strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        await message.answer("❌ Noto'g'ri format. Namuna: 2026-12-07 10:00")
        return
    
    await state.update_data(scheduled_at=scheduled_at.isoformat())
    await state.set_state(AdminScheduled.waiting_content)
    await message.answer("📝 Endi yuboriladigan xabarni yuboring:")


@router.message(StateFilter(AdminScheduled.waiting_content))
async def sched_content(message: Message, state: FSMContext):
    """Xabarni qabul qilish va saqlash"""
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    scheduled_at = data["scheduled_at"]
    # scheduled_at might be str or datetime - ensure it's datetime
    if isinstance(scheduled_at, str):
        scheduled_at = datetime.fromisoformat(scheduled_at)
    
    content = {
        "type": "text",
        "text": message.text or message.caption or "",
        "chat_id": message.chat.id,
        "message_id": message.message_id,
    }
    
    async with async_session() as db:
        await repo.add_scheduled_broadcast(db, message.from_user.id, str(content), scheduled_at)
        await repo.log_admin_action(
            db, message.from_user.id, "schedule_broadcast",
            details=f"at={scheduled_at}"
        )
    
    await state.clear()
    await message.answer(f"✅ Xabar {scheduled_at.strftime('%d.%m.%Y %H:%M')} ga rejalashtirildi!")