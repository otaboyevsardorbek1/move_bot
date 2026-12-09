"""
Move Bot — SQLAlchemy modellar
Barcha jadvallar shu faylda
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger, Boolean, Integer, String, Text, DateTime, Float,
    ForeignKey, UniqueConstraint, func, Index
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from typing import List, Optional


class Base(DeclarativeBase):
    """Asosiy klass"""
    pass


# ============ ASOSIY JADVALLAR ============

class User(Base):
    """Foydalanuvchilar"""
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # telegram id
    username: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(128))
    last_name: Mapped[Optional[str]] = mapped_column(String(128))
    language: Mapped[str] = mapped_column(String(8), default="uz")
    
    # Qidirish maydoni
    name: Mapped[Optional[str]] = mapped_column(String(128), default="")
    code: Mapped[Optional[str]] = mapped_column(String(64), default="", index=True)
    
    # Premium
    is_premium_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    premium_until: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Blok
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    block_reason: Mapped[Optional[str]] = mapped_column(String(256))
    block_until: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Vaqt
    joined_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    last_activity: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Referral
    referred_by: Mapped[Optional[int]] = mapped_column(BigInteger)
    referral_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Bildirishnomalar
    notify_new_movie: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_new_part: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_genre: Mapped[Optional[str]] = mapped_column(String(256))  # JSON array
    
    # O'yinlar
    coins: Mapped[int] = mapped_column(Integer, default=0)
    last_daily_reward: Mapped[Optional[datetime]] = mapped_column(DateTime)
    quiz_score: Mapped[int] = mapped_column(Integer, default=0)
    
    # Relationships
    states: Mapped[List["UserState"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    favorites: Mapped[List["Favorite"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    history: Mapped[List["WatchHistory"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    ratings: Mapped[List["Rating"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Admin(Base):
    """Adminlar"""
    __tablename__ = "admins"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    added_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Channel(Base):
    """Majburiy kanallar: public / secret / url"""
    __tablename__ = "channels"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(16))  # public | secret | url
    username: Mapped[Optional[str]] = mapped_column(String(64))  # @name
    invite_link: Mapped[Optional[str]] = mapped_column(String(256))
    chat_id: Mapped[Optional[int]] = mapped_column(BigInteger)  # maxfiy uchun
    added_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ChannelMember(Base):
    """Maxfiy kanalga a'zo bo'lgan foydalanuvchilar"""
    __tablename__ = "channel_members"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel_chat_id: Mapped[int] = mapped_column(BigInteger)
    user_id: Mapped[int] = mapped_column(BigInteger)
    joined_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    __table_args__ = (UniqueConstraint("channel_chat_id", "user_id"),)


class Movie(Base):
    """Kinolar"""
    __tablename__ = "movies"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # kino ID
    title: Mapped[str] = mapped_column(String(256), index=True)
    genre: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    tags: Mapped[Optional[str]] = mapped_column(String(256))  # JSON array of tags/labels
    year: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    country: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    poster_file_id: Mapped[Optional[str]] = mapped_column(String(256))
    trailer_file_id: Mapped[Optional[str]] = mapped_column(String(256))
    description: Mapped[Optional[str]] = mapped_column(Text)
    channel_message_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    views: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    serial_name: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    season: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    
    # 🆕 PREMIUM UCHUN YANGI USTUNLAR
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    premium_until: Mapped[Optional[datetime]] = mapped_column(DateTime)
    premium_description: Mapped[Optional[str]] = mapped_column(Text)
    
    parts: Mapped[List["MoviePart"]] = relationship(back_populates="movie", cascade="all, delete-orphan")


class MoviePart(Base):
    """Kino qismlari"""
    __tablename__ = "movie_parts"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id", ondelete="CASCADE"))
    part_number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(256))
    video_file_id: Mapped[str] = mapped_column(String(256))
    poster_file_id: Mapped[Optional[str]] = mapped_column(String(256))
    description: Mapped[Optional[str]] = mapped_column(Text)
    downloads: Mapped[int] = mapped_column(Integer, default=0)
    
    __table_args__ = (UniqueConstraint("movie_id", "part_number"),)
    
    movie: Mapped[Movie] = relationship(back_populates="parts")


class UserState(Base):
    """Foydalanuvchi holati: qayerda to'xtagan, qaysi qism"""
    __tablename__ = "user_states"
    
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id", ondelete="CASCADE"), index=True, nullable=True)
    state: Mapped[str] = mapped_column(String(64), default="", index=True)  # FSM holati
    payload: Mapped[str] = mapped_column(String(256), default="{}")  # FSM ma'lumotlari
    current_part: Mapped[int] = mapped_column(Integer, default=1)
    is_paused: Mapped[bool] = mapped_column(Boolean, default=False)
    last_watched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    total_parts: Mapped[int] = mapped_column(Integer, default=1)
    
    user: Mapped[User] = relationship(back_populates="states")


