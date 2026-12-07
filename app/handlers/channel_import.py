"""
Move Bot — Kanal orqali import
Telegram kanaldan kinolarni avtomat yuklash va bazaga saqlash
"""
import re
import html
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database.models import Channel, Movie, MoviePart
from app.database.crud.movies import create_movie, add_movie_part, get_movie_parts, get_movie, list_all_movies
from app.utils.helpers import is_admin, clean_username, bot_is_channel_admin
from app.utils.states import ImportState, ChannelState

router = Router()


# ============ KANAL SECQISH ============

@router.callback_query(F.data == "import_from_channel")
async def import_from_channel_start(call: CallbackQuery, state: FSMContext):
    """Importdan so'qish - kanal tanlash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ImportState.waiting_channel)
    await call.message.answer(
        "📥 <b>Importdan so'qish:</b>\n\n"
        "Import qilinadigan kanaldan birini tanlang:",
        reply_markup=await _channel_selection_kb(),
    )
    await call.answer()


async def _channel_selection_kb():
    """Kanallar ro'yxati klaviaturasi"""
    async with async_session() as db:
        channels = (await db.execute(select(Channel).order_by(Channel.id))).scalars().all()
    if not channels:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="❌ Kanalar yo'q", callback_data="no_channels")],
                [InlineKeyboardButton(text="◀️ Orqaga", callback_data="admin_import")],
            ]
        )
    kb = []
    for ch in channels:
        title = f"@{ch.username}" if ch.kind == "public" else f"ID: {ch.chat_id}"
        kb.append([InlineKeyboardButton(text=f"📢 {title}", callback_data=f"ch_import_{ch.id}")])
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="admin_import")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


# ============ KANAL IDSINI YUBORISH ============

@router.callback_query(F.data.startswith("ch_import_"))
async def import_channel_select(call: CallbackQuery, state: FSMContext):
    """Kanal tanlangan - import boshlash"""
    if not await is_admin(call.from_user.id):
        return
    # callback_data format: "ch_import_{ch_id}"
    data_parts = call.data.split("_")
    if len(data_parts) < 3:
        await call.answer("❌ Noto'g'ri ma'lumot formati.", show_alert=True)
        return
    ch_id = int(data_parts[2])
    await state.update_data(channel_id=ch_id)
    
    # Kanal haqida ma'lumot
    async with async_session() as db:
        ch = await db.get(Channel, ch_id)
    
    if not ch:
        await call.answer("❌ Kanal topilmadi.", show_alert=True)
        return
    
    await state.set_state(ImportState.waiting_messages)
    await call.message.answer(
        f"✅ <b>Kanal tanlandi:</b> {html.escape(str(ch))}\n\n"
        f"Kanaldan kinolarni yuklash boshlandi.\n"
        f"Iltimos, kanaldan <b>3-5 ta kinoga teng message</b> yuboring.\n\n"
        f"Quyida quyidagi ma'lumotlarni avtomatik ajratib olamiz:\n"
        f"• Kino ID (agar nomorda captionda yoki fayl nomi ichida)\n"
        f"• Kino nomi\n"
        f"• Zanrlanma (genre)\n"
        f"• Poster rasm (masalan, birinchi xabardagi rasm)\n"
        f"• Qismlar (agar bo'lsa)",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⏸️ Toxtatish", callback_data="import_pause")],
                [InlineKeyboardButton(text="◀️ Orqaga", callback_data="import_from_channel")],
            ]
        ),
    )
    await call.answer()


# ============ XABARLARNI QABUL QILISH ============

