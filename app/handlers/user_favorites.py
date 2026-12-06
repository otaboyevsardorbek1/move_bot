"""
Move Bot — Sevimlilar
Foydalanuvchi yoqtirgan kinolar ro'yxati
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.helpers import send_movie_by_id

router = Router()


@router.callback_query(F.data.startswith("fav_add|"))
async def fav_add(call: CallbackQuery):
    """Sevimlilarga qo'shish"""
    movie_id = int(call.data.split("|")[1])
    async with async_session() as db:
        ok = await repo.add_favorite(db, call.from_user.id, movie_id)
    await call.answer("❤️ Sevimlilarga qo'shildi!" if ok else "⚠️ Allaqachon qo'shilgan")


@router.callback_query(F.data.startswith("fav_remove|"))
async def fav_remove(call: CallbackQuery):
    """Sevimlilardan olib tashlash"""
    movie_id = int(call.data.split("|")[1])
    async with async_session() as db:
        await repo.remove_favorite(db, call.from_user.id, movie_id)
    await call.answer("❌ Olib tashlandi")
    # Menyuni yangilash
    await my_favorites(call)


@router.callback_query(F.data == "my_favorites")
async def my_favorites(call: CallbackQuery):
    """Sevimlilar ro'yxatini ko'rish"""
    async with async_session() as db:
        favs = await repo.get_user_favorites(db, call.from_user.id)
    
    if not favs:
        await call.message.edit_text(
            "❌ Sevimlilar ro'yxati bo'sh.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")]
            ])
        )
        await call.answer()
        return
    
    rows = []
    for fav in favs[:20]:
        async with async_session() as db:
            movie = await repo.get_movie(db, fav.movie_id)
        if movie:
            rows.append([
                InlineKeyboardButton(text=f"🎬 {movie.title[:30]}", callback_data=f"get_movie|{movie.id}"),
                InlineKeyboardButton(text="❌", callback_data=f"fav_remove|{movie.id}"),
            ])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
    
    await call.message.edit_text(
        f"<b>❤️ Sevimlilar:</b> {len(favs)} ta",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()