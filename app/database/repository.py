"""
Move Bot — CRUD operatsiyalar
Barcha database operatsiyalari shu faylda
"""
from typing import Optional, List, Tuple
from sqlalchemy import select, delete, func, and_, or_, desc, String
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from app.database.models import (
    User, Admin, Channel, ChannelMember,
    Movie, MoviePart, UserState, Setting,
    Favorite, WatchHistory, Rating, AdminLog,
    Advertisement, ScheduledBroadcast, NotificationSubscription
)


# ============ USERS ============

async def upsert_user(db: AsyncSession, uid: int, username=None, first_name=None, 
                      last_name=None, is_premium=False, referred_by=None):
    """Foydalanuvchini yaratish yoki yangilash"""
    user = await db.get(User, uid)
    if not user:
        user = User(id=uid, username=username, first_name=first_name, 
                   last_name=last_name, is_premium=is_premium, referred_by=referred_by)
        db.add(user)
        if referred_by and referred_by != uid:
            referrer = await db.get(User, referred_by)
            if referrer:
                referrer.referral_count = int(referrer.referral_count or 0) + 1
    else:
        user.username = username
        user.first_name = first_name
        user.last_name = last_name
        user.is_premium = is_premium
        user.last_activity = datetime.utcnow()
    await db.commit()
    return user


async def get_user(db: AsyncSession, uid: int) -> Optional[User]:
    """Foydalanuvchini olish"""
    return await db.get(User, uid)


async def block_user(db: AsyncSession, uid: int, reason: str = None, until: datetime = None):
    """Foydalanuvchini bloklash"""
    user = await db.get(User, uid)
    if user:
        user.is_blocked = True
        user.block_reason = reason
        user.block_until = until
        await db.commit()


async def unblock_user(db: AsyncSession, uid: int):
    """Foydalanuvchini blokdan chiqarish"""
    user = await db.get(User, uid)
    if user:
        user.is_blocked = False
        user.block_reason = None
        user.block_until = None
        await db.commit()


async def count_users(db: AsyncSession) -> int:
    """Jami foydalanuvchilar soni"""
    r = await db.execute(select(func.count()).select_from(User).where(User.is_blocked == False))
    return r.scalar() or 0


async def count_blocked(db: AsyncSession) -> int:
    """Bloklangan foydalanuvchilar soni"""
    r = await db.execute(select(func.count()).select_from(User).where(User.is_blocked == True))
    return r.scalar() or 0


async def get_active_users_24h(db: AsyncSession) -> int:
    """Oxirgi 24 soatda faol foydalanuvchilar"""
    since = datetime.utcnow() - timedelta(hours=24)
    r = await db.execute(select(func.count()).select_from(User).where(User.last_activity >= since))
    return r.scalar() or 0


async def search_users(db: AsyncSession, query: str, limit: int = 20) -> List[User]:
    """Foydalanuvchilarni qidirish"""
    q = query.strip()
    r = await db.execute(
        select(User).where(
            or_(
                User.username.ilike(f"%{q}%"),
                User.first_name.ilike(f"%{q}%"),
                User.last_name.ilike(f"%{q}%"),
                User.id.cast(String).ilike(f"%{q}%")
            )
        ).limit(limit)
    )
    return list(r.scalars().all())


async def get_all_users_ids(db: AsyncSession, blocked: bool = False) -> List[int]:
    """Barcha foydalanuvchi ID lari"""
    q = select(User.id)
    if not blocked:
        q = q.where(User.is_blocked == False)
    r = await db.execute(q)
    return list(r.scalars().all())


# ============ ADMINS ============

async def is_admin(db: AsyncSession, uid: int, owner_id: int) -> bool:
    """Admin yoki owner tekshirish"""
    if uid == owner_id:
        return True
    r = await db.execute(select(Admin).where(Admin.user_id == uid))
    return r.scalar_one_or_none() is not None