@router.message(StateFilter(ImportState.waiting_messages))
async def import_messages_handler(message: Message, state: FSMContext):
    """Kanaldan kelayotgan xabarlarni qayta ishlash va bazaga saqlash"""
    if not await is_admin(message.from_user.id):
        return
    if message.chat.type != "private":
        await message.answer("❌ Bu buyig personal xabarlar bilan amalga oshirilishi kerak.")
        return
    
    text = message.text or ""
    caption = message.caption or ""
    full_text = f"{text} {caption}".strip()
    
    # Kino ID ni ajratib olish (habar matnida ID yoki fayl nomi)
    movie_id: int | None = None
    movie_id_match = re.search(r"(?:id|#)(\d+)", full_text, re.IGNORECASE)
    if movie_id_match:
        movie_id = int(movie_id_match.group(1))
    
    # Kino nomini ajratib olish (ba'zi kanallarda captionda bo'ladi)
    title: str | None = None
    title_match = re.search(r'"([^"]+)"', full_text)
    if not title_match:
        title_match = re.search(r"Kino[:\s]+(\S+)", full_text, re.IGNORECASE)
    if not title_match:
        title_match = re.search(r"(?:kino|film)[:\s]+(\S+)", full_text, re.IGNORECASE)
    if title_match:
        title = title_match.group(1).strip()
    
    # Zanrlanma
    genre: str | None = None
    genre_match = re.search(r'"([^"]+)"', full_text)
    if not genre_match:
        genre_match = re.search(r"janr[:\s]+(\w+)", full_text, re.IGNORECASE)
    if genre_match:
        genre = genre_match.group(1).strip()
    
    # Poster rasm ID (photo yoki video thumbnail)
    poster_file_id: str | None = None
    # Fayl ID (video yoki rasm)
    video_file_id: str | None = None
    
    if message.photo:
        poster_file_id = message.photo[-1].file_id  # Eng kuchi raqamli photo
    elif message.video:
        video_file_id = message.video.file_id
        # Video dan poster olish mumkin (thumbnail)
        if message.video and message.video.thumbnail:
            poster_file_id = message.video.thumbnail.file_id
    
    # Yangi kino qo'shish yoki oldingi bilan birlashtirish
    async with async_session() as db:
        # Agar movie_id yo'q bo'lsa, yangi kino yaratamiz
        if not movie_id:
            await message.answer("⚠️ Kino ID topilmadi. Xabarda ID matnini yoki #ID ko'rinishida yozing.")
            return
        
        # Allaqachon bazada bucha kino mavjudligini tekshiramiz
        existing_movie = await get_movie(db, movie_id)
        
        if not existing_movie:
            # Yangi kino yaratish (poster bilan)
            await create_movie(
                db,
                movie_id=movie_id,
                title=title or f"Kino {movie_id}",
                genre=genre or "unknown",
                year=2024,
                poster=poster_file_id,  # Poster saqlanadi
            )
            created_new = True
        else:
            created_new = False
        
        # Video/qismni saqlash
        if video_file_id or poster_file_id:
            # Avvalgi qismlar sonini topamiz
            parts = await get_movie_parts(db, movie_id)
            next_part_number = len(parts) + 1
            
            await add_movie_part(
                db,
                movie_id=movie_id,
                part_number=next_part_number,
                title=title or f"Kino {movie_id}",
                video_file_id=video_file_id,
                poster=poster_file_id,
                description=full_text[:300] if full_text else None,
            )
        
        status = "yangi kino yaratildi" if created_new else "qism qo'shildi"
        parts_count = len(parts) + 1 if not created_new else 1
        await message.answer(
            f"✅ <b>Muvaffaqiyatli saqlandi!</b>\n"
            f"Quyidagilar saqlanadi: {status}\n"
            f"ID: <code>{movie_id}</code>\n"
            f"Nomi: {html.escape(title or 'Noma\u0027lum')}\n"
            f"Qismlar soni: {parts_count}"
        )
    
    # Keyingi xabar yoki toxtashish so'rovini kuzatamiz
    await state.clear()


# ============ KINO YUBORISH (Bazadan olish) ============

