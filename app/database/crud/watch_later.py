"""
Watch Later CRUD operations
Foydalanuvchilar kino saqlab, keyinroq ko'rish uchun
"""
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import WatchLater, Movie


async def add_watch_later(db: AsyncSession, user_id: int, movie_id: int) -> WatchLater:
    """Qo'lda kichkirishga kino qo'shish"""
    # Avval qoldi ekanligini tekshirish
    existing = (await db.execute(
        select(WatchLater).where(
            WatchLater.user_id == user_id, WatchLater.movie_id == movie_id
        )
    )).scalar_one_or_none()
    
    if existing:
        return existing
    
    watch_later = WatchLater(user_id=user_id, movie_id=movie_id)
    db.add(watch_later)
    await db.commit()
    await db.refresh(watch_later)
    return watch_later


async def get_user_watch_later(db: AsyncSession, user_id: int) -> List[WatchLater]:
    """Foydalanuvchini qo'lda kichkirilgiyKinolar ro'yxati"""
    result = await db.execute(
        select(WatchLater)
        .where(WatchLater.user_id == user_id)
        .order_by(WatchLater.added_at.desc())
    )
    return list(result.scalars().all())


async def remove_watch_later(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Qo'lda kichkirishdan kino o'chirish"""
    watch_later = await db.execute(
        select(WatchLater).where(
            WatchLater.user_id == user_id, WatchLater.movie_id == movie_id
        )
    )
    watch_later = watch_later.scalar_one_or_none()
    
    if watch_later:
        await db.delete(watch_later)
        await db.commit()
        return True
    return False


async def is_in_watch_later(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Kino qo'lda kichkirida ekanligini tekshirish"""
    result = await db.execute(
        select(WatchLater).where(
            WatchLater.user_id == user_id, WatchLater.movie_id == movie_id
        )
    )
    return result.scalar_one_or_none() is not None