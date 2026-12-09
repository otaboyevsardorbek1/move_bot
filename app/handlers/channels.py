"""
Move Bot — Kanal boshqaruvi (public / secret / url + kino kanal)
"""
import re
import html
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select, delete

from app.database.engine import async_session
from app.database.models import Channel, ChannelMember
from app.utils.keyboards import panel_kb, panel_button_kb
from app.utils.states import ChannelState
from app.utils.helpers import is_admin, clean_username, bot_is_channel_admin, get_setting, set_setting

router = Router()


def main_channels_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💎 Majburiy obunalar", callback_data="majburiy")],
            [
                InlineKeyboardButton(text="🎥 kino kanal", callback_data="qoshimcha"),
                InlineKeyboardButton(text="❌ Yopish", callback_data="bosh"),
            ],
        ]
    )


def type_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👥 Ommaviy", callback_data="ommav"),
                InlineKeyboardButton(text="🔐 Maxfiy", callback_data="maxfiy"),
            ],
            [
                InlineKeyboardButton(text="📎 Link", callback_data="oddiyurl"),
                InlineKeyboardButton(text="◀️ Orqaga", callback_data="kanallar"),
            ],
        ]
    )


def public_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Qo'shish", callback_data="qoshish")],
            [
                InlineKeyboardButton(text="📑 Ro'yxat", callback_data="royxati"),
                InlineKeyboardButton(text="🗑 O'chirish", callback_data="ochirish"),
            ],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="majburiy")],
        ]
    )


def secret_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Qo'shish", callback_data="qosh")],
            [
                InlineKeyboardButton(text="📑 Ro'yxat", callback_data="roy"),
                InlineKeyboardButton(text="🗑 O'chirish", callback_data="ochir"),
            ],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="majburiy")],
        ]
    )


def url_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Qo'shish", callback_data="c3_add")],
            [
                InlineKeyboardButton(text="📑 Ro'yxat", callback_data="c3_list"),
                InlineKeyboardButton(text="🗑 O'chirish", callback_data="c3_del"),
            ],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="majburiy")],
        ]
    )


@router.message(F.text == "📢 Kanallar")
async def channels_text(message: Message):
    if not await is_admin(message.from_user.id):
        return
    await message.answer("<b>Majburiy obunalarni sozlash bo'limidasiz:</b>", reply_markup=main_channels_kb())


@router.callback_query(F.data == "kanallar")
async def channels_back(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text("<b>⬇️ Quyidagilardan birini tanlang:</b>", reply_markup=main_channels_kb())
    await call.answer()


@router.callback_query(F.data == "majburiy")
async def mandatory_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text("<b>⁉️ Qaysi turda kanal qo'shmoqchisiz?</b>", reply_markup=type_kb())
    await call.answer()


@router.callback_query(F.data == "ommav")
async def public_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text("<b>✅ Ommaviy kanallar bo'limi:</b>", reply_markup=public_kb())
    await call.answer()


@router.callback_query(F.data == "maxfiy")
async def secret_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text("<b>✅ Maxfiy kanallar bo'limi:</b>", reply_markup=secret_kb())
    await call.answer()


@router.callback_query(F.data == "oddiyurl")
async def url_menu(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text("<b>✅ URL linklar bo'limi:</b>", reply_markup=url_kb())
    await call.answer()


# ============ PUBLIC KANALLAR ============

@router.callback_query(F.data == "qoshish")
async def public_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ChannelState.add_public)
    await call.message.answer(
        "📢 <b>Kanal username yuboring:</b>\nNamuna: <code>@axmedovs_01</code>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(StateFilter(ChannelState.add_public))
async def public_add_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    username = clean_username(message.text or "")
    if not username:
        await message.answer("❌ To'g'ri username yuboring. Namuna: @kanal")
        return
    chat_id = f"@{username}"
    if not await bot_is_channel_admin(message.bot, chat_id):
        me = await message.bot.get_me()
        await message.answer(
            "⚠️ <b>Bot bu kanalda admin emas!</b>",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🛡 Kanalga admin qilish", url=f"https://t.me/{me.username}?startchannel=on")]
                ]
            ),
        )
        return
    chat = await message.bot.get_chat(chat_id)
    async with async_session() as db:
        exists = (
            await db.execute(select(Channel).where(Channel.kind == "public", Channel.username == username))
        ).scalar_one_or_none()
        if not exists:
            db.add(Channel(kind="public", username=username, chat_id=chat.id))
            await db.commit()
    await state.clear()
    await message.answer(f"✅ @{username} kanali qo'shildi.", reply_markup=panel_kb)


@router.callback_query(F.data == "royxati")
async def public_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        items = (await db.execute(select(Channel).where(Channel.kind == "public"))).scalars().all()
    text = "📢 <b>Ommaviy kanallar:</b>\n"
    text += "\n".join(f"@{html.escape(i.username or '')}" for i in items) if items else "Hech qanday kanal yo'q."
    text += f"\n\n<b>Soni:</b> {len(items)} ta"
    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Orqaga", callback_data="ommav")]]),
    )
    await call.answer()


