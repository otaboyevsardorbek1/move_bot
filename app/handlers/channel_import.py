"""
Move Bot — Kanal orqali MANUAL Import
Admin kanaldan xabarlarni botga FORWARD qiladi.
Bot avtomatik parse qilib bazaga saqlaydi.

ESLATMA: Telegram Bot API kanal tarixini o'zi o'qiy olmaydi.
Shuning uchun admin xabarlarni botga forward qiladi.
"""
import re
import html
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from app.database.engine import async_session
from app.database.models import Channel, Movie, MoviePart
from app.database import repository as repo
from app.utils.helpers import is_admin
from app.utils.states import ImportState

router = Router()

def parse_movie_info(text: str | None, caption: str | None) -> dict:
    """Matn va captiondan kino ma'lumotlarini ajratib olish"""
    full_text = f"{text or ''}\n{caption or ''}".strip()
    data = {
        "movie_id": None,
        "title": None,
        "genre": None,
        "year": None,
        "part_number": None,
        "description": full_text[:1000],
    }
    
    # 1. ID qidirish
    id_patterns = [
        r"(?:^|\s)#(\d+)",
        r"(?:id|ID)[:\s]+(\d+)",
        r"ID[:\s-]+(\d+)",
    ]
    for p in id_patterns:
        m = re.search(p, full_text, re.IGNORECASE)
        if m:
            data["movie_id"] = int(m.group(1))
            break
    
    # 2. Nom qidirish
    title_patterns = [
        r'"([^"]+)"',
        r"(?:nom|name|title|kino|film)[:\s]+([^\n]+)",
    ]
    for p in title_patterns:
        m = re.search(p, full_text, re.IGNORECASE)
        if m:
            data["title"] = m.group(1).strip()
            break
    
    # 3. Janr qidirish
    m = re.search(r"(?:janr|genre|tur)[:\s]+(\w+)", full_text, re.IGNORECASE)
    if m:
        data["genre"] = m.group(1).strip().lower()
    
    # 4. Yil qidirish
    m = re.search(r"(?:yil|year)[:\s]+((?:19|20)\d{2})", full_text, re.IGNORECASE)
    if not m:
        m = re.search(r"\b((?:19|20)\d{2})\b", full_text)
    if m:
        data["year"] = int(m.group(1))
    
    # 5. Qism raqami
    m = re.search(r"(?:qism|part|seriya)[:\s]?(\d+)", full_text, re.IGNORECASE)
    if m:
        data["part_number"] = int(m.group(1))
    
    return data

@router.callback_query(F.data == "import_from_channel")
async def import_from_channel_start(call: CallbackQuery, state: FSMContext):
    """Import boshlash menyusi"""
    if not await is_admin(call.from_user.id):
        return
    
    await state.set_state(ImportState.waiting_messages)
    await call.message.edit_text(
        "📥 <b>Kanal orqali import</b>\n\n"
        "<b>Qanday ishlaydi:</b>\n"
        "1. Kanaldagi kino xabarlarini botga <b>FORWARD</b> qiling\n"
        "2. Bot avtomatik ID, nom, janr, poster, videoni ajratadi\n"
        "3. Bazaga saqlaydi\n\n"
        "<b>Xabar formati tavsiya:</b>\n"
        "<code>ID: 123\n"
        "Nomi: Avatar\n"
        "Janr: action\n"
        "Yil: 2024\n"
        "Qism: 1</code>\n\n"
        "<b>Tugatish uchun:</b> /done yuboring",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⏸ To'xtatish", callback_data="import_pause")]
        ])
    )
    await call.answer()

@router.message(StateFilter(ImportState.waiting_messages), F.text.in_({"/done", "/import_pause"}))
async def import_done(message: Message, state: FSMContext):
    """Importni to'xtatish"""
    if not await is_admin(message.from_user.id):
        return
    
    data = await state.get_data()
    processed = data.get("import_processed", 0)
    created = data.get("import_created", 0)
    
    await state.clear()
    await message.answer(
        f"✅ <b>Import to'xtatildi!</b>\n\n"
        f"📊 Ko'rib chiqildi: <b>{processed}</b> ta xabar\n"
        f"🆕 Yangi kinolar: <b>{created}</b> ta",
    )

@router.callback_query(F.data == "import_pause")
async def import_pause_callback(call: CallbackQuery, state: FSMContext):
    """To'xtatish tugmasi"""
    if not await is_admin(call.from_user.id):
        return
    
    data = await state.get_data()
    processed = data.get("import_processed", 0)
    created = data.get("import_created", 0)
    
    await state.clear()
    await call.message.edit_text(
        f"✅ <b>Import to'xtatildi!</b>\n\n"
        f"📊 Ko'rib chiqildi: <b>{processed}</b> ta xabar\n"
        f"🆕 Yangi kinolar: <b>{created}</b> ta"
    )
    await call.answer()

