"""
Move Bot — JSON fayl yimporti
Vozhdan JSON fayl orqali kinolarni import qilish
"""
import json
import asyncio
from typing import List

from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.database.models import ImportProgress, Movie
from app.utils.helpers import is_admin


# FSM holatlar
class ImportState(StatesGroup):
    waiting_file = State()
    processing = State()


import_router = Router()


@import_router.callback_query(F.data == "admin_import")
async def admin_import_start(call: CallbackQuery, state: FSMContext):
    """Import boshqaruvi sahifa"""
    if not await is_admin(call.from_user.id):
        await call.answer("❌ Siz admin emassiz.", show_alert=True)
        return
    
    await state.set_state(ImportState.waiting_file)
    await call.message.answer(
        "📥 <b>JSON fayl yuboring:</b>\n\n"
        "Kinolar ro'yxati JSON formatda bo'lishi kerak.\n"
        "Misol:\n"
        "{ \"movies\": [\n"
        "  { \"title\": \"Avatar\", \"year\": 2009, \"genre\": \"Sci-Fi\" },\n"
        "  { \"title\": \"Terminator\", \"year\": 1984, \"genre\": \"Action\" }\n"
        "] }",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="admin_panel")]
        ])
    )
    await call.answer()


@import_router.message(ImportState.waiting_file, F.document)
async def import_file_message(message: Message, state: FSMContext):
    """JSON fayl qabul qilish va import qilish"""
    if not await is_admin(message.from_user.id):
        await message.answer("❌ Siz admin emassiz.")
        await state.clear()
        return
    
    document = message.document
    
    # Faqat .json faylni qabul qilish
    if not document.file_name.endswith('.json'):
        await message.answer("❌ Iltimos, .json fayl yuboring.")
        await state.clear()
        return
    
    # Faylni yuklab olish
    file = await message.bot.get_file(document.file_id)
    file_content = await message.bot.download_file(file.file_path)
    data = json.loads(await file_content.read())
    
    # Import holatini yaratish
    async with async_session() as db:
        progress = await repo.create_import_progress(
            db=db,
            user_id=message.from_user.id,
            channel_id=0,  # Not needed for this simple import
            start_msg_id=message.message_id
        )
    
    # FSM holatini qayta ishlash
    await state.update_data(
        progress_id=progress.id,
        movies_data=data.get('movies', []),
    )
    await state.set_state(ImportState.processing)
    
    # Import jarayini boshlash
    await process_import(message.from_user.id, data.get('movies', []), message.bot, message.chat.id, progress.id)
    
    await call.answer()


async def process_import(user_id: int, movies_data: List[dict], bot, chat_id: int, progress_id: int):
    """Kinolarni import qilish jarayimi"""
    from app.database.crud.import_progress import increment_processed, increment_created, increment_errors, finish_import
    
    async with async_session() as db:
        progress = await repo.get_import_progress(db, progress_id)
        if not progress:
            return
        
        movies = movies_data
        total = len(movies)
        processed = 0
        created = 0
        errors = 0
        
        for i, movie_data in enumerate(movies):
            try:
                # Kerakli maydonlarni ajratib olish
                title = movie_data.get('title', '')
                year = movie_data.get('year')
                genre = movie_data.get('genre')
                # Qo'shimcha maydonlar
                country = movie_data.get('country', '')
                poster = movie_data.get('poster_file_id', '')
                trailer = movie_data.get('trailer_file_id', '')
                description = movie_data.get('description', '')
                
                # Kino yaratish
                from app.database.crud.movies import create_movie
                movie = await create_movie(
                    db,
                    title=title,
                    year=year,
                    genre=genre,
                    country=country,
                    poster_file_id=poster,
                    trailer_file_id=trailer,
                    description=description,
                )
                created += 1
                processed += 1
                
                # Progress yangilash
                if i % 10 == 0 or i == total - 1:
                    await increment_processed(db, progress_id, 1)
                    await increment_created(db, progress_id, 1)
                    
            except Exception as e:
                errors += 1
                processed += 1
                # Xatolik skip qilish, keyingi kino ga o'tish
                continue
        
        # Import tugash
        await finish_import(db, progress_id)
        
        # Natija xabari
        await bot.send_message(
            chat_id,
            f"✅ <b>Import tugallandi!</b>\n\n"
            f"Jami: {total} ta kino\n"
            f"Yaratildi: {created} ta\n"
            f"Xatolar: {errors} ta"
        )


@import_router.message(ImportState.processing)
async def import_processing_status(message: Message, state: FSMContext):
    """Import jarayini holati"""
    data = await state.get_data()
    progress_id = data.get('progress_id')
    
    if not progress_id:
        await state.clear()
        return
    
    async with async_session() as db:
        from app.database.crud.import_progress import get_import_progress
        progress = await get_import_progress(db, progress_id)
    
    if progress:
        await message.answer(
            f"⏳ <b>Import jarayoni:</b>\n"
            f"Jami: {progress.processed_movies or 0} ta qayta ishlanmoqda\n"
            f"Yaratildi: {progress.created_movies or 0} ta\n"
            f"Xatolar: {progress.errors or 0} ta\n"
            f"Status: {progress.status}"
        )
    
    await state.clear()