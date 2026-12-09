"""
Move Bot — Yordamchi funksiyalar
"""
import html
from datetime import datetime, timezone
from typing import Optional
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, User as TgUser
from sqlalchemy import select
from app.config import settings
from app.database.engine import async_session
from app.database.models import User, Admin, Setting, Channel, ChannelMember
from app.database.crud.movies import Movie, MoviePart


def clean_username(value: str) -> str:
    """Username tozalash"""
    value = (value or "").strip()
    value = value.replace("https://t.me/", "").replace("http://t.me/", "")
    value = value.replace("@", "").strip().strip("/")
    return value.split("?")[0]


def mention(user: TgUser) -> str:
    """Foydalanuvchini mention qilish"""
    name = html.escape(user.full_name or user.first_name or "foydalanuvchi")
    return f"<a href='tg://user?id={user.id}'>{name}</a>"


async def ensure_user(tg_user: Optional[TgUser]) -> tuple[Optional[User], bool]:
    """Foydalanuvchini bazada yaratish/yangilash"""
    if tg_user is None or tg_user.is_bot:
        return None, False
    
    async with async_session() as db:
        user = await db.get(User, tg_user.id)
        created = False
        
        if not user:
            user = User(
                id=tg_user.id,
                username=tg_user.username,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                name=tg_user.first_name or "",
                code="",
                is_premium_bot=bool(tg_user.is_premium),
                is_blocked=False,
            )
            db.add(user)
            created = True
        else:
            user.username = tg_user.username
            user.first_name = tg_user.first_name
            user.last_name = tg_user.last_name
            user.name = tg_user.first_name or ""
            user.code = ""
            user.is_premium_bot = bool(tg_user.is_premium)
            user.last_activity = datetime.now(timezone.utc)
        
        await db.commit()
        return user, created


async def is_admin(user_id: int) -> bool:
    """Admin tekshirish"""
    if user_id == settings.OWNER_ID:
        return True
    async with async_session() as db:
        q = await db.execute(select(Admin).where(Admin.user_id == user_id))
        return q.scalar_one_or_none() is not None


async def get_setting(key: str, default: str = "") -> str:
    """Sozlamani olish"""
    async with async_session() as db:
        item = await db.get(Setting, key)
        return item.value if item else default


async def set_setting(key: str, value: str) -> None:
    """Sozlamani saqlash"""
    async with async_session() as db:
        item = await db.get(Setting, key)
        if item:
            item.value = value
        else:
            db.add(Setting(key=key, value=value))
        await db.commit()


async def get_bool_setting(key: str, default: bool = False) -> bool:
    """Boolean sozlamani olish"""
    val = await get_setting(key, "true" if default else "false")
    return val.lower() in {"1", "true", "yes", "on", "yoqilgan", "✅ yoqilgan"}


async def set_bool_setting(key: str, value: bool) -> None:
    """Boolean sozlamani saqlash"""
    await set_setting(key, "true" if value else "false")


async def bot_is_channel_admin(bot: Bot, chat_id: int | str) -> bool:
    """Bot kanal admini ekanligini tekshirish"""
    try:
        admins = await bot.get_chat_administrators(chat_id)
        me = await bot.get_me()
        return any(a.user.id == me.id for a in admins)
    except Exception:
        return False