async def add_admin(db: AsyncSession, uid: int) -> bool:
    """Admin qo'shish"""
    if (await db.execute(select(Admin).where(Admin.user_id == uid))).scalar_one_or_none():
        return False
    db.add(Admin(user_id=uid))
    await db.commit()
    return True


async def remove_admin(db: AsyncSession, uid: int) -> bool:
    """Admin o'chirish"""
    admin = (await db.execute(select(Admin).where(Admin.user_id == uid))).scalar_one_or_none()
    if not admin:
        return False
    await db.delete(admin)
    await db.commit()
    return True


async def list_admins(db: AsyncSession) -> List[Admin]:
    """Adminlar ro'yxati"""
    r = await db.execute(select(Admin))
    return list(r.scalars().all())


# ============ MOVIES ============

async def get_movie(db: AsyncSession, movie_id: int) -> Optional[Movie]:
    """Kinoni olish"""
    return await db.get(Movie, movie_id)


async def create_movie(db: AsyncSession, movie_id: int, title: str, genre: str = None, 
                      year: int = None, country: str = None, poster: str = None, 
                      trailer: str = None, description: str = None, channel_message_id: int = None):
    """Kino yaratish"""
    db.add(Movie(id=movie_id, title=title, genre=genre, year=year, country=country,
                poster_file_id=poster, trailer_file_id=trailer, description=description,
                channel_message_id=channel_message_id))
    await db.commit()


async def update_movie(db: AsyncSession, movie_id: int, **kwargs) -> bool:
    """Kinoni yangilash"""
    movie = await db.get(Movie, movie_id)
    if not movie:
        return False
    for k, v in kwargs.items():
        if hasattr(movie, k):
            setattr(movie, k, v)
    await db.commit()
    return True


async def add_movie_part(db: AsyncSession, movie_id: int, part_number: int, title: str,
                        video_file_id: str, poster: str = None, description: str = None):
    """Kino qismi qo'shish"""
    db.add(MoviePart(movie_id=movie_id, part_number=part_number, title=title,
                    video_file_id=video_file_id, poster_file_id=poster, description=description))
    await db.commit()


async def get_movie_parts(db: AsyncSession, movie_id: int) -> List[MoviePart]:
    """Kino qismlarini olish"""
    r = await db.execute(select(MoviePart).where(MoviePart.movie_id == movie_id).order_by(MoviePart.part_number))
    return list(r.scalars().all())


async def increment_part_downloads(db: AsyncSession, movie_id: int, part_number: int):
    """Yuklash sonini oshirish"""
    part = (await db.execute(select(MoviePart).where(MoviePart.movie_id == movie_id, 
                                                     MoviePart.part_number == part_number))).scalar_one_or_none()
    if part:
        part.downloads += 1
        await db.commit()


async def increment_movie_views(db: AsyncSession, movie_id: int):
    """Ko'rishlar sonini oshirish"""
    movie = await db.get(Movie, movie_id)
    if movie:
        movie.views += 1
        await db.commit()


async def delete_movie(db: AsyncSession, movie_id: int) -> bool:
    """Kinoni o'chirish"""
    movie = await db.get(Movie, movie_id)
    if not movie:
        return False
    await db.delete(movie)
    await db.commit()
    return True


async def search_movies(db: AsyncSession, query: str, limit: int = 20) -> List[Movie]:
    """Kinolarni qidirish"""
    q = query.strip()
    r = await db.execute(
        select(Movie).where(
            or_(
                Movie.title.ilike(f"%{q}%"),
                Movie.description.ilike(f"%{q}%"),
                Movie.id.cast(String).ilike(f"%{q}%")
            )
        ).limit(limit)
    )
    return list(r.scalars().all())


async def get_movies_by_genre(db: AsyncSession, genre: str, limit: int = 20) -> List[Movie]:
    """Janr bo'yicha kinolar"""
    r = await db.execute(select(Movie).where(Movie.genre == genre).order_by(desc(Movie.created_at)).limit(limit))
    return list(r.scalars().all())


