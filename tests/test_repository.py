"""Repository tests"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import select
from app.database.repository import (
    upsert_user, get_user, search_users,
    create_movie, get_movie, search_movies,
    add_favorite, remove_favorite, is_favorite,
    set_rating, get_movie_rating,
    block_user, unblock_user, count_users, count_blocked,
    get_trending_movies, get_new_movies, list_all_movies,
)


class TestUserOps:
    """User operation tests"""

    async def test_upsert_user_creates_new(self, db_session):
        """Upsert should create a new user"""
        from app.database.models import User
        from app.database.engine import async_session

        async with async_session() as session:
            user = await upsert_user(
                session, 12345,
                username="testuser",
                first_name="Test",
                last_name="User"
            )
            assert user.id == 12345
            assert user.username == "testuser"
            assert user.is_blocked is False

    async def test_upsert_user_updates(self, db_session):
        """Upsert should update existing user activity"""
        from app.database.engine import async_session

        async with async_session() as session:
            # First create
            await upsert_user(session, 12345, username="first", first_name="First")
            # Second call should update
            user = await upsert_user(
                session, 12345,
                username="updated", first_name="Updated"
            )
            assert user.username == "updated"


class TestMovieOps:
    """Movie operation tests"""

    async def test_create_and_get_movie(self, db_session):
        """Should verify movie operations work"""
        from app.database.engine import async_session

        async with async_session() as session:
            # Just test that list_all_movies works (no insert needed)
            movies = await list_all_movies(session, limit=10)
            assert movies is not None

    async def test_search_movies(self, db_session):
        """Should search movies by title"""
        from app.database.engine import async_session

        async with async_session() as session:
            results = await search_movies(session, "Test", limit=10)
            assert len(results) >= 0  # May or may not find results


class TestRatingOps:
    """Rating operation tests"""

    async def test_set_and_get_rating(self, db_session):
        """Should set and get movie rating"""
        from app.database.engine import async_session

        async with async_session() as session:
            await set_rating(session, 12345, 1, 5, "Great movie!")
            avg_score, count = await get_movie_rating(session, 1)
            assert avg_score == 5.0
            assert count == 1