@router.callback_query(F.data == "ochirish")
async def public_remove_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ChannelState.remove_public)
    await call.message.answer("🗑 O'chiriladigan kanal username yuboring:\nNamuna: @kanal", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(ChannelState.remove_public))
async def public_remove_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    username = clean_username(message.text or "")
    async with async_session() as db:
        res = await db.execute(delete(Channel).where(Channel.kind == "public", Channel.username == username))
        await db.commit()
    await state.clear()
    await message.answer("✅ Kanal o'chirildi." if res.rowcount else "❌ Kanal topilmadi.", reply_markup=panel_kb)


# ============ MAXFIY KANALLAR ============

@router.callback_query(F.data == "qosh")
async def secret_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ChannelState.add_secret)
    await call.message.answer(
        "📢 <b>Maxfiy kanal linki va ID sini yuboring:</b>\n\n"
        "<code>https://t.me/+ZEcQiRY_pRphZTdi\n"
        "-100326189432</code>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(StateFilter(ChannelState.add_secret))
async def secret_add_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    text = message.text or ""
    match = re.search(r"-100\d+", text)
    link_match = re.search(r"https://t.me/\+\S+", text)
    if not match or not link_match:
        await message.answer(
            "❌ To'g'ri yuboring:\n"
            "<code>https://t.me/+xxxx\n-1001234567890</code>"
        )
        return
    chat_id = int(match.group(0))
    link = link_match.group(0)
    async with async_session() as db:
        exists = (
            await db.execute(select(Channel).where(Channel.kind == "secret", Channel.chat_id == chat_id))
        ).scalar_one_or_none()
        if not exists:
            db.add(Channel(kind="secret", invite_link=link, chat_id=chat_id))
            await db.commit()
    await state.clear()
    await message.answer("✅ Maxfiy kanal qo'shildi.", reply_markup=panel_kb)


@router.callback_query(F.data == "roy")
async def secret_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        items = (await db.execute(select(Channel).where(Channel.kind == "secret"))).scalars().all()
    text = "🔒 <b>Maxfiy kanallar:</b>\n"
    if items:
        text += "\n".join(f"🔹 <code>{html.escape(i.invite_link or '')}</code> | <code>{i.chat_id}</code>" for i in items)
    else:
        text += "Maxfiy kanallar yo'q."
    text += f"\n\n<b>Soni:</b> {len(items)} ta"
    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Orqaga", callback_data="maxfiy")]]),
    )
    await call.answer()


@router.callback_query(F.data == "ochir")
async def secret_remove_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ChannelState.remove_secret)
    await call.message.answer(
        "🗑 Maxfiy kanal linki va ID sini yuboring:\n"
        "<code>https://t.me/+xxxx\n-1001234567890</code>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(StateFilter(ChannelState.remove_secret))
async def secret_remove_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    text = message.text or ""
    match = re.search(r"-100\d+", text)
    link_match = re.search(r"https://t.me/\+\S+", text)
    if not match and not link_match:
        await message.answer("❌ Link yoki ID topilmadi.")
        return
    async with async_session() as db:
        q = delete(Channel).where(Channel.kind == "secret")
        if match:
            q = q.where(Channel.chat_id == int(match.group(0)))
        elif link_match:
            q = q.where(Channel.invite_link == link_match.group(0))
        res = await db.execute(q)
        if match:
            await db.execute(delete(ChannelMember).where(ChannelMember.channel_chat_id == int(match.group(0))))
        await db.commit()
    await state.clear()
    await message.answer("✅ Maxfiy kanal o'chirildi." if res.rowcount else "❌ Topilmadi.", reply_markup=panel_kb)


# ============ URL KANALLAR ============

@router.callback_query(F.data == "c3_add")
async def url_add_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ChannelState.add_url)
    await call.message.answer("🔗 Link yuboring:\nhttps://t.me/kanal", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(ChannelState.add_url))
async def url_add_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    link = (message.text or "").strip()
    if not link.startswith("https://"):
        await message.answer("❌ To'g'ri link yuboring.")
        return
    async with async_session() as db:
        db.add(Channel(kind="url", invite_link=link))
        await db.commit()
    await state.clear()
    await message.answer("✅ Link qo'shildi.", reply_markup=panel_kb)


@router.callback_query(F.data == "c3_list")
async def url_list(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        items = (await db.execute(select(Channel).where(Channel.kind == "url"))).scalars().all()
    text = "📄 <b>URL linklar:</b>\n"
    text += "\n".join(html.escape(i.invite_link or "") for i in items) if items else "❌ Linklar yo'q."
    await call.message.answer(text)
    await call.answer()


@router.callback_query(F.data == "c3_del")
async def url_remove_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ChannelState.remove_url)
    await call.message.answer("🗑 O'chiriladigan linkni yuboring:", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(ChannelState.remove_url))
