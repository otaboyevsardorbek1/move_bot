"""
Move Bot — Broadcast (copy/forward/user msg)
"""
import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramRetryAfter, TelegramForbiddenError, TelegramBadRequest
from sqlalchemy import select, func

from app.database.engine import async_session
from app.database.models import User
from app.utils.keyboards import panel_kb, panel_button_kb
from app.utils.states import AdminState
from app.utils.helpers import is_admin, get_bool_setting

router = Router()


def broadcast_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="💠 Oddiy xabar", callback_data="send"),
                InlineKeyboardButton(text="💠 Userga xabar", callback_data="user"),
            ],
            [
                InlineKeyboardButton(text="❌ Yopish", callback_data="bosh"),
                InlineKeyboardButton(text="💠 Forward xabar", callback_data="send2"),
            ],
        ]
    )


async def users_count():
    async with async_session() as db:
        q = await db.execute(select(func.count()).select_from(User).where(User.is_blocked == False))
        return q.scalar() or 0


async def get_user_ids():
    async with async_session() as db:
        q = await db.execute(select(User.id).where(User.is_blocked == False))
        return list(q.scalars().all())


async def mark_blocked(uid: int):
    async with async_session() as db:
        user = await db.get(User, uid)
        if user:
            user.is_blocked = True
            await db.commit()


async def broadcast_task(bot: Bot, admin_id: int, from_chat_id: int, message_id: int, forward: bool):
    """Broadcast vazifasi"""
    ids = await get_user_ids()
    sent = 0
    failed = 0
    protect = await get_bool_setting("protect_content", True)
    
    for uid in ids:
        try:
            if forward:
                await bot.forward_message(
                    chat_id=uid,
                    from_chat_id=from_chat_id,
                    message_id=message_id,
                    protect_content=protect,
                )
            else:
                await bot.copy_message(
                    chat_id=uid,
                    from_chat_id=from_chat_id,
                    message_id=message_id,
                    protect_content=protect,
                )
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
            try:
                if forward:
                    await bot.forward_message(
                        chat_id=uid,
                        from_chat_id=from_chat_id,
                        message_id=message_id,
                        protect_content=protect,
                    )
                else:
                    await bot.copy_message(
                        chat_id=uid,
                        from_chat_id=from_chat_id,
                        message_id=message_id,
                        protect_content=protect,
                    )
                sent += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            failed += 1
            await mark_blocked(uid)
        except TelegramBadRequest:
            failed += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.04)
    
    await bot.send_message(
        admin_id,
        f"<b>✅ Xabar yuborish yakunlandi!</b>\n"
        f"📨 Jami: <b>{len(ids)}</b>\n"
        f"✅ Yuborildi: <b>{sent}</b>\n"
        f"❌ Yuborilmadi: <b>{failed}</b>",
        reply_markup=panel_kb,
    )


@router.message(F.text == "✉ Xabarnoma")
async def broadcast_text(message: Message):
    if not await is_admin(message.from_user.id):
        return
    await message.answer("<b>❗ Yuboriladigan xabar turini tanlang:</b>", reply_markup=broadcast_menu())


@router.callback_query(F.data == "send")
async def broadcast_copy_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    count = await users_count()
    await state.set_state(AdminState.broadcast_copy)
    await call.message.answer(
        f"<b>📝 {count} ta foydalanuvchiga yuboriladigan xabarni yuboring.</b>\n"
        "<i>Oddiy copy ko'rinishda yuboriladi.</i>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(StateFilter(AdminState.broadcast_copy))
async def broadcast_copy_send(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer("🔄 <b>Xabar yuborish boshlandi!</b>")
    asyncio.create_task(
        broadcast_task(message.bot, message.chat.id, message.chat.id, message.message_id, False)
    )


@router.callback_query(F.data == "send2")
async def broadcast_forward_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    count = await users_count()
    await state.set_state(AdminState.broadcast_forward)
    await call.message.answer(
        f"<b>📝 {count} ta foydalanuvchiga forward qilinadigan xabarni yuboring.</b>",
        reply_markup=panel_button_kb,
    )
    await call.answer()


@router.message(StateFilter(AdminState.broadcast_forward))
async def broadcast_forward_send(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer("🔄 <b>Forward xabar yuborish boshlandi!</b>")
    asyncio.create_task(
        broadcast_task(message.bot, message.chat.id, message.chat.id, message.message_id, True)
    )


@router.callback_query(F.data == "user")
async def user_message_start(call: CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id):
        return
    await state.set_state(AdminState.user_id)
    await call.message.answer("📝 <b>Foydalanuvchi ID raqamini kiriting:</b>", reply_markup=panel_button_kb)
    await call.answer()


@router.message(StateFilter(AdminState.user_id))
async def user_message_id(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqamli ID kiriting.")
        return
    await state.update_data(target_id=int((message.text or "").strip()))
    await state.set_state(AdminState.user_message)
    await message.answer("📝 <b>Yuboriladigan xabarni kiriting:</b>")


@router.message(StateFilter(AdminState.user_message), F.text)
async def user_message_send(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    target_id = int(data["target_id"])
    try:
        await message.bot.send_message(
            target_id,
            f"<b>📩 Sizga yangi xabar keldi:</b>\n{message.text}",
        )
        await message.answer("✅ Xabaringiz foydalanuvchiga yetkazildi!", reply_markup=panel_kb)
    except Exception:
        await message.answer("❌ Xabar yuborilmadi. Foydalanuvchi botni bloklagan bo'lishi mumkin.", reply_markup=panel_kb)
    await state.clear()