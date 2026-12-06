"""
Move Bot — Reyting va izohlar
Foydalanuvchi kinoga baho berishi va izoh qoldirishi
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import UserRating

router = Router()


@router.callback_query(F.data.startswith("rate_movie|"))
async def rate_start(call: CallbackQuery, state: FSMContext):
    """Reyting berishni boshlash"""
    movie_id = int(call.data.split("|")[1])
    await state.update_data(rate_movie_id=movie_id)
    await state.set_state(UserRating.waiting_score)
    
    rows = []
    for i in range(1, 6):
        rows.append([InlineKeyboardButton(text="⭐" * i, callback_data=f"rate_score|{i}")])
    
    await call.message.answer(
        "⭐ <b>Baho bering:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()


@router.callback_query(F.data.startswith("rate_score|"))
async def rate_score(call: CallbackQuery, state: FSMContext):
    """Bahoni qabul qilish"""
    score = int(call.data.split("|")[1])
    data = await state.get_data()
    movie_id = data["rate_movie_id"]
    
    await state.update_data(rate_score=score)
    await state.set_state(UserRating.waiting_comment)
    await call.message.answer("💬 Izoh qoldiring (yoki '—' deb o'tkazib yuboring):")
    await call.answer()


@router.message(StateFilter(UserRating.waiting_comment))
async def rate_comment(message: Message, state: FSMContext):
    """Izohni qabul qilish va saqlash"""
    data = await state.get_data()
    comment = None if (message.text or "").strip() == "—" else (message.text or "").strip()
    
    async with async_session() as db:
        await repo.set_rating(
            db,
            message.from_user.id,
            data["rate_movie_id"],
            data["rate_score"],
            comment
        )
    
    await state.clear()
    await message.answer("✅ Rahmat! Bahongiz saqlandi.")