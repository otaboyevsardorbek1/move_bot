"""
Move Bot — User kino qidiruv
Nom/janr/yil bo'yicha qidirish
"""
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.database.engine import async_session
from app.database import repository as repo
from app.utils.states import UserSearch
from app.utils.helpers import send_movie_by_id

router = Router()

# Qidiruv turlariga bo‘lingan tugma klaviatürasi
search_type_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🆔 ID", callback_data="search_id")],
    [InlineKeyboardButton(text="📛 Nomi", callback_data="search_name")],
    [InlineKeyboardButton(text="🏷️ Janr", callback_data="search_genre")],
    [InlineKeyboardButton(text="🆕 Yangi", callback_data="search_new")],
    [InlineKeyboardButton(text="📅 Yil", callback_data="search_year")],
    [InlineKeyboardButton(text="🔍 Avans", callback_data="search_advanced")],
    [InlineKeyboardButton(text="🎭 Janr+yil", callback_data="search_genre_year")],
    [InlineKeyboardButton(text="🔖 Taglar", callback_data="search_tags")],
    [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="user_cancel")],
])


@router.callback_query(F.data == "user_search")
async def search_start(call: CallbackQuery, state: FSMContext):
    """Kino qidiruvni boshlash"""
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🔍 <b>Qidiruv turini tanlang:</b>\n\n"
        "Qaysi kriteriyoga bo‘lingan qidirilsin?",
        reply_markup=search_type_kb,
    )
    await call.answer()


@router.callback_query(F.data == "search_id")
async def search_by_id(call: CallbackQuery, state: FSMContext):
    """ID bo’yicha qidiruv"""
    await state.update_data(search_mode="id")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🆔 <b>Kino ID sini kiriting:</b>\n"
        "<i>Misol: 1, 2, 10 va h.</i>",
    )
    await call.answer()


@router.callback_query(F.data == "search_name")
async def search_by_name(call: CallbackQuery, state: FSMContext):
    """Nomi bo'yicha qidiruv"""
    await state.update_data(search_mode="name")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "📛 <b>Kino nomini yuboring:</b>\n"
        "Masalan: 'Avatar' yoki 'Terminator'",
    )
    await call.answer()


@router.callback_query(F.data == "search_tags")
async def search_by_tags_handler(call: CallbackQuery, state: FSMContext):
    """Tags/label bo'yicha qidiruv"""
    await state.update_data(search_mode="tags")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🔖 <b>Taglarni yuboring:</b>\n\n"
        "Taglarni avirgacha (, bilan ajraling):\n"
        "Misol: 'action,comedy,thriller'",
    )
    await call.answer()


@router.callback_query(F.data == "search_genre")
async def search_by_genre(call: CallbackQuery, state: FSMContext):
    """Janr bo’yicha qidiruv"""
    await state.update_data(search_mode="genre")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🏷️ <b>Qaysi janrlar orq qidirilsin?</b>\n"
        "Quyidagilaridan birni yoki baurchildagi belgilanay tanglingiz mumkin:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Action", callback_data="genre_action")],
            [InlineKeyboardButton(text="🎭 Drama", callback_data="genre_drama")],
            [InlineKeyboardButton(text="😄 Comedy", callback_data="genre_comedy")],
            [InlineKeyboardButton(text="😱 Horror", callback_data="genre_horror")],
            [InlineKeyboardButton(text="🔮 Thriller", callback_data="genre_thriller")],
            [InlineKeyboardButton(text="📽️ Sci-Fi", callback_data="genre_sci_fi")],
            [InlineKeyboardButton(text="🎨 Animation", callback_data="genre_animation")],
            [InlineKeyboardButton(text="📺 Documentary", callback_data="genre_documentary")],
            [InlineKeyboardButton(text="🆔 Barcha janrlar", callback_data="genre_all")],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="user_search")],
        ])
    )
    await call.answer()


