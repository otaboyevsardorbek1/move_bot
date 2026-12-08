"""
User CRUD operations
"""
from typing import Optional, List
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from app.database.models import User


async def upsert_user(db: AsyncSession, uid: int, username=None, first_name=None, 
                      last_name=None, name=None, code=None, is_premium_bot=False, referred_by=None):
    """Foydalanuvchini yaratish yoki yangilash"""
    user = await db.get(User, uid)
    if not user:
        user = User(id=uid, username=username, first_name=first_name, 
                   last_name=last_name, name=name, code=code, is_premium_bot=is_premium_bot, referred_by=referred_by)
        db.add(user)
        if referred_by and referred_by != uid:
            referrer = await db.get(User, referred_by)
            if referrer:
                referrer.referral_count = int(referrer.referral_count or 0) + 1
    else:
        user.username = username
        user.first_name = first_name
        user.last_name = last_name
        user.name = name
        user.code = code
        user.is_premium_bot = is_premium_bot
        user.last_activity = datetime.utcnow()
    await db.commit()
    return user


async def get_user(db: AsyncSession, uid: int) -> Optional[User]:
    """Foydalanuvchini olish"""
    return await db.get(User, uid)


async def block_user(db: AsyncSession, uid: int, reason: str = None, until: datetime = None):
    """Foydalanuvchini bloklash"""
    user = await db.get(User, uid)
    if user:
        user.is_blocked = True
        user.block_reason = reason
        user.block_until = until
        await db.commit()


async def unblock_user(db: AsyncSession, uid: int):
    """Foydalanuvchini blokdan chiqarish"""
    user = await db.get(User, uid)
    if user:
        user.is_blocked = False
        user.block_reason = None
        user.block_until = None
        await db.commit()


async def count_users(db: AsyncSession) -> int:
    """Jami foydalanuvchilar soni"""
    r = await db.execute(select(func.count()).select_from(User).where(User.is_blocked == False))
    return r.scalar() or 0


async def count_blocked(db: AsyncSession) -> int:
    """Bloklangan foydalanuvchilar soni"""
    r = await db.execute(select(func.count()).select_from(User).where(User.is_blocked == True))
    return r.scalar() or 0


async def get_active_users_24h(db: AsyncSession) -> int:
    """Oxirgi 24 soatda faol foydalanuvchilar"""
    since = datetime.utcnow() - timedelta(hours=24)
    r = await db.execute(select(func.count()).select_from(User).where(User.last_activity >= since))
    return r.scalar() or 0


async def search_users(db: AsyncSession, query: str, limit: int = 20) -> List[User]:
    """Foydalanuvchilarni qidirish (username, name, code, id orqali)"""
    q = query.strip()
    r = await db.execute(
        select(User).where(
            or_(
                User.username.ilike(f"%{q}%"),
                User.first_name.ilike(f"%{q}%"),
                User.last_name.ilike(f"%{q}%"),
                User.name.ilike(f"%{q}%"),
                User.code.ilike(f"%{q}%"),
                User.id.cast(String).ilike(f"%{q}%")
            )
        ).limit(limit)
    )
    return list(r.scalars().all())


async def search_users_by_code(db: AsyncSession, code: str, limit: int = 20) -> List[User]:
    """Foydalanuvchini faqat code maydonida qidirish"""
    q = code.strip()
    r = await db.execute(
        select(User).where(
            User.code.ilike(f"%{q}%")
        ).limit(limit)
    )
    return list(r.scalars().all())


async def get_premium_users(db: AsyncSession) -> List[User]:
    """Premium bo'lgan foydalanuvchilarni olish"""
    r = await db.execute(
        select(User).where(User.is_premium_bot == True)
    )
    return list(r.scalars().all())


async def get_all_users_ids(db: AsyncSession, blocked: bool = False) -> List[int]:
    """Barcha foydalanuvchi ID lari"""
    from sqlalchemy import or_
    q = select(User.id)
    if not blocked:
        q = q.where(User.is_blocked == False)
    r = await db.execute(q)
    return list(r.scalars().all())