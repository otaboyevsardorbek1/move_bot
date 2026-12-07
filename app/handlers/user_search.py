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


# Janr tugmalari klaviatürasi (qidiruv uchun)
search_genre_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🎬 Action", callback_data="genre_action")],
    [InlineKeyboardButton(text="🎭 Drama", callback_data="genre_drama")],
    [InlineKeyboardButton(text="😄 Comedy", callback_data="genre_comedy")],
    [InlineKeyboardButton(text="😱 Horror", callback_data="genre_horror")],
    [InlineKeyboardButton(text="🔮 Thriller", callback_data="genre_thriller")],
    [InlineKeyboardButton(text="📽️ Sci-Fi", callback_data="genre_sci_fi")],
    [InlineKeyboardButton(text="🎨 Animation", callback_data="genre_animation")],
    [InlineKeyboardButton(text="📺 Documentary", callback_data="genre_documentary")],
    [InlineKeyboardButton(text="🆔 Barcha janrlar", callback_data="genre_all")],
    [InlineKeyboardButton(text="◀️ Orqaga", callback_data="user_search")],
])


@router.callback_query(F.data == "search_genre")
async def search_by_genre(call: CallbackQuery, state: FSMContext):
    """Janr bo'yicha qidiruv"""
    await state.update_data(search_mode="genre")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🏷️ <b>Qaysi janrlar orq qidirilsin?</b>\n"
        "Quyidagilaridan birni yoki baurchildagi belgilanay tanglingiz mumkin:",
        reply_markup=search_genre_kb,
    )
    await call.answer()


@router.callback_query(F.data.startswith("genre_"), StateFilter(UserSearch.waiting_query))
async def search_by_genre_button(call: CallbackQuery, state: FSMContext):
    """Janr tugmasi bosilganda - kinolarni janr bo'yicha qidirish"""
    genre_map = {
        "genre_action": "action",
        "genre_drama": "drama",
        "genre_comedy": "comedy",
        "genre_horror": "horror",
        "genre_thriller": "thriller",
        "genre_sci_fi": "sci-fi",
        "genre_animation": "animation",
        "genre_documentary": "documentary",
        "genre_all": None,  # Barcha janrlar
    }
    
    data = call.data
    genre = genre_map.get(data)
    
    async with async_session() as db:
        if genre == "barcha" or genre is None:
            # Barcha janrlar - boshqalarla qidirish mumkin, lekin uchun bo'lim bilan
            movies = await repo.search_movies(db, "", limit=10)  # Bo'sh qidirish - barcha kinolar
        else:
            movies = await repo.get_movies_by_genre(db, genre, limit=10)
    
    if not movies:
        await call.message.answer("❌ Bu janrga o'xshay kinolar topilmadi.")
        await state.clear()
        await call.answer()
        return
    
    rows = []
    for m in movies:
        rows.append([InlineKeyboardButton(
            text=f"🎬 {m.title[:30]}",
            callback_data=f"get_movie|{m.id}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
    
    await call.message.answer(
        f"🔍 <b>{len(movies)} ta kino topildi:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await state.clear()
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