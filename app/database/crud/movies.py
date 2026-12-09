"""
Movies CRUD operations
"""
from typing import Optional, List, Tuple
from datetime import timedelta
from sqlalchemy import select, delete, func, desc, String, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Movie, MoviePart


async def get_movie(db: AsyncSession, movie_id: int) -> Optional[Movie]:
    """Kinoni olish"""
    return await db.get(Movie, movie_id)


async def create_movie(db: AsyncSession, movie_id: int, title: str, genre: str = None, 
                      year: int = None, country: str = None, poster: str = None, 
                      trailer: str = None, description: str = None, channel_message_id: int = None):
    """Kino yaratish"""
    from app.database.models import Movie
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
    from app.database.models import MoviePart
    db.add(MoviePart(movie_id=movie_id, part_number=part_number, title=title,
                    video_file_id=video_file_id, poster_file_id=poster, description=description))
    await db.commit()


async def get_movie_parts(db: AsyncSession, movie_id: int) -> List[MoviePart]:
    """Kino qismlarini olish"""
    r = await db.execute(select(MoviePart).where(MoviePart.movie_id == movie_id).order_by(MoviePart.part_number))
    return list(r.scalars().all())


async def increment_part_downloads(db: AsyncSession, movie_id: int, part_number: int):
    """Yuklash sonini oshirish"""
    from app.database.models import MoviePart
    part = (await db.execute(select(MoviePart).where(MoviePart.movie_id == movie_id, 
                                                     MoviePart.part_number == part_number))).scalar_one_or_none()
    if part:
        part.downloads += 1
        await db.commit()


async def increment_movie_views(db: AsyncSession, movie_id: int):
    """Ko'rishlar sonini oshirish"""
    from app.database.models import Movie
    movie = await db.get(Movie, movie_id)
    if movie:
        movie.views += 1
        await db.commit()


async def delete_movie(db: AsyncSession, movie_id: int) -> bool:
    """Kinini o'chirish"""
    from app.database.models import Movie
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
    from datetime import datetime
    from sqlalchemy import func
    since = datetime.utcnow() - timedelta(days=days)
    r = await db.execute(
        select(Movie).where(Movie.created_at >= since).order_by(desc(Movie.views)).limit(limit)
    )
    return list(r.scalars().all())


async def get_new_movies(db: AsyncSession, days: int = 7, limit: int = 10) -> List[Movie]:
    """Yangi kinolar"""
    from datetime import datetime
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

async def search_by_tags(db: AsyncSession, tags: str, limit: int = 20) -> List[Movie]:
    """Tags/label bo'lchiga kinolar qidirish"""
    # Tags JSON formatida saqlanadi, misol: "action,comedy,thriller"
    # Foydalanuvchi tags'lar comma ajaralganda, SQL ilike foydalanamiz
    tag_list = [t.strip().lower() for t in tags.split(",") if t.strip()]
    
    # Har bir tag uchun qidirish va ular boglashtirish
    # Oddiy approaches: title yoki maydondagi tags"larni qidirish
    # Bu yerda basit qidiruv: tags maydoni taglardan biri bilan mos keladi
    if tag_list:
        # Bir necha tag bo'lsa, kamida bitta mos bo'lganlari topamiz
        from sqlalchemy import or_
        conditions = []
        for tag in tag_list:
            conditions.append(Movie.tags.ilike(f"%{tag}%"))
        
        r = await db.execute(
            select(Movie).where(or_(*conditions)).order_by(desc(Movie.created_at)).limit(limit)
        )
    else:
        r = await db.execute(select(Movie).order_by(desc(Movie.created_at)).limit(limit))
    
    return list(r.scalars().all())
