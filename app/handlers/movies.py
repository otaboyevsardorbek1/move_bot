"""
Move Bot — Kino yuklash, qism qo'shish, o'chirish
"""
import html
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramAPIError
from sqlalchemy import select

from app.database.engine import async_session
from app.database.models import Movie, MoviePart
from app.utils.keyboards import panel_kb, panel_button_kb
from app.utils.states import MovieState
from app.utils.helpers import is_admin, get_setting, clean_username
from app.database.crud.movies import update_movie

router = Router()


def upload_menu(edit: bool = False):
    """Kino yuklash menyusi — tugmalar tahrirliq holatiga qarabubahdir"""
    rows = [
        [
            InlineKeyboardButton(text="✅ kino joylash", callback_data="oddiyk"),
            InlineKeyboardButton(text="➕ Qism qo'shish", callback_data="sseriya"),
        ],
        [InlineKeyboardButton(text="🗑 kinoni ochirish", callback_data="deletekino")],
    ]
    if edit:
        rows.append([InlineKeyboardButton(text="📝 Tahrirlash", callback_data="editkino")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def post_movie_to_channel(message: Message, movie_id: int, part_number: int, 
                                title: str, desc: str, photo: str):
    """Kinoni kanalga e'lon qilish"""
    channel = await get_setting("movie_channel", "")
    if not channel:
        return None
    me = await message.bot.get_me()
    caption = (
        "<b>🍿 Botga yangi kino joylandi!</b>\n"
        f"🎬 kino nomi: <b>{html.escape(title)}</b>\n"
        f"📄 kino haqida:\n<blockquote>{html.escape(desc)}</blockquote>\n"
        f"🔢 kino ID: <code>{movie_id}</code>\n"
        f"#️⃣ Qism: <code>{part_number}</code>\n"
        f"‼️ Bot manzili: @{me.username}\n"
        "<i>❗ Quyidagi tugma orqali kinoni tomosha qiling.</i>"
    )
    sent = await message.bot.send_photo(
        chat_id=channel,
        photo=photo,
        caption=caption,
        protect_content=False,
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="✨️ kinoni tomosha qilish", url=f"https://t.me/{me.username}?start={movie_id}")]
            ]
        ),
    )
    return sent.message_id


@router.message(F.text == "📥 kino Yuklash")
async def upload_text(message: Message):
    if not await is_admin(message.from_user.id):
        return
    await message.answer("<b>⁉️ Qaysi usulda kino yuklaysiz?</b>", reply_markup=upload_menu())


# ============ YANGI KINO ============

@router.callback_query(F.data == "oddiyk")
async def new_movie_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    channel = await get_setting("movie_channel", "")
    if not channel:
        await call.answer("⚠️ Kino kanal qo'shilmagan!", show_alert=True)
        return
    await state.set_state(MovieState.new_id)
    await call.message.answer("🔢 <b>Kino uchun ID raqam kiriting:</b>", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(MovieState.new_id))
