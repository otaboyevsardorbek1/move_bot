"""
Ratings CRUD operations
"""
from typing import Optional, List, Tuple
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Rating


async def set_rating(db: AsyncSession, user_id: int, movie_id: int, score: int, comment: str = None):
    """Reyting qo'yish"""
    from app.database.models import Rating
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


async def get_movie_comments(db: AsyncSession, movie_id: int, limit: int = 10) -> List:
    """Kino izohlari"""
    from sqlalchemy import desc
    r = await db.execute(
        select(Rating).where(and_(Rating.movie_id == movie_id, Rating.comment.isnot(None)))
        .order_by(desc(Rating.created_at)).limit(limit)
    )
    return list(r.scalars().all())