# -*- coding: utf-8 -*-
"""
xtys — Telegram-бот для каталога файлов Minecraft
- Разделы: 📱 На телефон / 💻 Компьютер -> ⚙️ Конфиги, 🎨 Ресурспаки, ⚔️ Моды.
- Карточки с фото, быстрый поиск по тексту, прямые ссылки на файлы и оценка от 1 до 5 звёзд.
- Выдача «Фото + Файл» в ЛС + Админ-панель (/admin) с загрузкой файлов, ОП и поддержкой.
- Поддержка Telegram-форматирования (жирный, курсив, спойлер, цитаты и др.) и Telegram Premium-эмодзи.

Запускается одним файлом: просто откройте двойным кликом.
"""

import os
import re
import sys
import json
import time
import zlib
import base64
import socket
import struct
import sqlite3
import threading
import subprocess
import traceback
import urllib.parse
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)

# ==========================================
#   НАСТРОЙКИ БОТА
# ==========================================
BOT_TOKEN = "9125026974:AAFaBao8c61dRJAO8EF8MDJsYQr_VqEfxBo"

# Можно указать свой Telegram ID заранее (например, 123456789).
# Если оставить 0 — первый пользователь, который напишет боту /start, автоматически станет Главным Админом.
SUPER_ADMIN_ID = 0

# Локальный прокси при необходимости (например, "socks5h://127.0.0.1:10808")
PROXY_URL = ""

DB_PATH = os.path.join(SCRIPT_DIR, "xtys_vault.db")

FILTER_CATEGORIES = [
    "FPS Boost",
    "Anarchy",
    "Survival",
    "PvP",
    "Vanilla+",
    "Event",
]

# ==========================================
#   АВТОУСТАНОВКА БИБЛИОТЕК
# ==========================================
def ensure_dependencies():
    try:
        import telebot
        from telebot import types, apihelper
    except ImportError:
        print("[!] Устанавливаю pyTelegramBotAPI...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pyTelegramBotAPI", "PySocks"])
        import telebot
        from telebot import types, apihelper
        return telebot, types, apihelper

    try:
        import socks  # noqa: F401
    except ImportError:
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "PySocks"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    return telebot, types, apihelper


telebot, types, apihelper = ensure_dependencies()
apihelper.CONNECT_TIMEOUT = 25
apihelper.READ_TIMEOUT = 60

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
BOT_USERNAME = ""


def get_bot_username():
    global BOT_USERNAME
    if not BOT_USERNAME:
        try:
            BOT_USERNAME = bot.get_me().username or ""
        except Exception:
            pass
    return BOT_USERNAME


admin_states = {}
upload_drafts = {}
channel_drafts = {}
broadcast_drafts = {}


# ==========================================
#   ПОДДЕРЖКА ФОРМАТИРОВАНИЯ И PREMIUM-ЭМОДЗИ TG
# ==========================================
def escape_html(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def strip_html_tags(html_text):
    if not html_text:
        return ""
    no_tags = re.sub(r"<[^>]+>", "", str(html_text))
    return (
        no_tags.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&amp;", "&")
    )


def _utf16_offset_map(text):
    """Строит карту соответствия UTF-16 code units (offset/length в Telegram API) -> индексы символов Python."""
    u16_to_py = []
    for py_idx, ch in enumerate(text):
        units = len(ch.encode("utf-16-le")) // 2
        for _ in range(units):
            u16_to_py.append(py_idx)
    u16_to_py.append(len(text))
    return u16_to_py


def _wrap_entity_html(ent, inner_html):
    etype = getattr(ent, "type", "")
    if etype == "bold":
        return f"<b>{inner_html}</b>"
    if etype == "italic":
        return f"<i>{inner_html}</i>"
    if etype == "underline":
        return f"<u>{inner_html}</u>"
    if etype == "strikethrough":
        return f"<s>{inner_html}</s>"
    if etype == "spoiler":
        return f"<tg-spoiler>{inner_html}</tg-spoiler>"
    if etype == "code":
        return f"<code>{inner_html}</code>"
    if etype == "pre":
        lang = getattr(ent, "language", None)
        if lang:
            return f'<pre><code class="language-{escape_html(lang)}">{inner_html}</code></pre>'
        return f"<pre>{inner_html}</pre>"
    if etype == "text_link":
        url = escape_html(getattr(ent, "url", "") or "").replace('"', "&quot;")
        return f'<a href="{url}">{inner_html}</a>'
    if etype == "text_mention":
        u = getattr(ent, "user", None)
        if u:
            return f'<a href="tg://user?id={u.id}">{inner_html}</a>'
    if etype == "custom_emoji":
        ce_id = getattr(ent, "custom_emoji_id", None)
        if ce_id:
            return f'<tg-emoji emoji-id="{escape_html(ce_id)}">{inner_html}</tg-emoji>'
    if etype == "blockquote":
        return f"<blockquote>{inner_html}</blockquote>"
    if etype == "expandable_blockquote":
        return f"<blockquote expandable>{inner_html}</blockquote>"
    return inner_html


def entities_to_html(text, entities):
    """Конвертирует текст и список MessageEntity (включая вложенные стили и custom_emoji) в HTML."""
    if not text:
        return ""
    if not entities:
        return escape_html(text)

    u16_map = _utf16_offset_map(text)
    max_u16 = len(u16_map) - 1

    norm = []
    for idx, ent in enumerate(entities):
        off = max(0, min(max_u16, int(getattr(ent, "offset", 0))))
        length = max(0, int(getattr(ent, "length", 0)))
        end = max(off, min(max_u16, off + length))
        if end > off:
            norm.append((off, end, idx, ent))

    if not norm:
        return escape_html(text)

    def render_range(r_start, r_end, candidates):
        inside = [c for c in candidates if c[0] >= r_start and c[1] <= r_end and not (c[0] == r_start and c[1] == r_end)]
        if not inside:
            py_s = u16_map[r_start]
            py_e = u16_map[r_end]
            return escape_html(text[py_s:py_e])

        inside.sort(key=lambda x: (x[0], -(x[1] - x[0]), x[2]))
        top = inside[0]
        t_start, t_end, _, top_ent = top

        out = []
        if t_start > r_start:
            out.append(render_range(r_start, t_start, inside))

        children = [c for c in inside if c is not top and c[0] >= t_start and c[1] <= t_end]
        inner = render_range(t_start, t_end, children)
        out.append(_wrap_entity_html(top_ent, inner))

        if t_end < r_end:
            rem = [c for c in inside if c[0] >= t_end]
            out.append(render_range(t_end, r_end, rem))

        return "".join(out)

    full_span = [c for c in norm if c[0] == 0 and c[1] == max_u16]
    full_span.sort(key=lambda x: x[2])
    inner_items = [c for c in norm if not (c[0] == 0 and c[1] == max_u16)]

    result = render_range(0, max_u16, inner_items)
    for _, _, _, f_ent in reversed(full_span):
        result = _wrap_entity_html(f_ent, result)
    return result


def message_to_html(message, is_caption=False):
    """Извлекает текст/подпись сообщения в виде готового HTML с сохранением стилей и Premium-эмодзи."""
    if is_caption:
        raw = message.caption or ""
        ents = getattr(message, "caption_entities", None) or []
    else:
        raw = message.text or ""
        ents = getattr(message, "entities", None) or []
    return entities_to_html(raw, ents)


# ==========================================
#   ПОДКЛЮЧЕНИЕ К TELEGRAM API
# ==========================================
def is_local_port_open(port, host="127.0.0.1"):
    try:
        with socket.create_connection((host, port), timeout=0.25):
            return True
    except Exception:
        return False


def try_connect_telegram(proxy_url=None):
    if proxy_url:
        apihelper.proxy = {"http": proxy_url, "https": proxy_url}
    else:
        apihelper.proxy = None
    return bot.get_me()


def establish_telegram_connection():
    attempt = 0
    while True:
        attempt += 1
        print(f"[{attempt}] Подключение к Telegram API...")

        if PROXY_URL.strip():
            try:
                return try_connect_telegram(PROXY_URL.strip())
            except Exception as e:
                print(f"[!] Ошибка прокси ({PROXY_URL}): {e}")

        try:
            return try_connect_telegram(None)
        except Exception:
            pass

        sys_proxies = urllib.request.getproxies()
        sys_proxy_url = sys_proxies.get("https") or sys_proxies.get("http")
        if sys_proxy_url:
            try:
                return try_connect_telegram(sys_proxy_url)
            except Exception:
                pass

        candidate_proxies = [
            (10808, "socks5h://127.0.0.1:10808"),
            (10809, "http://127.0.0.1:10809"),
            (7890, "http://127.0.0.1:7890"),
            (2080, "socks5h://127.0.0.1:2080"),
            (2081, "http://127.0.0.1:2081"),
            (1080, "socks5h://127.0.0.1:1080"),
            (10801, "socks5h://127.0.0.1:10801"),
            (8080, "http://127.0.0.1:8080"),
            (9050, "socks5h://127.0.0.1:9050"),
        ]
        for port, p_url in candidate_proxies:
            if is_local_port_open(port):
                try:
                    return try_connect_telegram(p_url)
                except Exception:
                    continue

        print("[!] Нет ответа от api.telegram.org (включите VPN). Повтор через 5 сек...")
        time.sleep(5)


# ==========================================
#   ГЕНЕРАТОР ВОКСЕЛЬНЫХ ПРЕВЬЮ-ЗАГЛУШЕК
# ==========================================
PREVIEW_CACHE = {}


def make_placeholder_png(seed_str, category="rp", width=640, height=480):
    key = f"{seed_str}_{category}_mc"
    if key in PREVIEW_CACHE:
        return PREVIEW_CACHE[key]

    h = zlib.crc32(key.encode("utf-8")) & 0xFFFFFFFF
    raw_rows = []
    block_sz = 32
    for y in range(height):
        row = bytearray([0])
        by = y // block_sz
        py = y % block_sz
        for x in range(width):
            bx = x // block_sz
            px = x % block_sz
            cell_hash = ((bx * 37 + by * 91 + (h & 0xFF)) ^ (h >> 8)) & 0x1F
            if by < 3:
                r, g, b = 34 + cell_hash, 128 + cell_hash, 54 + (cell_hash // 2)
            elif by == 3 and (cell_hash % 3 == 0):
                r, g, b = 34 + cell_hash, 120 + cell_hash, 50 + (cell_hash // 2)
            else:
                base = 28 + (cell_hash // 2)
                r, g, b = base, base + 3, base + 7

            if px == 0 or py == 0:
                r = min(255, int(r * 1.18))
                g = min(255, int(g * 1.18))
                b = min(255, int(b * 1.18))
            elif px == block_sz - 1 or py == block_sz - 1:
                r = int(r * 0.78)
                g = int(g * 0.78)
                b = int(b * 0.78)

            row.extend([r, g, b])
        raw_rows.append(bytes(row))

    raw_data = b"".join(raw_rows)

    def chunk(ctype, data):
        c = ctype + data
        crc = zlib.crc32(c) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + c + struct.pack("!I", crc)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw_data, 6))
        + chunk(b"IEND", b"")
    )
    PREVIEW_CACHE[key] = png
    return png


# ==========================================
#   БАЗА ДАННЫХ (SQLite)
# ==========================================
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT '',
            downloads_count INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            role TEXT DEFAULT 'admin',
            added_by INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT DEFAULT 'pc',
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            tags TEXT DEFAULT 'FPS Boost,PvP',
            author_name TEXT DEFAULT 'xtys',
            photo_file_id TEXT DEFAULT '',
            doc_file_id TEXT DEFAULT '',
            file_name TEXT DEFAULT '',
            file_size TEXT DEFAULT '',
            downloads INTEGER DEFAULT 0,
            added_by INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        )
    """)

    cur.execute("PRAGMA table_info(items)")
    item_cols = [r["name"] for r in cur.fetchall()]
    if "platform" not in item_cols:
        cur.execute("ALTER TABLE items ADD COLUMN platform TEXT DEFAULT 'pc'")
    if "author_name" not in item_cols:
        cur.execute("ALTER TABLE items ADD COLUMN author_name TEXT DEFAULT 'xtys'")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            stars INTEGER NOT NULL,
            created_at INTEGER DEFAULT 0,
            UNIQUE(user_id, item_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS required_channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT DEFAULT 'all',
            chat_id TEXT NOT NULL,
            title TEXT NOT NULL,
            invite_url TEXT NOT NULL,
            created_at INTEGER DEFAULT 0,
            UNIQUE(platform, chat_id)
        )
    """)

    cur.execute("PRAGMA table_info(required_channels)")
    ch_cols = [r["name"] for r in cur.fetchall()]
    if "platform" not in ch_cols:
        cur.execute("ALTER TABLE required_channels ADD COLUMN platform TEXT DEFAULT 'all'")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS download_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_name TEXT DEFAULT '',
            item_id INTEGER NOT NULL,
            item_title TEXT NOT NULL,
            category TEXT DEFAULT 'cfg',
            created_at INTEGER DEFAULT 0
        )
    """)

    if SUPER_ADMIN_ID:
        cur.execute(
            "INSERT OR IGNORE INTO admins (user_id, role, added_by, created_at) VALUES (?, 'superadmin', 0, ?)",
            (int(SUPER_ADMIN_ID), int(time.time())),
        )

    conn.commit()
    conn.close()


def get_setting(key, default=""):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_db()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()
    conn.close()


def get_support_url():
    raw = (get_setting("support_url", "") or "").strip()
    if raw:
        if raw.startswith("http://") or raw.startswith("https://") or raw.startswith("tg://"):
            return raw
        return f"https://t.me/{raw.lstrip('@')}"

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.username FROM admins a
        JOIN users u ON u.user_id = a.user_id
        WHERE u.username != ''
        ORDER BY CASE WHEN a.role = 'superadmin' THEN 0 ELSE 1 END, a.created_at ASC
        LIMIT 1
    """)
    row = cur.fetchone()
    conn.close()
    if row and row["username"]:
        return f"https://t.me/{row['username'].lstrip('@')}"
    return ""


def register_user(tg_user):
    user_id = tg_user.id
    username = (tg_user.username or "").strip()
    first_name = (tg_user.first_name or "Игрок").strip()
    now_ts = int(time.time())

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO users (user_id, username, first_name, downloads_count, created_at)
        VALUES (?, ?, ?, 0, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            first_name = excluded.first_name
    """, (user_id, username, first_name, now_ts))

    cur.execute("SELECT COUNT(*) AS cnt FROM admins")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT OR IGNORE INTO admins (user_id, role, added_by, created_at) VALUES (?, 'superadmin', 0, ?)",
            (user_id, now_ts),
        )
        conn.commit()
        conn.close()
        return True

    conn.commit()
    conn.close()
    return False


def is_admin(user_id):
    if SUPER_ADMIN_ID and int(user_id) == int(SUPER_ADMIN_ID):
        return True
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM admins WHERE user_id = ?", (int(user_id),))
    ok = cur.fetchone() is not None
    conn.close()
    return ok


def is_superadmin(user_id):
    if SUPER_ADMIN_ID and int(user_id) == int(SUPER_ADMIN_ID):
        return True
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT role FROM admins WHERE user_id = ?", (int(user_id),))
    row = cur.fetchone()
    conn.close()
    return bool(row and row["role"] == "superadmin")


def add_admin_user(target_user_id, added_by=0):
    conn = get_db()
    conn.execute(
        "INSERT OR IGNORE INTO admins (user_id, role, added_by, created_at) VALUES (?, 'admin', ?, ?)",
        (int(target_user_id), int(added_by), int(time.time())),
    )
    conn.commit()
    conn.close()


def remove_admin_user(target_user_id):
    if is_superadmin(target_user_id):
        return False
    conn = get_db()
    conn.execute("DELETE FROM admins WHERE user_id = ?", (int(target_user_id),))
    conn.commit()
    conn.close()
    return True


def get_admins_list():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT a.user_id, a.role, a.created_at, u.username, u.first_name
        FROM admins a
        LEFT JOIN users u ON u.user_id = a.user_id
        ORDER BY a.created_at ASC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def find_user_by_username(username):
    clean = username.strip().lstrip("@").lower()
    if not clean:
        return None
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE LOWER(username) = ?", (clean,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


# ==========================================
#   ОЦЕНКИ И РЕЙТИНГ (1–5 ЗВЁЗД)
# ==========================================
def rate_item(user_id, item_id, stars):
    stars_val = max(1, min(5, int(stars)))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO ratings (user_id, item_id, stars, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id, item_id) DO UPDATE SET
            stars = excluded.stars,
            created_at = excluded.created_at
    """, (int(user_id), int(item_id), stars_val, int(time.time())))
    conn.commit()

    cur.execute("SELECT COALESCE(AVG(stars), 0) AS avg_s, COUNT(*) AS cnt FROM ratings WHERE item_id = ?", (int(item_id),))
    row = cur.fetchone()
    conn.close()
    return round(float(row["avg_s"]), 1), int(row["cnt"])


def get_item_rating_stats(item_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(AVG(stars), 0) AS avg_s, COUNT(*) AS cnt FROM ratings WHERE item_id = ?", (int(item_id),))
    row = cur.fetchone()
    conn.close()
    return round(float(row["avg_s"]), 1), int(row["cnt"])


# ==========================================
#   ОБЯЗАТЕЛЬНАЯ ПОДПИСКА ПО РАЗДЕЛАМ
# ==========================================
def get_required_channels(platform=None):
    conn = get_db()
    cur = conn.cursor()
    if platform in ("mobile", "pc"):
        cur.execute("SELECT * FROM required_channels WHERE platform IN ('all', ?) ORDER BY id ASC", (platform,))
    else:
        cur.execute("SELECT * FROM required_channels ORDER BY id ASC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def add_required_channel(platform, chat_id, title, invite_url):
    plat = platform if platform in ("mobile", "pc", "all") else "all"
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM required_channels WHERE platform = ? AND chat_id = ?", (plat, str(chat_id).strip()))
    cur.execute("""
        INSERT INTO required_channels (platform, chat_id, title, invite_url, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (plat, str(chat_id).strip(), title.strip(), invite_url.strip(), int(time.time())))
    conn.commit()
    conn.close()


def remove_required_channel(row_id):
    conn = get_db()
    conn.execute("DELETE FROM required_channels WHERE id = ?", (int(row_id),))
    conn.commit()
    conn.close()


def check_user_subscriptions(user_id, item_platform="pc"):
    if not user_id or is_admin(user_id):
        return []

    channels = get_required_channels(item_platform)
    if not channels:
        return []

    missing = []
    seen_chats = set()
    for ch in channels:
        if ch["chat_id"] in seen_chats:
            continue
        seen_chats.add(ch["chat_id"])

        target_chat = ch["chat_id"]
        if str(target_chat).lstrip("-").isdigit():
            target_chat = int(target_chat)
        try:
            member = bot.get_chat_member(target_chat, int(user_id))
            status = getattr(member, "status", "left")
            if status in ("left", "kicked"):
                missing.append(ch)
        except Exception:
            missing.append(ch)

    return missing


def format_file_size(num_bytes):
    if not num_bytes:
        return "ZIP"
    size = float(num_bytes)
    for unit in ["Б", "КБ", "МБ", "ГБ"]:
        if size < 1024.0:
            if unit in ("Б", "КБ"):
                return f"{int(round(size))} {unit}"
            return f"{size:.1f} {unit}".replace(".", ",")
        size /= 1024.0
    return f"{size:.1f} ТБ"


def platform_label(platform):
    if platform == "mobile":
        return "📱 На телефон (Bedrock)"
    if platform == "pc":
        return "💻 Компьютер (Java)"
    return "🟩 Все версии"


def category_label(category):
    if category == "cfg":
        return "⚙️ Конфиг"
    if category == "mod":
        return "⚔️ Мод"
    return "🎨 Ресурспак"


def create_pack_item(platform, category, title, description, tags, author_name, photo_file_id, doc_file_id, file_name, file_size, added_by):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO items (platform, category, title, description, tags, author_name, photo_file_id, doc_file_id, file_name, file_size, downloads, added_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
    """, (
        platform if platform in ("mobile", "pc") else "pc",
        category if category in ("cfg", "rp", "mod") else "rp",
        title,
        description,
        tags,
        author_name or "xtys",
        photo_file_id,
        doc_file_id,
        file_name,
        file_size,
        int(added_by),
        int(time.time()),
    ))
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_item_by_id(item_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM items WHERE id = ?", (int(item_id),))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    avg_r, cnt_r = get_item_rating_stats(d["id"])
    d["rating_avg"] = avg_r
    d["rating_count"] = cnt_r
    return d


def get_items_filtered(platform=None, category=None, viewer_user_id=0):
    conn = get_db()
    cur = conn.cursor()

    where = []
    params = []
    if platform in ("mobile", "pc"):
        where.append("i.platform = ?")
        params.append(platform)
    if category in ("cfg", "rp", "mod"):
        where.append("i.category = ?")
        params.append(category)

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    cur.execute(f"""
        SELECT i.*,
               ROUND(COALESCE(AVG(r.stars), 0), 1) AS rating_avg,
               COUNT(r.id) AS rating_count
        FROM items i
        LEFT JOIN ratings r ON r.item_id = i.id
        {where_sql}
        GROUP BY i.id
        ORDER BY i.id DESC
    """, params)
    rows = [dict(r) for r in cur.fetchall()]

    user_votes = {}
    if viewer_user_id:
        cur.execute("SELECT item_id, stars FROM ratings WHERE user_id = ?", (int(viewer_user_id),))
        for vr in cur.fetchall():
            user_votes[vr["item_id"]] = vr["stars"]

    for item in rows:
        item["user_rating"] = user_votes.get(item["id"], 0)
        if not item.get("platform"):
            item["platform"] = "pc"
        if not item.get("author_name"):
            item["author_name"] = "xtys"

    conn.close()
    return rows


def delete_item_by_id(item_id):
    conn = get_db()
    conn.execute("DELETE FROM items WHERE id = ?", (int(item_id),))
    conn.execute("DELETE FROM ratings WHERE item_id = ?", (int(item_id),))
    conn.commit()
    conn.close()


# ==========================================
#   ОТПРАВКА «ФОТО + ФАЙЛ» + ОЦЕНКА 1–5 В ЛС
# ==========================================
def build_rating_keyboard(item_id):
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("⭐ 1", callback_data=f"rate:{item_id}:1"),
        types.InlineKeyboardButton("⭐ 2", callback_data=f"rate:{item_id}:2"),
        types.InlineKeyboardButton("⭐ 3", callback_data=f"rate:{item_id}:3"),
        types.InlineKeyboardButton("⭐ 4", callback_data=f"rate:{item_id}:4"),
        types.InlineKeyboardButton("⭐ 5", callback_data=f"rate:{item_id}:5"),
    )
    return ikb


def deliver_item_to_user_dm(target_chat_id, item_id):
    item = get_item_by_id(item_id)
    if not item:
        return False, "Предмет не найден в сундуке.", []

    missing = check_user_subscriptions(target_chat_id, item.get("platform", "pc"))
    if missing:
        return False, "SUB_REQUIRED", missing

    if not item.get("doc_file_id"):
        return False, "У этой карточки отсутствует прикреплённый архив.", []

    try:
        if item.get("photo_file_id"):
            bot.send_photo(target_chat_id, item["photo_file_id"])

        rating_line = (
            f"★ {item['rating_avg']} ({item['rating_count']})"
            if item["rating_count"] > 0
            else "нет оценок"
        )
        desc_part = f"\n📖 {item['description']}\n" if item.get("description") else "\n"
        caption = (
            f"📦 <b>{item['title']}</b>\n"
            f"Издание: {platform_label(item.get('platform', 'pc'))} {category_label(item['category'])}\n"
            f"Вес: 💎 {escape_html(item['file_size'])} Рейтинг: {rating_line}"
            f"{desc_part}\n"
            f"Оцени пак от 1 до 5 звёзд:"
        )
        bot.send_document(
            target_chat_id,
            item["doc_file_id"],
            caption=caption,
            reply_markup=build_rating_keyboard(item_id),
        )

        now_ts = int(time.time())
        conn = get_db()
        cur = conn.cursor()
        cur.execute("UPDATE items SET downloads = downloads + 1 WHERE id = ?", (int(item_id),))
        cur.execute("UPDATE users SET downloads_count = downloads_count + 1 WHERE user_id = ?", (int(target_chat_id),))
        cur.execute("SELECT first_name FROM users WHERE user_id = ?", (int(target_chat_id),))
        u_row = cur.fetchone()
        u_name = u_row["first_name"] if u_row else "Игрок"

        cur.execute(
            "INSERT INTO download_logs (user_id, user_name, item_id, item_title, category, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (int(target_chat_id), u_name, int(item_id), strip_html_tags(item["title"]), item["category"], now_ts),
        )
        conn.commit()
        conn.close()
        return True, "Предмет выдан в ЛС!", []
    except Exception as e:
        err = str(e)
        if "blocked" in err.lower() or "initiate" in err.lower() or "chat not found" in err.lower():
            return False, "Сначала нажми /start в боте, чтобы открыть инвентарь.", []
        return False, f"Ошибка выдачи: {err}", []


# ==========================================
#   КЛАВИАТУРЫ И ИНТЕРФЕЙС В БОТЕ (MINECRAFT STYLE)
# ==========================================
def get_user_reply_kb(user_id):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("📱 На телефон", "💻 Компьютер")
    if is_admin(user_id):
        kb.row("👑 Админ-панель", "📖 Поддержка")
    else:
        kb.row("📖 Поддержка")
    return kb


def reset_menu_button_to_commands(chat_id=None):
    try:
        bot.set_chat_menu_button(chat_id=chat_id, menu_button=types.MenuButtonCommands(type="commands"))
    except Exception:
        pass


def send_platform_prompt(chat_id, text="🟩 <b>Выбери нужную платформу в меню или напиши название файла для поиска:</b>"):
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("📱 На телефон", callback_data="pick_plat:mobile"),
        types.InlineKeyboardButton("💻 Компьютер", callback_data="pick_plat:pc"),
    )
    bot.send_message(chat_id, text, reply_markup=ikb)


def send_support_message(chat_id):
    sup_url = get_support_url()
    if sup_url:
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton(text="📖 Написать в поддержку", url=sup_url))
        bot.send_message(
            chat_id,
            "📖 <b>Поддержка xtys</b>\n\nНажми на кнопку ниже, чтобы написать в личные сообщения поддержки:",
            reply_markup=ikb,
        )
    else:
        bot.send_message(
            chat_id,
            "📖 Аккаунт поддержки пока не задан. Администратор может указать его в /admin → «📖 Поддержка».",
        )


def send_subscription_gate_dm(chat_id, missing_channels, item_id):
    ikb = types.InlineKeyboardMarkup()
    for ch in missing_channels:
        ikb.add(types.InlineKeyboardButton(text=f"📢 Подписаться: {ch['title']}", url=ch["invite_url"]))
    ikb.add(types.InlineKeyboardButton(text="✅ Проверить подписку", callback_data=f"get_item:{item_id}"))

    bot.send_message(
        chat_id,
        "🔒 <b>Сундук закрыт!</b> Подпишись на каналы ниже, чтобы забрать файл в ЛС:",
        reply_markup=ikb,
    )


def get_admin_panel_inline():
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("📱 Конфиг (Телефон)", callback_data="adm_add:mobile:cfg"),
        types.InlineKeyboardButton("💻 Конфиг (ПК)", callback_data="adm_add:pc:cfg"),
    )
    ikb.row(
        types.InlineKeyboardButton("📱 РП (Телефон)", callback_data="adm_add:mobile:rp"),
        types.InlineKeyboardButton("💻 РП (ПК)", callback_data="adm_add:pc:rp"),
    )
    ikb.row(
        types.InlineKeyboardButton("📱 Мод (Телефон)", callback_data="adm_add:mobile:mod"),
        types.InlineKeyboardButton("💻 Мод (ПК)", callback_data="adm_add:pc:mod"),
    )
    ikb.row(
        types.InlineKeyboardButton("📢 Обяз. подписка", callback_data="adm_channels"),
        types.InlineKeyboardButton("📦 Сундук файлов", callback_data="adm_list:all"),
    )
    ikb.row(
        types.InlineKeyboardButton("📖 Поддержка", callback_data="adm_support"),
        types.InlineKeyboardButton("👥 Админы", callback_data="adm_admins"),
    )
    ikb.row(
        types.InlineKeyboardButton("📊 Статистика", callback_data="adm_stats"),
        types.InlineKeyboardButton("📨 Рассылка", callback_data="adm_broadcast"),
    )
    return ikb


def show_admin_panel(chat_id, user_id):
    if not is_admin(user_id):
        bot.send_message(chat_id, "⛔ Нет прав доступа.")
        return

    admin_states.pop(user_id, None)
    upload_drafts.pop(user_id, None)
    channel_drafts.pop(user_id, None)
    broadcast_drafts.pop(user_id, None)

    items = get_items_filtered(None, None)
    channels = get_required_channels()
    sup_url = get_support_url() or "не задана"
    cfg_cnt = sum(1 for x in items if x["category"] == "cfg")
    rp_cnt = sum(1 for x in items if x["category"] == "rp")
    mod_cnt = sum(1 for x in items if x["category"] == "mod")

    text = (
        "👑 <b>Командный блок xtys (/admin)</b>\n\n"
        f"• ⚙️ Конфигов: <b>{cfg_cnt}</b>\n"
        f"• 🎨 Ресурспаков: <b>{rp_cnt}</b>\n"
        f"• ⚔️ Модов: <b>{mod_cnt}</b>\n"
        f"• 🔒 Каналов в ОП: <b>{len(channels)}</b>\n"
        f"• 📖 Поддержка: <code>{escape_html(sup_url)}</code>"
    )
    bot.send_message(chat_id, text, reply_markup=get_admin_panel_inline(), disable_web_page_preview=True)


# ==========================================
#   ПОШАГОВАЯ ЗАГРУЗКА:
#   - РП (rp): ФОТО+ФАЙЛ -> КАТЕГОРИИ -> ОПИСАНИЕ
#   - Конфиги и Моды (cfg, mod): ФОТО+ФАЙЛ -> ОПИСАНИЕ (без категорий)
# ==========================================
def build_draft_categories_kb(selected_list):
    ikb = types.InlineKeyboardMarkup()
    for i in range(0, len(FILTER_CATEGORIES), 2):
        row_btns = []
        for cat in FILTER_CATEGORIES[i:i + 2]:
            mark = "✅ " if cat in selected_list else "▫️ "
            row_btns.append(types.InlineKeyboardButton(f"{mark}{cat}", callback_data=f"draft_cat:{cat}"))
        ikb.row(*row_btns)
    ikb.row(
        types.InlineKeyboardButton("➡️ Далее", callback_data="draft_cats_done"),
        types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
    )
    return ikb


def prompt_draft_description(chat_id, user_id, step_num=3, total_steps=3):
    admin_states[user_id] = "upload_enter_desc"
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("⏭ Пропустить", callback_data="draft_skip_desc"),
        types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
    )
    bot.send_message(
        chat_id,
        f"📝 <b>Шаг {step_num} из {total_steps} — Описание файла</b>\n\n"
        "Напиши описание (поддерживаются жирный, курсив, спойлер, цитаты и Telegram Premium-эмодзи) или нажми «Пропустить»:",
        reply_markup=ikb,
    )


def proceed_after_media_uploaded(chat_id, user_id):
    draft = upload_drafts.get(user_id)
    if not draft:
        return
    if draft.get("category") in ("cfg", "mod"):
        draft["selected_cats"] = []
        prompt_draft_description(chat_id, user_id, step_num=2, total_steps=2)
    else:
        prompt_draft_categories(chat_id, user_id)


def prompt_draft_categories(chat_id, user_id, message_id=None):
    draft = upload_drafts.get(user_id)
    if not draft:
        return
    selected = draft.setdefault("selected_cats", ["FPS Boost", "PvP"])
    admin_states[user_id] = "upload_pick_cats"

    text = (
        "🏷 <b>Шаг 2 из 3 — Выбери категории</b>\n"
        f"Выбрано: <b>{escape_html(', '.join(selected) if selected else 'нет')}</b>"
    )
    kb = build_draft_categories_kb(selected)
    if message_id:
        try:
            bot.edit_message_text(text, chat_id=chat_id, message_id=message_id, reply_markup=kb)
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, reply_markup=kb)


def finalize_admin_upload_with_description(chat_id, user_id, description_html=""):
    draft = upload_drafts.pop(user_id, None)
    admin_states.pop(user_id, None)
    if not draft:
        return

    platform = draft.get("platform", "pc")
    category = draft["category"]
    file_name = draft["file_name"]
    file_size = draft["file_size"]
    photo_id = draft["photo_file_id"]
    doc_id = draft["doc_file_id"]
    author_name = draft.get("author_name") or "xtys"
    auto_title = escape_html(os.path.splitext(file_name)[0] or file_name)

    if category == "rp":
        selected_cats = draft.get("selected_cats") or []
        tags_str = ",".join(selected_cats) if selected_cats else "FPS Boost,PvP"
    else:
        tags_str = ""

    item_id = create_pack_item(
        platform=platform,
        category=category,
        title=auto_title,
        description=description_html.strip()[:1500],
        tags=tags_str,
        author_name=author_name,
        photo_file_id=photo_id,
        doc_file_id=doc_id,
        file_name=file_name,
        file_size=file_size,
        added_by=user_id,
    )

    plat_label = platform_label(platform)
    cat_label = category_label(category)
    ikb = types.InlineKeyboardMarkup()
    if category == "rp":
        ikb.row(
            types.InlineKeyboardButton("✏️ Название", callback_data=f"adm_edit_title:{item_id}"),
            types.InlineKeyboardButton("📝 Описание", callback_data=f"adm_edit_desc:{item_id}"),
            types.InlineKeyboardButton("🏷 Категории", callback_data=f"adm_edit_tags:{item_id}"),
        )
    else:
        ikb.row(
            types.InlineKeyboardButton("✏️ Название", callback_data=f"adm_edit_title:{item_id}"),
            types.InlineKeyboardButton("📝 Описание", callback_data=f"adm_edit_desc:{item_id}"),
        )
    ikb.row(
        types.InlineKeyboardButton("🗑 Удалить", callback_data=f"adm_del:{item_id}"),
        types.InlineKeyboardButton("👑 В админку", callback_data="adm_home"),
    )

    cats_line = f"\n• Категории: <b>{escape_html(tags_str)}</b>" if category == "rp" and tags_str else ""
    bot.send_message(
        chat_id,
        f"✅ <b>Предмет добавлен в каталог xtys!</b>\n"
        f"• Издание: <b>{plat_label} → {cat_label}</b>\n"
        f"• Название: <b>{auto_title}</b> · 💎 <b>{file_size}</b>"
        f"{cats_line}",
    )

    bot.send_photo(chat_id, photo_id)
    bot.send_document(chat_id, doc_id, reply_markup=ikb)


# ==========================================
#   ОБРАБОТЧИКИ КОМАНД
# ==========================================
def build_item_card_caption(item):
    rating_line = (
        f"★ {item['rating_avg']} ({item['rating_count']})"
        if item.get("rating_count", 0) > 0
        else "☆ нет оценок"
    )
    desc_part = f"\n📖 {item['description']}" if item.get("description") else ""
    return (
        f"📦 <b>{item['title']}</b>\n"
        f"Издание: {platform_label(item.get('platform', 'pc'))} {category_label(item['category'])}\n"
        f"Вес: 💎 {escape_html(item.get('file_size') or 'ZIP')} Рейтинг: {rating_line} 📥 {item.get('downloads', 0)}"
        f"{desc_part}"
    )


def build_item_card_keyboard(item):
    bot_uname = get_bot_username()
    deep_link = f"https://t.me/{bot_uname}?start=item_{item['id']}" if bot_uname else ""
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("📥 Скачать файл", callback_data=f"get_item:{item['id']}"),
        types.InlineKeyboardButton("🔗 Ссылка", callback_data=f"copy_link:{item['id']}"),
    )
    ikb.row(
        types.InlineKeyboardButton("⭐ 1", callback_data=f"card_rate:{item['id']}:1"),
        types.InlineKeyboardButton("⭐ 2", callback_data=f"card_rate:{item['id']}:2"),
        types.InlineKeyboardButton("⭐ 3", callback_data=f"card_rate:{item['id']}:3"),
        types.InlineKeyboardButton("⭐ 4", callback_data=f"card_rate:{item['id']}:4"),
        types.InlineKeyboardButton("⭐ 5", callback_data=f"card_rate:{item['id']}:5"),
    )
    if deep_link:
        clean_title = strip_html_tags(item["title"])
        share_url = f"https://t.me/share/url?url={urllib.parse.quote(deep_link)}&text={urllib.parse.quote('📦 ' + clean_title)}"
        ikb.add(types.InlineKeyboardButton("📤 Поделиться с другом", url=share_url))
    return ikb


def send_item_preview_card(chat_id, item, viewer_user_id=0):
    caption = build_item_card_caption(item)
    ikb = build_item_card_keyboard(item)

    if item.get("photo_file_id"):
        try:
            bot.send_photo(chat_id, item["photo_file_id"], caption=caption, reply_markup=ikb)
            return
        except Exception:
            pass

    png_bytes = make_placeholder_png(str(item["id"]), category=item.get("category", "rp"))
    bot.send_photo(chat_id, png_bytes, caption=caption, reply_markup=ikb)


def send_items_feed_with_photos(chat_id, items, title_header, page_key, offset=0, page_size=10, viewer_user_id=0):
    if not items:
        bot.send_message(chat_id, f"{title_header}\n\n<i>Пока нет файлов по этому запросу.</i>")
        return

    slice_items = items[offset:offset + page_size]
    bot.send_message(
        chat_id,
        f"{title_header}\nПоказано <b>{offset + 1}–{offset + len(slice_items)}</b> из <b>{len(items)}</b>:",
    )
    for it in slice_items:
        send_item_preview_card(chat_id, it, viewer_user_id=viewer_user_id)

    if offset + page_size < len(items):
        ikb = types.InlineKeyboardMarkup()
        ikb.add(
            types.InlineKeyboardButton(
                f"⬇️ Показать ещё ({len(items) - (offset + page_size)})",
                callback_data=f"feed_more:{page_key}:{offset + page_size}",
            )
        )
        bot.send_message(chat_id, "Листай дальше или введи название для поиска:", reply_markup=ikb)


@bot.message_handler(commands=["start"])
def cmd_start(message):
    became_super = register_user(message.from_user)
    user_id = message.from_user.id

    reset_menu_button_to_commands(chat_id=message.chat.id)

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("item_"):
        raw_id = parts[1].replace("item_", "").strip()
        if raw_id.isdigit():
            item = get_item_by_id(int(raw_id))
            if item:
                bot.send_message(
                    message.chat.id,
                    "🔗 <b>Открыт файл по прямой ссылке:</b>",
                    reply_markup=get_user_reply_kb(user_id),
                )
                send_item_preview_card(message.chat.id, item, viewer_user_id=user_id)
                return
            else:
                bot.send_message(message.chat.id, "⚠️ Файл по этой ссылке не найден или был удалён.", reply_markup=get_user_reply_kb(user_id))
                return

    welcome = (
        f"👋 <b>Привет, {escape_html(message.from_user.first_name or 'игрок')}!</b>\n\n"
        "Добро пожаловать в <b>xtys</b>! Здесь ты можешь скачать конфиги, ресурспаки и моды для <b>Minecraft (телефон и ПК)</b> абсолютно бесплатно.\n\n"
        "🔍 <b>Удобный поиск прямо в чате:</b> просто напиши название (например, <code>FPS</code>, <code>PvP</code>, <code>Anarchy</code>) или выбери раздел внизу — бот сразу покажет карточки <b>с фото и ссылкой</b>!"
    )
    if became_super:
        welcome += "\n\n👑 <i>Тебе выданы права Главного Администратора (/admin).</i>"

    bot.send_message(message.chat.id, welcome, reply_markup=get_user_reply_kb(user_id))
    send_platform_prompt(message.chat.id)


@bot.message_handler(commands=["admin"])
def cmd_admin(message):
    register_user(message.from_user)
    show_admin_panel(message.chat.id, message.from_user.id)


@bot.message_handler(commands=["id"])
def cmd_id(message):
    register_user(message.from_user)
    bot.send_message(message.chat.id, f"ID: <code>{message.from_user.id}</code>")


# ==========================================
#   ОБРАБОТЧИКИ ФОТО И ФАЙЛОВ
# ==========================================
@bot.message_handler(content_types=["photo"])
def on_photo(message):
    user_id = message.from_user.id
    state = admin_states.get(user_id)

    if state == "upload_media" and is_admin(user_id):
        draft = upload_drafts.setdefault(user_id, {})
        draft["photo_file_id"] = message.photo[-1].file_id
        draft["author_name"] = message.from_user.username or message.from_user.first_name or "xtys"

        if draft.get("doc_file_id"):
            proceed_after_media_uploaded(message.chat.id, user_id)
        else:
            def remind_file():
                time.sleep(1.1)
                cur_draft = upload_drafts.get(user_id)
                if cur_draft and cur_draft.get("photo_file_id") and not cur_draft.get("doc_file_id"):
                    bot.send_message(message.chat.id, "📸 Скриншот получен. Теперь отправь сам файл:")

            threading.Thread(target=remind_file, daemon=True).start()
        return

    if state == "broadcast_wait" and is_admin(user_id):
        broadcast_drafts[user_id] = {
            "photo_file_id": message.photo[-1].file_id,
            "text": message_to_html(message, is_caption=True),
        }
        ikb = types.InlineKeyboardMarkup()
        ikb.row(
            types.InlineKeyboardButton("✅ Отправить", callback_data="adm_bc_send"),
            types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
        )
        bot.send_message(message.chat.id, "Запустить рассылку с этим фото?", reply_markup=ikb)


