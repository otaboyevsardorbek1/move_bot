"""
Move Bot — User kino qidiruv
Nom/janr/yil bo'yicha qidirish
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import UserSearch
from app.utils.helpers import send_movie_by_id

router = Router()


@router.callback_query(F.data == "user_search")
async def search_start(call: CallbackQuery, state: FSMContext):
    """Kino qidiruvni boshlash"""
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🔍 <b>Kino qidirish:</b>\n\n"
        "Kino nomini yozing:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🏷️ Janr", callback_data="search_genre"),
                InlineKeyboardButton(text="📅 Yil", callback_data="search_year"),
            ],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="user_cancel")],
        ])
    )
    await call.answer()


@router.message(StateFilter(UserSearch.waiting_query))
async def search_query(message: Message, state: FSMContext):
    """Qidiruv so'rovini bajarish"""
    query = (message.text or "").strip()
    async with async_session() as db:
        movies = await repo.search_movies(db, query, limit=10)
    
    if not movies:
        await message.answer("❌ Hech narsa topilmadi.")
        await state.clear()
        return
    
    rows = []
    for m in movies:
        rows.append([InlineKeyboardButton(
            text=f"🎬 {m.title[:40]}",
            callback_data=f"get_movie|{m.id}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
    
    await message.answer(
        f"🔍 <b>Topildi: {len(movies)} ta</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await state.clear()


@router.callback_query(F.data == "search_genre")
async def search_by_genre(call: CallbackQuery, state: FSMContext):
    """Janr bo'yicha qidiruv"""
    await state.update_data(search_mode="genre")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🏷️ <b>Janr nomini kiriting:</b>\n"
        "<i>action, drama, comedy, horror, thriller</i>"
    )
    await call.answer()


@router.callback_query(F.data == "search_year")
async def search_by_year(call: CallbackQuery, state: FSMContext):
    """Yil bo'yicha qidiruv"""
    await state.update_data(search_mode="year")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer("📅 <b>Yilni kiriting:</b>\n<i>Masalan: 2025</i>")
    await call.answer()


@router.callback_query(F.data.startswith("get_movie|"))
async def get_movie(call: CallbackQuery):
    """Kinoni ko'rish"""
    movie_id = int(call.data.split("|")[1])
    await send_movie_by_id(call.bot, call.message.chat.id, movie_id)
    
    async with async_session() as db:
        await repo.increment_movie_views(db, movie_id)
        await repo.add_to_history(db, call.from_user.id, movie_id)
    
    await call.answer()


@router.callback_query(F.data == "user_cancel")
async def cancel(call: CallbackQuery, state: FSMContext):
    """Bekor qilish"""
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer()