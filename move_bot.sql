-- ============================================================
-- move_bot.sql — PostgreSQL uchun Move Bot ma'lumotlar bazasi shemasi
-- Ishlatish: psql yoki Python (psycopg2) orqali
-- Avtomatik DB sozlamasi: app/db.py init_db() yordamida amalga oshiriladi
-- ============================================================

-- ------------------------------------------------------------
-- 1. JADVALLAR (TABLES)  — Barcha jadvallar IF NOT EXISTS bilan
-- ------------------------------------------------------------

-- settings jadvali: sozlamalar saqlanadi
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- users jadvali: foydalanuvchilar ma'lumotlari
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY,
    first_name TEXT NOT NULL DEFAULT '',
    last_name  TEXT NOT NULL DEFAULT '',
    username   TEXT NOT NULL DEFAULT '',
    name       TEXT NOT NULL DEFAULT '',
    code       TEXT NOT NULL DEFAULT '',
    joined_at  TEXT NOT NULL,
    blocked    INTEGER NOT NULL DEFAULT 0
);

-- admins jadvali: adminlar ro'yxati
CREATE TABLE IF NOT EXISTS admins (
    user_id  INTEGER PRIMARY KEY,
    added_at TEXT NOT NULL
);

-- public_channels jadvali: oddiy kanallar (@username)
CREATE TABLE IF NOT EXISTS public_channels (
    username TEXT PRIMARY KEY
);

-- secret_channels jadvali: maxfiy kanallar (-100ID formatida)
CREATE TABLE IF NOT EXISTS secret_channels (
    chat_id     INTEGER PRIMARY KEY,
    invite_link TEXT NOT NULL
);

-- secret_joins jadvali: kanala obuna bo'lganlar
CREATE TABLE IF NOT EXISTS secret_joins (
    chat_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    PRIMARY KEY (chat_id, user_id)
);

-- link_channels jadvali: oddiy URL kanallari
CREATE TABLE IF NOT EXISTS link_channels (
    url TEXT PRIMARY KEY
);

-- movies jadvali: kinolar ma'lumotlari
CREATE TABLE IF NOT EXISTS movies (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    poster     TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- parts jadvalo: kinoga bog'liq qismlar
CREATE TABLE IF NOT EXISTS parts (
    movie_id    INTEGER NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
    part_no     INTEGER NOT NULL,
    title       TEXT NOT NULL,
    poster      TEXT NOT NULL,
    video       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    downloads   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (movie_id, part_no)
);

-- fsm jadvali: holatlar kuchurmasi (FSM)
CREATE TABLE IF NOT EXISTS fsm (
    bot_id  INTEGER NOT NULL,
    chat_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    state   TEXT,
    data    TEXT NOT NULL DEFAULT '{}',
    PRIMARY KEY (bot_id, chat_id, user_id)
);

-- ------------------------------------------------------------
-- 2. INDEXLAR (INDEXES)  — Qidiruv tezlashtiruvchilari
-- ------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_settings_key ON settings(key);
CREATE INDEX IF NOT EXISTS idx_users_blocked ON users(blocked);
CREATE INDEX IF NOT EXISTS idx_users_joined_at ON users(joined_at);
CREATE INDEX IF NOT EXISTS idx_users_name ON users(name);
CREATE INDEX IF NOT EXISTS idx_users_code ON users(code);
CREATE INDEX IF NOT EXISTS idx_parts_movie_id ON parts(movie_id);
CREATE INDEX IF NOT EXISTS idx_parts_movie_part ON parts(movie_id, part_no);
CREATE INDEX IF NOT EXISTS idx_admins_user_id ON admins(user_id);
CREATE INDEX IF NOT EXISTS idx_public_channels_username ON public_channels(username);
CREATE INDEX IF NOT EXISTS idx_secret_channels_chat_id ON secret_channels(chat_id);
CREATE INDEX IF NOT EXISTS idx_link_channels_url ON link_channels(url);
CREATE INDEX IF NOT EXISTS idx_fsm_bot_chat_user ON fsm(bot_id, chat_id, user_id);

-- ------------------------------------------------------------
-- 3. TRIGGERLAR (TRIGGERS)  — Avtomatik amallar
-- ------------------------------------------------------------

-- Foydalanuvchi qo'shilgida sana avtomatik saqlash
CREATE OR REPLACE TRIGGER tr_users_joined_at
    AFTER INSERT ON users
BEGIN
    UPDATE users SET joined_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Qismlar sonini avtomatik oshirish (yuklangich hisoblashi)
CREATE OR REPLACE TRIGGER tr_parts_downloads_update
    AFTER UPDATE ON parts
BEGIN
    IF NEW.downloads != OLD.downloads THEN
        UPDATE parts SET downloads = downloads + 1
        WHERE movie_id = NEW.movie_id AND part_no = NEW.part_no;
    END IF;
END;

-- ------------------------------------------------------------
-- 4. DEFAULT MA'LUMOTLAR (DEFAULT DATA) — Avtomatik sozlamalar
-- ------------------------------------------------------------

INSERT INTO settings (key, value) VALUES
    ('bot_enabled', '1'),
    ('share_enabled', '1'),
    ('kino_channel', 'HD_KINO_UZB') ON CONFLICT (key) DO NOTHING;