@bot.message_handler(content_types=["document"])
def on_document(message):
    user_id = message.from_user.id
    state = admin_states.get(user_id)

    if state == "upload_media" and is_admin(user_id):
        doc = message.document
        draft = upload_drafts.setdefault(user_id, {})
        draft["doc_file_id"] = doc.file_id
        draft["file_name"] = doc.file_name or "pack.zip"
        draft["file_size"] = format_file_size(doc.file_size)
        draft["author_name"] = message.from_user.username or message.from_user.first_name or "xtys"

        if draft.get("photo_file_id"):
            proceed_after_media_uploaded(message.chat.id, user_id)
        else:
            def remind_photo():
                time.sleep(1.1)
                cur_draft = upload_drafts.get(user_id)
                if cur_draft and cur_draft.get("doc_file_id") and not cur_draft.get("photo_file_id"):
                    bot.send_message(
                        message.chat.id,
                        f"📦 Архив <code>{escape_html(draft['file_name'])}</code> ({draft['file_size']}) получен. Теперь отправь скриншот (фото):",
                    )

            threading.Thread(target=remind_photo, daemon=True).start()


# ==========================================
#   ОБРАБОТЧИКИ INLINE-КНОПОК
# ==========================================
@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    user_id = call.from_user.id
    data = call.data or ""

    if data.startswith("rate:"):
        parts = data.split(":")
        item_id = int(parts[1])
        stars = int(parts[2])
        avg_s, cnt = rate_item(user_id, item_id, stars)
        bot.answer_callback_query(call.id, f"★ Оценка {stars}/5 принята! Рейтинг: {avg_s}")
        return

    if data.startswith("card_rate:"):
        parts = data.split(":")
        item_id = int(parts[1])
        stars = int(parts[2])
        avg_s, cnt = rate_item(user_id, item_id, stars)
        bot.answer_callback_query(call.id, f"★ Оценка {stars}/5 принята! Рейтинг: {avg_s}")
        updated_item = get_item_by_id(item_id)
        if updated_item:
            try:
                bot.edit_message_caption(
                    caption=build_item_card_caption(updated_item),
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    reply_markup=build_item_card_keyboard(updated_item),
                )
            except Exception:
                pass
        return

    if data.startswith("get_item:"):
        item_id = int(data.split(":", 1)[1])
        bot.answer_callback_query(call.id, "Выдаю из сундука...")
        ok, msg, missing = deliver_item_to_user_dm(call.message.chat.id, item_id)
        if not ok:
            if msg == "SUB_REQUIRED":
                send_subscription_gate_dm(call.message.chat.id, missing, item_id)
            else:
                bot.send_message(call.message.chat.id, f"⚠️ {msg}")
        return

    if data.startswith("copy_link:"):
        item_id = int(data.split(":", 1)[1])
        bot_uname = get_bot_username()
        deep_link = f"https://t.me/{bot_uname}?start=item_{item_id}" if bot_uname else ""
        bot.answer_callback_query(call.id, "Ссылка отправлена ниже — нажми на неё для копирования!")
        if deep_link:
            bot.send_message(
                call.message.chat.id,
                f"🔗 <b>Нажми на ссылку, чтобы скопировать:</b>\n<code>{deep_link}</code>",
            )
        return

    if data.startswith("feed_more:"):
        _, page_key, offset_str = data.split(":", 2)
        offset = int(offset_str)
        bot.answer_callback_query(call.id)
        if page_key.startswith("b_"):
            _, plat, cat = page_key.split("_", 2)
            p_arg = None if plat == "all" else plat
            c_arg = None if cat == "all" else cat
            items = get_items_filtered(p_arg, c_arg, viewer_user_id=user_id)
            send_items_feed_with_photos(
                call.message.chat.id,
                items,
                "📦 <b>Продолжение списка:</b>",
                page_key,
                offset=offset,
                viewer_user_id=user_id,
            )
        elif page_key.startswith("q_"):
            q = page_key[2:]
            all_items = get_items_filtered(None, None, viewer_user_id=user_id)
            matched = [
                it for it in all_items
                if q in f"{strip_html_tags(it['title'])} {it['file_name']} {strip_html_tags(it['description'])} {it['tags']} {it.get('author_name', '')}".lower()
            ]
            send_items_feed_with_photos(
                call.message.chat.id,
                matched,
                f"🔍 <b>Результаты поиска «{escape_html(q)}»:</b>",
                page_key,
                offset=offset,
                viewer_user_id=user_id,
            )
        return

    if data.startswith("pick_plat:"):
        plat = data.split(":", 1)[1]
        bot.answer_callback_query(call.id)
        title_txt = "📱 На телефон" if plat == "mobile" else "💻 Компьютер"
        ikb = types.InlineKeyboardMarkup()
        ikb.row(
            types.InlineKeyboardButton("⚙️ Конфиги", callback_data=f"browse:{plat}:cfg"),
            types.InlineKeyboardButton("🎨 Ресурспаки", callback_data=f"browse:{plat}:rp"),
            types.InlineKeyboardButton("⚔️ Моды", callback_data=f"browse:{plat}:mod"),
        )
        bot.send_message(call.message.chat.id, f"<b>{title_txt}</b> — выбери раздел:", reply_markup=ikb)
        return

    if data.startswith("browse:"):
        _, plat, cat = data.split(":")
        bot.answer_callback_query(call.id)
        p_arg = None if plat == "all" else plat
        c_arg = None if cat == "all" else cat
        items = get_items_filtered(p_arg, c_arg, viewer_user_id=user_id)
        if not items:
            bot.send_message(call.message.chat.id, "В этом разделе пока нет файлов.")
            return
        send_items_feed_with_photos(
            call.message.chat.id,
            items,
            f"📦 <b>{platform_label(plat)} · {category_label(cat) if cat != 'all' else 'Все категории'}</b>",
            f"b_{plat}_{cat}",
            offset=0,
            viewer_user_id=user_id,
        )
        return

    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "⛔ Нет прав доступа", show_alert=True)
        return

    if data == "adm_home":
        bot.answer_callback_query(call.id)
        show_admin_panel(call.message.chat.id, user_id)
        return

    if data == "adm_support":
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "set_support"
        cur_sup = get_support_url() or "не задана"
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"))
        bot.send_message(
            call.message.chat.id,
            "📖 <b>Настройка аккаунта поддержки</b>\n\n"
            f"Текущая ссылка: <code>{escape_html(cur_sup)}</code>\n\n"
            "Отправь <b>@username</b> или ссылку <code>https://t.me/username</code> аккаунта, на который будет перекидывать кнопка «Поддержка»:",
            reply_markup=ikb,
            disable_web_page_preview=True,
        )
        return

    if data.startswith("adm_add:"):
        parts = data.split(":")
        plat = parts[1]
        cat = parts[2]
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "upload_media"
        upload_drafts[user_id] = {"platform": plat, "category": cat}

        plat_name = platform_label(plat)
        cat_name = category_label(cat)
        total_steps = 3 if cat == "rp" else 2
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"))
        bot.send_message(
            call.message.chat.id,
            f"📤 <b>Шаг 1 из {total_steps} — {plat_name} → {cat_name}</b>\n\n"
            "Отправь <b>Фото (скриншот) + Файл</b>:",
            reply_markup=ikb,
        )
        return

    if data.startswith("draft_cat:"):
        cat_name = data.split(":", 1)[1]
        draft = upload_drafts.get(user_id)
        if not draft:
            bot.answer_callback_query(call.id, "Черновик устарел")
            return
        sel = draft.setdefault("selected_cats", [])
        if cat_name in sel:
            sel.remove(cat_name)
        else:
            sel.append(cat_name)
        bot.answer_callback_query(call.id)
        prompt_draft_categories(call.message.chat.id, user_id, message_id=call.message.message_id)
        return

    if data == "draft_cats_done":
        draft = upload_drafts.get(user_id)
        if not draft:
            bot.answer_callback_query(call.id, "Черновик устарел")
            return
        bot.answer_callback_query(call.id)
        prompt_draft_description(call.message.chat.id, user_id, step_num=3, total_steps=3)
        return

    if data == "draft_skip_desc":
        bot.answer_callback_query(call.id)
        finalize_admin_upload_with_description(call.message.chat.id, user_id, "")
        return

    if data == "adm_channels":
        bot.answer_callback_query(call.id)
        channels = get_required_channels()
        ikb = types.InlineKeyboardMarkup()
        lines = ["📢 <b>Обязательная подписка (ОП):</b>\n"]

        if not channels:
            lines.append("<i>Каналы не добавлены.</i>")
        else:
            for ch in channels:
                p_lbl = platform_label(ch.get("platform", "all"))
                lines.append(f"• <b>[{p_lbl}]</b> {escape_html(ch['title'])} (<code>{escape_html(ch['chat_id'])}</code>)")
                ikb.add(
                    types.InlineKeyboardButton(
                        f"❌ Удалить [{p_lbl}]: {ch['title']}",
                        callback_data=f"adm_del_ch:{ch['id']}",
                    )
                )

        ikb.row(
            types.InlineKeyboardButton("📱 + Канал (Телефон)", callback_data="adm_add_ch:mobile"),
            types.InlineKeyboardButton("💻 + Канал (Компьютер)", callback_data="adm_add_ch:pc"),
        )
        ikb.add(types.InlineKeyboardButton("🟩 + Канал (Все версии)", callback_data="adm_add_ch:all"))
        ikb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
        bot.send_message(call.message.chat.id, "\n".join(lines), reply_markup=ikb, disable_web_page_preview=True)
        return

    if data.startswith("adm_add_ch:"):
        plat = data.split(":", 1)[1]
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "add_channel"
        channel_drafts[user_id] = {"platform": plat}
        p_lbl = platform_label(plat)
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_channels"))
        bot.send_message(
            call.message.chat.id,
            f"➕ <b>Канал ОП для раздела: {p_lbl}</b>\n\n"
            "Добавь бота в админы канала и отправь <code>@username</code> канала, "
            "связку <code>-100ID https://t.me/+ссылка</code> или перешли пост из канала:",
            reply_markup=ikb,
        )
        return

    if data.startswith("adm_del_ch:"):
        row_id = int(data.split(":", 1)[1])
        remove_required_channel(row_id)
        bot.answer_callback_query(call.id, "Удалено")
        bot.send_message(call.message.chat.id, "✅ Канал удалён.")
        return

    if data.startswith("adm_edit_title:"):
        item_id = int(data.split(":", 1)[1])
        bot.answer_callback_query(call.id)
        admin_states[user_id] = f"edit_title:{item_id}"
        bot.send_message(call.message.chat.id, "✏️ Введи новое название (поддерживается форматирование и Premium-эмодзи):")
        return

    if data.startswith("adm_edit_desc:"):
        item_id = int(data.split(":", 1)[1])
        bot.answer_callback_query(call.id)
        admin_states[user_id] = f"edit_desc:{item_id}"
        bot.send_message(call.message.chat.id, "📝 Введи новое описание (поддерживаются жирный, курсив, спойлер, цитаты и Premium-эмодзи):")
        return

    if data.startswith("adm_edit_tags:"):
        item_id = int(data.split(":", 1)[1])
        item = get_item_by_id(item_id)
        if item and item.get("category") in ("cfg", "mod"):
            bot.answer_callback_query(call.id, "Для модов и конфигов категории отключены", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        admin_states[user_id] = f"edit_tags:{item_id}"
        bot.send_message(call.message.chat.id, "🏷 Введи категории через запятую (<code>FPS Boost, Anarchy, Survival, PvP, Vanilla+, Event</code>):")
        return

    if data.startswith("adm_del:"):
        item_id = int(data.split(":", 1)[1])
        delete_item_by_id(item_id)
        bot.answer_callback_query(call.id, "Удалено")
        bot.send_message(call.message.chat.id, "✅ Файл удалён.")
        return

    if data.startswith("adm_list:"):
        bot.answer_callback_query(call.id)
        items = get_items_filtered(None, None)
        if not items:
            bot.send_message(call.message.chat.id, "Сундук файлов пуст.")
            return

        ikb = types.InlineKeyboardMarkup()
        for it in items[:20]:
            p_ico = "📱" if it.get("platform") == "mobile" else "💻"
            clean_t = strip_html_tags(it["title"])
            ikb.row(
                types.InlineKeyboardButton(f"📝 {p_ico} {clean_t}", callback_data=f"adm_edit_desc:{it['id']}"),
                types.InlineKeyboardButton("🗑", callback_data=f"adm_del:{it['id']}"),
            )
        ikb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
        bot.send_message(call.message.chat.id, "📦 <b>Управление файлами:</b>", reply_markup=ikb)
        return

    if data == "adm_admins":
        bot.answer_callback_query(call.id)
        admins = get_admins_list()
        lines = ["👥 <b>Администраторы:</b>\n"]
        ikb = types.InlineKeyboardMarkup()
        for a in admins:
            role_tag = "Главный" if a["role"] == "superadmin" else "Админ"
            uname = f" (@{a['username']})" if a.get("username") else ""
            fname = escape_html(a.get("first_name") or "Игрок")
            lines.append(f"• <b>{fname}</b>{uname} — <code>{a['user_id']}</code> [{role_tag}]")
            if a["role"] != "superadmin":
                ikb.add(types.InlineKeyboardButton(f"❌ Снять: {a['user_id']}", callback_data=f"adm_rem_admin:{a['user_id']}"))

        ikb.add(types.InlineKeyboardButton("➕ Выдать админку", callback_data="adm_grant_admin"))
        ikb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
        bot.send_message(call.message.chat.id, "\n".join(lines), reply_markup=ikb)
        return

    if data == "adm_grant_admin":
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "grant_admin"
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_admins"))
        bot.send_message(
            call.message.chat.id,
            "➕ Отправь <b>@username</b> игрока, его числовой ID или перешли его сообщение сюда:",
            reply_markup=ikb,
        )
        return

    if data.startswith("adm_rem_admin:"):
        target_id = int(data.split(":", 1)[1])
        if remove_admin_user(target_id):
            bot.answer_callback_query(call.id, "Снято")
            bot.send_message(call.message.chat.id, f"✅ Права сняты с <code>{target_id}</code>.")
        else:
            bot.answer_callback_query(call.id, "Нельзя снять Главного Админа", show_alert=True)
        return

    if data == "adm_stats":
        bot.answer_callback_query(call.id)
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) AS cnt FROM users")
        users_cnt = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM items")
        packs_cnt = cur.fetchone()["cnt"]
        cur.execute("SELECT COALESCE(SUM(downloads), 0) AS s FROM items")
        dl_cnt = cur.fetchone()["s"]
        cur.execute("SELECT COUNT(*) AS cnt FROM ratings")
        ratings_cnt = cur.fetchone()["cnt"]
        conn.close()

        bot.send_message(
            call.message.chat.id,
            "📊 <b>Статистика xtys:</b>\n\n"
            f"• Пользователей в боте: <b>{users_cnt}</b>\n"
            f"• Файлов в каталоге: <b>{packs_cnt}</b>\n"
            f"• Скачиваний: <b>{dl_cnt}</b>\n"
            f"• Оценок (★): <b>{ratings_cnt}</b>",
        )
        return

    if data == "adm_broadcast":
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "broadcast_wait"
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"))
        bot.send_message(
            call.message.chat.id,
            "📨 Отправь текст или фото с подписью для рассылки (поддерживается всё форматирование Telegram и Premium-эмодзи):",
            reply_markup=ikb,
        )
        return

    if data == "adm_bc_send":
        draft = broadcast_drafts.pop(user_id, None)
        admin_states.pop(user_id, None)
        if not draft:
            return
        bot.answer_callback_query(call.id, "Отправляю...")
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM users")
        all_users = [r["user_id"] for r in cur.fetchall()]
        conn.close()

        sent, failed = 0, 0
        for uid in all_users:
            try:
                if draft.get("photo_file_id"):
                    bot.send_photo(uid, draft["photo_file_id"], caption=draft.get("text") or "")
                else:
                    bot.send_message(uid, draft.get("text") or "")
                sent += 1
            except Exception:
                failed += 1
            time.sleep(0.05)

        bot.send_message(call.message.chat.id, f"✅ Доставлено: <b>{sent}</b>, ошибок: <b>{failed}</b>.")
        return


