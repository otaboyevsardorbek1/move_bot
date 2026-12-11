"""
Move Bot — JSON import
Boshqa botdan kino bazasini import qilish
"""
import json
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from app.database.engine import async_session
from app.database import repository as repo
from app.utils.helpers import is_admin
from app.utils.states import ImportState

router = Router()

@router.callback_query(F.data == "admin_import")
async def import_start(call, state: FSMContext):
    """Import boshlash"""
    if not await is_admin(call.from_user.id):
        return
    
    await state.set_state(ImportState.waiting_file)
    await call.message.answer(
        "📥 <b>Import boshlandi:</b>\n\n"
        "Kino bazasi aks ettirilgan <b>JSON faylni</b> yuboring.\n\n"
        "<b>Format:</b>\n"
        "<code>[{\n"
        '  "id": 1,\n'
        '  "title": "Kino nomi",\n'
        '  "genre": "action",\n'
        '  "year": 2024,\n'
        '  "description": "...",\n'
        '  "parts": [{\n'
        '    "part_number": 1,\n'
        '    "title": "1-qism",\n'
        '    "video_file_id": "...",\n'
        '    "description": "..."\n'
        "  }]\n"
        "}]</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="import_cancel")]
        ])
    )
    await call.answer()

@router.callback_query(F.data == "import_cancel")
async def import_cancel(call: CallbackQuery, state: FSMContext):
    """Importni bekor qilish"""
    await state.clear()
    await call.message.answer("❌ Import bekor qilindi.")
    await call.answer()

@router.message(StateFilter(ImportState.waiting_file), F.document)
async def process_import(message: Message, state: FSMContext):
    """JSON faylni qabul qilish va import qilish"""
    if not await is_admin(message.from_user.id):
        return
    
    if not message.document.file_name.lower().endswith('.json'):
        await message.answer("❌ Faqat <b>.json</b> formatidagi fayllar qabul qilinadi.")
        return
    
    status_msg = await message.answer("⏳ <b>Fayl o'qilmoqda va bazaga joylanmoqda...</b>\n<i>Iltimos, kuting...</i>")
    
    try:
        file_info = await message.bot.get_file(message.document.file_id)
        file_bytes = await message.bot.download_file(file_info.file_path)
        data = json.loads(file_bytes.read().decode('utf-8'))
        
        if not isinstance(data, list):
            await state.clear()
            await status_msg.edit_text("❌ JSON formati noto'g'ri. Array bo'lishi kerak.")
            return
        
        imported_count = 0
        skipped_count = 0
        parts_count = 0
        
        async with async_session() as db:
            for movie_data in data:
                mid = int(movie_data.get("id", 0))
                if not mid:
                    continue
                
                # Allaqachon mavjud bo'lsa — o'tkazib yuborish
                if await repo.get_movie(db, mid):
                    skipped_count += 1
                    continue
                
                await repo.create_movie(
                    db,
                    movie_id=mid,
                    title=movie_data.get("title", "Noma'lum"),
                    genre=movie_data.get("genre"),
                    year=movie_data.get("year"),
                    country=movie_data.get("country"),
                    description=movie_data.get("description"),
                )
                
                for part in movie_data.get("parts", []):
                    await repo.add_movie_part(
                        db,
                        movie_id=mid,
                        part_number=int(part.get("part_number", 1)),
                        title=part.get("title", movie_data.get("title")),
                        video_file_id=part.get("video_file_id", ""),
                        description=part.get("description"),
                    )
                    parts_count += 1
                
                imported_count += 1
        
        await state.clear()
        await status_msg.edit_text(
            f"✅ <b>Muvaffaqiyatli import qilindi!</b>\n\n"
            f"🎬 Kinolar: <b>{imported_count}</b> ta\n"
            f"🎞️ Qismlar: <b>{parts_count}</b> ta\n"
            f"⏭️ O'tkazib yuborildi: <b>{skipped_count}</b> ta"
        )
    
    except json.JSONDecodeError:
        await state.clear()
        await status_msg.edit_text("❌ JSON faylni o'qib bo'lmadi. Formatni tekshiring.")
    except Exception as e:
        await state.clear()
        await status_msg.edit_text(f"❌ <b>Xatolik yuz berdi:</b>\n<code>{str(e)[:500]}</code>")