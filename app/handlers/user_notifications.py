"""
Move Bot — Bildirishnomalar
Foydalanuvchi qanday xabarlar olishini sozlash
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import UserNotifications

router = Router()


@router.callback_query(F.data == "my_notifications")
async def notif_menu(call: CallbackQuery):
    """Bildirishnoma sozlamalari"""
    async with async_session() as db:
        user = await repo.get_user(db, call.from_user.id)
    
    await call.message.edit_text(
        "<b>🔔 Bildirishnoma sozlamalari:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text=f"{'✅' if user.notify_new_movie else '❌'} Yangi kino",
                callback_data="toggle_new_movie"
            )],
            [InlineKeyboardButton(
                text=f"{'✅' if user.notify_new_part else '❌'} Yangi qism",
                callback_data="toggle_new_part"
            )],
            [InlineKeyboardButton(text="🏷️ Janr tanlash", callback_data="set_genre")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")],
        ])
    )
    await call.answer()


@router.callback_query(F.data == "toggle_new_movie")
async def toggle_new_movie(call: CallbackQuery):
    """Yangi kino bildirishnomasini yoqish/o'chirish"""
    async with async_session() as db:
        user = await repo.get_user(db, call.from_user.id)
        user.notify_new_movie = not user.notify_new_movie
        await db.commit()
    await call.answer("✅ O'zgartirildi")
    await notif_menu(call)


@router.callback_query(F.data == "toggle_new_part")
async def toggle_new_part(call: CallbackQuery):
    """Yangi qism bildirishnomasini yoqish/o'chirish"""
    async with async_session() as db:
        user = await repo.get_user(db, call.from_user.id)
        user.notify_new_part = not user.notify_new_part
        await db.commit()
    await call.answer("✅ O'zgartirildi")
    await notif_menu(call)


@router.callback_query(F.data == "set_genre")
async def set_genre(call: CallbackQuery, state: FSMContext):
    """Janr tanlashni boshlash"""
    await state.set_state(UserNotifications.waiting_genre)
    await call.message.answer(
        "🏷️ Qaysi janrdagi kinolar haqida xabar olmoqchisiz?\n"
        "<i>(action, drama, comedy, horror)</i>"
    )
    await call.answer()


@router.message(StateFilter(UserNotifications.waiting_genre))
async def genre_save(message: Message, state: FSMContext):
    """Janrni saqlash"""
    async with async_session() as db:
        user = await repo.get_user(db, message.from_user.id)
        user.notify_genre = (message.text or "").strip().lower()
        await db.commit()
    
    await state.clear()
    await message.answer("✅ Saqlandi!")