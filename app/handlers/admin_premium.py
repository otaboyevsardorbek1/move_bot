"""
Move Bot — Premium foydalanuvchilar
Premium berish va ro'yxat
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import AdminPremium
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_premium")
async def premium_menu(call: CallbackQuery):
    """Premium foydalanuvchilar ro'yxati"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        users = await repo.get_premium_users(db)
    
    text = f"<b>💎 Premium foydalanuvchilar:</b> {len(users)} ta\n\n"
    for u in users[:10]:
        text += f"• <code>{u.id}</code> — {u.first_name or 'user'} (gacha: {u.premium_until.strftime('%d.%m.%Y') if u.premium_until else 'lanjutg'})\n"
    
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Premium berish", callback_data="prem_add")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")],
    ]))
    await call.answer()


@router.callback_query(F.data == "prem_add")
async def prem_add(call: CallbackQuery, state: FSMContext):
    """Premium berishni boshlash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminPremium.waiting_id)
    await call.message.answer("🆔 Foydalanuvchi ID sini kiriting:")
    await call.answer()


@router.message(StateFilter(AdminPremium.waiting_id))
async def prem_id(message: Message, state: FSMContext):
    """ID kiritish"""
    if not await is_admin(message.from_user.id):
        return
    if not (message.text or "").strip().isdigit():
        await message.answer("❌ Faqat raqam.")
        return
    await state.update_data(prem_uid=int((message.text or "").strip()))
    await state.set_state(AdminPremium.waiting_days)
    await message.answer("📅 Necha kun premium berilsin?")


@router.message(StateFilter(AdminPremium.waiting_days))
async def prem_days(message: Message, state: FSMContext):
    """Kunlar kiritish va premium berish"""
    if not await is_admin(message.from_user.id):
        return
    if not (message.text or "").strip().isdigit():
        await message.answer("❌ Faqat raqam.")
        return
    data = await state.get_data()
    days = int((message.text or "").strip())
    
    async with async_session() as db:
        ok = await repo.set_premium(db, data["prem_uid"], days)
        if ok:
            await repo.log_admin_action(
                db, message.from_user.id, "give_premium",
                target=str(data["prem_uid"]), details=f"{days} kun"
            )
    
    await state.clear()
    await message.answer("✅ Premium berildi!")