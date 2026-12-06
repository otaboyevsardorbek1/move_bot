"""
Move Bot — Reklama boshqaruvi
Reklama qo'shish, o'chirish, yoqish/o'chirish
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import AdminAds
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_ads")
async def ads_menu(call: CallbackQuery):
    """Reklamalar ro'yxati"""
    if not await is_admin(call.from_user.id):
        return
    async with async_session() as db:
        ads = await repo.list_advertisements(db)
    
    text = "<b>📢 Reklamalar:</b>\n\n"
    rows = []
    for ad in ads[:10]:
        status = "✅" if ad.is_active else "❌"
        text += f"{status} <code>{ad.id}</code> — {ad.title}\n"
        rows.append([
            InlineKeyboardButton(text="🔄", callback_data=f"ad_toggle|{ad.id}"),
            InlineKeyboardButton(text="🗑", callback_data=f"ad_delete|{ad.id}"),
        ])
    rows.append([InlineKeyboardButton(text="➕ Yangi reklama", callback_data="ad_add")])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="bosh")])
    
    try:
        await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    except TelegramBadRequest:
        pass  # Message content is the same, no need to edit
    await call.answer()


@router.callback_query(F.data == "ad_add")
async def ad_add_start(call: CallbackQuery, state: FSMContext):
    """Reklama qo'shishni boshlash"""
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminAds.add_title)
    await call.message.answer("📝 Reklama nomini kiriting:")
    await call.answer()


@router.message(StateFilter(AdminAds.add_title))
async def ad_title(message: Message, state: FSMContext):
    """Nom kiritish"""
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(ad_title=message.text)
    await state.set_state(AdminAds.add_text)
    await message.answer("📄 Reklama matnini kiriting:")


@router.message(StateFilter(AdminAds.add_text))
async def ad_text(message: Message, state: FSMContext):
    """Matn kiritish"""
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(ad_text=message.text)
    await state.set_state(AdminAds.add_photo)
    await message.answer("🖼️ Rasm yuboring (yoki '—' deb o'tkazib yuboring):")


@router.message(StateFilter(AdminAds.add_photo))
async def ad_photo(message: Message, state: FSMContext):
    """Rasm kiritish"""
    if not await is_admin(message.from_user.id):
        return
    photo = None
    if message.photo:
        photo = message.photo[-1].file_id
    elif message.text and message.text.strip() == "—":
        photo = None
    else:
        await message.answer("❌ Rasm yuboring yoki '—' deb o'tkazib yuboring.")
        return
    
    await state.update_data(ad_photo=photo)
    await state.set_state(AdminAds.add_url)
    await message.answer("🔗 URL yuboring (yoki '—'):")


@router.message(StateFilter(AdminAds.add_url))
async def ad_url(message: Message, state: FSMContext):
    """URL kiritish va saqlash"""
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    url = None if message.text.strip() == "—" else message.text.strip()
    
    async with async_session() as db:
        await repo.add_advertisement(
            db, data["ad_title"], data["ad_text"],
            photo=data.get("ad_photo"), url=url
        )
        await repo.log_admin_action(
            db, message.from_user.id, "add_ad", details=data["ad_title"]
        )
    
    await state.clear()
    await message.answer("✅ Reklama qo'shildi!")


@router.callback_query(F.data.startswith("ad_toggle|"))
async def ad_toggle(call: CallbackQuery):
    """Reklamani yoqish/o'chirish"""
    if not await is_admin(call.from_user.id):
        return
    ad_id = int(call.data.split("|")[1])
    async with async_session() as db:
        await repo.toggle_advertisement(db, ad_id)
    await call.answer("✅ O'zgartirildi")
    # Menyuni yangilash
    await ads_menu(call)


@router.callback_query(F.data.startswith("ad_delete|"))
async def ad_delete(call: CallbackQuery):
    """Reklamani o'chirish"""
    if not await is_admin(call.from_user.id):
        return
    ad_id = int(call.data.split("|")[1])
    async with async_session() as db:
        await repo.delete_advertisement(db, ad_id)
    await call.answer("🗑 O'chirildi")
    # Menyuni yangilash
    await ads_menu(call)