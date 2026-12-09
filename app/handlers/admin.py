"""
Move Bot — Admin panel, adminlar, bot holati, video ulash, himoya
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select

from app.config import settings
from app.database.engine import async_session
from app.database.models import Admin, User
from app.utils.keyboards import panel_kb, panel_button_kb
from app.utils.states import AdminState
from app.utils.helpers import is_admin, get_setting, set_setting, get_bool_setting, set_bool_setting

router = Router()


def admins_menu(owner: bool) -> InlineKeyboardMarkup:
    """Adminlar menyusi"""
    rows = []
    if owner:
        rows.append([InlineKeyboardButton(text="➕ Yangi admin qo'shish", callback_data="add")])
    row = [InlineKeyboardButton(text="📑 Ro'yxat", callback_data="list")]
    if owner:
        row.append(InlineKeyboardButton(text="🗑 O'chirish", callback_data="remove"))
    rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(F.text.in_({"/panel", "🗄 Boshqaruv paneli"}))
async def panel_message(message: Message, state: FSMContext):
    """Admin paneliga kirish"""
    if not await is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer("<b>Admin paneliga xush kelibsiz!</b>", reply_markup=panel_kb)


from app.handlers.admin_2fa import is_verified
from app.utils.states import Admin2FAState
from app.config import settings

@router.callback_query(F.data.in_({"boshqar", "bosh"}))
async def panel_callback(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    
    # 2FA tekshiruvi (agar yoqilgan bo'lsa)
    if settings.is_2fa_enabled and not await is_verified(call.from_user.id):
        await state.set_state(Admin2FAState.waiting_password)
        try:
            await call.message.delete()
        except Exception:
            pass
        await call.message.answer(
            "🔐 <b>Xavfsizlik tekshiruvi:</b>\n"
            "Admin paneliga kirish uchun maxfiy parolni kiriting:"
        )
        await call.answer()
        return
    
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.message.answer("<b>🖥️ Boshqaruv panelidasiz!</b>", reply_markup=panel_kb)
    await call.answer()

@router.callback_query(F.data == "yopish")
async def close_callback(call: CallbackQuery):
    """Xabarni yopish"""
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer()


# ============ ADMINLAR ============

@router.message(F.text == "👥 Adminlar")
async def admins_text(message: Message):
    """Adminlar tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "🔰 <b>Quyidagilardan birini tanlang:</b>",
        reply_markup=admins_menu(message.from_user.id == settings.OWNER_ID),
    )


@router.callback_query(F.data == "admins")
async def admins_back(call: CallbackQuery):
    """Adminlar menyusi orqaga"""
    if not await is_admin(call.from_user.id):
        return
    await call.message.edit_text(
        "🔰 <b>Quyidagilardan birini tanlang:</b>",
        reply_markup=admins_menu(call.from_user.id == settings.OWNER_ID),
    )
    await call.answer()


