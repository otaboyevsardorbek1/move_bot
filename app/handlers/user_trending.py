"""
Move Bot — Trending, yangilar, tasodifiy kino
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo

router = Router()


@router.callback_query(F.data == "user_trending")
async def trending(call: CallbackQuery):
    """Trending kinolar"""
    async with async_session() as db:
        movies = await repo.get_trending_movies(db, days=7, limit=10)
    
    if not movies:
        await call.message.edit_text("❌ Hozircha trending yo'q.")
        await call.answer()
        return
    
    me = await call.bot.get_me()
    rows = []
    for m in movies:
        rows.append([InlineKeyboardButton(
            text=f"🔥 {m.title[:30]} ({m.views} 👁️)",
            url=f"https://t.me/{me.username}?start={m.id}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
    
    await call.message.edit_text(
        "<b>🔥 Trending kinolar:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()


@router.callback_query(F.data == "user_new")
async def new_movies(call: CallbackQuery):
    """Yangi kinolar"""
    async with async_session() as db:
        movies = await repo.get_new_movies(db, days=7, limit=10)
    
    if not movies:
        await call.message.edit_text("❌ Yangi kinolar yo'q.")
        await call.answer()
        return
    
    me = await call.bot.get_me()
    rows = []
    for m in movies:
        rows.append([InlineKeyboardButton(
            text=f"🆕 {m.title[:30]}",
            url=f"https://t.me/{me.username}?start={m.id}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
    
    await call.message.edit_text(
        "<b>🆕 Yangi kinolar:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()


@router.callback_query(F.data == "user_random")
async def random_movie(call: CallbackQuery):
    """Tasodifiy kino"""
    async with async_session() as db:
        movie = await repo.get_random_movie(db)
    
    if not movie:
        await call.message.edit_text("❌ Kino bazasi bo'sh.")
        await call.answer()
        return
    
    me = await call.bot.get_me()
    await call.message.edit_text(
        f"🎲 <b>Tasodifiy kino:</b>\n\n🎬 {movie.title}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Ko'rish", url=f"https://t.me/{me.username}?start={movie.id}")],
            [InlineKeyboardButton(text="🔄 Boshqa", callback_data="user_random")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")],
        ])
    )
    await call.answer()