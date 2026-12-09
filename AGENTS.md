# AGENTS.md — Move Bot

> Compact instruction file for future OpenCode sessions. Every line answers: "Would an agent likely miss this without help?" If not, it's left out.

## Quick Start
```bash
# 1. Clone + enter
git clone <url> && cd move_bot

# 2. Create venv + install deps
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 3. Copy .env and fill secrets
cp .env.example .env  # then edit BOT_TOKEN, OWNER_ID, etc.

# 4. Fix .env (critical): remove any '**' characters that break python-dotenv
#    The .env file must NOT contain '**' on any line — it causes:
#    "python-dotenv could not parse statement starting at line 26"

# 5. Init DB + run
python -m app.main   # polling mode
# or: python run_polling.py   # local polling with logging
# or: python set_webhook.py   # webhook setup (cPanel)
```

## Critical Warnings
- **.env never commits**: `.env` is in `.gitignore`. Never add it to git. The BOT_TOKEN in `.env` must be revoked via `@BotFather /revoke` and replaced immediately if exposed.
- **Webhook HTTPS required**: cPanel production webhook requires a valid SSL certificate (HTTPS domain). Polling mode (`app.main` or `run_polling.py`) does not require HTTPS.
- **Token exposure**: If the old PHP token (`8941569815:AAE2...`) is still active, rotate it before anything else.
- **`.env `**` parse bug**: Remove any `**` characters from `.env` — they break python-dotenv with error: `python-dotenv could not parse statement starting at line 26`.
- **Anti-flood datetime fix**: The `AntiFloodMiddleware` had a bug where `record.last_reset = record.last_reset` (no-op) and `datetime.utcnow()` handling caused `TypeError: fromisoformat: argument must be str`. This was fixed by properly resetting the timestamp.

## Development Commands
| Goal | Command |
|---|---|
| Init DB (create all tables) | `python -m app.main` (calls `init_db()`) |
| Polling mode (local/dev) | `python -m app.main` or `python run_polling.py` |
| Webhook mode (cPanel/prod) | `python set_webhook.py` |
| Rotate/verify DB | `python -c "from app.database.engine import init_db, close_db; import asyncio; asyncio.run(init_db())"` |
| Check 2FA status | `python -c "from app.config import settings; print(settings.is_2fa_enabled)"` |

## Architecture Notes
- **Monorepo style**: Root holds `.env`, `requirements.txt`, `README.md`, `bot.db`. The Python package is under `app/`.
- **Entry points**:
  - `app/main.py` — minimal polling (used by `python -m app.main`)
  - `run_polling.py` — full-featured local dev with logging
  - `set_webhook.py` — webhook registration (cPanel)
  - `passenger_wsgi.py` — cPanel Webhook entry point
- **SOLID + modular**: 25+ handler files, 5 middlewares, SQLAlchemy ORM with async support.
- **Router inclusion order matters**. Getting this wrong causes handlers to not register or numeric codes to be misrouted.

## Database
- **Default**: SQLite (`bot.db`), configured via `.env` `DB_TYPE=sqlite`.
- **PostgreSQL**: Supported set via `DB_TYPE=postgresql` and related DB_URL vars.
- **Init**: `init_db()` creates all tables via `Base.metadata.create_all`. Run once after setup.
- **FSM storage**: States + data stored in `user_states` table (not aiogram MemoryStorage). See `app/database/fsm_storage.py`.
- **Alembic** migration scripts exist elsewhere; `move_bot.sql` has the raw schema.
- **Common ops** (via `app/database/repository.py`):
  - `upsert_user(db, uid)` — create or update user
  - `block_user(db, uid)` / `unblock_user(db, uid)`
  - `search_movies(db, query)` / `get_movies_by_genre(db, genre)`
  - `set_rating(db, uid, mid, score)` / `get_movie_rating(db, mid)`
  - `add_favorite(db, uid, mid)` / `remove_favorite(db, uid, mid)`
  - `get_trending_movies(db, days=7, limit=10)`
  - `get_admin_logs(db, limit=20)` — admin logini olish`

