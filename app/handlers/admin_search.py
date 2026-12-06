"""
Move Bot — Admin kino qidiruv
Nom/ID/tavsif bo'yicha kino topish
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import AdminSearch
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_search")
async def search_start(call: CallbackQuery, state: FSMContext):
    """Kino qidiruvni boshlash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminSearch.waiting_query)
    await call.message.answer(
        "🔍 <b>Kino qidirish:</b>\n\n"
        "Kino nomini, ID sini yoki tavsifidan so'zni yuboring:",
    )
    await call.answer()


@router.message(StateFilter(AdminSearch.waiting_query))
async def search_query(message: Message, state: FSMContext):
    """Qidiruv so'rovini bajarish"""
    if not await is_admin(message.from_user.id):
        return
    query = (message.text or "").strip()
    async with async_session() as db:
        movies = await repo.search_movies(db, query, limit=10)
    
    if not movies:
        await message.answer("❌ Hech narsa topilmadi.")
        await state.clear()
        return
    
    text = f"🔍 <b>Topildi: {len(movies)} ta</b>\n\n"
    rows = []
    for m in movies:
        text += f"• <code>{m.id}</code> — {m.title}"
        if m.year:
            text += f" ({m.year})"
        text += "\n"
        rows.append([InlineKeyboardButton(
            text=f"📝 {m.title[:30]}",
            callback_data=f"admin_edit|{m.id}"
        )])
    rows.append([InlineKeyboardButton(text="❌ Yopish", callback_data="admin_cancel")])
    
    await message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await state.clear()


@router.callback_query(F.data == "admin_cancel")
async def cancel(call: CallbackQuery, state: FSMContext):
    """Bekor qilish"""
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer()