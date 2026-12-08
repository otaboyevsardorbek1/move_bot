"""
Move Bot — Reklama CRUD operatsiyalari
"""
from typing import List, Optional
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Advertisement


async def list_advertisements(db: AsyncSession) -> List[Advertisement]:
    """Barcha reklamlari olish"""
    r = await db.execute(select(Advertisement).order_by(Advertisement.priority.desc(), Advertisement.created_at.desc()))
    return list(r.scalars().all())


async def add_advertisement(
    db: AsyncSession,
    title: str,
    text: str,
    photo: Optional[str] = None,
    url: Optional[str] = None,
) -> Advertisement:
    """Yangi reklama qo'shish"""
    ad = Advertisement(title=title, text=text, photo_file_id=photo, url=url)
    db.add(ad)
    await db.commit()
    await db.refresh(ad)
    return ad


async def toggle_advertisement(db: AsyncSession, ad_id: int) -> bool:
    """Reklamani yoqish/o'chirish (is_active o'zgartirish)"""
    ad = await db.get(Advertisement, ad_id)
    if not ad:
        return False
    ad.is_active = not ad.is_active
    await db.commit()
    return True


async def delete_advertisement(db: AsyncSession, ad_id: int) -> bool:
    """Reklamani o'chirish"""
    ad = await db.get(Advertisement, ad_id)
    if not ad:
        return False
    await db.delete(ad)
    await db.commit()
    return True