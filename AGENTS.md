# AGENTS.md — Move Bot

## Quickstart

- **Run the bot**: `php move_bot.php` — serves updates via webhook or polling
- **Set webhook**: `php set_webhook.py` (if it exists) or configure via `.env`
- **Required env**: `BOT_TOKEN` in `.env` — the bot token from @BotFather
- **Admin ID**: `SUPER_ADMIN_ID=1838866117` in `.env` — only this user can run admin commands

## Environment

- Copy `.env.example` to `.env` and fill values. `.env` is gitignored.
- Key vars: `BOT_TOKEN`, `WEBHOOK_SECRET`, `SUPER_ADMIN_ID`, `TIMEZONE=Asia/Tashkent`
- DB fields in `.env` are commented out — the bot uses **file-based storage**, not PostgreSQL
- The `move_bot.sql` schema is documented but **not used** by the PHP code

## File-based "database"

The bot stores everything in files under `tizim/` and other directories. An agent must treat these as the source of truth:

- `tizim/` — general storage (admins, channels, temp files)
- `azo.dat` — list of user IDs who interacted with the bot
- `channel.txt` — public channel username (e.g. `@axmedovs_01`)
- `channel2.txt` — secret channels in `@-100ID / link` pairs
- `channel3.txt` — ordinary URL links
- `kino_ch.txt` — current movie channel
- `step/$cid.step` — per-user step state for multi-step flows
- `users/` — per-user text files (e.g. `users/$id.txt`)
- `block` — blocked user IDs, one per line
- `kino/` — movie directories (`kino/$id/parts/$n/` per-part files)
- `step/` — step state files

**Never assume a SQL database is involved.** All reads/writes are `file_get_contents`/`file_put_contents`.

## Common flows an agent should know

- **Onboard a user**: `joinchat($id)` checks required channels, then sends the start flow
- **Admin panel**: `$text == "🗄 Boshqaruv paneli"` or `$text == "/panel"` — only if `$cid in $admin`
- **Add admin**: user sends ID → step "add-admin" → verify user exists in `azo.dat` → append to `tizim/admins.txt`
- **Add channel (public)**: send `@username` → verify bot is admin → write to `channel.txt`
- **Add channel (secret)**: send `https://t.me/+ZEcQiRY_pRphZTdi...-100...` → write to `tizim/$kanalid.txt` and `channel2.txt`
- **Watch a movie**: user sends a numeric ID → bot checks `kino/$id/` is a directory, then serves parts
- **Video sharing**: toggle via `set_video_share(true/false)` or check `tizim/video_share.txt`

## Gotchas & pitfalls

- **`tizim/` must be writable** — the bot `mkdir("tizim", 0777, true)` on startup; if permissions are wrong, it silently fails
- **No database migrations** — `move_bot.sql` is reference only; schema changes require manual file edits
- **Rate limiting** — the bot handles 429 retries with `sleep(min(5, max(1, $wait)))`; avoid rapid sequential API calls
- **`$admin` array** is loaded from `tizim/admins.txt` at the top of the script; changes to that file require a script restart or re-evaluating `$admins`
- **`$Axmedovs = "1838866117"`** is the hardcoded superadmin; some checks use this, some use the `.env` `SUPER_ADMIN_ID`
- **Step system** uses `file_get_contents("step/$cid.step")` — step state persists across requests per user; clear step files when done
- **Callback data parsing** uses `explode("|", $data)` — e.g. `get_part|$kino_id|$part_num`

## Testing / verification

- There are no unit tests in the repo. Manual verification is done by talking to the bot on Telegram.
- To test webhook mode, set `WEBHOOK_URL` in `.env` and ensure the domain matches the cert.
- To test polling, keep webhook deleted: `curl "https://api.telegram.org/bot<TOKEN>/deleteWebhook?drop_pending_updates=true"`

## Directory structure (key bits)

```
move_bot/
├── .env                    # Token, DB, sozlamalar — gitignored
├── .gitignore
├── move_bot.php            # 1700-line bot entrypoint
├── move_bot.sql            # PostgreSQL schema — documented but NOT used
├── requirements.txt        # aiogram>=3.13,<4 — note: bot is PHP, not Python
├── set_webhook.py          # cPanel webhook entrypoint (if present)
├── passenger_wgi.py        # cPanel entrypoint
└── tizim/                  # runtime data dir (created at runtime)
    ├── admins.txt
    ├── video_share.txt
    └── ...
```