async def get_missing_channels(bot: Bot, user_id: int):
    """Majburiy kanallarni tekshirish"""
    need = []
    free = []
    
    async with async_session() as db:
        channels = (await db.execute(select(Channel).order_by(Channel.id))).scalars().all()
    
    for ch in channels:
        if ch.kind == "public":
            username = clean_username(ch.username or "")
            if not username:
                continue
            try:
                member = await bot.get_chat_member(chat_id=f"@{username}", user_id=user_id)
                ok = member.status in {"creator", "administrator", "member"}
            except Exception:
                ok = False
            if not ok:
                need.append(
                    InlineKeyboardButton(
                        text=f"❌ @{username}",
                        url=f"https://t.me/{username}",
                    )
                )
        elif ch.kind == "secret":
            async with async_session() as db:
                q = await db.execute(
                    select(ChannelMember).where(
                        ChannelMember.channel_chat_id == ch.chat_id,
                        ChannelMember.user_id == user_id,
                    )
                )
                exists = q.scalar_one_or_none() is not None
            if not exists:
                need.append(
                    InlineKeyboardButton(
                        text="❌ Maxfiy kanal",
                        url=ch.invite_link or "https://t.me",
                    )
                )
        elif ch.kind == "url":
            free.append(
                InlineKeyboardButton(
                    text="📎 Kanal",
                    url=ch.invite_link or "https://t.me",
                )
            )
    
    rows = [[btn] for btn in need] + [[btn] for btn in free]
    if need:
        rows.append([InlineKeyboardButton(text="🔄 Tekshirish", callback_data="checksuv")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    return need, kb


def parts_keyboard(movie_id: int, parts: list[MoviePart]):
    """Kino qismlari klaviaturasi"""
    rows = []
    row = []
    for part in parts:
        row.append(
            InlineKeyboardButton(
                text=str(part.part_number),
                callback_data=f"get_part|{movie_id}|{part.part_number}",
            )
        )
        if len(row) == 5:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_movie_by_id(bot: Bot, chat_id: int, movie_id: int):
    """Kinoni ID bo'yicha yuborish — PREMIUM TEKSHIRUVI BILAN"""
    async with async_session() as db:
        movie = await db.get(Movie, movie_id)
        if not movie:
            await bot.send_message(
                chat_id,
                f"<b>❌ Uzr, <code>{movie_id}</code> ID raqamli kino topilmadi.</b>",
            )
            return
        
        # 🆕 PREMIUM TEKSHIRUV
        if movie.is_premium:
            from app.database.models import User as DbUser
            user = await db.get(DbUser, chat_id)
            is_premium_user = (
                user and user.is_premium_bot and 
                user.premium_until and user.premium_until > datetime.utcnow()
            )
            
            if not is_premium_user:
                await bot.send_message(
                    chat_id,
                    f"💎 <b>{html.escape(movie.title)}</b>\n\n"
                    f"🔒 Bu video faqat <b>Premium</b> foydalanuvchilar uchun.\n\n"
                    f"💎 Premium obuna orqali b Videolarni tomosha qiling!",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="💎 Premium olish", callback_data="buy_premium")]
                    ])
                )
                return
        
        parts = (
            await db.execute(
                select(MoviePart)
                .where(MoviePart.movie_id == movie_id)
                .order_by(MoviePart.part_number)
            )
        ).scalars().all()
        
        if not parts:
            await bot.send_message(chat_id, "<b>❌ Bu kinoga hali qism joylanmagan.</b>")
            return
        
        me = await bot.get_me()
        share_enabled = await get_bool_setting("video_share", True)
        protect_content = await get_bool_setting("protect_content", True)
        
        if len(parts) == 1:
            part = parts[0]
            part.downloads = int(part.downloads or 0) + 1
            await db.commit()
            
            caption = (
                f"<b>🍿 kino nomi: {html.escape(part.title)} (1-qism)</b>\n"
                f"kino haqida:\n<blockquote>{html.escape(part.description or '')}</blockquote>\n"
                f"Id: <code>{movie.id}</code>\n"
                f"#️⃣ Qism: <code>{part.part_number}</code>\n"
                f"🗂 Yuklashlar soni: {part.downloads}\n"
                f"🤖 Bizning bot: @{me.username}"
            )
            
            kb = None
            # Share havolani avvalyangilar uchun to`g`rilash
            share_url = f"https://t.me/share/url?url=https://t.me/{me.username}?start={movie.id}&movie_title={part.title}"
            if share_enabled:
                kb = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="📋 Ulashish",
                                url=share_url,
                            )
                        ]
                    ]
                )
            
            await bot.send_video(
                chat_id=chat_id,
                video=part.video_file_id,
                caption=caption,
                protect_content=protect_content,
                reply_markup=kb,
            )
            return
        
        desc = parts[0].description or movie.description or "Ma'lumot topilmadi."
        caption = (
            f"<b>🍿 kino nomi: {html.escape(movie.title)}</b>\n"
            f"kino haqida:\n<blockquote>{html.escape(desc)}</blockquote>\n"
            f"Id: <code>{movie.id}</code>\n"
            f"<b>Qismlari:</b>"
        )
        
        poster = movie.poster_file_id or parts[0].poster_file_id
        kb = parts_keyboard(movie.id, parts)
        
        if poster:
            await bot.send_photo(
                chat_id=chat_id,
                photo=poster,
                caption=caption,
                reply_markup=kb,
                protect_content=protect_content,
            )
        else:
            await bot.send_message(chat_id, caption, reply_markup=kb)


