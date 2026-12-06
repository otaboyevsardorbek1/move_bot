"""
Move Bot — Kino tahrirlash
Mavjud kinoni o'zgartirish (nom, janr, yil, poster...)
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import MovieState
from app.utils.helpers import is_admin

router = Router()


def edit_menu(movie_id: int) -> InlineKeyboardMarkup:
    """Kino tahrirlash menyusi"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📝 Nom", callback_data=f"edit_title|{movie_id}"),
            InlineKeyboardButton(text="🏷️ Janr", callback_data=f"edit_genre|{movie_id}"),
        ],
        [
            InlineKeyboardButton(text="📅 Yil", callback_data=f"edit_year|{movie_id}"),
            InlineKeyboardButton(text="🌍 Davlat", callback_data=f"edit_country|{movie_id}"),
        ],
        [
            InlineKeyboardButton(text="🖼️ Poster", callback_data=f"edit_poster|{movie_id}"),
            InlineKeyboardButton(text="🎞️ Treyler", callback_data=f"edit_trailer|{movie_id}"),
        ],
        [InlineKeyboardButton(text="📄 Tavsif", callback_data=f"edit_desc|{movie_id}")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_search")],
    ])


@router.callback_query(F.data.startswith("admin_edit|"))
async def edit_start(call: CallbackQuery):
    """Kinoni tahrirlash oynasini ochish"""
    if not await is_admin(call.from_user.id):
        return
    movie_id = int(call.data.split("|")[1])
    async with async_session() as db:
        movie = await repo.get_movie(db, movie_id)
    
    if not movie:
        await call.answer("❌ Kino topilmadi", show_alert=True)
        return
    
    text = (
        f"<b>📝 Tahrirlash:</b>\n\n"
        f"🔢 ID: <code>{movie.id}</code>\n"
        f"📝 Nom: {movie.title}\n"
        f"🏷️ Janr: {movie.genre or '—'}\n"
        f"📅 Yil: {movie.year or '—'}\n"
        f"🌍 Davlat: {movie.country or '—'}\n"
        f"👁️ Ko'rishlar: {movie.views}\n"
    )
    await call.message.edit_text(text, reply_markup=edit_menu(movie.id))
    await call.answer()


@router.callback_query(F.data.startswith("edit_"))
async def edit_field_start(call: CallbackQuery, state: FSMContext):
    """Maydonni tahrirlashni boshlash"""
    if not await is_admin(call.from_user.id):
        return
    parts = call.data.split("|")
    field = parts[0].replace("edit_", "")
    movie_id = int(parts[1])
    
    await state.update_data(edit_movie_id=movie_id, edit_field=field)
    await state.set_state(MovieState.edit_field)
    
    prompts = {
        "title": "📝 Yangi nomni kiriting:",
        "genre": "🏷️ Yangi janrni kiriting (action, drama, comedy, horror, thriller):",
        "year": "📅 Yangi yilni kiriting (masalan: 2025):",
        "country": "🌍 Yangi davlatni kiriting:",
        "desc": "📄 Yangi tavsifni kiriting:",
    }
    
    if field in {"poster", "trailer"}:
        if field == "poster":
            await call.message.answer("🖼️ Yangi poster rasmni yuboring:")
        else:
            await call.message.answer("🎞️ Yangi treyler videoni yuboring:")
        await call.answer()
        return
    
    await call.message.answer(prompts.get(field, "Yangi qiymatni kiriting:"))
    await call.answer()


@router.message(StateFilter(MovieState.edit_field), F.text)
async def edit_field_text(message: Message, state: FSMContext):
    """Matnli maydonni yangilash"""
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    movie_id = data["edit_movie_id"]
    field = data["edit_field"]
    value = (message.text or "").strip()
    
    if field == "year":
        if not value.isdigit():
            await message.answer("❌ Yil faqat raqam bo'lishi kerak.")
            return
        value = int(value)
    
    field_map = {
        "title": "title",
        "genre": "genre",
        "year": "year",
        "country": "country",
        "desc": "description",
    }
    
    if field not in field_map:
        await message.answer("❌ Noma'lum maydon.")
        await state.clear()
        return
    
    async with async_session() as db:
        ok = await repo.update_movie(db, movie_id, **{field_map[field]: value})
        if ok:
            await repo.log_admin_action(
                db, message.from_user.id, "edit_movie",
                target=str(movie_id), details=f"{field}={str(value)[:50]}"
            )
    
    await state.clear()
    await message.answer("✅ Kino yangilandi!")


@router.message(StateFilter(MovieState.edit_field), F.photo)
async def edit_field_photo(message: Message, state: FSMContext):
    """Poster yangilash"""
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    if data["edit_field"] != "poster":
        return
    photo = message.photo[-1].file_id if message.photo else ""
    
    async with async_session() as db:
        await repo.update_movie(db, data["edit_movie_id"], poster_file_id=photo)
        await repo.log_admin_action(
            db, message.from_user.id, "edit_poster",
            target=str(data["edit_movie_id"])
        )
    
    await state.clear()
    await message.answer("✅ Poster yangilandi!")


@router.message(StateFilter(MovieState.edit_field), F.video)
async def edit_field_video(message: Message, state: FSMContext):
    """Treyler yangilash"""
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    if data["edit_field"] != "trailer":
        return
    
    async with async_session() as db:
        await repo.update_movie(db, data["edit_movie_id"], trailer_file_id=message.video.file_id)
        await repo.log_admin_action(
            db, message.from_user.id, "edit_trailer",
            target=str(data["edit_movie_id"])
        )
    
    await state.clear()
    await message.answer("✅ Treyler yangilandi!")