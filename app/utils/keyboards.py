"""
Move Bot — Klaviaturalar
Reply va Inline klaviaturalar (5-bosqich kengaytirilgan)
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


# Admin panel (Reply keyboard) — TO'LIQ
panel_kb = ReplyKeyboardMarkup(
    resize_keyboard=True,
    keyboard=[
        [KeyboardButton(text="📢 Kanallar"), KeyboardButton(text="📥 kino Yuklash")],
        [KeyboardButton(text="✉ Xabarnoma"), KeyboardButton(text="📊 Statistika")],
        [KeyboardButton(text="🤖 Bot holati"), KeyboardButton(text="👥 Adminlar")],
        [KeyboardButton(text="🎬 Video ulash"), KeyboardButton(text="🛡 Himoya sukut")],
        [KeyboardButton(text="🔍 Qidiruv"), KeyboardButton(text="🏆 Top")],
        [KeyboardButton(text="📢 Reklama"), KeyboardButton(text="💎 Premium")],
        [KeyboardButton(text="🎁 Referral"), KeyboardButton(text="📝 Log")],
        [KeyboardButton(text="💾 Eksport"), KeyboardButton(text="⏰ Reja")],
        [KeyboardButton(text="🛡 Moderatsiya"), KeyboardButton(text="📊 Grafik")],
        [KeyboardButton(text="📥 Import"), KeyboardButton(text="🧠 Viktorina")],
        [KeyboardButton(text="◀️ Orqaga")],
    ],
)

# Boshqaruv paneli tugmasi
panel_button_kb = ReplyKeyboardMarkup(
    resize_keyboard=True,
    keyboard=[[KeyboardButton(text="🗄 Boshqaruv paneli")]],
)

# Orqaga tugmasi
back_kb = ReplyKeyboardMarkup(
    resize_keyboard=True,
    keyboard=[[KeyboardButton(text="◀️ Orqaga")]],
)