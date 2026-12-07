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


# Janr tugmalari klaviatürasi
genre_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🎬 Action", callback_data="genre_action")],
    [InlineKeyboardButton(text="🎭 Drama", callback_data="genre_drama")],
    [InlineKeyboardButton(text="😄 Comedy", callback_data="genre_comedy")],
    [InlineKeyboardButton(text="😱 Horror", callback_data="genre_horror")],
    [InlineKeyboardButton(text="🔮 Thriller", callback_data="genre_thriller")],
    [InlineKeyboardButton(text="📽️ Sci-Fi", callback_data="genre_sci_fi")],
    [InlineKeyboardButton(text="🎨 Animation", callback_data="genre_animation")],
    [InlineKeyboardButton(text="📺 Documentary", callback_data="genre_documentary")],
    [InlineKeyboardButton(text="🆔 Barcha janrlar", callback_data="genre_all")],
    [InlineKeyboardButton(text="◀️ Orqaga", callback_data="my_notifications")],
])


@router.callback_query(F.data == "set_genre")
async def set_genre(call: CallbackQuery, state: FSMContext):
    """Janr tanlashni boshlash"""
    await state.set_state(UserNotifications.waiting_genre)
    await call.message.answer(
        "🏷️ <b>Qaysi janrlar orq xabar olmoqchisiz?</b>\n"
        "Quyidagilaridan birni yoki baurchildagi belgilanay tanglingiz mumkin:",
        reply_markup=genre_kb,
    )
    await call.answer()


@router.callback_query(F.data.startswith("genre_"), StateFilter(UserNotifications.waiting_genre))
async def genre_button_handler(call: CallbackQuery, state: FSMContext):
    """Janr tugmasi bosilganda - saqlash va xabaringa o'rnat"""
    genre_map = {
        "genre_action": "action",
        "genre_drama": "drama",
        "genre_comedy": "comedy",
        "genre_horror": "horror",
        "genre_thriller": "thriller",
        "genre_sci_fi": "sci-fi",
        "genre_animation": "animation",
        "genre_documentary": "documentary",
    }
    
    data = call.data
    if data == "genre_all":
        # Barcha janrlar - notify_genre ga "barcha" yozamiz
        async with async_session() as db:
            user = await repo.get_user(db, call.from_user.id)
            user.notify_genre = "barcha"
            await db.commit()
        await state.clear()
        await call.message.answer("✅ Barcha janrlar tanlandi! Barcha yangi kinolarga xabar bo'ldi.")
    elif data in genre_map:
        genre = genre_map[data]
        async with async_session() as db:
            user = await repo.get_user(db, call.from_user.id)
            user.notify_genre = genre
            await db.commit()
        await state.clear()
        await call.message.answer(f"✅ {genre.capitalize()} janr tanlandi!")
    else:
        await call.answer("Noma'lum janr.", show_alert=True)
        return
    
    await call.answer()


@router.callback_query(F.data == "genre_back_to_notif", StateFilter(UserNotifications.waiting_genre))
async def genre_back_to_notif(call: CallbackQuery, state: FSMContext):
    """Orqaga qaytish - sozlamalar meni"""
    await state.clear()
    await notif_menu(call)