@router.callback_query(F.data.startswith("send_movie_"))
async def send_movie_from_db(call: CallbackQuery, state: FSMContext):
    """Bazadans kino yuborish"""
    if not await is_admin(call.from_user.id):
        return
    
    # Kino ID ni callback dan olish
    data_parts = call.data.split("_")
    if len(data_parts) < 3:
        await call.answer("❌ Noto'g'ri ma'lumot formati.", show_alert=True)
        return
    movie_id = int(data_parts[2])
    
    async with async_session() as db:
        movie = await get_movie(db, movie_id)
        if not movie:
            await call.answer("❌ Kino bazada topilmadi.", show_alert=True)
            return
        
        parts = await get_movie_parts(db, movie_id)
    
    if not parts:
        await call.message.answer("❌ Bu kinoda hali qismlar yo'q.")
        await call.answer()
        return
    
    # Agar faqat 1 qism bo'lsa
    if len(parts) == 1:
        part = parts[0]
        caption = (
            f"<b>🍿 kino nomi: {html.escape(movie.title)}</b>\n"
            f"kino haqida:\n<blockquote>{html.escape(part.description or '')}</blockquote>\n"
            f"Id: <code>{movie.id}</code>\n"
            f"#️⃣ Qism: <code>{part.part_number}</code>\n"
            f"🗂 Yuklashlar soni: {part.downloads or 0}\n"
            f"🤖 Bizning bot: @{call.bot.username}"
        )
        
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📋 Ulashish", url=f"https://t.me/share/url?url=https://t.me/{call.bot.username}?start={movie.id}&movie_title={movie.title}")]
            ]
        )
        
        try:
            await call.bot.send_video(
                chat_id=call.from_user.id,
                video=part.video_file_id,
                caption=caption,
                protect_content=True,
                reply_markup=kb if len(parts) == 1 else None,
            )
        except Exception as e:
            await call.message.answer(f"❌ Video yuborishda xatolik: {str(e)[:200]}")
    
    # Agar bir nechta qism bo'lsa (qismlar tuzilmasi)
    else:
        # Birinchi qismni yuboramiz
        part = parts[0]
        all_parts_text = ""
        for p in parts:
            all_parts_text += f"<b>Qism {p.part_number}:</b> {html.escape(p.description or '')[:100]}...\n"
        
        caption = (
            f"<b>🍿 kino nomi: {html.escape(movie.title)}</b>\n"
            f"{len(parts)} ta qismdan tashkil topgan kino\n"
            f"{all_parts_text}"
            f"Id: <code>{movie.id}</code>"
        )
        
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="▶️ Birinchi qism", callback_data=f"play_part_{movie_id}_1")],
                [InlineKeyboardButton(text="📋 Barcha qismlar", callback_data=f"list_parts_{movie_id}")],
            ]
        )
        
        try:
            await call.bot.send_video(
                chat_id=call.from_user.id,
                video=part.video_file_id,
                caption=caption,
                protect_content=True,
                reply_markup=kb,
            )
        except Exception as e:
            await call.message.answer(f"❌ Video yuborishda xatolik: {str(e)[:200]}")
    
    await call.answer()


# ============ QISMIN O'RNI INLINE DAVONI ============

@router.callback_query(F.data.startswith("play_part_"))
async def play_part(call: CallbackQuery, state: FSMContext):
    """Kino qismini o'ynash (inline)"""
    if not await is_admin(call.from_user.id):
        return
    
    data_parts = call.data.split("_")
    if len(data_parts) < 4:
        await call.answer("❌ Noto'g'ri ma'lumot formati.", show_alert=True)
        return
    
    movie_id = int(data_parts[2])
    part_number = int(data_parts[3])
    
    async with async_session() as db:
        parts = await get_movie_parts(db, movie_id)
        part = None
        for p in parts:
            if p.part_number == part_number:
                part = p
                break
    
    if not part:
        await call.message.answer("❌ Qism topilmadi.")
        await call.answer()
        return
    
    # Keyingi/qoldiq qismlarni ko'rsatish
    next_part = part_number + 1 if part_number < len(parts) else None
    prev_part = part_number - 1 if part_number > 1 else None
    
    caption = (
        f"<b>🍿 kino nomi: {html.escape(part.title or '')}</b>\n"
        f"Qism {part.part_number} from {len(parts)}\n"
        f"🗂 Yuklashlar: {part.downloads or 0}"
    )
    
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            []  # Tugmalar qo'shiladi keyin
        ]
    )
    
    # Tugmalarni o'rnatamiz
    row = []
    if prev_part:
        row.append(InlineKeyboardButton(text="⏪ Oldingi", callback_data=f"play_part_{movie_id}_{prev_part}"))
    row.append(InlineKeyboardButton(text="▶️ Yuborish", callback_data=f"send_part_{movie_id}_{part_number}"))
    if next_part:
        row.append(InlineKeyboardButton(text="Keyingi ⏩", callback_data=f"play_part_{movie_id}_{next_part}"))
    
    if row:
        kb.inline_keyboard = [row]
    
    try:
        await call.message.answer_video(
            video=part.video_file_id,
            caption=caption,
            protect_content=True,
        )
    except Exception as e:
        await call.message.answer(f"❌ Qism yuborishda xatolik: {str(e)[:200]}")
    
    await call.answer()


