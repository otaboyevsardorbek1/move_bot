# AGENTS.md — Move Bot

## Quickstart

- **Run Python bot**: `python -m app.main` — polling mode (webhook deleted auto)
- **Set webhook**: `python set_webhook.py` — config via `.env` WEBHOOK_URL
- **Required env**: `BOT_TOKEN` in `.env` — token from @BotFather
- **Super admin ID**: `1838866117` — only this user runs admin commands

## Environment

- Copy `.env.example` to `.env` and fill values. `.env` is gitignored.
- Key vars: `BOT_TOKEN`, `WEBHOOK_SECRET`, `SUPER_ADMIN_ID`, `TIMEZONE=Asia/Tashkent`
- `DB_TYPE` defaults to `"sqlite"` — file-based, not PostgreSQL (despite `move_bot.sql`)
- `DB_SQLITE_PATH` defaults to `"bot.db"` — path relative to script cwd

## File-based storage (tizim/)

- `tizim/` — runtime data dir, created at startup with `mkdir("tizim", 0777, true)`
- Must be writable — if permissions wrong, bot silently fails
- `azo.dat` — list of user IDs who interacted
- `channel.txt` — public channel username (e.g. `@axmedovs_01`)
- `channel2.txt` — secret channels in `@-100ID / link` pairs
- `channel3.txt` — ordinary URL links
- `kino_ch.txt` — current movie channel
- `step/$cid.step` — per-user step state for multi-step flows
- `users/` — per-user text files (e.g. `users/$id.txt`)
- `block` — blocked user IDs, one per line
- **Never assume SQL database is involved.** PHP bot uses files; Python uses SQLite.

## Common flows

- **Onboard a user**: bot checks required channels, then sends start flow
- **Admin panel**: text `"🗄 Boshqaruv paneli"` or `"/panel"` — only if user is admin
- **Add admin**: user sends ID → step "add-admin" → verify user exists in `azo.dat` → append to `tizim/admins.txt`
- **Add channel (public)**: send `@username` → verify bot is channel admin → write to `channel.txt`
- **Add channel (secret)**: send `https://t.me/+ZEcQiRY_pRphZTdi...-100...` → write to `tizim/$kanalid.txt` and `channel2.txt`
- **Watch a movie**: user sends numeric ID → bot checks `kino/$id/` is directory, then serves parts
- **Video sharing**: toggle via `set_bool_setting("video_share", true/false)` or check `tizim/video_share.txt`
- **2FA**: enabled via `ADMIN_2FA_PASSWORD` in `.env`; step "add-admin" checks verification

## Gotchas & pitfalls

- **`tizim/` must be writable** — bot `mkdir("tizim", 0777, true)` on startup; wrong perms = silent fail
- **No database migrations** — `move_bot.sql` is reference only; schema changes require manual file edits
- **Rate limiting** — bot handles 429 retries with `sleep(min(5, max(1, $wait)))`; avoid rapid API calls
- **`$admin` array** loaded from `tizim/admins.txt` at script top; changes require script restart
- **Hardcoded superadmin** `$Axmedovs = "1838866117"` — some checks use this, some use `.env` `SUPER_ADMIN_ID`
- **Step system** uses `file_get_contents("step/$cid.step")` — state persists per user across requests; clear step files when done
- **Callback data parsing** uses `explode("|", $data)` — e.g. `get_part|$kino_id|$part_num`
- **Middleware order matters** — AntiFlood first, then Subscription, then AdminLog, then Ads, then AntiFlood
- **2FA check order** — `admin_2fa.router` included before other admin routers in `main.py`
- **`.env` case sensitivity** — `config.py` has `case_sensitive: True`; env var names must match exactly
- **SQLite thread safety** — `DB_TYPE=sqli` requires `check_same_thread: False` in engine config

## Code quality lessons (from Pylance errors)

These errors appear in `fixed.txt` and indicate real type-safety issues to watch:

- **`reportAttributeAccessIssue`** — verify attribute exists before access; use `hasattr` or type guards
- **`reportOptionalMemberAccess`** — check for `None` before accessing members; `Optional[str]` may be `None` at runtime
- **`reportIncompatibleMethodOverride`** — override method signatures must be compatible with base class; parameter types must match
- **`reportArgumentType`** — function argument types must match declaration; `str | None` not assignable to `str` without null check

## Testing / verification

- No unit tests in repo. Manual verification done by talking to the bot on Telegram.
- **Webhook mode**: set `WEBHOOK_URL` in `.env` and ensure domain matches SSL cert.
- **Polling mode**: keep webhook deleted: `curl "https://api.telegram.org/bot<TOKEN>/deleteWebhook?drop_pending_updates=true"`
- **Restart bot** after `.env` or `tizim/` changes — in-memory state (admins, settings) not auto-reloaded

## Directory structure (key bits)

```
move_bot/
├── .env                    # Token, DB, sozlamalar — gitignored
├── .gitignore
├── move_bot.php            # 1700-line PHP bot entrypoint (legacy)
├── move_bot.sql            # PostgreSQL schema — documented but NOT used
├── requirements.txt        # aiogram==3.13.1, SQLAlchemy[asyncio], etc.
├── set_webhook.py          # cPanel webhook entrypoint
├── passenger_wsgi.py       # cPanel entrypoint
├── app/                    # Python bot source
│   ├── config.py           # Pydantic-settings .env loader
│   ├── main.py             # Entry point — polling or webhook
│   ├── database/           # SQLAlchemy models + engine
│   │   ├── models.py       # 20+ DB models (User, Movie, Channel, etc.)
│   │   ├── engine.py       # Async engine + init_db()
│   │   └── fsm_storage.py# DB-backed FSM storage
│   ├── handlers/           # 30+ handler routers
│   ├── middlewares/        # Subscription, ads, antiflood, logging
│   └── utils/              # helpers.py, keyboards.py, states.py
└── tizim/                  # runtime data dir (created at runtime)
    ├── admins.txt
    ├── video_share.txt
    └── ...