async def send_part(bot: Bot, chat_id: int, movie_id: int, part_number: int) -> bool:
    """Kino qismini yuborish"""
    async with async_session() as db:
        part = (
            await db.execute(
                select(MoviePart).where(
                    MoviePart.movie_id == movie_id,
                    MoviePart.part_number == part_number,
                )
            )
        ).scalar_one_or_none()
        
        if not part:
            return False
        
        part.downloads = int(part.downloads or 0) + 1
        await db.commit()
        
        me = await bot.get_me()
        share_enabled = await get_bool_setting("video_share", True)
        protect_content = await get_bool_setting("protect_content", True)
        
        caption = (
            f"<b>🍿 kino nomi: {html.escape(part.title)}</b>\n"
            f"kino haqida:\n<blockquote>{html.escape(part.description or '')}</blockquote>\n"
            f"Id: <code>{movie_id}</code>\n"
            f"#️⃣ Qism: <code>{part_number}</code>\n"
            f"🗂 Yuklashlar soni: {part.downloads}\n"
            f"🤖 Bizning bot: @{me.username}"
        )
        
        kb = None
        # Share havolini avvalyangilar uchun to`g`rilash
        share_url = f"https://t.me/share/url?url=https://t.me/{me.username}?start={movie_id}&movie_title={part.title}"
        if share_enabled:
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="📋 Ulashish",
                            url=share_url,
                        )
                    ]
                ]
            )
        
        await bot.send_video(
            chat_id=chat_id,
            video=part.video_file_id,
            caption=caption,
            reply_markup=kb,
            protect_content=protect_content,
        )
        
        return True


async def check_premium(bot: Bot, user_id: int) -> bool:
    """Premium tekshirish"""
    from app.database import repository as repo
    async with async_session() as db:
        return await repo.check_premium(db, user_id)


# ============ UI YORDAMCHI FUNKSIYALAR ============

from aiogram.exceptions import TelegramBadRequest


async def safe_edit_text(message, text: str, reply_markup=None) -> bool:
    """
    Xabarni xavfsiz tahrirlash.
    Agar xabar tahrirlanmasa (masalan, bir xil matn bo'lsa), yangi xabar yuboradi.
    """
    try:
        await message.edit_text(text, reply_markup=reply_markup)
        return True
    except TelegramBadRequest as e:
        # "message is not modified" xatosi bo'lsa
        if "not modified" in str(e).lower():
            return True
        # Boshqa xato bo'lsa, yangi xabar yuborish
        try:
            await message.answer(text, reply_markup=reply_markup)
            return True
        except Exception:
            return False
    except Exception:
        try:
            await message.answer(text, reply_markup=reply_markup)
            return True
        except Exception:
            return False


async def safe_edit_reply_markup(message, reply_markup) -> bool:
    """Faqat klaviaturani xavfsiz yangilash"""
    try:
        await message.edit_reply_markup(reply_markup=reply_markup)
        return True
    except TelegramBadRequest:
        return False
    except Exception:
        return False


async def show_loading(message, text: str = "⏳ <b>Yuklanmoqda...</b>"):
    """Loading xabarini ko'rsatish"""
    return await message.answer(text)


async def delete_message_safe(message):
    """Xabarni xavfsiz o'chirish"""
    try:
        await message.delete()
        return True
    except Exception:
        return False


def format_number(n: int) -> str:
    """Sonlarni chiroyli formatlash (1000 -> 1K, 1000000 -> 1M)"""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def truncate(text: str, max_len: int = 30, suffix: str = "...") -> str:
    """Matnni qisqartirish"""
    if not text:
        return ""
    text = str(text)
    if len(text) <= max_len:
        return text
    return text[: max_len - len(suffix)] + suffix


def format_datetime(dt, fmt: str = "%d.%m.%Y %H:%M") -> str:
    """Sana/vaqtni formatlash (None bo'lsa '—')"""
    if not dt:
        return "—"
    try:
        return dt.strftime(fmt)
    except Exception:
        return "—"


def empty_state_text(emoji: str, title: str, subtitle: str = "") -> str:
    """Bo'sh holat uchun chiroyli matn"""
    text = f"{emoji} <b>{title}</b>"
    if subtitle:
        text += f"\n\n<i>{subtitle}</i>"
    return text