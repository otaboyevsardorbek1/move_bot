# Move Bot — Info

## Tizim tuzilmasi
- **Dastur:** Move Bot — Telegram kinolar bo'yicha qidiruvchi bot
- **Dastlik tili:** Python 3.11+
- **Framework:** aiogram 3.x (Async)
- **Database:** SQLAlchemy ORM (SQLite by default, PostgreSQL available)
- **Konfiguratsiya:** `.env` fayl through Pydantic BaseSettings

---

## ⚠️ Avvalgi xatolar va tuzilmalar

### 1. `AttributeError: module 'app.database.repository' has no attribute 'get_admin_logs'`

**Sabab:** `app/database/crud/admin_log.py` faylida `get_admin_logs()` funksiyasi yo'q ekan.

**Tuzildi:** `app/database/crud/admin_log.py`ga `get_admin_logs(db, limit=20)` qo'shildi va `app/database/repository.py`ga import qilib o'tkazildi.

**Kod:**
```python
# app/database/crud/admin_log.py
async def get_admin_logs(db: AsyncSession, limit: int = 20) -> List[AdminLog]:
    result = await db.execute(
        select(AdminLog).order_by(AdminLog.created_at.desc()).limit(limit)
    )
    return result.scalars().all()
```

```python
# app/database/repository.py
from app.database.crud.admin_log import get_admin_logs
```

---

### 2. User qidiruv UI — tugmalar [id], [name], [genre], [new], [year]

**Sabab:** Foydalanuvchiga qidiruv turini tanlash uchun inline tugmalar yo'q ekan.

**Tuzildi:** `app/handlers/user_search.py` ga quyidagilar qo'shildi:

- `search_type_kb` — 6 ta inline tugma:
  - 🆔 ID → `search_id`
  - 📛 Nomi → `search_name`
  - 🏷️ Janr → `search_genre`
  - 🆕 Yangi → `search_new`
  - 📅 Yil → `search_year`
  - ❌ Bekor qilish → `user_cancel`

- Yangi handlerlar:
  - `search_by_id` — ID bo'yicha kino qidirish
  - `search_by_name` — Nomi bo'yicha qidirish (standart)
  - `search_new_movies` — Yangi kinolar ro'yxati

**Bosqich-qarash:**
1. Boshlang'ich menyudan "🔍 Qidiruv"ni bosing
2. Qidiruv turini tanlang ([id], [name], [genre], [new], [year])
3. Sourtma qiymatni kiriting
4. Natijalar ko'rinadi

---

## 📂 Muhim fayllar va yo'llar

| Maqsad | Fayl | Yo'l |
|--------|------|------|
| Asosiy bot | `app/main.py` | /
| Database CRUD | `app/database/crud/` | `app/database/`
| Repository (DB amlolar) | `app/database/repository.py` | `app/database/|
| User handlers | `app/handlers/` | `app/handlers/|
| Konfiguratsiya | `.env` | ROOT |
| Bazni ishga tushurish | `python -m app.main` | ROOT |

---

## 🛠️ Loyihani ishga tushurish

```bash
# 1. Klonlash + kirish
git clone <url> && cd move_bot

# 2. Venv + pip install
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 3. .env ochg‘i (BOT_TOKEN va boshqalarni to‘ldir)
cp .env.example .env
# .env faylini tahrirlang, '*' belgilarni olib tashlang!

# 4. DB ishga tushurish
python -m app.main   # ya da: python run_polling.py

# 5. Webhook (agar kerak bo‘lsa)
python set_webhook.py
```

---

## 🔧 Ehtiyatiylgi ijobatlar

- **`.env`** — `**` belgilarini (.env-da `**`) himoya qiling, balki `python-dotenv` xato beradi.
- **AntiFloodMiddleware** — Birinchi middleware (spamga qarz).
- **Router darajasini unutmang** — `start.router` oxirgi bo‘lishi zarur.
- **Admin 2FA** — `ADMIN_2FA_PASSWORD` .env-da bo‘lsa, admin kirish parol so‘radi.
- **`bot.db`** — SQLite fayl, vaqtla backup amalga oshiring.

---

## 📞 Bog‘lanish / Xatolar

- BOT_TOKEN o‘zgartirilgan? `@BotFather /revoke` qiling va yangilarni `.env`ga yozing.
- DB ulanish xatolari? `.env` `DB_URL` yoki `DB_SQLITE_PATH` ustunlarini tekshiring.
- Agar xatolik yuz bersa — `python -c "from app.database.engine import init_db, close_db; import asyncio; asyncio.run(init_db())"` yordamida DB ni qayta ishga tushuring.
