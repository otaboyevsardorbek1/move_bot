"""
Move Bot — Ko'rish tarihi
JOIN bilan tezlashtirilgan.
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest

from sqlalchemy import select

from app.database.engine import async_session
from app.database import repository as repo
from app.database.models import WatchHistory, Movie

router = Router()


async def safe_edit(call: CallbackQuery, text: str, reply_markup=None):
    try:
        await call.message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest:
        await call.message.answer(text, reply_markup=reply_markup)


@router.callback_query(F.data == "my_history")
async def my_history(call: CallbackQuery):
    """Ko'rish tarixini ko'rish — JOIN bilan tezlashtirilgan"""
    async with async_session() as db:
        result = await db.execute(
            select(WatchHistory, Movie)
            .join(Movie, WatchHistory.movie_id == Movie.id)
            .where(WatchHistory.user_id == call.from_user.id)
            .order_by(WatchHistory.watched_at.desc())
            .limit(50)
        )
        rows_data = result.all()

    if not rows_data:
        safe_edit(
            call,
            "❌ Tarix bo'sh.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Menyu", callback_data="user_menu")]
                ]
            ),
        )
        await call.answer()
        return

    rows = []
    seen = set()

    for history, movie in rows_data:
        if movie.id in seen:
            continue
        seen.add(movie.id)

        rows.append([
            InlineKeyboardButton(
                text=f"🎬 {movie.title[:35]}",
                callback_data=f"get_movie|{movie.id}",
            )
        ])

        if len(rows) >= 20:
            break

    rows.append([InlineKeyboardButton(text="🔙 Menyu", callback_data="user_menu")])

    safe_edit(
        call,
        "<b>📖 Ko'rish tarixi:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await call.answer()