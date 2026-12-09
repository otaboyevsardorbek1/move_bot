"""
Move Bot — Database engine
Async SQLAlchemy engine va session
"""
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.config import settings


# ✅ OPTIMALLASHTIRILGAN engine
engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
    # 🆕 Connection pool sozlamalari
    pool_size=20,           # Maksimal ulanishlar soni
    max_overflow=10,        # Qo'shimcha ulanishlar
    pool_timeout=30,        # Ulanish kutish vaqti (sekund)
    pool_recycle=1800,      # Ulanishni qayta ishlatish (30 daqiqa)
    # SQLite uchun maxsus
    **({"connect_args": {"check_same_thread": False}} if settings.DB_TYPE == "sqlite" else {}),
)

# Session factory
async_session = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession
)


async def init_db():
    """Bazani yaratish (barcha jadvallar)"""
    from app.database.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database tayyor!")


async def close_db():
    """Bazani yopish"""
    await engine.dispose()