async def get_movies_by_year(db: AsyncSession, year: int, limit: int = 20) -> List[Movie]:
    """Yil bo'yicha kinolar"""
    r = await db.execute(select(Movie).where(Movie.year == year).order_by(desc(Movie.created_at)).limit(limit))
    return list(r.scalars().all())


async def get_trending_movies(db: AsyncSession, days: int = 7, limit: int = 10) -> List[Movie]:
    """Trending kinolar"""
    since = datetime.utcnow() - timedelta(days=days)
    r = await db.execute(
        select(Movie).where(Movie.created_at >= since).order_by(desc(Movie.views)).limit(limit)
    )
    return list(r.scalars().all())


async def get_new_movies(db: AsyncSession, days: int = 7, limit: int = 10) -> List[Movie]:
    """Yangi kinolar"""
    since = datetime.utcnow() - timedelta(days=days)
    r = await db.execute(select(Movie).where(Movie.created_at >= since).order_by(desc(Movie.created_at)).limit(limit))
    return list(r.scalars().all())


async def get_random_movie(db: AsyncSession) -> Optional[Movie]:
    """Tasodifiy kino"""
    r = await db.execute(select(Movie).order_by(func.random()).limit(1))
    return r.scalar_one_or_none()


async def get_top_movies_by_downloads(db: AsyncSession, limit: int = 10) -> List[Tuple[Movie, int]]:
    """Top kinolar (yuklash bo'yicha)"""
    r = await db.execute(
        select(Movie, func.sum(MoviePart.downloads).label("total"))
        .join(MoviePart, Movie.id == MoviePart.movie_id)
        .group_by(Movie.id)
        .order_by(desc("total"))
        .limit(limit)
    )
    return list(r.all())


async def list_all_movies(db: AsyncSession, offset: int = 0, limit: int = 20) -> List[Movie]:
    """Barcha kinolar"""
    r = await db.execute(select(Movie).order_by(desc(Movie.created_at)).offset(offset).limit(limit))
    return list(r.scalars().all())


# ============ FAVORITES ============

