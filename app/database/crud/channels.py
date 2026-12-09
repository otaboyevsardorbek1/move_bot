"""
Channel CRUD operations
Maxburiy kanallar va a'zo statistika
"""
from typing import Optional, List
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Channel, ChannelMember


async def get_channel_stats(db: AsyncSession, channel_id: int) -> dict:
    """Kanal statistikasi"""
    # Kanal obini olish
    channel = await db.execute(select(Channel).where(Channel.id == channel_id))
    channel = channel.scalar_one_or_none()
    
    if not channel:
        return {}
    
    # A'zo soni (ChannelMember lar soni)
    subscribers_count = (await db.execute(
        select(func.count()).select_from(ChannelMember).where(
            ChannelMember.channel_chat_id == channel.chat_id or ChannelMember.channel_chat_id == None if channel.kind == 'public' else True
        )
    )).scalar() or 0
    
    # Joriy a'zo (haftalik o'sish)
    weekly_subscribers = (await db.execute(
        select(func.count()).select_from(ChannelMember).where(
            and_(
                ChannelMember.channel_chat_id == channel.chat_id,
                ChannelMember.joined_at >= func.now() - func.intervall(weeks=1)
            )
        )
    )).scalar() or 0
    
    # O'chirilgan a'zo (agar modelda bu maydoni bo'lsa)
    # Shan'lansin, avvalgi ma'lumotlar asosida
    
    # Eng yangi a'zo sanasi
    latest_join = (await db.execute(
        select(func.max(ChannelMember.joined_at)).select_from(ChannelMember).where(
            ChannelMember.channel_chat_id == channel.chat_id
        )
    )).scalar()
    
    return {
        "channel_id": channel.id,
        "channel_username": channel.username,
        "channel_kind": channel.kind,
        "subscribers_count": subscribers_count,
        "weekly_subscribers": weekly_subscribers,
        "latest_join": latest_join,
        "added_at": channel.added_at,
    }


async def increment_channel_subscribers(db: AsyncSession, channel_id: int, user_id: int) -> bool:
    """Yangiy a'zo qo'shish"""
    # Avavval qoldi ekanligini tekshirish
    existing = (await db.execute(
        select(ChannelMember).where(
            ChannelMember.channel_chat_id == channel_id,
            ChannelMember.user_id == user_id
        )
    )).scalar_one_or_none()
    
    if existing:
        return False  # Avval a'zo bo'lgan
    
    member = ChannelMember(
        channel_chat_id=channel_id,
        user_id=user_id
    )
    db.add(member)
    await db.commit()
    return True