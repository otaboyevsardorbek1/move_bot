"""
Move Bot — Import Progress CRUD Operations
Database-backed progress tracking for channel imports
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload

from app.database.models import ImportProgress


async def create_import_progress(db: AsyncSession, user_id: int, channel_id: int, start_msg_id: int) -> ImportProgress:
    """Yangavotgan import progress yozuvi"""
    progress = ImportProgress(
        user_id=user_id,
        channel_id=channel_id,
        start_msg_id=start_msg_id,
        current_msg_id=start_msg_id,
    )
    db.add(progress)
    await db.commit()
    await db.refresh(progress)
    return progress


async def get_import_progress(db: AsyncSession, progress_id: int) -> ImportProgress | None:
    """ID bo'yicha progress qaytarish"""
    result = await db.execute(
        select(ImportProgress).where(ImportProgress.id == progress_id)
    )
    return result.scalar_one_or_none()


async def get_import_progress_by_user_channel(db: AsyncSession, user_id: int, channel_id: int) -> ImportProgress | None:
    """user_id va channel_id bo'yicha progress qaytarish"""
    result = await db.execute(
        select(ImportProgress).where(
            ImportProgress.user_id == user_id,
            ImportProgress.channel_id == channel_id
        )
    )
    return result.scalar_one_or_none()


async def update_import_progress(
    db: AsyncSession,
    progress_id: int,
    **kwargs
) -> ImportProgress:
    """Progress ma'lumotlarini yangilash"""
    await db.execute(
        update(ImportProgress)
        .where(ImportProgress.id == progress_id)
        .values(**kwargs)
    )
    await db.commit()
    
    # Yangilangan ni qaytarish
    return await get_import_progress(db, progress_id)


async def set_status(db: AsyncSession, progress_id: int, status: str) -> ImportProgress:
    """Faqat status o'zgartirish"""
    return await update_import_progress(db, progress_id, status=status)


async def increment_processed(db: AsyncSession, progress_id: int, count: int = 1) -> ImportProgress:
    """Yaqtilangan xabar sonini oshirish"""
    result = await db.execute(
        update(ImportProgress)
        .where(ImportProgress.id == progress_id)
        .values(processed=ImportProgress.processed + count)
    )
    await db.commit()
    return await get_import_progress(db, progress_id)


async def increment_created(db: AsyncSession, progress_id: int, count: int = 1) -> ImportProgress:
    """Yangi kinolar sonini oshirish"""
    return await update_import_progress(db, progress_id, created_movies=ImportProgress.created_movies + count)


async def increment_updated_parts(db: AsyncSession, progress_id: int, count: int = 1) -> ImportProgress:
    """Qo'shilgan qismlar sonini oshirish"""
    return await update_import_progress(db, progress_id, updated_parts=ImportProgress.updated_parts + count)


async def increment_errors(db: AsyncSession, progress_id: int, count: int = 1) -> ImportProgress:
    """Xatoliklar sonini oshirish"""
    return await update_import_progress(db, progress_id, errors=ImportProgress.errors + count)


async def finish_import(db: AsyncSession, progress_id: int) -> ImportProgress:
    """Importni tugallash"""
    return await update_import_progress(db, progress_id, status="finished")


async def fail_import(db: AsyncSession, progress_id: int, error_msg: str = "") -> ImportProgress:
    """Importni xatolikka yo'naltirish"""
    return await update_import_progress(db, progress_id, status="error")