@router.callback_query(F.data.startswith("genre_"), StateFilter(UserSearch.waiting_query))
async def search_by_genre_button(call: CallbackQuery, state: FSMContext):
    """Janr tugmasi bosilganda - kinolarni janr bo’yicha qidirish"""
    genre_map = {
        "genre_action": "action",
        "genre_drama": "drama",
        "genre_comedy": "comedy",
        "genre_horror": "horror",
        "genre_thriller": "thriller",
        "genre_sci_fi": "sci-fi",
        "genre_animation": "animation",
        "genre_documentary": "documentary",
        "genre_all": None,
    }

    data = call.data
    genre = genre_map.get(data)

    async with async_session() as db:
        if genre == "barcha" or genre is None:
            movies = await repo.search_movies(db, "", limit=10)
        else:
            movies = await repo.get_movies_by_genre(db, genre, limit=10)

    if not movies:
        await call.message.answer("❌ Bu janrga o'xshay kinolar topilmadi.")
        await state.clear()
        await call.answer()
        return

    rows = []
    for m in movies:
        rows.append([InlineKeyboardButton(
            text=f"🎬 {m.title[:30]}",
            callback_data=f"get_movie|{m.id}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])

    await call.message.answer(
        f"🔍 <b>{len(movies)} ta kino topildi:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await state.clear()
    await call.answer()


@router.callback_query(F.data == "search_year")
async def search_by_year(call: CallbackQuery, state: FSMContext):
    """Yil bo’yicha qidiruv"""
    await state.update_data(search_mode="year")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer("📅 <b>Yilni kiriting:</b>\n<i>Masalan: 2025</i>")
    await call.answer()


@router.callback_query(F.data == "search_new")
async def search_new_movies(call: CallbackQuery, state: FSMContext):
    """Yangi kinolarni ko'rish"""
    from app.database.repository import get_new_movies
    async with async_session() as db:
        movies = await repo.get_new_movies(db, days=7, limit=10)

    if not movies:
        await call.message.answer("❌ Yangi kinolar yo'q.")
        await call.answer()
        return

    me = await call.bot.get_me()
    rows = []
    for m in movies:
        rows.append([InlineKeyboardButton(
            text=f"🆕 {m.title[:30]}",
            url=f"https://t.me/{me.username}?start={m.id}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])

    await call.message.answer(
        f"🆕 <b>{len(movies)} ta yangi kino topildi:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()


@router.callback_query(F.data == "search_advanced")
async def search_advanced(call: CallbackQuery, state: FSMContext):
    """Avans qidiruv turini tanlash"""
    await state.update_data(search_mode="advanced")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🔍 <b>Avans qidiruv turini tanlang:</b>\n\n"
        "Qaysi kombinatsiyalarga qidirilsin?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏷️ Janr+yil", callback_data="search_genre_year")],
            [InlineKeyboardButton(text="🎬 Janr va nom", callback_data="search_genre_and_name")],
            [InlineKeyboardButton(text="📅 Yil va nom", callback_data="search_year_and_name")],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="user_search")],
        ])
    )
    await call.answer()


@router.callback_query(F.data == "search_genre_year")
async def search_genre_year(call: CallbackQuery, state: FSMContext):
    """Janr va yil bo’yicha qidiruv"""
    await state.update_data(search_mode="genre_year")
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        "🎬 <b>Qaysi janr va qanchi yildagi kinolar qidirilsin?</b>\n\n"
        "Avval janrni tanlang:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Action", callback_data="adv_genre_action")],
            [InlineKeyboardButton(text="🎭 Drama", callback_data="adv_genre_drama")],
            [InlineKeyboardButton(text="😄 Comedy", callback_data="adv_genre_comedy")],
            [InlineKeyboardButton(text="😱 Horror", callback_data="adv_genre_horror")],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="search_advanced")],
        ])
    )
    await call.answer()


# Janr tugmalari advanced qidiruv uchun
genre_map_adv = {
    "adv_action": "action",
    "adv_drama": "drama",
    "adv_comedy": "comedy",
    "adv_horror": "horror",
}


@router.callback_query(F.data.startswith("adv_genre_"), StateFilter(UserSearch.waiting_query))
async def search_advanced_genre(call: CallbackQuery, state: FSMContext):
    """Advanced janr tanlash va yil so'rovi"""
    data = call.data
    genre = genre_map_adv.get(data)

    # Yilni so'ramiz
    await state.update_data(advanced_genre=genre)
    await state.set_state(UserSearch.waiting_query)
    await call.message.answer(
        f"🏷️ <b>Janr: {genre}</b> tanlandi.\n\n"
        "Qaysi yildagi kinolar qidirilsin? (Masalan: 2023, 2024)",
    )
    await call.answer()


