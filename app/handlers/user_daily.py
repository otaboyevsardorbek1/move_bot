"""
Move Bot — Kunlik mukofot
Har 24 soatda bir marta bonus olish
"""
from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.config import settings
from app.database.engine import async_session
from app.database import repository as repo

router = Router()


@router.callback_query(F.data == "daily_reward")
async def claim_daily_reward(call: CallbackQuery):
    """Kunlik mukofotni olish"""
    async with async_session() as db:
        user = await repo.get_user(db, call.from_user.id)
        now = datetime.utcnow()
        
        # 24 soat ichida olgan bo'lsa
        if user.last_daily_reward and (now - user.last_daily_reward) < timedelta(hours=24):
            next_time = user.last_daily_reward + timedelta(hours=24)
            delta = next_time - now
            hours_left = int(delta.total_seconds() // 3600)
            minutes_left = int((delta.total_seconds() % 3600) // 60)
            await call.answer(
                f"⏳ Keyingi mukofotgacha: {hours_left} soat {minutes_left} daqiqa",
                show_alert=True
            )
            return
        
        # Mukofot berish
        reward_coins = settings.DAILY_REWARD_COINS
        user.coins = int(user.coins or 0) + reward_coins
        user.last_daily_reward = now
        await db.commit()
        
        await call.message.answer(
            f"🎉 <b>Tabriklaymiz!</b>\n\n"
            f"Siz kunlik mukofotni oldingiz:\n"
            f"💰 <b>+{reward_coins} tanga</b>\n\n"
            f"Jami tangalaringiz: <b>{user.coins}</b>\n\n"
            f"<i>Ertaga qaytib keling va yana mukofot oling!</i>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🧠 Viktorina o'ynash", callback_data="start_quiz")]
            ])
        )
        await call.answer("✅ Mukofot olindi!")