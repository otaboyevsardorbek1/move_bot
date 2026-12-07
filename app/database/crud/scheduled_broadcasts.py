"""
Move Bot — Rejalashtirilgan Broadcast CRUD
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import ScheduledBroadcast


async def list_scheduled_broadcasts(db: AsyncSession) -> List[ScheduledBroadcast]:
    """Barcha rejalashtirilgan broadcastlarni olish"""
    r = await db.execute(select(ScheduledBroadcast).order_by(ScheduledBroadcast.scheduled_at.desc()))
    return list(r.scalars().all())


async def add_scheduled_broadcast(
    db: AsyncSession,
    admin_id: int,
    content: str,
    scheduled_at: datetime
) -> ScheduledBroadcast:
    """Yangi rejalashtirilgan broadcast qo'shish"""
    from app.database.models import ScheduledBroadcast
    sb = ScheduledBroadcast(
        admin_id=admin_id,
        content=content,
        scheduled_at=scheduled_at,
        sent=False
    )
    db.add(sb)
    await db.commit()
    await db.refresh(sb)
    return sb


async def mark_scheduled_broadcast_sent(db: AsyncSession, sb_id: int) -> bool:
    """Rejalashtirilgan broadcast yuborilgani belgilash"""
    sb = await db.get(ScheduledBroadcast, sb_id)
    if not sb:
        return False
    sb.sent = True
    await db.commit()
    return True