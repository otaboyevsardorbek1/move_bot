"""
Move Bot — Inline rejim
Boshqa chatlarda kino qidirish
"""
from aiogram import Router, F
from aiogram.types import (
    InlineQuery, InlineQueryResultArticle, InputTextMessageContent,
    InlineQueryResultPhoto, InlineKeyboardMarkup, InlineKeyboardButton
)

from app.database.engine import async_session
from app.database import repository as repo

router = Router()


@router.inline_query()
async def inline_search(inline_query: InlineQuery):
    """Inline qidiruv"""
    query = inline_query.query.strip()
    
    if not query:
        results = [
            InlineQueryResultArticle(
                id="help",
                title="🔍 Kino qidirish",
                description="Kino nomini yozing...",
                input_message_content=InputTextMessageContent(
                    message_text="🔍 Botga kino nomini yuboring!"
                ),
            )
        ]
        await inline_query.answer(results, cache_time=1)
        return
    
    async with async_session() as db:
        movies = await repo.search_movies(db, query, limit=20)
    
    results = []
    me = await inline_query.bot.get_me()
    
    for m in movies:
        desc = m.description[:80] if m.description else "Ma'lumot yo'q"
        
        if m.poster_file_id:
            results.append(InlineQueryResultPhoto(
                id=str(m.id),
                photo_file_id=m.poster_file_id,
                title=m.title,
                description=f"{m.year or ''} • {m.genre or ''}",
                caption=f"🎬 <b>{m.title}</b>\n{desc}",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(
                        text="🎬 Ko'rish",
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