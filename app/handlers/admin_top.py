"""
Move Bot — Top kinolar, faol foydalanuvchilar
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select, desc

from app.database.engine import async_session
from app.database.models import Movie
from app.database import repository as repo
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_top")
async def top_menu(call: CallbackQuery):
    """Top statistikalar menyusi"""
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text(
        "<b>🏆 Top statistikalar:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📥 Top kinolar (yuklash)", callback_data="top_downloads")],
            [InlineKeyboardButton(text="👁️ Top kinolar (ko'rish)", callback_data="top_views")],
            [InlineKeyboardButton(text="👥 Faol foydalanuvchilar (24h)", callback_data="top_active")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")],
        ])
    )
    await call.answer()


@router.callback_query(F.data == "top_downloads")
async def top_downloads(call: CallbackQuery):
    """Top kinolar (yuklash bo'yicha)"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        top = await repo.get_top_movies_by_downloads(db, limit=10)
    
    text = "<b>📥 Top 10 kino (yuklash bo'yicha):</b>\n\n"
    for i, (movie, total) in enumerate(top, 1):
        text += f"{i}. <code>{movie.id}</code> — <b>{movie.title}</b> ({total} ta)\n"
    
    await call.message.edit_text(
        text or "❌ Ma'lumot yo'q",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_top")]
        ])
    )
    await call.answer()


@router.callback_query(F.data == "top_views")
async def top_views(call: CallbackQuery):
    """Top kinolar (ko'rish bo'yicha)"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        r = await db.execute(select(Movie).order_by(desc(Movie.views)).limit(10))
        top = r.scalars().all()
    
    text = "<b>👁️ Top 10 kino (ko'rish bo'yicha):</b>\n\n"
    for i, movie in enumerate(top, 1):
        text += f"{i}. <code>{movie.id}</code> — <b>{movie.title}</b> ({movie.views} ta)\n"
    
    await call.message.edit_text(
        text or "❌ Ma'lumot yo'q",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_top")]
        ])
    )
    await call.answer()


@router.callback_query(F.data == "top_active")
async def top_active(call: CallbackQuery):
    """Faol foydalanuvchilar (24h)"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        count = await repo.get_active_users_24h(db)
    
    await call.message.edit_text(
        f"<b>👥 Oxirgi 24 soatda faol:</b> <code>{count}</code> ta foydalanuvchi",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_top")]
        ])
    )
    await call.answer()