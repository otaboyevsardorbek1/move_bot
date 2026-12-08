"""
Move Bot — FSM holatlari
Barcha StatesGroup shu faylda
"""
from aiogram.fsm.state import StatesGroup, State


class AdminState(StatesGroup):
    """Admin holatlari"""
    add_admin = State()
    remove_admin = State()
    user_id = State()
    user_message = State()
    broadcast_copy = State()
    broadcast_forward = State()


class ChannelState(StatesGroup):
    """Kanal holatlari"""
    add_public = State()
    remove_public = State()
    add_secret = State()
    remove_secret = State()
    add_url = State()
    remove_url = State()
    set_movie_channel = State()


class MovieState(StatesGroup):
    """Kino holatlari"""
    new_id = State()
    new_name = State()
    new_genre = State()
    new_year = State()
    new_country = State()
    new_photo = State()
    new_trailer = State()
    new_video = State()
    new_desc = State()
    part_movie_id = State()
    part_number = State()
    part_name = State()
    part_photo = State()
    part_video = State()
    part_desc = State()
    delete_id = State()
    edit_id = State()
    edit_field = State()
    search_movie = State()


class AdminSearch(StatesGroup):
    """Admin qidiruv"""
    waiting_query = State()


class AdminBlock(StatesGroup):
    """Admin blok"""
    waiting_id = State()
    waiting_reason = State()
    waiting_duration = State()


class AdminExport(StatesGroup):
    """Admin eksport"""
    waiting_format = State()


class AdminAds(StatesGroup):
    """Admin reklama"""
    add_title = State()
    add_text = State()
    add_photo = State()
    add_url = State()


class AdminScheduled(StatesGroup):
    """Admin rejalashtirish"""
    waiting_time = State()
    waiting_content = State()


class AdminPremium(StatesGroup):
    """Admin premium"""
    waiting_id = State()
    waiting_days = State()


class UserSearch(StatesGroup):
    """User qidiruv"""
    waiting_query = State()


class UserRating(StatesGroup):
    """User reyting"""
    waiting_score = State()
    waiting_comment = State()


class UserNotifications(StatesGroup):
    """User bildirishnomalar"""
    waiting_genre = State()


class Admin2FAState(StatesGroup):
    """Admin 2FA"""
    waiting_password = State()


class ImportState(StatesGroup):
    """Import"""
    waiting_file = State()
    waiting_channel = State()
    waiting_messages = State()
    waiting_start_msg_id = State()

