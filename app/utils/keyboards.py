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
        [KeyboardButton(text="💎 Premium Video"), KeyboardButton(text="📊 Statistika")],
        [KeyboardButton(text="✉ Xabarnoma"), KeyboardButton(text="⏰ Reja")],
        [KeyboardButton(text="🤖 Bot holati"), KeyboardButton(text="👥 Adminlar")],
        [KeyboardButton(text="🎬 Video ulash"), KeyboardButton(text="🛡 Himoya sukut")],
        [KeyboardButton(text="🔍 Qidiruv"), KeyboardButton(text="🏆 Top")],
        [KeyboardButton(text="📢 Reklama"), KeyboardButton(text="💎 Premium")],
        [KeyboardButton(text="🎁 Referral"), KeyboardButton(text="📝 Log")],
        [KeyboardButton(text="💾 Eksport"), KeyboardButton(text="⏰ Reja")],
        [KeyboardButton(text="🛡 Moderatsiya"), KeyboardButton(text="📊 Grafik")],
        [KeyboardButton(text="📥 Import"),KeyboardButton(text="🧠 Viktorina")],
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


# ============ INLINE KEYBOARDLAR ============

# Inline keyboard: Kino ro'yxati (maximum 2 ta qatordan)
def movies_list_kb(movies, page=0, per_page=2):
    """
    Kino ro'yxati pagination bilan
    """
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = []
    start = page * per_page
    end = start + per_page
    page_movies = movies[start:end]
    for m in page_movies:
        parts_count = 1
        # Yangi qatorga qo'shamiz
        kb.append([InlineKeyboardButton(
            text="🎬 " + m.title + " (" + (m.year or '') + ") [" + str(parts_count) + " qism]",
            callback_data="movie_" + str(m.id)
        )])
    # Pagination tugmalari
    navigation = []
    if page > 0:
        navigation.append(InlineKeyboardButton(text="⬅️ Oldin", callback_data="movies_page_prev"))
    if end < len(movies):
        navigation.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data="movies_page_next"))
    if navigation:
        kb.append(navigation)
    # Orqaga tugmasi -- IMPORTANT: single close bracket for the list
    # The pattern should be: kb.append([InlineKeyboardButton(...)]) 
    # NOT kb.append([InlineKeyboardButton(...)])])
    # Fix: remove one trailing ]
    btn = InlineKeyboardButton(text="◀️ Orqaga", callback_data="panel")
    # Close the list: one ] for the outer list, one for the button list
    # Actually the correct AIogram pattern is: kb.append([button])
    # So: kb.append([InlineKeyboardButton(...)])
    # Let me just use the exact working pattern
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="panel")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


# Qismlar uchun inline keyboard
def part_navigation_kb(current_part, total_parts, movie_id):
    """
    Qism navigatsiya tugmalari
    """
    kb = []
    parts_per_row = 3
    start_part = current_part
    end_part = min(current_part + parts_per_row, total_parts + 1)
    for part_num in range(start_part, end_part):
        # Qism tugmasi har qatordan
        kb.append([InlineKeyboardButton(text=str(part_num) + "-qism", callback_data="part_" + str(part_num))])
    # Navigasiya tugmalari
    nav = []
    if current_part > 1:
        nav.append(InlineKeyboardButton(text="⏮ Avvalgi qism", callback_data="prev_part_block"))
    if current_part < total_parts:
        nav.append(InlineKeyboardButton(text="Keyingi qism ⏭", callback_data="next_part_block"))
    if nav:
        kb.append(nav)
    # Pauza tugmasi
    kb.append([InlineKeyboardButton(text="⏸ Pauza", callback_data="toggle_pause")])
    # DM yuborish tugmasi
    kb.append([InlineKeyboardButton(text="📤 Guruhga yuborish", callback_data="share_dm")])
    # Orqaga tugmasi -- same pattern as above
    btn2 = InlineKeyboardButton(text="◀️ Orqaga", callback_data="back_to_movies_list")
    kb.append([btn2])
    return InlineKeyboardMarkup(inline_keyboard=kb)


# Serial/season info keyboard
def serial_info_kb(serial_name, season, total_episodes):
    """
    Serial ma'lumotlari uchun keyboard
    """
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    # Boshlang'ich -- be careful with the closing brackets
    kb = [
        # Row 1: Serial info
        [InlineKeyboardButton(text="📺 " + serial_name + " Sezona " + str(season), callback_data="serial_info")],
        # Row 2: Episodes count
        [InlineKeyboardButton(text="📊 " + str(total_episodes) + " ta epizoda", callback_data="serial_episodes")],
        # Row 3: Back button -- IMPORTANT single close
        [InlineKeyboardButton(text="◀️ Orqaga", callback_data="back_to_movies_list")]
    ]
    # Return statement -- need to close kb list and return function
    return InlineKeyboardMarkup(inline_keyboard=kb)