async def add_favorite(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Sevimlilarga qo'shish"""
    existing = (await db.execute(select(Favorite).where(Favorite.user_id == user_id, 
                                                        Favorite.movie_id == movie_id))).scalar_one_or_none()
    if existing:
        return False
    db.add(Favorite(user_id=user_id, movie_id=movie_id))
    await db.commit()
    return True


async def remove_favorite(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Sevimlilardan olib tashlash"""
    fav = (await db.execute(select(Favorite).where(Favorite.user_id == user_id, 
                                                   Favorite.movie_id == movie_id))).scalar_one_or_none()
    if not fav:
        return False
    await db.delete(fav)
    await db.commit()
    return True


async def get_user_favorites(db: AsyncSession, user_id: int) -> List[Favorite]:
    """Foydalanuvchi sevimlilari"""
    r = await db.execute(select(Favorite).where(Favorite.user_id == user_id).order_by(desc(Favorite.added_at)))
    return list(r.scalars().all())


async def is_favorite(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Sevimlida borligini tekshirish"""
    r = await db.execute(select(Favorite).where(Favorite.user_id == user_id, Favorite.movie_id == movie_id))
    return r.scalar_one_or_none() is not None


# ============ HISTORY ============

async def add_to_history(db: AsyncSession, user_id: int, movie_id: int, part_number: int = None):
    """Tarixga qo'shish"""
    db.add(WatchHistory(user_id=user_id, movie_id=movie_id, part_number=part_number))
    await db.commit()


async def get_user_history(db: AsyncSession, user_id: int, limit: int = 20) -> List[WatchHistory]:
    """Foydalanuvchi tarixi"""
    r = await db.execute(select(WatchHistory).where(WatchHistory.user_id == user_id).order_by(desc(WatchHistory.watched_at)).limit(limit))
    return list(r.scalars().all())


# ============ RATINGS ============

async def set_rating(db: AsyncSession, user_id: int, movie_id: int, score: int, comment: str = None):
    """Reyting qo'yish"""
    existing = (await db.execute(select(Rating).where(Rating.user_id == user_id, 
                                                      Rating.movie_id == movie_id))).scalar_one_or_none()
    if existing:
        existing.score = score
        existing.comment = comment
    else:
        db.add(Rating(user_id=user_id, movie_id=movie_id, score=score, comment=comment))
    await db.commit()


async def get_movie_rating(db: AsyncSession, movie_id: int) -> Tuple[float, int]:
    """Kino reytingi"""
    r = await db.execute(select(func.avg(Rating.score), func.count()).where(Rating.movie_id == movie_id))
    row = r.one()
    return (float(row[0] or 0), int(row[1] or 0))


async def get_movie_comments(db: AsyncSession, movie_id: int, limit: int = 10) -> List[Rating]:
    """Kino izohlari"""
    r = await db.execute(
        select(Rating).where(and_(Rating.movie_id == movie_id, Rating.comment.isnot(None)))
        .order_by(desc(Rating.created_at)).limit(limit)
    )
    return list(r.scalars().all())


# ============ ADMIN LOG ============

async def log_admin_action(db: AsyncSession, admin_id: int, action: str, target: str = None, details: str = None):
    """Admin harakatini log qilish"""
    db.add(AdminLog(admin_id=admin_id, action=action, target=target, details=details))
    await db.commit()


async def get_admin_logs(db: AsyncSession, limit: int = 50) -> List[AdminLog]:
    """Admin loglari"""
    r = await db.execute(select(AdminLog).order_by(desc(AdminLog.created_at)).limit(limit))
    return list(r.scalars().all())


# ============ ADS ============

async def get_active_ads(db: AsyncSession) -> List[Advertisement]:
    """Faol reklamalar"""
    r = await db.execute(select(Advertisement).where(Advertisement.is_active == True).order_by(desc(Advertisement.priority)))
    return list(r.scalars().all())


async def add_advertisement(db: AsyncSession, title: str, text: str, photo: str = None, url: str = None) -> int:
    """Reklama qo'shish"""
    ad = Advertisement(title=title, text=text, photo_file_id=photo, url=url)
    db.add(ad)
    await db.commit()
    await db.refresh(ad)
    return ad.id


async def toggle_advertisement(db: AsyncSession, ad_id: int) -> bool:
    """Reklamani yoqish/o'chirish"""
    ad = await db.get(Advertisement, ad_id)
    if not ad:
        return False
    ad.is_active = not ad.is_active
    await db.commit()
    return True


async def delete_advertisement(db: AsyncSession, ad_id: int) -> bool:
    """Reklamani o'chirish"""
    ad = await db.get(Advertisement, ad_id)
    if not ad:
        return False
    await db.delete(ad)
    await db.commit()
    return True


async def list_advertisements(db: AsyncSession) -> List[Advertisement]:
    """Barcha reklamalar"""
    r = await db.execute(select(Advertisement).order_by(desc(Advertisement.created_at)))
    return list(r.scalars().all())


# ============ SCHEDULED BROADCAST ============

async def add_scheduled_broadcast(db: AsyncSession, admin_id: int, content: str, scheduled_at: datetime) -> int:
    """Rejalashtirilgan xabar qo'shish"""
    sb = ScheduledBroadcast(admin_id=admin_id, content=content, scheduled_at=scheduled_at)
    db.add(sb)
    await db.commit()
    await db.refresh(sb)
    return sb.id


async def get_pending_broadcasts(db: AsyncSession) -> List[ScheduledBroadcast]:
    """Kutilayotgan xabarlar"""
    now = datetime.utcnow()
    r = await db.execute(select(ScheduledBroadcast).where(and_(ScheduledBroadcast.sent == False, 
                                                               ScheduledBroadcast.scheduled_at <= now)))
    return list(r.scalars().all())


async def mark_broadcast_sent(db: AsyncSession, broadcast_id: int):
    """Xabar yuborildi deb belgilash"""
    sb = await db.get(ScheduledBroadcast, broadcast_id)
    if sb:
        sb.sent = True
        await db.commit()


async def list_scheduled_broadcasts(db: AsyncSession) -> List[ScheduledBroadcast]:
    """Barcha rejalashtirilgan xabarlar"""
    r = await db.execute(select(ScheduledBroadcast).order_by(ScheduledBroadcast.scheduled_at))
    return list(r.scalars().all())


# ============ PREMIUM ============

async def set_premium(db: AsyncSession, user_id: int, days: int):
    """Premium berish"""
    user = await db.get(User, user_id)
    if not user:
        return False
    now = datetime.utcnow()
    if user.premium_until and user.premium_until > now:
        user.premium_until = user.premium_until + timedelta(days=days)
    else:
        user.premium_until = now + timedelta(days=days)
    user.is_premium_bot = True
    await db.commit()
    return True


async def check_premium(db: AsyncSession, user_id: int) -> bool:
    """Premium tekshirish"""
    user = await db.get(User, user_id)
    if not user or not user.is_premium_bot or not user.premium_until:
        return False
    return user.premium_until > datetime.utcnow()


async def get_premium_users(db: AsyncSession) -> List[User]:
    """Premium foydalanuvchilar"""
    now = datetime.utcnow()
    r = await db.execute(select(User).where(and_(User.is_premium_bot == True, User.premium_until > now)))
    return list(r.scalars().all())


# ============ NOTIFICATIONS ============

async def subscribe_to_movie(db: AsyncSession, user_id: int, movie_id: int):
    """Kinoga obuna bo'lish"""
    existing = (await db.execute(select(NotificationSubscription).where(
        NotificationSubscription.user_id == user_id, NotificationSubscription.movie_id == movie_id
    ))).scalar_one_or_none()
    if not existing:
        db.add(NotificationSubscription(user_id=user_id, movie_id=movie_id))
        await db.commit()


async def get_subscribers_for_movie(db: AsyncSession, movie_id: int) -> List[int]:
    """Kino obunachilari"""
    r = await db.execute(select(NotificationSubscription.user_id).where(NotificationSubscription.movie_id == movie_id))
    return list(r.scalars().all())


# ============ STATS ============

async def get_users_joined_between(db: AsyncSession, start: datetime, end: datetime) -> int:
    """Vaqt oralig'ida qo'shilgan foydalanuvchilar"""
    r = await db.execute(select(func.count()).select_from(User).where(User.joined_at.between(start, end)))
    return r.scalar() or 0


# ============ SETTINGS ============

async def get_setting(db: AsyncSession, key: str, default: str = "") -> str:
    """Sozlamani olish"""
    s = await db.get(Setting, key)
    return s.value if s else default


async def set_setting(db: AsyncSession, key: str, value: str):
    """Sozlamani saqlash"""
    s = await db.get(Setting, key)
    if not s:
        db.add(Setting(key=key, value=value))
    else:
        s.value = value
    await db.commit()


# ============ CHANNEL MEMBERS ============

async def add_channel_member(db: AsyncSession, channel_chat_id: int, user_id: int):
    """Kanal a'zosini qo'shish"""
    existing = (await db.execute(select(ChannelMember).where(
        ChannelMember.channel_chat_id == channel_chat_id, ChannelMember.user_id == user_id
    ))).scalar_one_or_none()
    if not existing:
        db.add(ChannelMember(channel_chat_id=channel_chat_id, user_id=user_id))
        await db.commit()


async def is_channel_member(db: AsyncSession, channel_chat_id: int, user_id: int) -> bool:
    """Kanal a'zosi tekshirish"""
    r = await db.execute(
        select(ChannelMember).where(ChannelMember.channel_chat_id == channel_chat_id, 
                                   ChannelMember.user_id == user_id)
    )
    return r.scalar_one_or_none() is not None