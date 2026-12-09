"""
Move Bot — Sozlamalar (pydantic-settings)
.env fayldan o'qiydi
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal, Optional


class Settings(BaseSettings):
    """Bot sozlamalari"""
    
    # Telegram
    BOT_TOKEN: str
    SUPER_ADMIN_ID: int = 1838866117
    OWNER_ID: int = 1838866117
    
    # Database
    DB_TYPE: Literal["sqlite", "postgresql"] = "sqlite"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "move_bot"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""
    DB_SQLITE_PATH: str = "bot.db"
    
    # Webhook
    WEBHOOK_URL: str = ""
    WEBHOOK_SECRET: str = ""
    
    # Vaqt zonasi
    TIMEZONE: str = "Asia/Tashkent"
    
    # Boshqa
    LOGO_URL: str = "https://move.otaboyev-sardorbek.uz/webapp/assets/img/logo.jpg"
    SUPPORT_URL: str = "https://t.me/Prodevuzoff"
    
    # 🆕 Admin 2FA
    ADMIN_2FA_PASSWORD: Optional[str] = None
    
    # 🆕 Anti-flood
    ANTIFLOOD_LIMIT: int = 10
    ANTIFLOOD_WINDOW: int = 15
    
    # 🆕 Reklama
    ADS_EVERY_N_MESSAGES: int = 5
    
    # 🆕 Kunlik mukofot
    DAILY_REWARD_COINS: int = 10
    
    # 🆕 Pul tolov va Premium
    PREMIUM_PRICE: int = 50
    
    # Channels (from .env)
    PUBLIC_CHANNELS: str = ""
    SECRET_CHANNELS: str = ""
    LINK_CHANNELS: str = ""
    
    @property
    def database_url(self) -> str:
        """Database URL yaratish"""
        if self.DB_TYPE == "postgresql":
            return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        return f"sqlite+aiosqlite:///{self.DB_SQLITE_PATH}"
    
    @property
    def is_2fa_enabled(self) -> bool:
        """2FA yoqilganmi?"""
        return bool(self.ADMIN_2FA_PASSWORD and self.ADMIN_2FA_PASSWORD.strip())
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True
    }


# Global settings instance
settings = Settings()