@router.callback_query(F.data.startswith("send_part_"))
async def send_part_action(call: CallbackQuery, state: FSMContext):
    """Belgi qismni yuborish"""
    if not await is_admin(call.from_user.id):
        return
    
    data_parts = call.data.split("_")
    if len(data_parts) < 4:
        await call.answer("❌ Noto'g'ri ma'lumot formati.", show_alert=True)
        return
    
    movie_id = int(data_parts[2])
    part_number = int(data_parts[3])
    
    async with async_session() as db:
        from app.database.crud.movies import get_movie_parts
        parts = await get_movie_parts(db, movie_id)
        part = None
        for p in parts:
            if p.part_number == part_number:
                part = p
                break
    
    if not part:
        await call.message.answer("❌ Qism topilmadi.")
        await call.answer()
        return
    
    caption = (
        f"<b>🍿 kino nomi: {html.escape(part.title or '')}</b>\n"
        f"Qism {part.part_number}\n"
        f"🗂 Yuklashlar: {part.downloads or 0}"
    )
    
    try:
        await call.message.bot.send_video(
            chat_id=call.from_user.id,
            video=part.video_file_id,
            caption=caption,
            protect_content=True,
        )
        # Yuklash sonini oshiramiz
        from app.database.crud.movies import increment_part_downloads
        await increment_part_downloads(db, movie_id, part_number)
    except Exception as e:
        await call.message.answer(f"❌ Yuborishda xatolik: {str(e)[:200]}")
    
    await call.answer()


# ============ BARCHA QISMLAR RO'YXATI ============

@router.callback_query(F.data.startswith("list_parts_"))
async def list_parts(call: CallbackQuery, state: FSMContext):
    """Barcha qismlarni ro'yxatdan olish"""
    if not await is_admin(call.from_user.id):
        return
    
    data_parts = call.data.split("_")
    if len(data_parts) < 3:
        await call.answer("❌ Noto'g'ri ma'lumot formati.", show_alert=True)
        return
    movie_id = int(data_parts[2])
    
    async with async_session() as db:
        parts = await get_movie_parts(db, movie_id)
        movie = await get_movie(db, movie_id)
    
    if not parts:
        await call.message.answer("❌ Bu kinoda hali qismlar yo'q.")
        await call.answer()
        return
    
    text = f"<b>🎬 {html.escape(movie.title or 'Noma\u0027lum')}</b> - {len(parts)} ta qism\n\n"
    for p in parts:
        text += f"<b>Qism {p.part_number}:</b> {html.escape(p.description or '')[:80]}...\n"
    
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="▶️ Barcha qismlarni yuborish", callback_data=f"send_all_parts_{movie_id}")],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data=f"send_movie_{movie_id}")],
        ]
    )
    
    await call.message.answer(text, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("send_all_parts_"))
async def send_all_parts(call: CallbackQuery, state: FSMContext):
    """Barcha qismlarni o'rdek yuborish"""
    if not await is_admin(call.from_user.id):
        return
    
    data_parts = call.data.split("_")
    if len(data_parts) < 4:
        await call.answer("❌ Noto'g'ri ma'lumot formati.", show_alert=True)
        return
    movie_id = int(data_parts[3])
    
    async with async_session() as db:
        parts = await get_movie_parts(db, movie_id)
    
    if not parts:
        await call.message.answer("❌ Kinoda qismlar yo'q.")
        await call.answer()
        return
    
    # Barcha qismlarni ketma-ket yuboramiz
    sent_count = 0
    for i, part in enumerate(parts, 1):
        movie = await get_movie(db, movie_id)
        caption = (
            f"<b>🍿 kino nomi:</b> {html.escape(movie.title or '')}\n"
            f"Qism {part.part_number} from {len(parts)}\n"
        )
        
        try:
            await call.message.bot.send_video(
                chat_id=call.from_user.id,
                video=part.video_file_id,
                caption=caption,
                protect_content=True,
            )
            sent_count += 1
        except Exception:
            pass  # Agar yuborib bo'lmasa davom etamiz
    
    await call.message.answer(f"✅ {sent_count} ta qism yuborildi.")
    await call.answer()


# ============ TOXATISH ============

@router.callback_query(F.data == "import_pause")
async def import_pause(call: CallbackQuery, state: FSMContext):
    """Import to'xtatish"""
    if not await is_admin(call.from_user.id):
        return
    await state.clear()
    await call.message.answer("⏸️ Import to'xtatildi.", reply_markup=InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🔄 Davom etish", callback_data="import_from_channel")]]
    ))
    await call.answer()