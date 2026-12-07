"""
Move Bot — Inline rejim
Boshqa chatlarda kino qidirish va rasimli natijalar
"""
from typing import cast, Sequence
from aiogram import Router, F
from aiogram.types import (
    InlineQuery, InlineQueryResultArticle, InlineQueryResultPhoto,
    InlineQueryResultUnion, InputTextMessageContent,
    InlineKeyboardMarkup, InlineKeyboardButton
)

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import UserSearch

router = Router()


async def _get_user_watched_movie_ids(user_id: int, limit: int = 10) -> set[int]:
    """Foydalanuvchi tarihsiz ko'rgan kinolar ID-setini olish"""
    async with async_session() as db:
        history = await repo.get_user_history(db, user_id, limit=limit)
    return {h.movie_id for h in history}


@router.inline_query()
async def inline_search(inline_query: InlineQuery):
    """Inline qidiruv va rasimli natijalar"""
    query = inline_query.query.strip()
    
    if not query:
        await inline_query.answer([
            InlineQueryResultArticle(
                id="help",
                title="🔍 Kino qidirish",
                description="Kino nomini yozing...",
                input_message_content=InputTextMessageContent(
                    message_text="🔍 Botga kino nomini yuboring!"
                ),
            )
        ], cache_time=1)
        return
    
    async with async_session() as db:
        movies = await repo.search_movies(db, query, limit=20)
    
    # Foydalanuvchi Tarixini olish (recently watched)
    user_id = inline_query.from_user.id
    watched_ids = await _get_user_watched_movie_ids(user_id, limit=20)
    
    results: list[InlineQueryResultUnion] = []
    me = await inline_query.bot.get_me()  # type: ignore
    
    for m in movies:
        desc = m.description[:80] if m.description else "Ma'lumot yo'q"
        # Poster rasm ko'rsatish — agar bazada rasm bo'lsa Photo, bo'lsa Article
        is_watched = m.id in watched_ids
        watch_indicator = "🔥 " if is_watched else ""
        
        if m.poster_file_id:
            results.append(InlineQueryResultPhoto(
                id=str(m.id),
                photo_file_id=m.poster_file_id,
                photo_url="",
                thumbnail_url="",
                title=m.title,
                description=f"{m.year or ''} • {m.genre or ''}",
                caption=f"🎬 <b>{m.title}</b>\n{desc}",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(
                        text="▶️ Ko'rish",
                        url=f"https://t.me/{me.username}?start={m.id}"
                    )]
                ]),
            ))
        else:
            results.append(InlineQueryResultArticle(
                id=str(m.id),
                title=m.title,
                description=f"{m.year or ''} • {desc}",
                input_message_content=InputTextMessageContent(
                    message_text=f"🎬 <b>{m.title}</b>\n{desc}\n\nhttps://t.me/{me.username}?start={m.id}",
                    parse_mode="HTML"
                ),
            ))
    
    await inline_query.answer(results, cache_time=5)