"""
Watch history CRUD operations
"""
from typing import Optional, List
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import WatchHistory


async def add_to_history(db: AsyncSession, user_id: int, movie_id: int, part_number: int = None):
    """Tarixga qo'shish"""
    from app.database.models import WatchHistory
    db.add(WatchHistory(user_id=user_id, movie_id=movie_id, part_number=part_number))
    await db.commit()


async def get_user_history(db: AsyncSession, user_id: int, limit: int = 20) -> List[WatchHistory]:
    """Foydalanuvchi tarixi"""
    from sqlalchemy import desc
    r = await db.execute(select(WatchHistory).where(WatchHistory.user_id == user_id).order_by(desc(WatchHistory.watched_at)).limit(limit))
    return list(r.scalars().all())