"""
Move Bot — Admin log CRUD operations
"""
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import AdminLog


async def log_admin_action(
    db: AsyncSession,
    user_id: int,
    action: str,
    target: Optional[str] = None,
    details: Optional[str] = None
) -> None:
    """Admin amaliyotini bazaga yozish"""
    from app.database.models import AdminLog
    log_entry = AdminLog(
        admin_id=user_id,
        action=action,
        target=target,
        details=details
    )
    db.add(log_entry)
    await db.commit()


async def get_admin_logs(db: AsyncSession, limit: int = 20) -> List[AdminLog]:
    """Admin logini olish"""
    result = await db.execute(
        select(AdminLog).order_by(AdminLog.created_at.desc()).limit(limit)
    )
    return result.scalars().all()