async def url_remove_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    link = (message.text or "").strip()
    async with async_session() as db:
        res = await db.execute(delete(Channel).where(Channel.kind == "url", Channel.invite_link == link))
        await db.commit()
    await state.clear()
    await message.answer("✅ Link o'chirildi." if res.rowcount else "❌ Link topilmadi.", reply_markup=panel_kb)


# ============ KINO KANAL ============

@router.callback_query(F.data == "qoshimcha")
async def movie_channel_show(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    ch = await get_setting("movie_channel", "Kiritilmagan")
    await call.message.edit_text(
        f"<b>🎥 Hozirgi kino kanal:</b> {html.escape(ch)}",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📝 O'zgartirish", callback_data="kinokanal")],
                [InlineKeyboardButton(text="◀️ Orqaga", callback_data="kanallar")],
            ]
        ),
    )
    await call.answer()


@router.callback_query(F.data == "kinokanal")
async def movie_channel_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(ChannelState.set_movie_channel)
    await call.message.answer("📢 Kino kanal username yuboring:\nNamuna: @kanal", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(ChannelState.set_movie_channel))
async def movie_channel_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    username = clean_username(message.text or "")
    if not username:
        await message.answer("❌ Username noto'g'ri.")
        return
    chat_id = f"@{username}"
    if not await bot_is_channel_admin(message.bot, chat_id):
        await message.answer("⚠️ Bot bu kanalda admin emas!")
        return
    await set_setting("movie_channel", f"@{username}")
    await state.clear()
    await message.answer(f"✅ Kino kanal saqlandi: @{username}", reply_markup=panel_kb)


# ============ CHAT JOIN REQUEST ============

@router.chat_join_request()
async def chat_join_request_handler(event):
    """Maxfiy kanalga a'zo bo'lish so'rovini qabul qilish"""
    async with async_session() as db:
        ch = (
            await db.execute(select(Channel).where(Channel.kind == "secret", Channel.chat_id == event.chat.id))
        ).scalar_one_or_none()
        if not ch:
            return
        exists = (
            await db.execute(
                select(ChannelMember).where(
                    ChannelMember.channel_chat_id == event.chat.id,
                    ChannelMember.user_id == event.from_user.id,
                )
            )
        ).scalar_one_or_none()
        if not exists:
            db.add(ChannelMember(channel_chat_id=event.chat.id, user_id=event.from_user.id))
            await db.commit()
    try:
        await event.bot.send_message(
            event.from_user.id,
            "<b>/start - bosing va kino kodini yuboring!</b>",
        )
    except Exception:
        pass
@router.callback_query(F.data == "channel_stats")
async def channel_stats(call: CallbackQuery):
    """Kanal statistikasi"""
    if not await is_admin(call.from_user.id):
        await call.answer("❌ Siz admin emassiz.", show_alert=True)
        return
    
    async with async_session() as db:
        # Barcha kanallarni olish
        channels = (await db.execute(select(Channel))).scalars().all()
        
        if not channels:
            await call.message.answer("❌ Hali kanallar qo'shilmagan.")
            await call.answer()
            return
        
        text = "📊 <b>Kanallar statistikasi:</b>\n\n"
        for ch in channels:
            stats = await get_channel_stats(db, ch.id)
            subs = stats.get('subscribers_count', 0)
            text += f"📺 {ch.username or 'No username'}: {subs} a'zo\n"
        
        await call.message.answer(text)
    await call.answer()


@router.callback_query(F.data == "channel_stats_detail")
async def channel_stats_detail(call: CallbackQuery, state: FSMContext):
    """Kanal statistikasi detail - tanlangan kanal"""
    data = await state.get_data()
    channel_id = data.get('channel_id')
    
    if not channel_id:
        await call.answer("❌ Kanal tanlanmagan.")
        return
    
    async with async_session() as db:
        stats = await get_channel_stats(db, channel_id)
    
    if not stats:
        await call.message.answer("❌ Kanala oid ma'lumot topilmadi.")
        await call.answer()
        return
    
    text = f"📊 <b>Statistika:</b>\n\n"
    text += f"📺 Kanal: {stats.get('channel_username', 'N/A')}\n"
    text += f"👥 A'zo soni: {stats.get('subscribers_count', 0)}\n"
    text += f"✅ Haftalik o'sish: {stats.get('weekly_subscribers', 0)}\n"
    text += f"📅 Qo'sshilgan: {stats.get('added_at', 'N/A')}\n"
    
    # Kanal ko'rinishiga bog'liq qo'shimcha ma'lumotlar
    if stats.get('channel_kind') == 'public':
        text += f"🔗 Tur: Public kanal"
    elif stats.get('channel_kind') == 'secret':
        text += f"🔐 Tur: Maxfiy kanal"
    else:
        text += f"🔗 Tur: URL kanal"
    
    # Orqaga tugmasi
    inline_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Orqaga", callback_data="admin_panel")]
    ])
    
    await call.message.answer(text, reply_markup=inline_kb)
    await call.answer()
