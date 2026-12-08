"""
Move Bot — CRUD operatsiyalar
Barcha database operatsiyali modullar app/database/crud/ papkadasa
"""
from typing import Optional, List, Tuple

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
)

# Favorites CRUD
from app.database.crud.favorites import (
    add_favorite, remove_favorite, get_user_favorites, is_favorite,
)

# Premium CRUD
from app.database.crud.premium import set_premium, remove_premium, is_user_premium

# Ratings CRUD
from app.database.crud.ratings import (
    set_rating, get_movie_rating, get_movie_comments,
)

# History CRUD
from app.database.crud.history import (
    add_to_history, get_user_history,
)

# Scheduled Broadcasts CRUD
from app.database.crud.scheduled_broadcasts import (
    list_scheduled_broadcasts, add_scheduled_broadcast, mark_scheduled_broadcast_sent,
)

# Admin Log CRUD
from app.database.crud.admin_log import log_admin_action

# Advertisements CRUD
from app.database.crud.advertisements import (
    list_advertisements,
    add_advertisement,
    toggle_advertisement,
    delete_advertisement,
)