@router.message(StateFilter(ImportState.waiting_messages))
async def import_message_handler(message: Message, state: FSMContext):
    """Forward qilingan xabarni qabul qilish va parse qilish"""
    if not await is_admin(message.from_user.id):
        return
    
    # Progress hisoblash
    data = await state.get_data()
    processed = data.get("import_processed", 0) + 1
    created = data.get("import_created", 0)
    
    # Xabarni parse qilish
    info = parse_movie_info(message.text, message.caption)
    
    if not info["movie_id"]:
        await message.answer(
            "❌ <b>Kino ID topilmadi!</b>\n\n"
            "Xabarga quyidagilardan birini qo'shing:\n"
            "• <code>#123</code>\n"
            "• <code>ID: 123</code>\n"
            "• <code>id 123</code>"
        )
        await state.update_data(import_processed=processed)
        return
    
    movie_id = info["movie_id"]
    poster_id = None
    video_id = None
    
    # Poster va video ID larni olish
    if message.photo:
        poster_id = message.photo[-1].file_id
    
    if message.video:
        video_id = message.video.file_id
        if not poster_id and message.video.thumbnail:
            poster_id = message.video.thumbnail.file_id
    
    if message.document and message.document.mime_type:
        if "video" in message.document.mime_type:
            video_id = message.document.file_id
            if not poster_id and message.document.thumbnail:
                poster_id = message.document.thumbnail.file_id
    
    # Forward qilingan xabardan ma'lumotlarni olish
    if message.forward_from_chat:
        # Kanal xabari forward qilingan
        pass
    
    async with async_session() as db:
        movie = await repo.get_movie(db, movie_id)
        
        if not movie:
            # Yangi kino yaratish
            await repo.create_movie(
                db,
                movie_id=movie_id,
                title=info["title"] or f"Kino {movie_id}",
                genre=info["genre"],
                year=info["year"],
                poster=poster_id,
                description=info["description"],
            )
            created += 1
            movie_created = True
        else:
            # Mavjud kinoni yangilash (agar bo'sh maydonlar bo'lsa)
            update_data = {}
            if info["title"] and not movie.title:
                update_data["title"] = info["title"]
            if info["genre"] and not movie.genre:
                update_data["genre"] = info["genre"]
            if info["year"] and not movie.year:
                update_data["year"] = info["year"]
            if poster_id and not movie.poster_file_id:
                update_data["poster_file_id"] = poster_id
            if info["description"] and not movie.description:
                update_data["description"] = info["description"]
            
            if update_data:
                await repo.update_movie(db, movie_id, **update_data)
            movie_created = False
        
        # Qism qo'shish (agar video bo'lsa)
        part_added = False
        if video_id:
            # Allaqachon shu video qo'shilganmi tekshirish
            existing_part = (
                await db.execute(
                    select(MoviePart).where(
                        MoviePart.movie_id == movie_id,
                        MoviePart.video_file_id == video_id,
                    )
                )
            ).scalar_one_or_none()
            
            if not existing_part:
                parts = await repo.get_movie_parts(db, movie_id)
                part_number = info["part_number"] or (len(parts) + 1)
                
                # Agar bu raqam band bo'lsa, keyingisini olish
                existing_number = (
                    await db.execute(
                        select(MoviePart).where(
                            MoviePart.movie_id == movie_id,
                            MoviePart.part_number == part_number,
                        )
                    )
                ).scalar_one_or_none()
                
                if existing_number:
                    part_number = max([p.part_number for p in parts] or [0]) + 1
                
                await repo.add_movie_part(
                    db,
                    movie_id=movie_id,
                    part_number=part_number,
                    title=info["title"] or f"{movie_id}-kino {part_number}-qism",
                    video_file_id=video_id,
                    poster=poster_id,
                    description=info["description"],
                )
                part_added = True
        
        await state.update_data(import_processed=processed, import_created=created)
        
        # Javob berish
        status_emoji = "🆕" if movie_created else "📝"
        await message.answer(
            f"{status_emoji} <b>Saqlandi!</b>\n\n"
            f"🆔 ID: <code>{movie_id}</code>\n"
            f"🎬 Nomi: {html.escape(info['title'] or f'Kino {movie_id}')}\n"
            f"🏷️ Janr: {html.escape(info['genre'] or '—')}\n"
            f"📅 Yil: {info['year'] or '—'}\n"
            f"🆕 Yangi kino: {'✅ Ha' if movie_created else '❌ Yo\'q'}\n"
            f"🎞️ Qism qo'shildi: {'✅ Ha' if part_added else '❌ Yo\'q'}\n\n"
            f"<i>Keyingi xabarni forward qiling yoki /done yuboring.</i>"
        )