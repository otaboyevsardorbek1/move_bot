"""
Move Bot — FSM storage (bazada)
Aiogram FSM holatlarini bazada saqlaydi
"""
import json
from typing import Any, Mapping, Optional
from aiogram.fsm.storage.base import BaseStorage, StorageKey, StateType
from app.database.engine import async_session
from app.database.models import User, UserState


class DatabaseStorage(BaseStorage):
    """ FSM storage — bazada saqlanadi """
    
    async def _ensure_user(self, db, user_id: int):
        """Foydalanuvchi mavjudligini tekshirish"""
        user = await db.get(User, user_id)
        if not user:
            db.add(User(id=user_id))
            await db.flush()
    
    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        """Holatni o'rnatish"""
        user_id = key.user_id
        if state is None:
            state_value = ""
        elif hasattr(state, "state"):
            state_value = state.state
        else:
            state_value = state
        
        async with async_session() as db:
            await self._ensure_user(db, user_id)
            item = await db.get(UserState, user_id)
            if item:
                item.state = state_value
            else:
                db.add(UserState(user_id=user_id, state=state_value, payload="{}"))
            await db.commit()
    
    async def get_state(self, key: StorageKey) -> Optional[str]:
        """Holatni olish"""
        async with async_session() as db:
            item = await db.get(UserState, key.user_id)
            if not item or not item.state:
                return None
            return item.state
    
    async def set_data(self, key: StorageKey, data: Mapping[str, Any]) -> None:
        """Ma'lumotni saqlash"""
        user_id = key.user_id
        payload = json.dumps(data or {}, ensure_ascii=False)
        
        async with async_session() as db:
            await self._ensure_user(db, user_id)
            item = await db.get(UserState, user_id)
            if item:
                item.payload = payload
            else:
                db.add(UserState(user_id=user_id, state="", payload=payload))
            await db.commit()
    
    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        """Ma'lumotni olish"""
        async with async_session() as db:
            item = await db.get(UserState, key.user_id)
            if not item or not item.payload:
                return {}
            try:
                return json.loads(item.payload)
            except Exception:
                return {}
    
    async def clear(self, key: StorageKey) -> None:
        """Tozalash"""
        async with async_session() as db:
            item = await db.get(UserState, key.user_id)
            if item:
                await db.delete(item)
                await db.commit()
    
    async def close(self) -> None:
        """Yopish"""
        pass