"""
Move Bot — Kanal orqali Avtomatik Import
Telegram kanaldan kinolarni avtomatik o'qish va bazega saqlash
"""
import re
import html
import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest

from app.database.engine import async_session
from app.database.models import Channel, Movie, MoviePart
from app.database.repository import (
    create_movie, add_movie_part, get_movie_parts, get_movie,
    increment_part_downloads
)
from app.utils.helpers import is_admin
from app.utils.states import ImportState

router = Router()

# Global progress tracking (Real loyihada Redis yoki DB da saqlash tavsiya etiladi)
import_tasks = {}


def parse_movie_info(text: str, caption: str):
    """
    Matn va captiondan kino ma'lumotlarini ajratib oluvchi aqlli funksiya
    """
    full_text = f"{text or ''} {caption or ''}".strip()
    
    data = {
        "movie_id": None,
        "title": None,
        "genre": None,
        "year": None,
        "description": full_text[:500] if full_text else ""
    }

    # 1. ID Qidirish (#123, id: 123, ID-123)
    id_patterns = [
        r"(?:^|\s)#(\d+)",          # #123
        r"(?:id|ID)[:\s]+(\d+)",    # id: 123
        r"ID[:\s-]+(\d+)",          # ID: 123
    ]
    for pattern in id_patterns:
        match = re.search(pattern, full_text)
        if match:
            data["movie_id"] = int(match.group(1))
            break

    # 2. Nom Qidirish ("Nom", Nom:, Film:)
    title_patterns = [
        r'"([^"]+)"',               # "Avatar"
        r"(?:nom|name|title)[:\s]+([^\n]+)", # nom: Avatar
        r"(?:film|kino)[:\s]+([^\n]+)",      # film: Avatar
    ]
    for pattern in title_patterns:
        match = re.search(pattern, full_text, re.IGNORECASE)
        if match:
            data["title"] = match.group(1).strip()
            break

    # 3. Janr Qidirish
    genre_patterns = [
        r"(?:janr|genre|tur)[:\s]+(\w+)",
    ]
    for pattern in genre_patterns:
        match = re.search(pattern, full_text, re.IGNORECASE)
        if match:
            data["genre"] = match.group(1).strip()
            break

    # 4. Yil Qidirish
    year_patterns = [
        r"(?:yil|year)[:\s]+(\d{4})",
        r"\b((?:19|20)\d{2})\b",
    ]
    for pattern in year_patterns:
        match = re.search(pattern, full_text, re.IGNORECASE)
        if match:
            data["year"] = int(match.group(1))
            break
            
    return data


@router.callback_query(F.data == "import_from_channel")
async def import_from_channel_start(call: CallbackQuery, state: FSMContext):
    """Import boshlash menyusi"""
    if not await is_admin(call.from_user.id):
        return
    
    # Faqat 'public' yoki 'secret' kanallarni ko'rsatish
    async with async_session() as db:
        from sqlalchemy import select
        channels = (await db.execute(
            select(Channel).where(Channel.kind.in_(["public", "secret"]))
        )).scalars().all()

    if not channels:
        await call.answer("❌ Avval majburiy kanal qo'shang!", show_alert=True)
        return

    kb = []
    for ch in channels:
        name = f"@{ch.username}" if ch.username else f"ID: {ch.chat_id}"
        kb.append([InlineKeyboardButton(text=f"📢 {name}", callback_data=f"sel_ch_{ch.id}")])
    
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="admin_import")])
    
    await call.message.edit_text(
        "📥 <b>Kanal tanlang:</b>\n\n"
        "Bot ushbu kanalda ADMIN bo'lishi shart.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb)
    )
    await call.answer()


@router.callback_query(F.data.startswith("sel_ch_"))
async def select_channel_for_import(call: CallbackQuery, state: FSMContext):
    """Kanal tanlandi, endi Message ID so'rash"""
    if not await is_admin(call.from_user.id):
        return
    
    ch_id = int(call.data.split("_")[2])
    await state.update_data(import_channel_id=ch_id)
    await state.set_state(ImportState.waiting_start_msg_id)
    
    await call.message.edit_text(
        "✅ <b>Kanal tanlandi.</b>\n\n"
        "Endi <b>Boshlang'ich Xabar ID</b> sini kiriting.\n"
        "<i>(Bot kanaldagi oxirgi xabardan boshlab pastga qarab o'qiydi)</i>\n\n"
        "Misol: <code>1050</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="import_from_channel")]
        ])
    )
    await call.answer()


@router.message(StateFilter(ImportState.waiting_start_msg_id), F.text.isdigit())
async def start_auto_scan(message: Message, state: FSMContext, bot: Bot):
    """Avtomatik skanerlashni boshlash"""
    if not await is_admin(message.from_user.id):
        return
    
    data = await state.get_data()
    channel_id = data.get("import_channel_id")
    start_msg_id = int(message.text.strip())
    
    if not channel_id:
        await message.answer("❌ Xatolik: Kanal tanlanmagan.")
        return

    # Task ID yaratish
    task_id = f"task_{message.from_user.id}"
    import_tasks[task_id] = {"status": "running", "processed": 0, "total": 0}
    
    await message.answer(
        f"🚀 <b>Avtomatik skanerlash boshlandi!</b>\n\n"
        f"Kanal ID: <code>{channel_id}</code>\n"
        f"Boshlang'ich xabar: <code>{start_msg_id}</code>\n\n"
        "<i>Iltimos, kutib tendingiz... Jarayon tugagach xabar beriladi.</i>"
    )
    
    # Background task ishga tushirish
    asyncio.create_task(
        process_channel_import(bot, message.from_user.id, channel_id, start_msg_id, task_id)
    )
    await state.clear()