# ==========================================
#   ОБРАБОТЧИК ТЕКСТОВЫХ СООБЩЕНИЙ
# ==========================================
@bot.message_handler(content_types=["text"])
def on_text(message):
    register_user(message.from_user)
    user_id = message.from_user.id
    chat_id = message.chat.id
    text = (message.text or "").strip()
    html_text = message_to_html(message, is_caption=False).strip()
    state = admin_states.get(user_id)

    if is_admin(user_id) and state:
        if state == "set_support":
            clean = text.strip()
            if clean.lower() in ("off", "удалить", "none"):
                set_setting("support_url", "")
                admin_states.pop(user_id, None)
                bot.send_message(chat_id, "✅ Ссылка на поддержку сброшена.")
                return
            if clean.startswith("@"):
                clean = f"https://t.me/{clean.lstrip('@')}"
            elif not clean.startswith("http") and not clean.startswith("tg://"):
                clean = f"https://t.me/{clean.lstrip('@')}"
            set_setting("support_url", clean)
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, f"✅ Аккаунт поддержки обновлён: <code>{escape_html(clean)}</code>")
            return

        if state == "upload_enter_desc":
            finalize_admin_upload_with_description(chat_id, user_id, html_text)
            return

        if state == "add_channel":
            ch_plat = (channel_drafts.get(user_id) or {}).get("platform", "all")
            chat_ref = None
            invite_url = ""
            ch_title = ""

            if message.forward_from_chat and message.forward_from_chat.type == "channel":
                fchat = message.forward_from_chat
                chat_ref = str(fchat.id)
                ch_title = fchat.title or "Канал"
                if fchat.username:
                    invite_url = f"https://t.me/{fchat.username}"
                else:
                    try:
                        invite_url = bot.export_chat_invite_link(fchat.id)
                    except Exception:
                        bot.send_message(
                            chat_id,
                            f"⚠️ Для закрытого канала укажи ID и ссылку:\n<code>{fchat.id} https://t.me/+ссылка</code>",
                        )
                        return
            else:
                parts = text.split()
                if not parts:
                    return
                raw_target = parts[0]
                if raw_target.startswith("https://t.me/"):
                    uname = raw_target.split("https://t.me/")[-1].strip("/")
                    if not uname.startswith("+"):
                        raw_target = "@" + uname

                chat_ref = raw_target
                if len(parts) >= 2 and parts[1].startswith("http"):
                    invite_url = parts[1]
                elif str(chat_ref).startswith("@"):
                    invite_url = f"https://t.me/{str(chat_ref).lstrip('@')}"

                try:
                    info = bot.get_chat(int(chat_ref) if str(chat_ref).lstrip("-").isdigit() else chat_ref)
                    ch_title = info.title or str(chat_ref)
                    if not invite_url:
                        if info.username:
                            invite_url = f"https://t.me/{info.username}"
                        else:
                            invite_url = bot.export_chat_invite_link(info.id)
                except Exception as e:
                    if not invite_url:
                        bot.send_message(
                            chat_id,
                            f"⚠️ Не удалось получить канал ({e}). Добавь бота в админы канала и отправь <code>@username</code>.",
                        )
                        return
                    ch_title = str(chat_ref)

            add_required_channel(ch_plat, chat_ref, ch_title, invite_url)
            admin_states.pop(user_id, None)
            channel_drafts.pop(user_id, None)
            bot.send_message(
                chat_id,
                f"✅ Канал <b>{escape_html(ch_title)}</b> добавлен в ОП ({platform_label(ch_plat)}).",
            )
            return

        if state == "grant_admin":
            target_id = None
            if message.forward_from:
                target_id = message.forward_from.id
            elif text.isdigit():
                target_id = int(text)
            elif text.startswith("@"):
                found = find_user_by_username(text)
                if found:
                    target_id = found["user_id"]
                else:
                    bot.send_message(chat_id, "⚠️ Игрок ещё не запускал бота. Попроси его нажать /start.")
                    return

            if not target_id:
                bot.send_message(chat_id, "⚠️ Отправь @username, ID или перешли сообщение от игрока.")
                return

            add_admin_user(target_id, added_by=user_id)
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, f"✅ Игрок <code>{target_id}</code> назначен администратором.")
            try:
                bot.send_message(
                    target_id,
                    "👑 Тебе выданы права администратора в <b>xtys</b> (/admin).",
                    reply_markup=get_user_reply_kb(target_id),
                )
            except Exception:
                pass
            return

        if state.startswith("edit_title:"):
            item_id = int(state.split(":", 1)[1])
            new_title_html = html_text[:300]
            conn = get_db()
            conn.execute("UPDATE items SET title = ? WHERE id = ?", (new_title_html, item_id))
            conn.commit()
            conn.close()
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, f"✅ Название обновлено: <b>{new_title_html}</b>")
            return

        if state.startswith("edit_desc:"):
            item_id = int(state.split(":", 1)[1])
            conn = get_db()
            conn.execute("UPDATE items SET description = ? WHERE id = ?", (html_text[:1500], item_id))
            conn.commit()
            conn.close()
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, "✅ Описание обновлено.")
            return

        if state.startswith("edit_tags:"):
            item_id = int(state.split(":", 1)[1])
            conn = get_db()
            conn.execute("UPDATE items SET tags = ? WHERE id = ?", (text[:120], item_id))
            conn.commit()
            conn.close()
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, "✅ Категории обновлены.")
            return

        if state == "broadcast_wait":
            broadcast_drafts[user_id] = {"text": html_text}
            ikb = types.InlineKeyboardMarkup()
            ikb.row(
                types.InlineKeyboardButton("✅ Отправить", callback_data="adm_bc_send"),
                types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
            )
            bot.send_message(chat_id, f"Отправить рассылку?\n\n{html_text}", reply_markup=ikb)
            return

    # --- КНОПКИ ПОЛЬЗОВАТЕЛЬСКОГО МЕНЮ ---
    if text == "👑 Админ-панель":
        show_admin_panel(chat_id, user_id)
        return

    if text == "📖 Поддержка":
        send_support_message(chat_id)
        return

    if text in ("📱 На телефон", "💻 Компьютер"):
        plat = "mobile" if "телефон" in text else "pc"
        ikb = types.InlineKeyboardMarkup()
        ikb.row(
            types.InlineKeyboardButton("⚙️ Конфиги", callback_data=f"browse:{plat}:cfg"),
            types.InlineKeyboardButton("🎨 Ресурспаки", callback_data=f"browse:{plat}:rp"),
            types.InlineKeyboardButton("⚔️ Моды", callback_data=f"browse:{plat}:mod"),
        )
        bot.send_message(chat_id, f"<b>{text}</b> — выбери раздел:", reply_markup=ikb)
        return

    q = text.lower()
    if len(q) >= 1 and not text.startswith("/"):
        all_items = get_items_filtered(None, None, viewer_user_id=user_id)
        matched = [
            it for it in all_items
            if q in f"{strip_html_tags(it['title'])} {it['file_name']} {strip_html_tags(it['description'])} {it['tags']} {it.get('author_name', '')}".lower()
        ]
        if matched:
            send_items_feed_with_photos(
                chat_id,
                matched,
                f"🔍 <b>Найдено по запросу «{escape_html(text)}»:</b>",
                f"q_{q[:32]}",
                offset=0,
                viewer_user_id=user_id,
            )
            return
        else:
            bot.send_message(
                chat_id,
                f"🔍 По запросу <b>«{escape_html(text)}»</b> ничего не найдено.\n"
                "Попробуй другое слово (например, <code>FPS</code>, <code>PvP</code>, <code>Anarchy</code>) или выбери платформу в меню (<b>📱 На телефон</b> / <b>💻 Компьютер</b>).",
            )
            return

    send_platform_prompt(chat_id)


# ==========================================
#   ТОЧКА ВХОДА
# ==========================================
def main():
    init_db()
    me = establish_telegram_connection()
    global BOT_USERNAME
    BOT_USERNAME = me.username or ""

    try:
        bot.remove_webhook()
    except Exception:
        pass

    reset_menu_button_to_commands()

    try:
        bot.set_my_commands([
            types.BotCommand("start", "Главное меню"),
            types.BotCommand("admin", "👑 Админ-панель (/admin)"),
        ])
    except Exception:
        pass

    print("==================================================")
    print(f"  [OK] Бот xtys (@{me.username}) запущен!")
    print("==================================================")

    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=25)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            err_text = str(e)
            if "409" in err_text or "Conflict" in err_text:
                print("\n[ОШИБКА] Этот бот уже запущен в другом окне!")
                break
            time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nБот остановлен.")
    except Exception:
        traceback.print_exc()
    finally:
        input("\nНажмите Enter, чтобы закрыть окно...")
