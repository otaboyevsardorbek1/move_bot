"""
Move Bot — Premium Video Boshqaruvi
Admin: premium video qo'shish/o'chirish
User: premium videolarni ko'rish (faqat premium foydalanuvchilar)
"""
import html
from datetime import datetime, timedelta
from aiogram import Router, F, Bot
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message, CallbackQuery, 
    InlineKeyboardMarkup, InlineKeyboardButton
)
from sqlalchemy import select, desc

from app.database.engine import async_session
from app.database.models import Movie, User
from app.database import repository as repo
from app.utils.keyboards import panel_kb, panel_button_kb
from app.utils.helpers import is_admin, send_movie_by_id

router = Router()


# ============ ADMIN: PREMIUM VIDEO MENU ============

@router.callback_query(F.data == "admin_premium_movies")
async def premium_movies_menu(call: CallbackQuery):
    """Admin: Premium videolar menyusi"""
    if not await is_admin(call.from_user.id):
        return
    
    async with async_session() as db:
        result = await db.execute(
            select(Movie).where(Movie.is_premium == True).order_by(desc(Movie.created_at)).limit(20)
        )
        premium_movies = result.scalars().all()
    
    text = "<b>💎 Premium videolar:</b>\n\n"
    if not premium_movies:
        text += "<i>Hozircha premium videolar yo'q.</i>"
    else:
        text += f"Jami: <b>{len(premium_movies)}</b> ta\n\n"
        for m in premium_movies[:10]:
            text += f"• <code>{m.id}</code> — {html.escape(m.title)}\n"
    
    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ Premium qo'shish", callback_data="prem_movie_add"),
                InlineKeyboardButton(text="🗑 O'chirish", callback_data="prem_movie_remove"),
            ],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")],
        ])
    )
    await call.answer()


@router.callback_query(F.data == "prem_movie_add")
async def prem_movie_add_start(call: CallbackQuery, state: FSMContext):
    """Admin: Mavjud kinoni premium qilish"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state("prem_add_id")
    await call.message.answer(
        "💎 <b>Premium qilish uchun kino ID sini kiriting:</b>\n\n"
        "<i>Mavjud kinoni premium qilasiz yoki yangi premium video yuklaysiz.</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="📥 Yangi yuklash", callback_data="prem_new_upload"),
                InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_premium_movies"),
            ]
        ])
    )
    await call.answer()


@router.callback_query(F.data == "prem_new_upload")
async def prem_new_upload(call: CallbackQuery, state: FSMContext):
    """Admin: Yangi premium video yuklash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state("MovieState.new_id")
    await state.update_data(is_premium_upload=True)
    await call.message.answer(
        "💎 <b>Yangi premium video yuklash:</b>\n\n"
        "🔢 Kino ID sini kiriting:",
        reply_markup=panel_button_kb,
    )
    await call.answer()


# Yangi kino yuklash jarayoni (movies.py bilan bir xil, lekin is_premium=True)
# Bu yerda movies.py daki new_movie_finish funksiyasini kengaytiramiz


