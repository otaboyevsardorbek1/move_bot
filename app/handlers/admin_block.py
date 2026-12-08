"""
Move Bot — Foydalanuvchi blok/unblok
Vaqtinchalik yoki doimiy bloklash
"""
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.database.crud.users import search_users_by_code
from app.utils.states import AdminBlock
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_block_menu")
async def block_menu(call: CallbackQuery):
    """Moderatsiya paneli"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        total = await repo.count_users(db)
        blocked = await repo.count_blocked(db)
    
    await call.message.edit_text(
        f"<b>🛡 Moderatsiya paneli</b>\n\n"
        f"👥 Jami foydalanuvchilar: <b>{total}</b>\n"
        f"🚫 Bloklanganlar: <b>{blocked}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🚫 Bloklash", callback_data="block_user"),
                InlineKeyboardButton(text="✅ Unblock", callback_data="unblock_user"),
            ],
            [InlineKeyboardButton(text="🔍 Qidiruv", callback_data="search_user")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")],
        ])
    )
    await call.answer()


@router.callback_query(F.data == "block_user")
async def block_start(call: CallbackQuery, state: FSMContext):
    """Bloklashni boshlash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminBlock.waiting_id)
    await state.update_data(action="block")
    await call.message.answer("🚫 Bloklanadigan foydalanuvchi ID sini kiriting:")
    await call.answer()


@router.callback_query(F.data == "unblock_user")
async def unblock_start(call: CallbackQuery, state: FSMContext):
    """Unblock qilishni boshlash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminBlock.waiting_id)
    await state.update_data(action="unblock")
    await call.message.answer("✅ Unblock qilinadigan foydalanuvchi ID sini kiriting:")
    await call.answer()


@router.callback_query(F.data == "search_user")
async def search_user_start(call: CallbackQuery, state: FSMContext):
    """Foydalanuvchi qidiruv"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminBlock.waiting_id)
    await state.update_data(action="search")
    await call.message.answer("🔍 Foydalanuvchi ID, username yoki ismini kiriting:")
    await call.answer()


@router.message(StateFilter(AdminBlock.waiting_id))
async def block_id(message: Message, state: FSMContext):
    """ID kiritish"""
    if not await is_admin(message.from_user.id):
        return
    
    data = await state.get_data()
    action = data.get("action", "block")
    text = (message.text or "").strip()
    
    # Qidiruv rejimi
    if action == "search":
        async with async_session() as db:
            users = await repo.search_users_by_code(db, text, limit=10)
        if not users:
            await message.answer("❌ Code yordamida foydalanuvchi topilmadi.")
            await state.clear()
            return
        
        result = "🔍 <b>Topildi:</b>\n\n"
        for u in users:
            status = "🚫" if u.is_blocked else "✅"
            result += f"{status} <code>{u.id}</code> — {u.first_name or '—'} (@{u.username or 'yo\'q'})\n"
        await message.answer(result)
        await state.clear()
        return
    
    # Unblock rejimi
    if action == "unblock":
        if not text.isdigit():
            await message.answer("❌ Faqat raqamli ID kiriting.")
            return
        uid = int(text)
        async with async_session() as db:
            await repo.unblock_user(db, uid)
            await repo.log_admin_action(
                db, message.from_user.id, "unblock_user",
                target=str(uid)
            )
        await state.clear()
        await message.answer(f"✅ <code>{uid}</code> blokdan chiqarildi!")
        return
    
    # Blok rejimi
    if not text.isdigit():
        await message.answer("❌ Faqat raqamli ID kiriting.")
        return
    uid = int(text)
    await state.update_data(block_uid=uid)
    await state.set_state(AdminBlock.waiting_reason)
    await message.answer(
        f"📝 <code>{uid}</code> uchun blok sababini yozing (yoki '—' deb o'tkazib yuboring):"
    )


@router.message(StateFilter(AdminBlock.waiting_reason))
async def block_reason(message: Message, state: FSMContext):
    """Sabab kiritish"""
    if not await is_admin(message.from_user.id):
        return
    reason = None if (message.text or "").strip() in {"-", ""} else (message.text or "").strip()
    await state.update_data(block_reason=reason)
    await state.set_state(AdminBlock.waiting_duration)
    await message.answer(
        "⏰ Blok muddatini kiriting:\n"
        "• <code>1h</code> — 1 soat\n"
        "• <code>1d</code> — 1 kun\n"
        "• <code>7d</code> — 1 hafta\n"
        "• <code>perm</code> — doimiy"
    )


@router.message(StateFilter(AdminBlock.waiting_duration))
async def block_duration(message: Message, state: FSMContext):
    """Muddat kiritish va bloklash"""
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    uid = data["block_uid"]
    reason = data.get("block_reason")
    text = (message.text or "").strip().lower()
    
    until = None
    if text == "perm":
        until = None
    elif text.endswith("h") and text[:-1].isdigit():
        until = datetime.utcnow() + timedelta(hours=int(text[:-1]))
    elif text.endswith("d") and text[:-1].isdigit():
        until = datetime.utcnow() + timedelta(days=int(text[:-1]))
    else:
        await message.answer("❌ Noto'g'ri format. Qayta urinib ko'ring.")
        return
    
    async with async_session() as db:
        await repo.block_user(db, uid, reason=reason, until=until)
        await repo.log_admin_action(
            db, message.from_user.id, "block_user",
            target=str(uid), details=f"reason={reason}, until={until}"
        )
    
    await state.clear()
    await message.answer(f"✅ <code>{uid}</code> bloklandi!")