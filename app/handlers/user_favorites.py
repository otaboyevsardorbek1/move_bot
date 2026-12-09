"""
Move Bot — Sevimlilar
N+1 query o'rniga JOIN bilan tezlashtirilgan.
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest

from sqlalchemy import select

from app.database.engine import async_session
from app.database import repository as repo
from app.database.models import Favorite, Movie, WatchHistory

router = Router()


async def safe_edit(call: CallbackQuery, text: str, reply_markup=None):
    try:
        await call.message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest:
        await call.message.answer(text, reply_markup=reply_markup)


@router.callback_query(F.data.startswith("fav_add|"))
async def fav_add(call: CallbackQuery):
    """Sevimlilarga qo'shish"""
    movie_id = int(call.data.split("|")[1])
    async with async_session() as db:
        ok = await repo.add_favorite(db, call.from_user.id, movie_id)
    await call.answer(
        "❤️ Sevimlilarga qo'shildi!" if ok else "⚠️ Allaqachon sevimlilarda bor."
    )


@router.callback_query(F.data.startswith("fav_remove|"))
async def fav_remove(call: CallbackQuery):
    """Sevimlilardan olib tashlash"""
    movie_id = int(call.data.split("|")[1])
    async with async_session() as db:
        await repo.remove_favorite(db, call.from_user.id, movie_id)
    await my_favorites(call)


@router.callback_query(F.data == "my_favorites")
async def my_favorites(call: CallbackQuery):
    """Sevimlilar ro'yxatini ko'rish — OPTIMALLASHTIRILGAN"""
    # ✅ BIR MARTA so'rov — barcha kinolarni birdaniga olamiz
    async with async_session() as db:
        result = await db.execute(
            select(Favorite, Movie)
            .join(Movie, Favorite.movie_id == Movie.id)
            .where(Favorite.user_id == call.from_user.id)
            .order_by(Favorite.added_at.desc())
            .limit(20)
        )
        rows_data = result.all()

    # Tarixdan ko'rilgan kinolarni olish (🔥 belgisi uchun)
    async with async_session() as db:
        history = await repo.get_user_history(db, call.from_user.id, limit=50)
        watched_ids = {h.movie_id for h in history}

    if not rows_data:
        safe_edit(
            call,
            "❌ Sevimlilar ro'yxati bo'sh.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Menyu", callback_data="user_menu")]
                ]
            ),
        )
        await call.answer()
        return

    rows = []
    for fav, movie in rows_data:
        is_watched = movie.id in watched_ids
        icon = "🔥" if is_watched else "🎬"
        title = movie.title[:28] + ("..." if len(movie.title) > 28 else "")
        
        rows.append([
            InlineKeyboardButton(
                text=f"{icon} {title}",
                callback_data=f"get_movie|{movie.id}"
            ),
            InlineKeyboardButton(text="❌", callback_data=f"fav_remove|{movie.id}"),
        ])

    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])

    safe_edit(
        call,
        f"<b>❤️ Sevimlilar:</b> {len(rows_data)} ta",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await call.answer()