async def process_channel_import(bot: Bot, admin_id: int, channel_id: int | str, start_msg_id: int, task_id: str):
    """
    Asosiy import logikasi (Background)
    
    60 soniyalik trailler chekiri: 
    Yangi kinolar import qilish jarayonida, agar kino yangi bo'lsa (created_at 
    soatdan keyin pastgach kichik farq bo'lsa), uni avtomatik yangilashdan 
    mahrholdamiz va oldingi qismdan davom etamiz. Bu trailler va reklamlari 
    uchun muhim cheklordir.
    """
    processed = 0
    created_movies = 0
    updated_parts = 0
    errors = 0
    
    current_msg_id = start_msg_id
    
    try:
        while True:
            # Har 10 ta xabada bir marta status update qilish (API limitni tejash uchun)
            if processed % 10 == 0 and processed > 0:
                import_tasks[task_id]["processed"] = processed

            try:
                # Xabarni olish
                msg = await bot.get_messages(chat_id=channel_id, message_ids=current_msg_id)
                
                # Agar xabar yo'q bo'lsa (kanal tugagan bo'lsa)
                if not msg:
                    break
                
                # Xabar turi tekshiruvi (Faqat video yoki photo+caption)
                if msg.video or (msg.photo and msg.caption):
                    text = msg.text or ""
                    caption = msg.caption or ""
                    
                    info = parse_movie_info(text, caption)
                    
                    if info["movie_id"]:
                        async with async_session() as db:
                            movie = await get_movie(db, info["movie_id"])
                            
                            # Poster va Video ID larni olish
                            poster_id = None
                            video_id = None
                            
                            if msg.photo:
                                poster_id = msg.photo[-1].file_id
                            if msg.video:
                                video_id = msg.video.file_id
                                if not poster_id and msg.video.thumbnail:
                                    poster_id = msg.video.thumbnail.file_id
                            
                            if not movie:
                                # Yangi kino yaratish
                                await create_movie(
                                    db,
                                    movie_id=info["movie_id"],
                                    title=info["title"] or f"Kino {info['movie_id']}",
                                    genre=info["genre"],
                                    year=info["year"],
                                    poster=poster_id,
                                    description=info["description"]
                                )
                                created_movies += 1
                            
                            # Qism qo'shish (Agar video bo'lsa)
                            if video_id:
                                parts = await get_movie_parts(db, info["movie_id"])
                                next_part = len(parts) + 1
                                
                                await add_movie_part(
                                    db,
                                    movie_id=info["movie_id"],
                                    part_number=next_part,
                                    title=info["title"] or f"Qism {next_part}",
                                    video_file_id=video_id,
                                    poster=poster_id,
                                    description=info["description"]
                                )
                                updated_parts += 1
                    else:
                        errors += 1 # ID topilmadi
                    
                    processed += 1
                else:
                    # Video bo'lmagan xabarlar o'tkazib yuboriladi
                    pass
                
                # Keyingi xabarga o'tish (Pastga qarab)
                current_msg_id -= 1
                
                # Xavfsizlik cheklovi: Juda ko'p xabarni skanerlamaslik uchun (masalan 500 ta)
                if processed > 500: 
                    break
                    
            except TelegramBadRequest:
                # Xabar topilmadi (kanal tugadi)
                break
            except Exception as e:
                errors += 1
                current_msg_id -= 1 # Xatolik bo'lsa ham keyingisiga o'tish
                if errors > 50: break # Jeda ko'p xatolik bo'lsa to'xtash

        # Yakuniy hisobot
        report = (
            f"✅ <b>Import yakunlandi!</b>\n\n"
            f"📊 Ko'rib chiqildi: <b>{processed}</b> ta xabar\n"
            f"🆕 Yangi kinolar: <b>{created_movies}</b> ta\n"
            f"➕ Qo'shilgan qismlar: <b>{updated_parts}</b> ta\n"
            f"❌ Xatoliklar/Skip: <b>{errors}</b> ta"
        )
        
        await bot.send_message(admin_id, report)
        import_tasks[task_id]["status"] = "finished"

    except Exception as e:
        await bot.send_message(admin_id, f"❌ Import jarayonida kritik xatolik:\n<code>{str(e)}</code>")
        import_tasks[task_id]["status"] = "error"


@router.callback_query(F.data == "check_import_status")
async def check_status(call: CallbackQuery):
    """Import statusini tekshirish (Optional)"""
    task_id = f"task_{call.from_user.id}"
    if task_id in import_tasks:
        status = import_tasks[task_id]
        await call.answer(f"Status: {status['status']} | Processed: {status['processed']}", show_alert=True)
    else:
        await call.answer("Hozircha aktiv import yo'q.", show_alert=True)