class Setting(Base):
    """Bot sozlamalari"""
    __tablename__ = "settings"
    
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))


# ============ QO'SHIMCHA JADVALLAR ============

class Favorite(Base):
    """Sevimlilar"""
    __tablename__ = "favorites"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id", ondelete="CASCADE"))
    added_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    user: Mapped[User] = relationship(back_populates="favorites")
    
    __table_args__ = (UniqueConstraint("user_id", "movie_id"),)


class WatchHistory(Base):
    """Ko'rish tarixi"""
    __tablename__ = "watch_history"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id", ondelete="CASCADE"))
    part_number: Mapped[Optional[int]] = mapped_column(Integer)
    watched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    
    user: Mapped[User] = relationship(back_populates="history")


class Rating(Base):
    """Reyting va izohlar"""
    __tablename__ = "ratings"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id", ondelete="CASCADE"))
    score: Mapped[int] = mapped_column(Integer)  # 1-5
    comment: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    user: Mapped[User] = relationship(back_populates="ratings")
    
    __table_args__ = (UniqueConstraint("user_id", "movie_id"),)


class AdminLog(Base):
    """Admin harakatlari logi"""
    __tablename__ = "admin_logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(BigInteger, index=True)
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[Optional[str]] = mapped_column(String(256))
    details: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)


class Advertisement(Base):
    """Reklamalar"""
    __tablename__ = "advertisements"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(256))
    text: Mapped[str] = mapped_column(Text)
    photo_file_id: Mapped[Optional[str]] = mapped_column(String(256))
    url: Mapped[Optional[str]] = mapped_column(String(512))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ScheduledBroadcast(Base):
    """Rejalashtirilgan xabarlar"""
    __tablename__ = "scheduled_broadcasts"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(BigInteger)
    content: Mapped[str] = mapped_column(Text)  # JSON
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    sent: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class NotificationSubscription(Base):
    """Bildirishnoma obunalari"""
    __tablename__ = "notification_subscriptions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    __table_args__ = (UniqueConstraint("user_id", "movie_id"),)

# ============ ILGOR FUNKSIYALAR UCHUN JADVALLAR ============

class FloodRecord(Base):
    """Anti-flood yozuvlari"""
    __tablename__ = "flood_records"
    
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    message_count: Mapped[int] = mapped_column(Integer, default=1)
    last_reset: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class QuizQuestion(Base):
    """Viktorina savollari"""
    __tablename__ = "quiz_questions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question_text: Mapped[str] = mapped_column(Text)
    option_a: Mapped[str] = mapped_column(String(256))
    option_b: Mapped[str] = mapped_column(String(256))
    option_c: Mapped[str] = mapped_column(String(256))
    option_d: Mapped[str] = mapped_column(String(256))
    correct_option: Mapped[str] = mapped_column(String(1))  # 'a', 'b', 'c', 'd'
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Admin2FASession(Base):
    """Admin 2FA sessiyalari"""
    __tablename__ = "admin_2fa_sessions"
    
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class ImportProgress(Base):
    """Import progress tracking"""
    __tablename__ = "import_progress"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    channel_id: Mapped[int] = mapped_column(Integer, index=True)
    start_msg_id: Mapped[int] = mapped_column(Integer)
    current_msg_id: Mapped[int] = mapped_column(Integer)
    processed: Mapped[int] = mapped_column(Integer, default=0)
    created_movies: Mapped[int] = mapped_column(Integer, default=0)
    updated_parts: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="running")  # running | paused | finished | error
    last_check: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class WatchLater(Base):
    """Qo'lda kichkirish ro'yxati"""
    __tablename__ = "watch_later"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    movie_id: Mapped[int] = mapped_column(Integer, index=True)
    added_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    __table_args__ = (UniqueConstraint("user_id", "movie_id"),)
