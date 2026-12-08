"""
Move Bot — User State CRUD Operations
Foydalanuvchi holati uchun database operatsiyalari
"""
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from sqlalchemy import select, update, delete

from app.database.models import UserState


async def get_user_state(db: AsyncSession, user_id: int, movie_id: int) -> UserState | None:
    """Foydalanuvchi holatini olish (user_id va movie_id bo'yicha)"""
    result = await db.execute(
        select(UserState).where(
            UserState.user_id == user_id,
            UserState.movie_id == movie_id
        )
    )
    return result.scalar_one_or_none()


async def upsert_user_state(db: AsyncSession, user_id: int, movie_id: int,
                            current_part: int = 1, is_paused: bool = False,
                            total_parts: int = 1) -> UserState:
    """Foydalanuvchi holatini yaratish yoki yangilash"""
    existing = await get_user_state(db, user_id, movie_id)
    
    if existing:
        existing.current_part = current_part
        existing.is_paused = is_paused
        existing.total_parts = total_parts
        existing.last_watched_at = datetime.now() if hasattr(existing, 'last_watched_at') else None
        await db.commit()
        return existing
    else:
        new_state = UserState(
            user_id=user_id,
            movie_id=movie_id,
            current_part=current_part,
            is_paused=is_paused,
            total_parts=total_parts,
            last_watched_at=datetime.now()
        )
        db.add(new_state)
        await db.commit()
        await db.refresh(new_state)
        return new_state


async def delete_user_state(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    """Foydalanuvchi holatini o'chirish"""
    existing = await get_user_state(db, user_id, movie_id)
    if existing:
        await db.delete(existing)
        await db.commit()
        return True
    return False


async def get_user_current_part(db: AsyncSession, user_id: int, movie_id: int) -> int:
    """Foydalanuvchini qaysi qismda ekanligini olish"""
    state = await get_user_state(db, user_id, movie_id)
    if state:
        return state.current_part
    return 1


async def get_user_total_parts(db: AsyncSession, user_id: int, movie_id: int) -> int:
    """Foydalanuvchini umumiy qismlar sonini olish"""
    state = await get_user_state(db, user_id, movie_id)
    if state:
        return state.total_parts
    return 1