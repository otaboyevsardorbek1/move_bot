"""
Move Bot — Foydalanuvchi profili
Shaxsiy statistika va ma'lumotlar
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select, func

from app.database.engine import async_session
from app.database import repository as repo
from app.database.models import WatchHistory, Favorite, Rating, WatchLater

router = Router()


@router.callback_query(F.data == "my_profile")
async def my_profile(call: CallbackQuery):
    """Profilni ko'rish"""
    async with async_session() as db:
        user = await repo.get_user(db, call.from_user.id)
        history_count = (await db.execute(
            select(func.count()).select_from(WatchHistory).where(WatchHistory.user_id == user.id)
        )).scalar() or 0
        fav_count = (await db.execute(
            select(func.count()).select_from(Favorite).where(Favorite.user_id == user.id)
        )).scalar() or 0
        rate_count = (await db.execute(
            select(func.count()).select_from(Rating).where(Rating.user_id == user.id)
        )).scalar() or 0
        watch_later_count = (await db.execute(
            select(func.count()).select_from(WatchLater).where(WatchLater.user_id == user.id)
        )).scalar() or 0
        
        is_prem = await repo.check_premium(db, call.from_user.id)
    
    prem_text = f"💎 Premium (gacha: {user.premium_until.strftime('%d.%m.%Y')})" if is_prem else "🆓 Oddiy"
    
    text = (
        f"<b>👤 Sizning profilingiz:</b>\n\n"
        f"👤 Ism: {user.first_name or '—'}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"📅 Qo'shilgan: {user.joined_at.strftime('%d.%m.%Y')}\n"
        f"💎 Status: {prem_text}\n\n"
        f"📖 Ko'rilgan: <b>{history_count}</b> ta\n"
        f"❤️ Sevimli: <b>{fav_count}</b> ta\n"
        f"⭐ Baholangan: <b>{rate_count}</b> ta\n"
        f"📌 Qo'lda kichkirish: <b>{watch_later_count}</b> ta\n"
    )
    
    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📌 Qo'lda kichkirish", callback_data="watch_later")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")]
        ])
    )
    await call.answer()


@router.callback_query(F.data == "watch_later")
async def watch_later_list(call: CallbackQuery):
    """Qo'lda kichkirish ro'yxati"""
    async with async_session() as db:
        watch_later_items = await repo.get_user_watch_later(db, call.from_user.id)
    
    if not watch_later_items:
        await call.message.answer(
            "❌ Qo'lda kichkirilgiy kinolar yo'q.\n\n"
            "Kinolarni qo'lda kichirish uchun:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")]
            ])
        )
        await call.answer()
        return
    
    me = await call.bot.get_me()
    rows = []
    for item in watch_later_items:
        # Kinoni topamiz
        movie = await repo.get_movie(db, item.movie_id)
        if movie:
            rows.append([InlineKeyboardButton(
                text=f"🎬 {movie.title[:30]}",
                url=f"https://t.me/{me.username}?start={movie.id}"
            )])
    
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
    
    await call.message.answer(
        f"📌 <b>Qo'lda kichkirish ro'yxati:</b> ({len(watch_later_items)} ta kino)",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()