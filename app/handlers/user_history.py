"""
Move Bot — Ko'rish tarixi
Foydalanuvchi qaysi kinolarni ko'rgani
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo

router = Router()


@router.callback_query(F.data == "my_history")
async def my_history(call: CallbackQuery):
    """Ko'rish tarixini ko'rish"""
    async with async_session() as db:
        history = await repo.get_user_history(db, call.from_user.id, limit=20)
    
    if not history:
        await call.message.edit_text(
            "❌ Tarix bo'sh.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")]
            ])
        )
        await call.answer()
        return
    
    rows = []
    seen = set()
    for h in history:
        if h.movie_id in seen:
            continue
        seen.add(h.movie_id)
        async with async_session() as db:
            movie = await repo.get_movie(db, h.movie_id)
        if movie:
            rows.append([InlineKeyboardButton(
                text=f"🎬 {movie.title[:30]}",
                callback_data=f"get_movie|{movie.id}"
            )])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
    
    await call.message.edit_text(
        f"<b>📖 Ko'rish tarixi:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()