async def new_movie_id(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqamli ID kiriting.")
        return
    movie_id = int(message.text.strip())
    async with async_session() as db:
        if await db.get(Movie, movie_id):
            await message.answer(f"❌ <code>{movie_id}</code> ID band. Boshqa ID kiriting.")
            return
    await state.update_data(movie_id=movie_id, part_number=1)
    await state.set_state(MovieState.new_name)
    await message.answer("✅ ID saqlandi.\n<b>Endi kino nomini kiriting:</b>")


@router.message(StateFilter(MovieState.new_name))
async def new_movie_name(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(title=message.text or "")
    await state.set_state(MovieState.new_photo)
    await message.answer("🖼️ <b>Kino posterini yuboring.</b>")


@router.message(StateFilter(MovieState.new_photo), F.photo)
async def new_movie_photo(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(photo=message.photo[-1].file_id)
    await state.set_state(MovieState.new_video)
    await message.answer("🎬 <b>Endi 1-qism MP4 videoni yuboring.</b>")


@router.message(StateFilter(MovieState.new_video), F.video)
async def new_movie_video(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(video=message.video.file_id)
    await state.set_state(MovieState.new_desc)
    await message.answer("📝 <b>Kino haqida ma'lumot kiriting.</b>")


@router.message(StateFilter(MovieState.new_desc))
async def new_movie_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    movie_id = int(data["movie_id"])
    title = data["title"]
    photo = data["photo"]
    video = data["video"]
    desc = message.text or ""
    
    async with async_session() as db:
        movie = Movie(
            id=movie_id,
            title=title,
            poster_file_id=photo,
            description=desc,
        )
        db.add(movie)
        await db.flush()
        db.add(
            MoviePart(
                movie_id=movie_id,
                part_number=1,
                title=title,
                video_file_id=video,
                poster_file_id=photo,
                description=desc,
                downloads=0,
            )
        )
        await db.commit()
    
    channel_msg_id = None
    try:
        channel_msg_id = await post_movie_to_channel(message, movie_id, 1, title, desc, photo)
        if channel_msg_id:
            async with async_session() as db:
                movie = await db.get(Movie, movie_id)
                movie.channel_message_id = channel_msg_id
                await db.commit()
    except TelegramAPIError as e:
        await message.answer(f"⚠️ Kino saqlandi, lekin kanalga e'lon qilinmadi:\n<code>{html.escape(str(e))}</code>")
    
    await state.clear()
    kb = None
    channel = clean_username(await get_setting("movie_channel", ""))
    if channel and channel_msg_id:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📢 kinoni Ko'rish", url=f"https://t.me/{channel}/{channel_msg_id}")]
            ]
        )
    await message.answer(
        f"<b>✅ Kino bazaga joylandi!</b>\n🔢 ID: <code>{movie_id}</code>",
        reply_markup=kb,
    )
    await message.answer("<b>✅ Admin paneliga qaytdingiz!</b>", reply_markup=panel_kb)


# ============ QISM QO'SHISH ============

@router.callback_query(F.data == "sseriya")
async def part_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(MovieState.part_movie_id)
    await call.message.answer("➕ <b>Qaysi kinoga qism qo'shasiz? Kino ID kiriting:</b>", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(MovieState.part_movie_id))
async def part_movie_id(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat ID kiriting.")
        return
    movie_id = int(message.text.strip())
    async with async_session() as db:
        if not await db.get(Movie, movie_id):
            await message.answer(f"❌ <code>{movie_id}</code> ID li kino topilmadi.")
            return
    await state.update_data(movie_id=movie_id)
    await state.set_state(MovieState.part_number)
    await message.answer(f"🎬 <b>{movie_id}</b> ID lik kinoga nechanchi qism qo'shasiz?")


@router.message(StateFilter(MovieState.part_number))
async def part_number(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Qism raqamini kiriting.")
        return
    await state.update_data(part_number=int(message.text.strip()))
    await state.set_state(MovieState.part_name)
    await message.answer("📄 <b>Qism nomini kiriting.</b>\nMasalan: <code>Naruto. 2-qism</code>")


@router.message(StateFilter(MovieState.part_name))
async def part_name(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(title=message.text or "")
    await state.set_state(MovieState.part_photo)
    await message.answer("🖼️ <b>Qism uchun rasm yuboring.</b>")


@router.message(StateFilter(MovieState.part_photo), F.photo)
async def part_photo(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(photo=message.photo[-1].file_id)
    await state.set_state(MovieState.part_video)
    await message.answer("🎬 <b>Endi qism videosini yuboring.</b>")


@router.message(StateFilter(MovieState.part_video), F.video)
async def part_video(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(video=message.video.file_id)
    await state.set_state(MovieState.part_desc)
    await message.answer("📝 <b>Qism haqida ma'lumot kiriting.</b>")


@router.message(StateFilter(MovieState.part_desc))
async def part_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    movie_id = int(data["movie_id"])
    part_number = int(data["part_number"])
    title = data["title"]
    photo = data["photo"]
    video = data["video"]
    desc = message.text or ""
    
    async with async_session() as db:
        part = (
            await db.execute(
                select(MoviePart).where(
                    MoviePart.movie_id == movie_id,
                    MoviePart.part_number == part_number,
                )
            )
        ).scalar_one_or_none()
        if part:
            part.title = title
            part.video_file_id = video
            part.poster_file_id = photo
            part.description = desc
            part.downloads = 0
        else:
            db.add(
                MoviePart(
                    movie_id=movie_id,
                    part_number=part_number,
                    title=title,
                    video_file_id=video,
                    poster_file_id=photo,
                    description=desc,
                    downloads=0,
                )
            )
        await db.commit()
    
    try:
        await post_movie_to_channel(message, movie_id, part_number, title, desc, photo)
    except TelegramAPIError as e:
        await message.answer(f"⚠️ Qism saqlandi, lekin kanalga e'lon qilinmadi:\n<code>{html.escape(str(e))}</code>")
    
    await state.clear()
    await message.answer(
        f"<b>✅ Qism saqlandi!</b>\n🔢 Kino ID: <code>{movie_id}</code>\n#️⃣ Qism: <code>{part_number}</code>",
        reply_markup=panel_kb,
    )


# ============ KINO O'CHIRISH ============

@router.callback_query(F.data == "deletekino")
async def delete_movie_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(MovieState.delete_id)
    await call.message.answer("🗑 <b>O'chiriladigan kino ID sini kiriting:</b>", reply_markup=panel_button_kb)
    await call.answer()


@router.callback_query(F.data == "editkino")
async def edit_movie_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(MovieState.edit_id)
    await call.message.answer("📝 <b>Tahrirlash uchun kino ID sini kiriting:</b>", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(MovieState.delete_id))
async def delete_movie_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat ID kiriting.")
        return
    movie_id = int(message.text.strip())
    async with async_session() as db:
        movie = await db.get(Movie, movie_id)
        if movie:
            await db.delete(movie)
            await db.commit()
            text = f"✅ <code>{movie_id}</code> ID li kino o'chirildi."
        else:
            text = f"⚠️ <code>{movie_id}</code> ID li kino topilmadi."
    await state.clear()
    await message.answer(text, reply_markup=panel_kb)


@router.message(StateFilter(MovieState.edit_id))
async def edit_movie_id(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat ID kiriting.")
        return
    movie_id = int(message.text.strip())
    async with async_session() as db:
        movie = await db.get(Movie, movie_id)
        if not movie:
            await message.answer(f"❌ <code>{movie_id}</code> ID li kino topilmadi.")
            return
    await state.update_data(edit_movie_id=movie_id)
    await state.set_state(MovieState.edit_field)
    # Boshlang'ich menyu: qaysi maydonni tahrir qilamiz?
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Nom", callback_data="edit_title|{movie_id}".format(movie_id=movie_id))],
        [InlineKeyboardButton(text="🏷️ Janr", callback_data="edit_genre|{movie_id}".format(movie_id=movie_id))],
        [InlineKeyboardButton(text="📅 Yil", callback_data="edit_year|{movie_id}".format(movie_id=movie_id))],
        [InlineKeyboardButton(text="🌍 Davlat", callback_data="edit_country|{movie_id}".format(movie_id=movie_id))],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="upload_menu")],
    ])
    await message.answer(f"📽 <b>{movie_id}</b> ID li kino tahrir qilinayapti.\nQaysi maydonni o'zgartirmoqchisiz?", reply_markup=kb)


@router.callback_query(F.data.startswith("edit_title|") | F.data.startswith("edit_genre|") | F.data.startswith("edit_year|") | F.data.startswith("edit_country|"))
async def edit_field_callback(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    data = call.data.split("|")
    field = data[0].replace("edit_", "")
    movie_id = int(data[1])
    await state.update_data(edit_movie_id=movie_id, edit_field=field)
    
    prompts = {
        "title": "📝 Yangi nomni kiriting:",
        "genre": "🏷️ Yangi janrni kiriting (action, drama, comedy, horror, thriller):",
        "year": "📅 Yangi yilni kiriting (masalan: 2025):",
        "country": "🌍 Yangi davlatni kiriting:",
    }
    
    await call.message.answer(prompts.get(field, "Yangi qiymatni kiriting:"))
    await state.set_state(MovieState.edit_field)
    await call.answer()


@router.message(StateFilter(MovieState.edit_field), F.text)
async def edit_field_text(message: Message, state: FSMContext):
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
    }
    
    if field not in field_map:
        await message.answer("❌ Noma'lum maydon.")
        await state.clear()
        return
    
    async with async_session() as db:
        ok = await update_movie(db, movie_id, **{field_map[field]: value})
        if ok:
            await repo.log_admin_action(
                db, message.from_user.id, "edit_movie",
                target=str(movie_id), details=f"{field}={str(value)[:50]}"
            )
    
    await state.clear()
    await message.answer("✅ Kino yangilandi!")
    await message.answer("<b>✅ Admin paneliga qaytdingiz!</b>", reply_markup=panel_kb)


@router.message(StateFilter(MovieState.edit_field), F.photo)
async def edit_field_photo(message: Message, state: FSMContext):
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
    await message.answer("<b>✅ Admin paneliga qaytdingiz!</b>", reply_markup=panel_kb)


@router.message(StateFilter(MovieState.edit_field), F.video)
async def edit_field_video(message: Message, state: FSMContext):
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
    await message.answer("<b>✅ Admin paneliga qaytdingiz!</b>", reply_markup=panel_kb)