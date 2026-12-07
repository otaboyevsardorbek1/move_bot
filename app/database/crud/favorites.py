"""
Favorites CRUD operations
"""
from typing import Optional, List
from sqlalchemy import select, delete, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Favorite


async def add_favorite(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Sevimlilarga qo'shish"""
    from app.database.models import Favorite
    existing = (await db.execute(select(Favorite).where(Favorite.user_id == user_id, 
                                                         Favorite.movie_id == movie_id))).scalar_one_or_none()
    if existing:
        return False
    db.add(Favorite(user_id=user_id, movie_id=movie_id))
    await db.commit()
    return True


async def remove_favorite(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Sevimlilardan olib tashlash"""
    from app.database.models import Favorite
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