@router.callback_query(F.data == "list")
async def admins_list(call: CallbackQuery):
    """Adminlar ro'yxati"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        admins = (await db.execute(select(Admin).order_by(Admin.id))).scalars().all()
    
    if admins:
        text = "👮‍♂️ <b>Adminlar ro'yxati:</b>\n"
        text += "\n".join(f"<code>{a.user_id}</code>" for a in admins)
    else:
        text = "🚫 <b>Yordamchi adminlar topilmadi!</b>"
    
    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 Orqaga", callback_data="admins")]]
        ),
    )
    await call.answer()


@router.callback_query(F.data == "add")
async def add_admin_start(call: CallbackQuery, state: FSMContext):
    """Admin qo'shish boshlash"""
    if call.from_user.id != settings.OWNER_ID:
        await call.answer("Faqat asosiy owner admin qo'sha oladi.", show_alert=True)
        return
    await state.set_state(AdminState.add_admin)
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.message.answer(
        "🔢 <b>Kerakli foydalanuvchi ID raqamini yuboring:</b>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(StateFilter(AdminState.add_admin))
async def add_admin_finish(message: Message, state: FSMContext):
    """Admin qo'shish yakunlash"""
    if message.from_user.id != settings.OWNER_ID:
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat foydalanuvchi ID raqamini yuboring.")
        return
    
    uid = int((message.text or "").strip())
    async with async_session() as db:
        user = await db.get(User, uid)
        if not user:
            await message.answer(
                "🚫 <b>Ushbu foydalanuvchi botdan foydalanmaydi!</b>\n"
                "🔢 Boshqa ID kiriting:"
            )
            return
        
        exists = (
            await db.execute(select(Admin).where(Admin.user_id == uid))
        ).scalar_one_or_none()
        if exists:
            await message.answer("🚫 <b>Bu foydalanuvchi allaqachon admin!</b>")
            return
        
        db.add(Admin(user_id=uid))
        await db.commit()
    
    await state.clear()
    await message.answer(
        f"✅ <code>{uid}</code> <b>adminlar ro'yxatiga qo'shildi!</b>",
        reply_markup=panel_kb,
    )


@router.callback_query(F.data == "remove")
async def remove_admin_start(call: CallbackQuery, state: FSMContext):
    """Admin o'chirish boshlash"""
    if call.from_user.id != settings.OWNER_ID:
        await call.answer("Faqat asosiy owner admin o'chira oladi.", show_alert=True)
        return
    await state.set_state(AdminState.remove_admin)
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.message.answer(
        "🔢 <b>O'chiriladigan admin ID raqamini yuboring:</b>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(StateFilter(AdminState.remove_admin))
async def remove_admin_finish(message: Message, state: FSMContext):
    """Admin o'chirish yakunlash"""
    if message.from_user.id != settings.OWNER_ID:
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat ID raqam yuboring.")
        return
    
    uid = int((message.text or "").strip())
    async with async_session() as db:
        admin = (
            await db.execute(select(Admin).where(Admin.user_id == uid))
        ).scalar_one_or_none()
        if not admin:
            await message.answer("🚫 <b>Bu foydalanuvchi adminlar ro'yxatida yo'q!</b>")
            return
        await db.delete(admin)
        await db.commit()
    
    await state.clear()
    await message.answer(
        f"✅ <code>{uid}</code> <b>adminlar ro'yxatidan olib tashlandi!</b>",
        reply_markup=panel_kb,
    )


# ============ BOT HOLATI ============

async def bot_status_keyboard():
    """Bot holati klaviaturasi"""
    status = await get_setting("bot_enabled", "on")
    btn = "❌ O'chirish" if status == "on" else "✅ Yoqish"
    text = "✅ Yoqilgan" if status == "on" else "❌ O'chirilgan"
    return text, InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=btn, callback_data="bot_toggle")]]
    )


@router.message(F.text == "🤖 Bot holati")
async def bot_status_message(message: Message):
    """Bot holati tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    text, kb = await bot_status_keyboard()
    await message.answer(f"<b>📄 Hozirgi holat:</b> {text}", reply_markup=kb)


@router.callback_query(F.data == "bot_toggle")
async def bot_toggle(call: CallbackQuery):
    """Bot holatini o'zgartirish"""
    if not await is_admin(call.from_user.id):
        return
    status = await get_setting("bot_enabled", "on")
    await set_setting("bot_enabled", "off" if status == "on" else "on")
    text, kb = await bot_status_keyboard()
    await call.message.edit_text(
        f"<b>✅ Bot holati o'zgartirildi!</b>\n<b>Hozirgi holat:</b> {text}",
        reply_markup=kb,
    )
    await call.answer()


# ============ VIDEO ULASH ============

@router.message(F.text == "🎬 Video ulash")
async def video_share_message(message: Message):
    """Video ulash tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    enabled = await get_bool_setting("video_share", True)
    status = "✅ Yoqilgan" if enabled else "❌ O'chirilgan"
    await message.answer(
        f"<b>🎬 Video ulash:</b> {status}",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔄 O'zgartirish", callback_data="videoshare")]
            ]
        ),
    )


@router.callback_query(F.data == "videoshare")
async def video_share_toggle(call: CallbackQuery):
    """Video ulash holatini o'zgartirish"""
    if not await is_admin(call.from_user.id):
        return
    enabled = await get_bool_setting("video_share", True)
    await set_bool_setting("video_share", not enabled)
    status = "✅ Yoqildi" if not enabled else "❌ O'chirildi"
    await call.message.answer(f"<b>🎬 Video ulash {status}!</b>", reply_markup=panel_kb)
    await call.answer()


