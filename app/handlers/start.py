"""
Move Bot — /start, /help, checksuv, get_part handlerlari
"""
from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.filters.command import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.config import settings
from app.utils.helpers import (
    mention,
    is_admin,
    get_setting,
    clean_username,
    get_missing_channels,
    send_movie_by_id,
    send_part,
)

router = Router()


async def send_welcome(message: Message):
    """Start xabarini yuborish"""
    movie_channel = clean_username(await get_setting("movie_channel", ""))
    rows = []
    # send_welcome funksiyasida rows ga quyidagini qo'shing:
    rows.append([InlineKeyboardButton(text="👤 Menyu", callback_data="user_menu")])
    if movie_channel:
        rows.append(
            [
                InlineKeyboardButton(
                    text="🔎 kino kodlari",
                    url=f"https://t.me/{movie_channel}",
                )
            ]
        )
    
    if await is_admin(message.from_user.id):
        rows.append([InlineKeyboardButton(text="🗄 Boshqaruv paneli", callback_data="boshqar")])
    
    await message.answer(
        text=(
            f"😊 Assalomu alaykum, {mention(message.from_user)}!\n\n"
            f"<blockquote>Agar foydalanishda qiyinchilik bo'lsa yoki administrator bilan "
            f"aloqaga chiqmoqchi bo'lsangiz — /help buyrug'ini yuboring.</blockquote>\n"
            f"<b>🎬 Iltimos, kino kodingizni yuboring:</b>"
        ),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows) if rows else None,
    )


@router.message(CommandStart())
async def start_handler(message: Message, command: CommandObject, state: FSMContext):
    """ /start handler """
    await state.clear()
    
    # /start {movie_id} — kinoni to'g'ridan-to'g'ri yuborish
    if command.args and command.args.strip().isdigit():
        await send_movie_by_id(message.bot, message.chat.id, int(command.args.strip()))
        return
    
    await send_welcome(message)


@router.message(Command("help"))
async def help_handler(message: Message):
    """ /help handler """
    await message.answer(
        text=(
            "<b>📖 Yordam</b>\n\n"
            "/help — Yordam ma'lumotlari\n"
            "/dev — Dasturchi va texnologiya ma'lumotlari\n"
            "/panel — Admin paneli (faqat adminlar)\n\n"
            "🔧 Bot funktsiyalari:\n"
            "• Kino qidirish va ko'rish\n"
            "• Kino yuklash va boshqarish\n"
            "• statistika va tarix\n\n"
            "📞 Texnik yordam: @HD_KINO_SUPPORT"
        ),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")],
                [InlineKeyboardButton(text="📊 Statistika", callback_data="stats")]
            ]
        ),
    )


@router.message(F.text == "◀️ Orqaga")
async def back_handler(message: Message, state: FSMContext):
    """Orqaga tugmasi"""
    await state.clear()
    await message.answer(
        f"Assalomu alaykum, {mention(message.from_user)}\n<b>kino kodini yuboring:</b>"
    )


@router.callback_query(F.data == "checksuv")
async def check_subscription_callback(call: CallbackQuery, state: FSMContext):
    """Majburiy obuna tekshirish tugmasi"""
    try:
        await call.message.delete()
    except Exception:
        pass
    
    missing, kb = await get_missing_channels(call.bot, call.from_user.id)
    if missing:
        await call.message.answer(
            "⚠️ <b>Hali barcha majburiy kanallarga obuna bo'lmadingiz!</b>",
            reply_markup=kb,
        )
        await call.answer("❌ Obuna tasdiqlanmadi", show_alert=True)
        return
    
    # Oldin saqlangan kino ID ni tekshirish
    data = await state.get_data()
    pending_movie_id = data.get("pending_movie_id")
    await state.clear()
    
    await call.message.answer("<b>✅ Obunangiz tasdiqlandi!</b>")
    
    if pending_movie_id:
        await send_movie_by_id(call.bot, call.message.chat.id, int(pending_movie_id))
    else:
        await call.message.answer(
            f"Assalomu alaykum, {mention(call.from_user)}\n<b>kino kodini yuboring:</b>"
        )
    
    await call.answer()


@router.callback_query(F.data.startswith("get_part|"))
async def get_part_callback(call: CallbackQuery):
    """Kino qismini yuborish"""
    try:
        _, movie_id, part_number = call.data.split("|")
        ok = await send_part(
            call.bot,
            call.message.chat.id,
            int(movie_id),
            int(part_number),
        )
        if ok:
            await call.answer(f"{part_number}-qism yuborildi.")
        else:
            await call.answer(f"❌ {part_number}-qism topilmadi!", show_alert=True)
    except Exception:
        await call.answer("❌ Xatolik yuz berdi.", show_alert=True)


@router.message(StateFilter(None), F.text.regexp(r"^\d+$"))
async def search_movie_by_code(message: Message):
    """Raqamli kino kodi bo'yicha qidirish"""
    await send_movie_by_id(message.bot, message.chat.id, int((message.text or "").strip()))

# ============ USER MENU (to'liq) ============

@router.callback_query(F.data == "user_menu")
async def user_menu(call: CallbackQuery):
    """Foydalanuvchi menyusi"""
    await call.message.edit_text(
        "<b>👤 Menyu:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🔍 Qidiruv", callback_data="user_search"),
                InlineKeyboardButton(text="❤️ Sevimlilar", callback_data="my_favorites"),
            ],
            [
                InlineKeyboardButton(text="📖 Tarix", callback_data="my_history"),
                InlineKeyboardButton(text="👤 Profil", callback_data="my_profile"),
            ],
            [
                InlineKeyboardButton(text="🔥 Trending", callback_data="user_trending"),
                InlineKeyboardButton(text="🆕 Yangilar", callback_data="user_new"),
            ],
            [
                InlineKeyboardButton(text="🎲 Tasodifiy", callback_data="user_random"),
                InlineKeyboardButton(text="🔔 Bildirishnoma", callback_data="my_notifications"),
            ],
            [
                InlineKeyboardButton(text="🧠 Viktorina", callback_data="start_quiz"),
                InlineKeyboardButton(text="🎁 Kunlik mukofot", callback_data="daily_reward"),
            ],
            [
                InlineKeyboardButton(text="❓ Texnik yordam", callback_data="tech_help"),
            ],
        ])
    )
    await call.answer()

@router.message(Command("dev"))
async def dev_handler(message: Message):
    """ /dev handler — Dasturchi va savollar"""
    await message.answer(
        text=(
            "<b>👨‍💻 Dasturchi</b>\n\n"
            "Move Bot ilova tasavvuru va rivojlantirishi:\n"
            "@otaboyev_sardorbek\n\n"
            "✨ Bot texnologiyalari:\n"
            "• Aiogram 3.x framework\n"
            "• SQLAlchemy ORM\n"
            "• Async SQLite/PostgreSQL ma'lumotlar bazasi\n\n"
            "📡 Kontaktlar:\n"
            "• GitHub: @otaboyev\n"
            "• Telegram: @HD_KINO_UZB_BOT\n\n"
            "🔧 Bot ID: 8941569815\n"
            "👑 Owner ID: 1838866117"
        ),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")],
            ]
        ),
    )


