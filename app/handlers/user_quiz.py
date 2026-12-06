"""
Move Bot — Viktorina o'yini
Kino haqida savollarga javob berib, ball yig'ish
"""
import random

from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select

from app.database.engine import async_session
from app.database.models import QuizQuestion, User
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "start_quiz")
async def start_quiz(call: CallbackQuery):
    """Viktorinani boshlash"""
    async with async_session() as db:
        result = await db.execute(
            select(QuizQuestion).where(QuizQuestion.is_active == True)
        )
        questions = list(result.scalars().all())
    
    if not questions:
        await call.message.answer(
            "❌ Hozircha viktorina savollari mavjud emas.\n"
            "<i>Admin tez orada savollar qo'shadi.</i>"
        )
        await call.answer()
        return
    
    question = random.choice(questions)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"A) {question.option_a}", callback_data=f"quiz_ans|{question.id}|a")],
        [InlineKeyboardButton(text=f"B) {question.option_b}", callback_data=f"quiz_ans|{question.id}|b")],
        [InlineKeyboardButton(text=f"C) {question.option_c}", callback_data=f"quiz_ans|{question.id}|c")],
        [InlineKeyboardButton(text=f"D) {question.option_d}", callback_data=f"quiz_ans|{question.id}|d")],
    ])
    
    await call.message.answer(
        f"🧠 <b>Viktorina:</b>\n\n{question.question_text}",
        reply_markup=kb
    )
    await call.answer()


@router.callback_query(F.data.startswith("quiz_ans|"))
async def check_quiz_answer(call: CallbackQuery):
    """Javobni tekshirish"""
    parts = call.data.split("|")
    if len(parts) != 3:
        await call.answer("❌ Xatolik!", show_alert=True)
        return
    
    _, q_id, answer = parts
    
    async with async_session() as db:
        question = await db.get(QuizQuestion, int(q_id))
        user = await db.get(User, call.from_user.id)
        
        if not question or not user:
            await call.answer("❌ Xatolik!", show_alert=True)
            return
        
        if answer == question.correct_option.lower():
            user.quiz_score = int(user.quiz_score or 0) + 10
            user.coins = int(user.coins or 0) + 5
            await db.commit()
            await call.message.answer(
                f"✅ <b>To'g'ri!</b>\n\n"
                f"🎯 +10 ball\n"
                f"💰 +5 tanga\n\n"
                f"📊 Jami ball: <b>{user.quiz_score}</b>\n"
                f"💰 Jami tanga: <b>{user.coins}</b>"
            )
        else:
            correct_text = {
                "a": question.option_a,
                "b": question.option_b,
                "c": question.option_c,
                "d": question.option_d,
            }[question.correct_option.lower()]
            await call.message.answer(
                f"❌ <b>Noto'g'ri!</b>\n\n"
                f"To'g'ri javob: <b>{correct_text}</b>"
            )
    
    await call.answer()