# ============ HIMOKA SUKUT ============

@router.message(F.text == "🛡 Himoya sukut")
async def protect_message(message: Message):
    """Himoya sukut tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    enabled = await get_bool_setting("protect_content", True)
    status = "✅ Yoqilgan" if enabled else "❌ O'chirilgan"
    await message.answer(
        f"<b>🛡 Himoya sukut:</b> {status}",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔄 O'zgartirish", callback_data="protect_content")]
            ]
        ),
    )


@router.callback_query(F.data == "protect_content")
async def protect_toggle(call: CallbackQuery):
    """Himoya sukut holatini o'zgartirish"""
    if not await is_admin(call.from_user.id):
        return
    enabled = await get_bool_setting("protect_content", True)
    await set_bool_setting("protect_content", not enabled)
    status = "✅ Yoqildi" if not enabled else "❌ O'chirildi"
    await call.message.answer(f"<b>🛡 Himoya {status}!</b>", reply_markup=panel_kb)
    await call.answer()


# ============ BOT BLOKLANGANLIK DETEKTORI ============

@router.my_chat_member()
async def bot_blocked_detector(event):
    """Foydalanuvchi botni bloklaganini aniqlash"""
    uid = event.from_user.id
    status = event.new_chat_member.status
    async with async_session() as db:
        user = await db.get(User, uid)
        if user:
            user.is_blocked = status in {"kicked", "left"}
            await db.commit()


# ============ YANGI TUGMALAR ============

@router.message(F.text == "🔍 Qidiruv")
async def search_btn(message: Message):
    """Kino qidiruv tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "🔍 <b>Kino qidirish:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Boshlash", callback_data="admin_search")]
        ])
    )


@router.message(F.text == "🏆 Top")
async def top_btn(message: Message):
    """Top statistikalar tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "🏆",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏆 Top statistikalar", callback_data="admin_top")]
        ])
    )


@router.message(F.text == "📢 Reklama")
async def ads_btn(message: Message):
    """Reklamalar tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "📢",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📢 Reklamalar", callback_data="admin_ads")]
        ])
    )


@router.message(F.text == "💎 Premium Video")
async def premium_video_btn(message: Message):
    """Premium videolar tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "💎",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💎 Premium Videolar", callback_data="admin_premium_movies")]
        ])
    )


@router.message(F.text == "💎 Premium")
async def prem_btn(message: Message):
    """Premium tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "💎",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💎 Premium", callback_data="admin_premium")]
        ])
    )


@router.message(F.text == "🎁 Referral")
async def ref_btn(message: Message):
    """Referral tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "🎁",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎁 Referral", callback_data="admin_referral")]
        ])
    )


@router.message(F.text == "📝 Log")
async def log_btn(message: Message):
    """Admin log tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "📝",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📝 Admin log", callback_data="admin_logs")]
        ])
    )


@router.message(F.text == "💾 Eksport")
async def exp_btn(message: Message):
    """Eksport tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "💾",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💾 Eksport", callback_data="admin_export")]
        ])
    )


@router.message(F.text == "⏰ Reja")
async def sched_btn(message: Message):
    """Rejalashtirish tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "⏰",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⏰ Rejalashtirish", callback_data="admin_scheduled")]
        ])
    )


@router.message(F.text == "🛡 Moderatsiya")
async def mod_btn(message: Message):
    """Moderatsiya tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "🛡",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🛡 Moderatsiya", callback_data="admin_block_menu")]
        ])
    )


@router.message(F.text == "📊 Grafik")
async def chart_btn(message: Message):
    """Grafik tugmasi (4-bosqichda to'liq ishlaydi)"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "📊",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📊 Grafik", callback_data="admin_chart")]
        ])
    )

# ============ ILGOR FUNKSIYALAR TUGMALARI ============

@router.message(F.text == "📊 Grafik")
async def chart_btn(message: Message):
    """Grafik tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "📊",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📊 Grafikni ko'rish", callback_data="admin_chart")]
        ])
    )


@router.message(F.text == "📥 Import")
async def import_btn(message: Message):
    """Import tugmasi"""
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "📥 <b>Import turini tanlang:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📥 JSON import", callback_data="admin_import")],
            [InlineKeyboardButton(text="📢 Kanal import", callback_data="import_from_channel")],
        ])
    )