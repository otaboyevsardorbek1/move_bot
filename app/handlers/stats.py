"""
Move Bot — Statistika (kun/hafta/oy)
"""
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select, func
from zoneinfo import ZoneInfo
from app.database.engine import async_session
from app.database.models import User
from app.utils.helpers import is_admin

router = Router()

TZ = ZoneInfo("Asia/Tashkent")


def now_local():
    return datetime.now(TZ).replace(tzinfo=None)


def stat_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📅 Kunlik", callback_data="kunlik"),
                InlineKeyboardButton(text="📆 Haftalik", callback_data="haftalik"),
                InlineKeyboardButton(text="📊 Oylik", callback_data="oylik"),
            ]
        ]
    )


async def total_users():
    async with async_session() as db:
        q = await db.execute(select(func.count()).select_from(User))
        return q.scalar() or 0


async def count_between(start: datetime, end: datetime):
    async with async_session() as db:
        q = await db.execute(
            select(func.count()).select_from(User).where(User.joined_at >= start, User.joined_at < end)
        )
        return q.scalar() or 0



def month_start(dt: datetime, offset: int = 0) -> datetime:
    """
    Berilgan sanadan offset (siljish) hisobiga oyning birinchi kunini qaytaradi.
    offset=0: joriy oy, offset=-1: o'tgan oy, offset=1: keyingi oy
    """
    # Yil va oylarni to'g'ri hisoblash (12 dan oshib ketish yoki 1 dan tushib ketishning oldini oladi)
    total_months = dt.year * 12 + (dt.month - 1) + offset
    target_year = total_months // 12
    target_month = (total_months % 12) + 1
    
    return datetime(target_year, target_month, 1)

@router.message(F.text == "📊 Statistika")
async def stats_message(message: Message):
    if not await is_admin(message.from_user.id):
        return
    total = await total_users()
    await message.answer(
        f"<b>📊 Qaysi statistikani ko'rmoqchisiz?\n✅ Jami foydalanuvchilar: {total} ta</b>",
        reply_markup=stat_menu(),
    )


@router.callback_query(F.data == "stat")
async def stats_back(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    total = await total_users()
    await call.message.edit_text(
        f"<b>📊 Qaysi statistikani ko'rmoqchisiz?\n✅ Jami foydalanuvchilar: {total} ta</b>",
        reply_markup=stat_menu(),
    )
    await call.answer()


@router.callback_query(F.data == "kunlik")
async def daily_stats(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    today = now_local().replace(hour=0, minute=0, second=0, microsecond=0)
    labels = ["Bugun", "Kecha", "2 kun oldin", "3 kun oldin", "4 kun oldin", "5 kun oldin"]
    lines = []
    for i, label in enumerate(labels):
        start = today - timedelta(days=i)
        end = start + timedelta(days=1)
        lines.append(f"🔹 {label}: {await count_between(start, end)} ta")
    await call.message.edit_text(
        "<b>📅 Kunlik statistika:</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Ortga qaytish", callback_data="stat")]]
        ),
    )
    await call.answer()


@router.callback_query(F.data == "haftalik")
async def weekly_stats(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    now = now_local()
    week_start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    labels = ["Shu hafta", "O'tgan hafta", "2 hafta oldin"]
    lines = []
    for i, label in enumerate(labels):
        start = week_start - timedelta(days=7 * i)
        end = start + timedelta(days=7)
        lines.append(f"🔹 {label}: {await count_between(start, end)} ta")
    await call.message.edit_text(
        "<b>📆 Haftalik statistika:</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Ortga qaytish", callback_data="stat")]]
        ),
    )
    await call.answer()


@router.callback_query(F.data == "oylik")
async def monthly_stats(call: CallbackQuery):
    if not await is_admin(call.from_user.id):
        return
    now = now_local()
    lines = []
    for i, label in enumerate(["Shu oy", "O'tgan oy", "2 oy oldin"]):
        start = month_start(now, i)
        end = month_start(now, i - 1) if i > 0 else month_start(now, -1)
        lines.append(f"🔹 {label}: {await count_between(start, end)} ta")
    await call.message.edit_text(
        "<b>📊 Oylik statistika:</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Ortga qaytish", callback_data="stat")]]
        ),
    )
    await call.answer()