@router.message(StateFilter(UserSearch.waiting_query))
async def search_query(message: Message, state: FSMContext):
    """Qidiruv so'rovini bajarish"""
    data = await state.get_data()
    search_mode = data.get("search_mode", "name")

    async with async_session() as db:
        if search_mode == "id":
            # ID bo’yicha qidirish - faqat bitta kino
            try:
                movie_id = int(message.text.strip())
                movie = await repo.get_movie(db, movie_id)
                if not movie:
                    await message.answer("❌ Bunday ID li kino topilmadi.")
                    await state.clear()
                    return
                await send_movie_by_id(message.bot, message.chat.id, movie.id)
                await repo.add_to_history(db, message.from_user.id, movie.id)
            except ValueError:
                await message.answer("❌ Iltimos, to'g'ri ID raqam kiriting.")
                await state.clear()
                return

        elif search_mode == "name":
            query = message.text or ""
            movies = await repo.search_movies(db, query, limit=10)
            if not movies:
                await message.answer("❌ Hech narsa topilmadi.")
                await state.clear()
                return
            rows = []
            for m in movies:
                # Qisqartma va tugmalar
                short_title = (m.title[:20] + "...") if len(m.title) > 20 else m.title
                rows.append([InlineKeyboardButton(
                    text=f"📖 {short_title}",
                    callback_data=f"get_movie|{m.id}"
                ), InlineKeyboardButton(
                    text="▶️ Ko'rish",
                    callback_data=f"get_movie|{m.id}"
                ), InlineKeyboardButton(
                    text="❤️ Fav",
                    callback_data=f"fav_{m.id}"
                )])
            rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
            await message.answer(
                f"🔍 <b>Topildi: {len(movies)} ta</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
            )
            await state.clear()
            return

        elif search_mode == "year":
            try:
                year = int(message.text.strip())
                movies = await repo.get_movies_by_year(db, year, limit=10)
                if not movies:
                    await message.answer("❌ Bu yillarda kino topilmadi.")
                    await state.clear()
                    return
                rows = []
                for m in movies:
                    # Qisqartma va tugmalar
                    short_title = (m.title[:20] + "...") if len(m.title) > 20 else m.title
                    rows.append([InlineKeyboardButton(
                        text=f"📖 {short_title}",
                        callback_data=f"get_movie|{m.id}"
                    ), InlineKeyboardButton(
                        text="▶️ Ko'rish",
                        callback_data=f"get_movie|{m.id}"
                    ), InlineKeyboardButton(
                        text="❤️ Fav",
                        callback_data=f"fav_{m.id}"
                    )])
                rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
                await message.answer(
                    f"📅 <b>{len(movies)} ta kino topildi:</b>",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
                )
            except ValueError:
                await message.answer("❌ Iltimos, to'g'ri yil raqam kiriting.")
            await state.clear()

        elif search_mode == "new":
            movies = await repo.get_new_movies(db, days=7, limit=10)
            if not movies:
                await message.answer("❌ Yangi kinolar yo'q.")
                await state.clear()
                return
            me = await message.bot.get_me()
            rows = []
            for m in movies:
                # Qisqartma va tugmalar
                short_title = (m.title[:20] + "...") if len(m.title) > 20 else m.title
                rows.append([InlineKeyboardButton(
                    text=f"📖 {short_title}",
                    url=f"https://t.me/{me.username}?start={m.id}"
                ), InlineKeyboardButton(
                    text="▶️ Ko'rish",
                    url=f"https://t.me/{me.username}?start={m.id}"
                ), InlineKeyboardButton(
                    text="❤️ Fav",
                    callback_data=f"fav_{m.id}"
                )])
            rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
            await message.answer(
                f"🆕 <b>{len(movies)} ta yangi kino topildi:</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
            )
            await state.clear()

        elif search_mode == "genre":
            # Janr qidiruv - avvalgi logika ishlatiladi
            query = message.text or ""
            movies = await repo.search_movies(db, query, limit=10)
            if not movies:
                await message.answer("❌ Hech narsa topilmadi.")
                await state.clear()
                return
            rows = []
            for m in movies:
                # Qisqartma va tugmalar
                short_title = (m.title[:20] + "...") if len(m.title) > 20 else m.title
                rows.append([InlineKeyboardButton(
                    text=f"📖 {short_title}",
                    callback_data=f"get_movie|{m.id}"
                ), InlineKeyboardButton(
                    text="▶️ Ko'rish",
                    callback_data=f"get_movie|{m.id}"
                ), InlineKeyboardButton(
                    text="❤️ Fav",
                    callback_data=f"fav_{m.id}"
                )])
            rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
            await message.answer(
                f"🔍 <b>Topildi: {len(movies)} ta</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
            )
            await state.clear()

        elif search_mode == "tags":
            # Tags/label bo'yicha qidiruv
            tags = message.text or ""
            movies = await repo.search_by_tags(db, tags, limit=10)
            if not movies:
                await message.answer("❌ Bunday taglarga o'xshay kinolar topilmadi.")
                await state.clear()
                return
            rows = []
            for m in movies:
                # Qisqartma va tugmalar
                short_title = (m.title[:20] + "...") if len(m.title) > 20 else m.title
                rows.append([InlineKeyboardButton(
                    text=f"📖 {short_title}",
                    callback_data=f"get_movie|{m.id}"
                ), InlineKeyboardButton(
                    text="▶️ Ko'rish",
                    callback_data=f"get_movie|{m.id}"
                ), InlineKeyboardButton(
                    text="❤️ Fav",
                    callback_data=f"fav_{m.id}"
                )])
            rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
            await message.answer(
                f"🔍 <b>Topildi: {len(movies)} ta</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
            )
            await state.clear()

        elif search_mode == "genre_year":
            # Janr va yil kombinasiyasi
            adv_data = await state.get_data()
            genre = adv_data.get("advanced_genre")
            if not genre:
                await message.answer("❌ Janr tanlanmagan.")
                await state.clear()
                return
            try:
                year = int(message.text.strip())
                movies = await repo.get_movies_by_genre(db, genre, limit=10)
                # Filtrlash yil bo'yicha (repozitoriyada yil filter yo'qushsa, buni o'zgartirish mumkin)
                # Avvalgi natijani ko'ramiz
                if not movies:
                    await message.answer("❌ Bu janrga o'xshay kinolar topilmadi.")
                    await state.clear()
                    return
                rows = []
                for m in movies:
                    rows.append([InlineKeyboardButton(
                        text=f"🎬 {m.title[:30]}",
                        callback_data=f"get_movie|{m.id}"
                    )])
                rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
                await message.answer(
                    f"🎬 <b>{len(movies)} ta {genre} janrdagi {year} yilda bormi?</b>",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
                )
            except ValueError:
                await message.answer("❌ Iltimos, to'g'ri yil raqam kiriting.")
            await state.clear()

        elif search_mode == "advanced":
            # Avans holati - so'rov berilganda qanday e'tiborsiz
            await message.answer(
                "🔍 Avans qidiruv rejimida.\n"
                "Iltimos, qidiruv turini tanlang menyudan.",
            )
            await state.clear()

        else:
            # Default: nom qidirish
            query = message.text or ""
            movies = await repo.search_movies(db, query, limit=10)
            if not movies:
                await message.answer("❌ Hech narsa topilmadi.")
                await state.clear()
                return
            rows = []
            for m in movies:
                rows.append([InlineKeyboardButton(
                    text=f"🎬 {m.title[:40]}",
                    callback_data=f"get_movie|{m.id}"
                )])
            rows.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="user_menu")])
            await message.answer(
                f"🔍 <b>Topildi: {len(movies)} ta</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
            )
            await state.clear()

    await state.clear()


@router.callback_query(F.data == "user_cancel")
async def cancel(call: CallbackQuery, state: FSMContext):
    """Bekor qilish"""
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer()