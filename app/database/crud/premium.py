"""
Premium foydalanuvchi CRUD operatsiyalari
"""
from typing import Optional
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from app.database.models import User


async def set_premium(db: AsyncSession, user_id: int, days: int) -> bool:
    """Foydalanuvchiga premium berish (kunlar soni)"""
    user = await db.get(User, user_id)
    if not user:
        return False
    
    # Endigi premium muddatini hisoblash
    if user.premium_until:
        new_until = user.premium_until + timedelta(days=days)
    else:
        new_until = datetime.utcnow() + timedelta(days=days)
    
    user.is_premium_bot = True
    user.premium_until = new_until
    await db.commit()
    return True


async def remove_premium(db: AsyncSession, user_id: int) -> bool:
    """Premium berishni bekor qilish"""
    user = await db.get(User, user_id)
    if not user:
        return False
    
    user.is_premium_bot = False
    user.premium_until = None
    await db.commit()
    return True


async def is_user_premium(db: AsyncSession, user_id: int) -> Optional[bool]:
    """Foydalanuvchiga premium ekanligini tekshirish"""
    user = await db.get(User, user_id)
    if not user:
        return None
    return user.is_premium_bot