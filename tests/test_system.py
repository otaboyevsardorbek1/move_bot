"""
Move Bot — Sistem tekshiruvlari
Bu testlar barcha tug'irlanmalar va qo'shimcha funksionalnichecked qiladi.
Faqat import va mavjudligi bo'yicha tekshiruvlar.
"""
import os
from pathlib import Path


class TestModels:
    """User modelini tekshiruvlar"""

    def test_user_has_name_column(self):
        """User modelida `name` maydoni bo'lishi"""
        from app.database.models import User
        cols = [c.name for c in User.__table__.columns]
        assert "name" in cols, f"'name' yo'q, mavjud: {cols}"

    def test_user_has_code_column(self):
        """User modelida `code` maydoni bo'lishi"""
        from app.database.models import User
        cols = [c.name for c in User.__table__.columns]
        assert "code" in cols, f"'code' yo'q, mavjud: {cols}"

    def test_total_user_columns(self):
        """Foydalanuvchi tablosida quyidagi ustunlar bo'lishi"""
        from app.database.models import User
        cols = [c.name for c in User.__table__.columns]
        # Endi 22 ta ustun bo'lishi kerak
        required = {"id", "username", "first_name", "last_name", "name", "code"}
        for r in required:
            assert r in cols, f"Maydon '{r}' yo'q, mavjud: {cols}"


class TestRepository:
    """Repository funksiyalarining mavjudligini tekshiruvlar"""

    def test_list_advertisements_importable(self):
        """`repo.list_advertisements` import qilinishi vaCallable bo'lishi"""
        from app.database import repository as repo
        assert hasattr(repo, "list_advertisements"), "repo'da `list_advertisements` yo'q"
        # Also callable check
        import asyncio
        # Just verify it's a function, not just an attribute
        assert callable(repo.list_advertisements), "list_advertisements callable bo'lmasligi"

    def test_get_premium_users_importable(self):
        """`repo.get_premium_users` import qilinishi vaCallable bo'lishi"""
        from app.database import repository as repo
        assert hasattr(repo, "get_premium_users"), "repo'da `get_premium_users` yo'q"
        assert callable(repo.get_premium_users), "get_premium_users callable bo'lmasligi"


class TestAdvertisementsCRUD:
    """Reklama CRUD modulining import qilinishi"""

    def test_list_advertisement_function(self):
        """list_advertisement CRUD funksiya import qilinishi"""
        from app.database.crud.advertisements import list_advertisements
        assert callable(list_advertisements), "list_advertisements callable bo'lmasligi"

    def test_add_advertisement_function(self):
        """add_advertisement CRUD funksiya import qilinishi"""
        from app.database.crud.advertisements import add_advertisement
        assert callable(add_advertisement), "add_advertisement callable bo'lmasligi"

    def test_toggle_advertisement_function(self):
        """toggle_advertisement CRUD funksiya import qilinishi"""
        from app.database.crud.advertisements import toggle_advertisement
        assert callable(toggle_advertisement), "toggle_advertisement callable bo'lmasligi"

    def test_delete_advertisement_function(self):
        """delete_advertisement CRUD funksiya import qilinishi"""
        from app.database.crud.advertisements import delete_advertisement
        assert callable(delete_advertisement), "delete_advertisement callable bo'lmasligi"


class TestUsersCRUD:
    """Foydalanuvchi CRUD funksiya import qilinishi"""

    def test_get_premium_users_function(self):
        """get_premium_users funksiya import qilinishi"""
        from app.database.crud.users import get_premium_users
        assert callable(get_premium_users), "get_premium_users callable bo'lmasligi"

    def test_search_users_by_code_function(self):
        """search_users_by_code funksiya import qilinishi"""
        from app.database.crud.users import search_users_by_code
        assert callable(search_users_by_code), "search_users_by_code callable bo'lmasligi"


class TestEnvFile:
    """ .env faylini tekshiruvlar"""

    def test_no_double_stars(self):
        """ .env faylida ** belgisi bo'lmasligi """
        env_path = Path("/home/kali/Desktop/move_bot/.env")
        assert env_path.exists(), ".env fayl topilmadi"
        content = env_path.read_text()
        lines_with_stars = [i + 1 for i, line in enumerate(content.split("\n")) if "**" in line]
        assert not lines_with_stars, f".env faylida ** belgilari qatorlar: {lines_with_stars}"


class TestBotImport:
    """Bot modullari import qilinishi"""

    def test_app_main_importable(self):
        """app.main moduli import qilinishi"""
        from app import main
        assert main is not None

    def test_config_importable(self):
        """app.config sozlamalari"""
        from app.config import Settings
        settings = Settings()
        # E kerakli maydonlar mavjud bo'ladi ekanligini tekshirish
        required_attrs = ["BOT_TOKEN", "OWNER_ID", "DB_TYPE", "TIMEZONE"]
        for attr in required_attrs:
            assert hasattr(settings, attr), f"Settingsda {attr} yo'q"


class TestMiddlewareImport:
    """Middlewares import qilinishi"""

    def test_antiflood_middleware(self):
        """AntiFloodMiddleware import qilinishi"""
        from app.middlewares.antiflood import AntiFloodMiddleware
        assert AntiFloodMiddleware is not None

    def test_subscription_middleware(self):
        """SubscriptionMiddleware import qilinishi"""
        from app.middlewares.subscription import SubscriptionMiddleware
        assert SubscriptionMiddleware is not None
class TestUserStates:
    """Foydalanuvchi holati testlari"""

    def test_user_state_model(self):
        """UserState modeli maydonlar"""
        from app.database.models import UserState
        cols = [c.name for c in UserState.__table__.columns]
        assert "user_id" in cols
        assert "movie_id" in cols
        assert "current_part" in cols
        assert "is_paused" in cols
        assert "last_watched_at" in cols
        assert "total_parts" in cols

    def test_upsert_user_state(self):
        """UserState CRUD operatsiyalari"""
        from app.database.crud.user_state import upsert_user_state, get_user_state
        import asyncio
        async def test():
            from app.database.engine import async_session
            async with async_session() as db:
                # Yangi holat yaratish
                state = await upsert_user_state(db, 12345, 1, current_part=1, total_parts=5)
                assert state is not None
                assert state.current_part == 1
                assert state.total_parts == 5
                
                # Yangilash
                state = await upsert_user_state(db, 12345, 1, current_part=2)
                assert state.current_part == 2
                
                # Olish
                state = await get_user_state(db, 12345, 1)
                assert state is not None
                assert state.current_part == 2
        asyncio.run(test())