## Middleware & Router Order
**Middleware order (in `run_polling.py` and `app/main.py`)**:
1. `AntiFloodMiddleware` — must be first (spam protection)
2. `SubscriptionMiddleware` — mandatory channel check
3. `AdminLogMiddleware` — logs admin actions
4. `AdsMiddleware` — shows ads every N messages

**Router inclusion order (in `main.py` and `run_polling.py`)**:
1. `admin_2fa.router` — must be first among routers (2FA gate before other admins)
2. `admin.router`, `channels.router`, `movies.router`, `stats.router`, `broadcast.router`
3. Admin extensions: `admin_search`, `admin_edit`, `admin_block`, `admin_export`, `admin_top`, `admin_log`, `admin_scheduled`, `admin_referral`, `admin_ads`, `admin_premium`, `admin_stats_chart`, `admin_import`
4. User extensions: `user_search`, `user_favorites`, `user_history`, `user_rating`, `user_notifications`, `user_profile`, `user_trending`, `user_quiz`, `user_daily`
5. `user_inline.router` — inline mode
6. `start.router` — **must be last** — catches all numeric `/start {movie_id}` args; placed after all other routers so they take priority

If `/start {movie_id}` always goes to the wrong handler, check: `start.router` is likely too early.

## Env & Config
- **`.env`** is the single source of truth for all runtime config. Loaded by `app/config.py` (Pydantic `BaseSettings`).
- **Key env vars** (from `.env` and `app/config.py`):
  - `BOT_TOKEN` — required, Telegram bot token
  - `OWNER_ID` / `SUPER_ADMIN_ID` — `1838866117`, admin guard
  - `DB_TYPE` — `"sqlite"` or `"postgresql"` (default: `"sqlite"`)
  - `DB_SQLITE_PATH` — path for SQLite file (default: `"bot.db"`)
  - `WEBHOOK_URL` — required for webhook mode, must be HTTPS URL
  - `WEBHOOK_SECRET` — secret token for webhook updates
  - `TIMEZONE` — `"Asia/Tashkent"` default
  - `ADS_EVERY_N_MESSAGES` — `10` default
  - `ANTIFLOOD_LIMIT` / `ANTIFLOOD_WINDOW` — flood protection
  - `DAILY_REWARD_COINS` — `50` default
  - `ADMIN_2FA_PASSWORD` — optional, enables 2FA admin gate
- **Never edit `app/config.py` defaults by hand** to change config — edit `.env` instead. The `model_config` in `config.py` points to `.env`.

## Testing & Dev Flow
- **No test suite** exists in the repo currently. If adding tests, the `DatabaseStorage` FSM and middlewares are the most complex units.
- **Database fixtures**: `bot.db` is the SQLite file. It persists across runs. Delete or reset if state gets stale.
- **Services required**: None (all-local: SQLite, no external services for dev polling).
- **Expensive/flaky**: None identified. The bot makes Telegram API calls, which are external but not under repo control.

## Important Gotchas
- **`start.router` placement**: Must be the last router included. It uses `F.text.regexp(r"^\d+$")` to catch numeric messages — if placed earlier, it will intercept messages meant for other handlers.
- **Anti-flood admin bypass**: `AntiFloodMiddleware.__call__` checks `is_admin(event.from_user.id)` first and skips flood logic for admins. Non-admins are tracked per `user_id`.
- **SubscriptionMiddleware and non-private chats**: Returns early for group/supergroup chats (`event.chat.type != "private"`), allowing bot commands in groups without channel check.
- **`DatabaseStorage` one session per op**: Each middleware/method opens its own `async_session()`. Do not share a single session across multiple operations expecting it to work — each function creates its own.
- **`check_premium` uses `event.from_user.id % every_n`**: Ads middleware checks user id modulo `every_n`. Changing `ADS_EVERY_N_MESSAGES` changes ad frequency.
- **2FA gate**: If `ADMIN_2FA_PASSWORD` is set in `.env`, every admin panel access requires entering the password via a stateful flow. Disable by setting to empty/None in `.env`.
- **`bot.db` is the SQLite file**: It grows over time with users, movies, favorites, history, etc. Back it up if needed.
- **`ensure_user` timezone**: Uses `datetime.now(timezone.utc)` — avoid mixing aware/naive datetimes with SQLAlchemy `DateTime` columns.