@router.callback_query(F.data == "prem_movie_remove")
async def prem_movie_remove_start(call: CallbackQuery, state: FSMContext):
    """Admin: Premium statusini olib tashlash (o'chirmasdan)"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state("prem_remove_id")
    await call.message.answer(
        "🗑 <b>Premium statusini olib tashlash uchun kino ID sini kiriting:</b>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(lambda m: m.text and m.text.strip().isdigit(), StateFilter("prem_remove_id"))
async def prem_movie_remove_finish(message: Message, state: FSMContext):
    """Admin: Premium statusini olib tashlash"""
    if not await is_admin(message.from_user.id):
        return
    movie_id = int(message.text.strip())
    async with async_session() as db:
        movie = await db.get(Movie, movie_id)
        if not movie:
            await message.answer(f"❌ <code>{movie_id}</code> ID li kino topilmadi.")
            await state.clear()
            return
        
        movie.is_premium = False
        movie.premium_until = None
        await db.commit()
    
    await state.clear()
    await message.answer(
        f"✅ <code>{movie_id}</code> ID li kino endi <b>oddiy</b> holatga o'tkazildi.",
        reply_markup=panel_kb,
    )


# ============ USER: PREMIUM VIDEO KO'RISH ============

@router.callback_query(F.data == "user_premium")
async def user_premium_menu(call: CallbackQuery):
    """User: Premium videolar ro'yxati"""
    async with async_session() as db:
        user = await db.get(User, call.from_user.id)
        is_premium_user = user and user.is_premium_bot and user.premium_until and user.premium_until > datetime.utcnow()
        
        result = await db.execute(
            select(Movie).where(Movie.is_premium == True).order_by(desc(Movie.created_at)).limit(20)
        )
        premium_movies = result.scalars().all()
    
    if not premium_movies:
        await call.message.edit_text(
            "💎 <b>Premium videolar</b>\n\n"
            "<i>Hozircha premium videolar mavjud emas.</i>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")]
            ])
        )
        await call.answer()
        return
    
    # Premium user uchun to'liq ro'yxat
    if is_premium_user:
        kb_rows = []
        for m in premium_movies[:15]:
            kb_rows.append([
                InlineKeyboardButton(
                    text=f"💎 {m.title[:30]}",
                    callback_data=f"get_movie|{m.id}"
                )
            ])
        kb_rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
        
        await call.message.edit_text(
            f"💎 <b>Premium videolar:</b> {len(premium_movies)} ta\n\n"
            f"<i>Siz premium foydalanuvchisiz! Barcha videolarni tomosha qiling.</i>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows)
        )
    else:
        # Oddiy user uchun faqat teaser
        kb_rows = []
        for m in premium_movies[:5]:
            kb_rows.append([
                InlineKeyboardButton(
                    text=f"🔒 {m.title[:30]}",
                    callback_data=f"prem_locked|{m.id}"
                )
            ])
        kb_rows.append([
            InlineKeyboardButton(text="💎 Premium olish", callback_data="buy_premium")
        ])
        kb_rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
        
        await call.message.edit_text(
            f"💎 <b>Premium videolar</b>\n\n"
            f"🔒 {len(premium_movies)} ta maxsus video mavjud.\n\n"
            f"<b>Premium obuna</b> orqali barcha videolarni tomosha qiling:\n"
            f"✅ Reklamasiz ko'rish\n"
            f"✅ Ekskluziv kontent\n"
            f"✅ Birinchi bo'lib yangiliklar\n",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows)
        )
    
    await call.answer()


@router.callback_query(F.data.startswith("prem_locked|"))
async def prem_locked_info(call: CallbackQuery):
    """User: Premium video bloklangan"""
    movie_id = int(call.data.split("|")[1])
    async with async_session() as db:
        movie = await db.get(Movie, movie_id)
    
    if not movie:
        await call.answer("❌ Kino topilmadi", show_alert=True)
        return
    
    await call.message.answer(
        f"🔒 <b>{html.escape(movie.title)}</b>\n\n"
        f"Bu video faqat <b>Premium</b> foydalanuvchilar uchun.\n\n"
        f"💎 Premium obuna orqali b Videolarni tomosha qiling!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💎 Premium olish", callback_data="buy_premium")],
            [InlineKeyboardButton(text="❌ Yopish", callback_data="yopish")],
        ])
    )
    await call.answer()


@router.callback_query(F.data == "buy_premium")
async def buy_premium(call: CallbackQuery):
    """User: Premium sotib olish"""
    await call.message.answer(
        "💎 <b>Premium obuna</b>\n\n"
        "📅 <b>1 oy</b> — 30,000 so'm\n"
        "📅 <b>3 oy</b> — 75,000 so'm (15% tejash)\n"
        "📅 <b>1 yil</b> — 250,000 so'm (30% tejash)\n\n"
        "<b>Afzalliklar:</b>\n"
        "✅ Barcha premium videolar\n"
        "✅ Reklamasiz ko'rish\n"
        "✅ Birinchi bo'lib yangi kinolar\n"
        "✅ Maxsus badge\n\n"
        "<i>Obuna uchun admin bilan bog'laning:</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📞 Admin bilan bog'lanish", url="https://t.me/Prodevuzoff")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_premium")],
        ])
    )
    await call.answer()


# ============ ADMIN: MAVJUD KINONI PREMIUM QILISH ============

@router.message(lambda m: m.text and m.text.strip().isdigit(), StateFilter("prem_add_id"))
async def prem_add_id_finish(message: Message, state: FSMContext):
    """Admin: Kino ID kiritildi, premium qilish"""
    if not await is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqamli ID kiriting.")
        return
    
    movie_id = int(message.text.strip())
    async with async_session() as db:
        movie = await db.get(Movie, movie_id)
        if not movie:
            await message.answer(f"❌ <code>{movie_id}</code> ID li kino topilmadi.")
            await state.clear()
            return
        
        # 30 kun premium
        movie.is_premium = True
        movie.premium_until = datetime.utcnow() + timedelta(days=30)
        await db.commit()
    
    await state.clear()
    await message.answer(
        f"✅ <code>{movie_id}</code> ID li kino <b>PREMIUM</b> qilindi!\n"
        f"📅 Amal qilish muddati: <b>30 kun</b>",
        reply_markup=panel_kb,
    )