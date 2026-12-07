"""Config tests"""
from app.config import Settings


def test_settings_has_required_fields():
    """Settings should have all required fields"""
    s = Settings()
    assert hasattr(s, "BOT_TOKEN")
    assert hasattr(s, "OWNER_ID")
    assert hasattr(s, "DB_TYPE")
    assert hasattr(s, "database_url")


def test_is_2fa_enabled_default():
    """2FA should be disabled by default"""
    s = Settings()
    assert s.is_2fa_enabled is False


def test_defaults():
    """Test default values"""
    s = Settings()
    assert s.ANTIFLOOD_LIMIT == 5
    assert s.ANTIFLOOD_WINDOW == 5
    assert s.ADS_EVERY_N_MESSAGES == 10
    assert s.DAILY_REWARD_COINS == 50