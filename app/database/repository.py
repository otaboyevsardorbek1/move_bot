"""
Move Bot — CRUD operatsiyalar
Barcha database operatsiyali modullar app/database/crud/ papkadasa
"""
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

# Users CRUD
from app.database.crud.users import (
    upsert_user, get_user, block_user, unblock_user,
    count_users, count_blocked, get_active_users_24h, search_users,
    search_users_by_code,
    get_all_users_ids, get_premium_users,
)

# Movies CRUD
from app.database.crud.movies import (
    get_movie, create_movie, update_movie, add_movie_part,
    get_movie_parts, increment_part_downloads, increment_movie_views,
    delete_movie, search_movies, get_movies_by_genre,
    get_movies_by_year, get_trending_movies, get_new_movies,
    get_random_movie, get_top_movies_by_downloads, list_all_movies,
    search_by_tags,
)

# Favorites CRUD
from app.database.crud.favorites import (
    add_favorite, remove_favorite, get_user_favorites, is_favorite,
)

# Premium CRUD
from app.database.crud.premium import set_premium, remove_premium, is_user_premium


async def check_premium(db: AsyncSession, user_id: int) -> bool:
    """Foydalanuvchiga premium ekanligini tekshirish"""
    from app.database.models import User
    user = await db.get(User, user_id)
    if not user:
        return False
    return user.is_premium_bot

# Ratings CRUD
from app.database.crud.ratings import (
    set_rating, get_movie_rating, get_movie_comments,
)

# History CRUD
from app.database.crud.history import (
    add_to_history, get_user_history,
)

# Watch Later CRUD
from app.database.crud.watch_later import add_watch_later, get_user_watch_later, remove_watch_later

# Scheduled Broadcasts CRUD
from app.database.crud.scheduled_broadcasts import (
    list_scheduled_broadcasts, add_scheduled_broadcast, mark_scheduled_broadcast_sent,
)

# Admin Log CRUD
from app.database.crud.admin_log import log_admin_action, get_admin_logs

# Advertisements CRUD
from app.database.crud.advertisements import (
    list_advertisements,
    add_advertisement,
    toggle_advertisement,
    delete_advertisement,
)

# Import Progress CRUD
from app.database.crud.import_progress import (
    create_import_progress, get_import_progress, get_import_progress_by_user_channel,
    update_import_progress, set_status, increment_processed, increment_created,
    increment_updated_parts, increment_errors, finish_import, fail_import,
)

# Channel stats CRUD
from app.database.crud.channels import get_channel_stats, increment_channel_subscribers

# Optimallashtirilgan funksiya: kinolar va sevimlilar birga
async def get_movies_with_favorites(db: AsyncSession, user_id: int, limit: int = 20):
    """✅ Kinolarni sevimlilar belgisi bilan birga olish (1 so'rov)"""
    from sqlalchemy import case, desc
    from app.database.models import Favorite
    
    result = await db.execute(
        select(
            Movie,
            case(
                (Favorite.movie_id.isnot(None), True),
                else_=False
            ).label("is_favorite")
        )
        .outerjoin(
            Favorite, 
            (Favorite.movie_id == Movie.id) & (Favorite.user_id == user_id)
        )
        .order_by(desc(Movie.created_at))
        .limit(limit)
    )
    return result.all()


# Bulk olish: ko'p kinolarni bir so'rovda olish
async def bulk_get_movies(db: AsyncSession, movie_ids: list[int]):
    """✅ Ko'p kinolarni bir so'rovda olish"""
    if not movie_ids:
        return {}
    result = await db.execute(
        select(Movie).where(Movie.id.in_(movie_ids))
    )
    return {m.id: m for m in result.scalars().all()}
