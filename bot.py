import asyncio
from datetime import datetime
import html
import io
import json
import logging
import os
import re
import sqlite3

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    LinkPreviewOptions,
    MenuButtonCommands,
    Message,
    ReplyKeyboardMarkup,
)
from aiohttp import web

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("zoro404_bot")

# IMPORTANT: Set BOT_TOKEN in your hosting environment. Never hard-code a real token.
BOT_TOKEN = "PASTE_YOUR_BOT_TOKEN_HERE"  # এখানে নিজের আসল BotFather token বসান
ADMIN_ID = int(os.getenv("ADMIN_ID", "8524854849"))
SUPPORT_HANDLE = os.getenv("SUPPORT_HANDLE", "@ZORO_BROTHER").strip()
WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "01778878676").strip()
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/SORDAR100").strip()
PAYMENT_PROOF_CHANNEL_URL = os.getenv("PAYMENT_PROOF_CHANNEL_URL", CHANNEL_URL).strip() or CHANNEL_URL
DB_PATH = os.getenv("DB_PATH", "store_v9.db").strip()
PORT = int(os.getenv("PORT", "8080"))

NO_PREVIEW = LinkPreviewOptions(is_disabled=True)
DEFAULT_BKASH = "01862849299"
DEFAULT_NAGAD = "01778879676"

CATEGORY_LABELS = {
    "NON_ROOT": "📱 NON ROOT PANELS",
    "ROOT": "🛡 ROOT",
    "IOS": "🍏 IOS PANELS",
    "PC": "💻 PC PANELS",
    "ALL": "📦 OTHER / ALL",
}

# Kept as the initial catalogue for a brand-new database only.
DEFAULT_CATALOG_SEED = [
    ("LUNOX AIMKILL - PC", "PC", [("1 DAY", 95, 50, ""), ("7 DAYS", 320, 50, ""), ("15 DAYS", 500, 50, ""), ("30 DAYS", 690, 50, "Best Value")]),
    ("BR MODS - PC", "PC", [("1 DAY", 95, 50, ""), ("10 DAYS", 365, 50, ""), ("30 DAYS", 640, 50, "Best Value")]),
    ("GBOX / ESING - IOS", "IOS", [("365 DAYS", 600, 50, "Best Value")]),
    ("FLUORITE FF - IOS", "IOS", [("1 DAY", 290, 50, ""), ("7 DAYS", 760, 50, ""), ("30 DAYS", 1420, 50, "Best Value")]),
    ("FLUORITE MAGIC - IOS", "IOS", [("1 DAY", 190, 50, ""), ("7 DAYS", 710, 50, ""), ("30 DAYS", 1420, 50, "Best Value")]),
    ("FLASH - IOS", "IOS", [("1 DAY", 145, 50, ""), ("7 DAYS", 470, 50, ""), ("30 DAYS", 1320, 50, "Best Value")]),
    ("MIGUL PRO AIMKILL", "IOS", [("1 DAY", 80, 50, ""), ("7 DAYS", 235, 50, ""), ("31 DAYS", 470, 50, "Best Value")]),
    ("HEX BLADE - ROOT", "ROOT", [("1 DAY", 65, 50, ""), ("3 DAYS", 170, 50, ""), ("7 DAYS", 300, 50, ""), ("15 DAYS", 500, 50, ""), ("30 DAYS", 790, 50, "Best Value")]),
    ("SPIDER PANEL - ROOT", "ROOT", [("1 DAY", 35, 50, ""), ("7 DAYS", 165, 50, ""), ("15 DAYS", 320, 50, ""), ("30 DAYS", 500, 50, "Best Value")]),
    ("TITAN MODS - ROOT", "ROOT", [("1 DAY", 35, 50, ""), ("7 DAYS", 185, 50, ""), ("15 DAYS", 350, 50, ""), ("30 DAYS", 520, 50, "Best Value")]),
    ("ZYTRON PRO - ROOT", "ROOT", [("1 DAY", 65, 50, ""), ("7 DAYS", 280, 50, ""), ("15 DAYS", 460, 50, ""), ("30 DAYS", 640, 50, "Best Value")]),
    ("HIJI DIDI ROOT", "ROOT", [("1 DAY", 65, 50, ""), ("7 DAYS", 65, 50, "")]),
    ("DELTA MODZ", "ROOT", [("1 DAY", 45, 50, ""), ("7 DAYS", 190, 50, ""), ("15 DAYS", 330, 50, ""), ("30 DAYS", 460, 50, "Best Value")]),
    ("PRIME MOD-NON ROOT", "NON_ROOT", [("1 DAY", 40, 0, ""), ("3 DAYS", 125, 50, ""), ("7 DAYS", 255, 50, ""), ("10 DAYS", 255, 50, "Best Value")]),
    ("BR MOD APK MOD", "NON_ROOT", [("1 DAY", 25, 50, ""), ("10 DAYS", 240, 50, ""), ("30 DAYS", 400, 50, "Best Value")]),
    ("PHANTOM ANDROID-IOS", "NON_ROOT", [("1 HOUR", 20, 0, ""), ("3 HOURS", 40, 0, ""), ("6 HOURS", 70, 0, ""), ("1 DAY", 80, 50, ""), ("12 HOURS", 155, 50, ""), ("3 DAYS", 290, 50, ""), ("7 DAYS", 440, 0, ""), ("30 DAYS", 995, 50, "Best Value")]),
    ("MYTH PANEL ANDROID & IOS", "NON_ROOT", [("1 HOUR", 15, 0, ""), ("3 HOURS", 25, 0, ""), ("6 HOURS", 35, 0, ""), ("12 HOURS", 90, 50, ""), ("24 HOURS", 115, 50, ""), ("3 DAYS", 165, 50, ""), ("7 DAYS", 290, 50, ""), ("15 DAYS", 405, 50, ""), ("30 DAYS", 405, 50, "Best Value")]),
    ("HG CHEATS APK", "NON_ROOT", [("1 DAY", 55, 0, ""), ("7 DAYS", 140, 0, ""), ("10 DAYS", 200, 0, ""), ("30 DAYS", 280, 0, "Best Value")]),
]

admin_states: dict[int, dict] = {}
user_states: dict[int, dict] = {}
bot = Bot(token=BOT_TOKEN) if BOT_TOKEN else None
dp = Dispatcher()


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_conn():
    db_dir = os.path.dirname(os.path.abspath(DB_PATH))
    os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=15000")
    return conn


def build_tg_support_url(handle):
    clean = re.sub(r"^https?://t\.me/", "", (handle or "").strip(), flags=re.I)
    return f"https://t.me/{clean.lstrip('@').strip() or 'ZORO_BROTHER'}"


def build_wa_url(number):
    digits = re.sub(r"\D", "", number or "")
    if digits.startswith("0"):
        digits = "88" + digits
    return f"https://wa.me/{digits}" if digits else "https://wa.me/"


def support_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Telegram Support", url=build_tg_support_url(SUPPORT_HANDLE))],
        [InlineKeyboardButton(text="📱 WhatsApp Support", url=build_wa_url(WHATSAPP_NUMBER))],
        [InlineKeyboardButton(text="JOIN UPDATE CHANNEL 🗣️", url=CHANNEL_URL)],
    ])


def back_to_admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")]
    ])


def canon_duration(value):
    s = re.sub(r"\s+", " ", (value or "").strip())
    m = re.fullmatch(r"(\d+)\s*(hours?|hrs?|ঘণ্টা|ঘন্টা|h)", s, flags=re.I)
    if m:
        n = int(m.group(1))
        return f"{n} HOUR" if n == 1 else f"{n} HOURS"
    m = re.fullmatch(r"(\d+)\s*(days?|দিন|d)", s, flags=re.I)
    if m:
        n = int(m.group(1))
        return f"{n} DAY" if n == 1 else f"{n} DAYS"
    return s.upper()


def parse_clean_price(raw):
    try:
        return float(re.sub(r"[^\d.]", "", (raw or "").strip()) or "0")
    except ValueError:
        return 0.0


def round_to_zero(amount):
    return float(max(10, round(float(amount) / 10) * 10)) if amount > 0 else 0.0


def get_payment_numbers():
    with get_conn() as conn:
        row = conn.execute("SELECT bkash,nagad FROM payment_settings WHERE id=1").fetchone()
    return ((row["bkash"] or DEFAULT_BKASH).strip(), (row["nagad"] or DEFAULT_NAGAD).strip()) if row else (DEFAULT_BKASH, DEFAULT_NAGAD)


def update_payment_number(method, number):
    col = "bkash" if method == "bkash" else "nagad"
    with get_conn() as conn:
        conn.execute(f"UPDATE payment_settings SET {col}=? WHERE id=1", (number,))
        conn.commit()


def build_bd_payment_block(amount):
    bkash, nagad = get_payment_numbers()
    proof = f'<a href="{html.escape(PAYMENT_PROOF_CHANNEL_URL)}">Click Here👈</a>'
    return (
        f"🇧🇩<b>𝗕𝗗 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗠𝗘𝗧𝗛𝗢𝗗</b> 💰\n"
        f"💵 <b>Amount:</b> <b>৳{amount:.0f}</b>\n\n"
        f"👉 <b>𝗕𝗞𝗮𝘀𝗵 :</b> <code>{html.escape(bkash)}</code> 👈\n"
        f"👉 <b>𝗡𝗮𝗴𝗮𝗱 :</b> <code>{html.escape(nagad)}</code>👈\n\n"
        f"✅<b>PAYMENT PROOF CHANNEL</b>\n{proof}\n\n"
        "Send money allow⚠️\nSend Screenshot After Payment ⚠️"
    )


def split_text_chunks(text, limit=3500):
    chunks, buf, size = [], [], 0
    for line in (text or "").splitlines():
        extra = len(line) + (1 if buf else 0)
        if buf and size + extra > limit:
            chunks.append("\n".join(buf))
            buf, size = [line], len(line)
        else:
            buf.append(line)
            size += extra
    if buf:
        chunks.append("\n".join(buf))
    return chunks or [""]


def build_catalog_seed_text():
    with get_conn() as conn:
        products = conn.execute("SELECT id,name,category FROM products ORDER BY id").fetchall()
        lines, total_plans = ["DEFAULT_CATALOG_SEED = ["], 0
        for product in products:
            plans = conn.execute("SELECT duration,price,stock,bonus FROM plans WHERE product_id=? ORDER BY id", (product["id"],)).fetchall()
            total_plans += len(plans)
            lines += ["    (", f"        {product['name']!r},", f"        {(product['category'] or 'ALL')!r},", "        ["]
            for plan in plans:
                lines.append(f"            ({plan['duration']!r}, {int(round(plan['price']))}, {int(plan['stock'] or 0)}, {(plan['bonus'] or '')!r}),")
            lines += ["        ],", "    ),"]
        lines.append("]")
    return "\n".join(lines), len(products), total_plans


def seed_default_catalog(force=False):
    with get_conn() as conn:
        existing = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if existing and not force:
            return
        for name, category, plans in DEFAULT_CATALOG_SEED:
            row = conn.execute("SELECT id FROM products WHERE UPPER(name)=UPPER(?)", (name,)).fetchone()
            if row:
                pid = row["id"]
                conn.execute("UPDATE products SET category=? WHERE id=?", (category, pid))
            else:
                cur = conn.execute("INSERT INTO products(name,category) VALUES(?,?)", (name, category))
                pid = cur.lastrowid
            for duration, price, stock, bonus in plans:
                old = conn.execute("SELECT id FROM plans WHERE product_id=? AND duration=?", (pid, duration)).fetchone()
                if old:
                    conn.execute("UPDATE plans SET price=?,stock=?,bonus=? WHERE id=?", (price, stock, bonus, old["id"]))
                else:
                    conn.execute("INSERT INTO plans(product_id,duration,price,stock,bonus) VALUES(?,?,?,?,?)", (pid, duration, price, stock, bonus))
        conn.commit()


def init_db():
    with get_conn() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY, full_name TEXT DEFAULT '', username TEXT DEFAULT '',
            lang TEXT DEFAULT 'bn', total_spent REAL DEFAULT 0, joined_at TEXT DEFAULT '')""")
        conn.execute("CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,category TEXT DEFAULT 'ALL')")
        conn.execute("""CREATE TABLE IF NOT EXISTS plans(
            id INTEGER PRIMARY KEY AUTOINCREMENT,product_id INTEGER NOT NULL,duration TEXT NOT NULL,
            price REAL NOT NULL,stock INTEGER DEFAULT 50,bonus TEXT DEFAULT '')""")
        conn.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,plan_id INTEGER NOT NULL,
            trx_id TEXT DEFAULT '',proof_photo_id TEXT DEFAULT '',delivered_key TEXT DEFAULT '',
            final_amount REAL DEFAULT 0,status TEXT DEFAULT 'pending_payment',created_at TEXT DEFAULT '')""")
        conn.execute("CREATE TABLE IF NOT EXISTS payment_settings(id INTEGER PRIMARY KEY CHECK(id=1),bkash TEXT DEFAULT '',nagad TEXT DEFAULT '')")
        conn.execute("CREATE TABLE IF NOT EXISTS resellers(user_id INTEGER PRIMARY KEY, added_at TEXT DEFAULT '')")
        conn.execute("CREATE TABLE IF NOT EXISTS reseller_prices(user_id INTEGER NOT NULL, plan_id INTEGER NOT NULL, price REAL NOT NULL, PRIMARY KEY(user_id,plan_id), FOREIGN KEY(user_id) REFERENCES resellers(user_id) ON DELETE CASCADE)")
        conn.execute("INSERT OR IGNORE INTO payment_settings(id,bkash,nagad) VALUES(1,?,?)", (DEFAULT_BKASH, DEFAULT_NAGAD))
        conn.commit()
    seed_default_catalog(False)


def export_full_backup_payload():
    with get_conn() as conn:
        tables, counts = {}, {}
        for table, order_col in [("users", "user_id"), ("products", "id"), ("plans", "id"), ("orders", "id")]:
            rows = [dict(r) for r in conn.execute(f"SELECT * FROM {table} ORDER BY {order_col}")]
            tables[table], counts[table] = rows, len(rows)
        payment = conn.execute("SELECT * FROM payment_settings WHERE id=1").fetchone()
        tables["payment_settings"] = [dict(payment)] if payment else []
        tables["resellers"] = [dict(r) for r in conn.execute("SELECT * FROM resellers ORDER BY user_id")]
        tables["reseller_prices"] = [dict(r) for r in conn.execute("SELECT * FROM reseller_prices ORDER BY user_id,plan_id")]
    return {"version": "zoro404_backup_v18", "exported_at": now_str(), "counts": counts, "tables": tables}


def import_full_backup_payload(payload):
    tables = payload["tables"]
    restored = {"users": 0, "products": 0, "plans": 0, "orders": 0}
    with get_conn() as conn:
        try:
            conn.execute("BEGIN IMMEDIATE")
            for table in ("reseller_prices", "resellers", "orders", "plans", "products", "users"):
                conn.execute(f"DELETE FROM {table}")
            for p in tables.get("products", []):
                conn.execute("INSERT INTO products(id,name,category) VALUES(?,?,?)", (int(p["id"]), p["name"], p.get("category") or "ALL"))
                restored["products"] += 1
            for p in tables.get("plans", []):
                conn.execute("INSERT INTO plans(id,product_id,duration,price,stock,bonus) VALUES(?,?,?,?,?,?)", (int(p["id"]), int(p["product_id"]), p["duration"], float(p["price"]), int(p.get("stock") or 0), p.get("bonus") or ""))
                restored["plans"] += 1
            for u in tables.get("users", []):
                conn.execute("INSERT INTO users(user_id,full_name,username,lang,total_spent,joined_at) VALUES(?,?,?,?,?,?)", (int(u["user_id"]), u.get("full_name") or "", u.get("username") or "", u.get("lang") or "bn", float(u.get("total_spent") or 0), u.get("joined_at") or now_str()))
                restored["users"] += 1
            for o in tables.get("orders", []):
                conn.execute("INSERT INTO orders(id,user_id,plan_id,trx_id,proof_photo_id,delivered_key,final_amount,status,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (int(o["id"]), int(o["user_id"]), int(o["plan_id"]), o.get("trx_id") or "", o.get("proof_photo_id") or "", o.get("delivered_key") or "", float(o.get("final_amount") or 0), o.get("status") or "pending", o.get("created_at") or now_str()))
                restored["orders"] += 1
            for r in tables.get("resellers", []):
                conn.execute("INSERT INTO resellers(user_id,added_at) VALUES(?,?)", (int(r["user_id"]), r.get("added_at") or now_str()))
            for r in tables.get("reseller_prices", []):
                conn.execute("INSERT INTO reseller_prices(user_id,plan_id,price) VALUES(?,?,?)", (int(r["user_id"]), int(r["plan_id"]), float(r["price"])))
            pay = tables.get("payment_settings", [])
            if pay:
                p = pay[0]
                conn.execute("""INSERT INTO payment_settings(id,bkash,nagad) VALUES(1,?,?)
                    ON CONFLICT(id) DO UPDATE SET bkash=excluded.bkash,nagad=excluded.nagad""",
                    ((p.get("bkash") or DEFAULT_BKASH).strip(), (p.get("nagad") or DEFAULT_NAGAD).strip()))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return restored


async def send_backup_file_to_admin(chat_id, title_prefix="BACKUP"):
    if not bot:
        return
    raw = json.dumps(export_full_backup_payload(), ensure_ascii=False, indent=2).encode()
    filename = f"zoro404_backup_{datetime.now():%Y%m%d_%H%M%S}.json"
    await bot.send_document(chat_id, BufferedInputFile(raw, filename), caption=f"💾 <b>{html.escape(title_prefix)}</b>", parse_mode="HTML", reply_markup=back_to_admin_kb())


def register_or_update_user(message):
    user = message.from_user
    uid, full_name = user.id, user.full_name or "User"
    username = f"@{user.username}" if user.username else "N/A"
    joined = now_str()
    with get_conn() as conn:
        row = conn.execute("SELECT lang,total_spent FROM users WHERE user_id=?", (uid,)).fetchone()
        is_new = row is None
        if is_new:
            lang, spent = "bn", 0.0
            conn.execute("INSERT INTO users(user_id,full_name,username,lang,joined_at) VALUES(?,?,?,'bn',?)", (uid, full_name, username, joined))
        else:
            lang, spent = row["lang"] or "bn", float(row["total_spent"] or 0)
            conn.execute("UPDATE users SET full_name=?,username=? WHERE user_id=?", (full_name, username, uid))
        total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        conn.commit()
    return is_new, lang, spent, total, full_name, username, joined


def main_menu(uid, lang):
    rows = (
        [[KeyboardButton(text="🛒 Buy Keys"), KeyboardButton(text="📦 My Orders")],
         [KeyboardButton(text="🌐 Change Language"), KeyboardButton(text="📞 Support")]]
        if lang == "en" else
        [[KeyboardButton(text="🛒 পাসওয়ার্ড কিনুন"), KeyboardButton(text="📦 আমার অর্ডার")],
         [KeyboardButton(text="🌐 ভাষা পরিবর্তন"), KeyboardButton(text="📞 সাপোর্ট")]]
    )
    if uid == ADMIN_ID:
        rows.append([KeyboardButton(text="🛠 Admin Panel")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def admin_panel_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚡ Quick / Bulk Add", callback_data="adm_quickadd")],
        [InlineKeyboardButton(text="🌱 Re-Seed Default", callback_data="adm_reseed"), InlineKeyboardButton(text="✏️ Edit Price", callback_data="adm_editplan")],
        [InlineKeyboardButton(text="⏱ Add Plan", callback_data="adm_addplan"), InlineKeyboardButton(text="🗑 Del Item", callback_data="adm_delmenu")],
        [InlineKeyboardButton(text="🤝 Reseller Program", callback_data="adm_resellers")],
        [InlineKeyboardButton(text="📋 Pending Orders", callback_data="adm_orders"), InlineKeyboardButton(text="💳 Payment Nos", callback_data="adm_paynums")],
        [InlineKeyboardButton(text="📊 Sales Report", callback_data="adm_report"), InlineKeyboardButton(text="📢 Broadcast", callback_data="adm_broadcast")],
        [InlineKeyboardButton(text="💾 Backup", callback_data="adm_backup"), InlineKeyboardButton(text="♻️ Restore JSON", callback_data="adm_restore")],
        [InlineKeyboardButton(text="💥 Reset All", callback_data="adm_resetall"), InlineKeyboardButton(text="📋 Export Seed", callback_data="adm_export_seed")],
    ])


def build_category_kb(categories):
    rows, seen = [], set()
    for key in ["ROOT", "NON_ROOT", "IOS", "PC", "ALL"] + list(categories):
        key = (key or "ALL").strip().upper()
        if key in seen or key not in categories:
            continue
        seen.add(key)
        rows.append([InlineKeyboardButton(text=CATEGORY_LABELS.get(key, f"📂 {key.replace('_',' ')}"), callback_data=f"cat_{key}")])
    if not rows:
        rows = [[InlineKeyboardButton(text="📦 ALL PRODUCTS", callback_data="cat_ALL")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def get_categories():
    with get_conn() as conn:
        cats = [r[0] for r in conn.execute("SELECT DISTINCT UPPER(COALESCE(category,'ALL')) FROM products ORDER BY category")]
    return cats or ["ALL"]


def is_reseller(uid):
    with get_conn() as conn:
        return conn.execute("SELECT 1 FROM resellers WHERE user_id=?", (uid,)).fetchone() is not None


def get_user_plan_price(uid, plan_id, base_price):
    with get_conn() as conn:
        row = conn.execute("SELECT price FROM reseller_prices WHERE user_id=? AND plan_id=?", (uid, plan_id)).fetchone()
    return float(row["price"]) if row else float(base_price)


def reseller_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Add Reseller by ID", callback_data="res_add")],
        [InlineKeyboardButton(text="💰 Set Reseller Price", callback_data="res_setprice")],
        [InlineKeyboardButton(text="📋 Bulk Price Update (One Reseller)", callback_data="res_bulkprice")],
        [InlineKeyboardButton(text="🌐 ALL Resellers Price Update", callback_data="res_allbulkprice")],
        [InlineKeyboardButton(text="➖ Remove Reseller", callback_data="res_remove")],
        [InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")],
    ])


def order_approve_kb(oid):
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔑 Approve & Send Key", callback_data=f"reqapp_{oid}"),
        InlineKeyboardButton(text="❌ Reject", callback_data=f"rej_{oid}"),
    ]])


def parse_bulk_products(raw):
    """Format: PRODUCT: name / CATEGORY: ROOT / 1 DAY = 50 / 7 DAYS = 150.
    Separate products with a blank line or another PRODUCT: line.
    """
    blocks = re.split(r"(?im)(?=^\s*PRODUCT\s*:)", raw.strip())
    parsed = []
    errors = []
    for block_no, block in enumerate(blocks, 1):
        if not block.strip():
            continue
        name, category, plans = "", "ALL", []
        for line_no, line in enumerate(block.splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if re.match(r"^PRODUCT\s*:", line, re.I):
                name = line.split(":", 1)[1].strip()
            elif re.match(r"^CATEGORY\s*:", line, re.I):
                category = line.split(":", 1)[1].strip().upper().replace(" ", "_")
            elif "=" in line:
                duration, price_text = line.split("=", 1)
                price = parse_clean_price(price_text)
                duration = canon_duration(duration)
                if not duration or price <= 0:
                    errors.append(f"Block {block_no}, line {line_no}: invalid plan '{line}'")
                else:
                    plans.append((duration, round_to_zero(price), 50, ""))
            else:
                errors.append(f"Block {block_no}, line {line_no}: unrecognized line '{line}'")
        if not name:
            errors.append(f"Block {block_no}: PRODUCT name is missing")
        if not plans:
            errors.append(f"Block {block_no}: at least one valid plan is required")
        if name and plans:
            parsed.append((name[:100], category[:40] or "ALL", plans))
    return parsed, errors


def parse_reseller_price_sheet(raw):
    """Parse PRODUCT/CATEGORY/Duration=price blocks for reseller-only prices."""
    blocks = re.split(r"(?im)(?=^\s*PRODUCT\s*:)", (raw or "").strip())
    parsed, errors = [], []
    for block_no, block in enumerate(blocks, 1):
        if not block.strip():
            continue
        name, category, plans = "", "", []
        for line_no, raw_line in enumerate(block.splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if re.match(r"^PRODUCT\s*:", line, re.I):
                name = line.split(":", 1)[1].strip()
            elif re.match(r"^CATEGORY\s*:", line, re.I):
                category = line.split(":", 1)[1].strip().upper().replace(" ", "_")
            elif "=" in line:
                duration_text, price_text = line.split("=", 1)
                duration = canon_duration(duration_text)
                price = parse_clean_price(price_text)
                if not duration or price <= 0:
                    errors.append(f"Block {block_no}, line {line_no}: invalid duration/price")
                else:
                    plans.append((duration, price))
            else:
                errors.append(f"Block {block_no}, line {line_no}: unrecognized line")
        if not name:
            errors.append(f"Block {block_no}: PRODUCT name missing")
        if not plans:
            errors.append(f"Block {block_no}: no valid prices")
        if name and plans:
            parsed.append((name[:100], category, plans))
    return parsed, errors


def save_reseller_price_sheet(reseller_id, products):
    updated, missing_products, missing_plans = 0, [], []
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM resellers WHERE user_id=?", (reseller_id,)).fetchone():
            raise ValueError("Reseller not found")
        for name, category, plans in products:
            query = "SELECT id FROM products WHERE UPPER(name)=UPPER(?)"
            params = [name]
            if category:
                query += " AND UPPER(COALESCE(category,''))=UPPER(?)"
                params.append(category)
            product = conn.execute(query, params).fetchone()
            if not product:
                missing_products.append(name)
                continue
            for duration, price in plans:
                plan = conn.execute("SELECT id FROM plans WHERE product_id=? AND UPPER(duration)=UPPER(?)", (product["id"], duration)).fetchone()
                if not plan:
                    missing_plans.append(f"{name} — {duration}")
                    continue
                conn.execute("INSERT INTO reseller_prices(user_id,plan_id,price) VALUES(?,?,?) ON CONFLICT(user_id,plan_id) DO UPDATE SET price=excluded.price", (reseller_id, plan["id"], price))
                updated += 1
        conn.commit()
    return updated, missing_products, missing_plans


def save_reseller_price_sheet_all(products):
    """Apply the supplied reseller price sheet to every reseller, never to retail prices."""
    updated, missing_products, missing_plans = 0, [], []
    with get_conn() as conn:
        reseller_ids = [r[0] for r in conn.execute("SELECT user_id FROM resellers").fetchall()]
        for name, category, plans in products:
            query = "SELECT id FROM products WHERE UPPER(name)=UPPER(?)"
            params = [name]
            if category:
                query += " AND UPPER(REPLACE(COALESCE(category,''),' ', '_'))=UPPER(?)"
                params.append(category.replace(" ", "_"))
            product = conn.execute(query, params).fetchone()
            if not product:
                missing_products.append(name)
                continue
            for duration, price in plans:
                plan = conn.execute(
                    "SELECT id FROM plans WHERE product_id=? AND UPPER(duration)=UPPER(?)",
                    (product["id"], duration),
                ).fetchone()
                if not plan:
                    missing_plans.append(f"{name} — {duration}")
                    continue
                for reseller_id in reseller_ids:
                    conn.execute(
                        "INSERT INTO reseller_prices(user_id,plan_id,price) VALUES(?,?,?) "
                        "ON CONFLICT(user_id,plan_id) DO UPDATE SET price=excluded.price",
                        (reseller_id, plan["id"], price),
                    )
                    updated += 1
        conn.commit()
    return updated, len(reseller_ids), missing_products, missing_plans


def save_products_batch(products):
    created, updated, plan_count = 0, 0, 0
    with get_conn() as conn:
        for name, category, plans in products:
            existing = conn.execute("SELECT id FROM products WHERE UPPER(name)=UPPER(?)", (name,)).fetchone()
            if existing:
                pid = existing["id"]
                conn.execute("UPDATE products SET category=? WHERE id=?", (category, pid))
                updated += 1
            else:
                pid = conn.execute("INSERT INTO products(name,category) VALUES(?,?)", (name, category)).lastrowid
                created += 1
            for duration, price, stock, bonus in plans:
                old = conn.execute("SELECT id FROM plans WHERE product_id=? AND UPPER(duration)=UPPER(?)", (pid, duration)).fetchone()
                if old:
                    conn.execute("UPDATE plans SET price=?,stock=?,bonus=? WHERE id=?", (price, stock, bonus, old["id"]))
                else:
                    conn.execute("INSERT INTO plans(product_id,duration,price,stock,bonus) VALUES(?,?,?,?,?)", (pid, duration, price, stock, bonus))
                plan_count += 1
        conn.commit()
    return created, updated, plan_count


@dp.message(CommandStart())
async def cmd_start(message: Message):
    uid = message.from_user.id
    admin_states.pop(uid, None)
    user_states.pop(uid, None)
    is_new, lang, _, total, full_name, username, joined = register_or_update_user(message)
    if is_new and uid != ADMIN_ID and bot:
        try:
            await bot.send_message(ADMIN_ID, f"🎉 New User!\n👤 {html.escape(full_name)} ({html.escape(username)})\n🆔 <code>{uid}</code>\n🕒 {joined}\n👥 Total: {total}", parse_mode="HTML")
        except Exception:
            logger.exception("Could not notify admin about new user")
    await message.answer(f"👋 <b>স্বাগতম, {html.escape(full_name)}!</b>", parse_mode="HTML", reply_markup=main_menu(uid, lang))


@dp.message(Command("admin"))
@dp.message(F.text == "🛠 Admin Panel")
async def cmd_admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        plans = conn.execute("SELECT COUNT(*) FROM plans").fetchone()[0]
        pending = conn.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
    await message.answer(f"🛠 <b>ADMIN MANAGER</b>\n👥 Users: <b>{users}</b> | 📦 Products: <b>{products}</b> | ⏱ Plans: <b>{plans}</b> | ⏳ Pending: <b>{pending}</b>", parse_mode="HTML", reply_markup=admin_panel_kb())


@dp.callback_query(F.data == "back_adm_panel")
async def cb_back_adm(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states.pop(ADMIN_ID, None)
    await callback.message.edit_text("🛠 <b>ADMIN MANAGER</b>", parse_mode="HTML", reply_markup=admin_panel_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_resellers")
async def cb_resellers(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM resellers").fetchone()[0]
        ids = conn.execute("SELECT user_id FROM resellers ORDER BY user_id LIMIT 15").fetchall()
    listing = "\n".join(f"• <code>{r['user_id']}</code>" for r in ids) or "এখনো কোনো Reseller নেই।"
    await callback.message.edit_text(f"🤝 <b>RESELLER MANAGER</b>\nমোট Reseller: <b>{count}</b>\n\n{listing}", parse_mode="HTML", reply_markup=reseller_menu_kb())
    await callback.answer()


@dp.callback_query(F.data == "res_add")
async def cb_res_add(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states[ADMIN_ID] = {"step": "res_add_id"}
    await callback.message.answer("যে ইউজারকে Reseller বানাতে চাও তার Telegram numeric ID পাঠাও।", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "res_setprice")
async def cb_res_setprice(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        rows = conn.execute("SELECT user_id FROM resellers ORDER BY user_id").fetchall()
    if not rows:
        await callback.answer("আগে Reseller যোগ করো।", show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"👤 {r['user_id']}", callback_data=f"rsp_user_{r['user_id']}")] for r in rows] + [[InlineKeyboardButton(text="⬅️ Back", callback_data="adm_resellers")]])
    await callback.message.edit_text("যার দাম সেট করবে সেই Reseller বেছে নাও:", reply_markup=kb)
    await callback.answer()


@dp.callback_query(F.data.startswith("rsp_user_"))
async def cb_rsp_user(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    rid = int(callback.data.rsplit("_", 1)[1])
    with get_conn() as conn:
        plans = conn.execute("SELECT pl.id,p.name,pl.duration,pl.price FROM plans pl JOIN products p ON p.id=pl.product_id ORDER BY p.name,pl.id LIMIT 90").fetchall()
    if not plans:
        await callback.answer("কোনো Plan নেই।", show_alert=True)
        return
    rows = [[InlineKeyboardButton(text=f"{p['name'][:18]} | {p['duration']} (৳{p['price']:.0f})", callback_data=f"rsp_plan_{rid}_{p['id']}")] for p in plans]
    rows.append([InlineKeyboardButton(text="⬅️ Back", callback_data="adm_resellers")])
    await callback.message.edit_text(f"Reseller ID: <code>{rid}</code>\nযে Plan-এর Reseller Price সেট করবে সেটি বেছে নাও:", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()


@dp.callback_query(F.data.startswith("rsp_plan_"))
async def cb_rsp_plan(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    _, _, rid, plan_id = callback.data.split("_")
    admin_states[ADMIN_ID] = {"step": "res_set_price", "reseller_id": int(rid), "plan_id": int(plan_id)}
    await callback.message.answer(f"Reseller <code>{rid}</code>-এর জন্য নতুন দাম পাঠাও (শুধু সংখ্যা, যেমন 250):", parse_mode="HTML", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "res_bulkprice")
async def cb_res_bulkprice(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        rows = conn.execute("SELECT user_id FROM resellers ORDER BY user_id").fetchall()
    if not rows:
        await callback.answer("আগে Reseller যোগ করো।", show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"👤 {r['user_id']}", callback_data=f"resbp_user_{r['user_id']}")] for r in rows] + [[InlineKeyboardButton(text="⬅️ Back", callback_data="adm_resellers")]])
    await callback.message.edit_text("একসঙ্গে দাম আপডেট করার জন্য Reseller বেছে নাও:", reply_markup=kb)
    await callback.answer()


@dp.callback_query(F.data == "res_allbulkprice")
async def cb_res_allbulkprice(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM resellers").fetchone()[0]
    if not count:
        await callback.answer("আগে অন্তত একজন Reseller যোগ করো।", show_alert=True)
        return
    admin_states[ADMIN_ID] = {"step": "res_all_bulk_input"}
    sample = (
        f"<b>🌐 ALL RESELLERS — BULK PRICE UPDATE</b>\nমোট <b>{count}</b> জন Reseller-এর দাম একসঙ্গে আপডেট হবে।\n\n"
        "নিচের ফরম্যাটে পুরো প্রাইস লিস্ট পাঠাও:\n\n"
        "<pre>PRODUCT: ROX MODS LITE\nCATEGORY: ROOT\n1 DAY = 80\n7 DAYS = 250\n14 DAYS = 450\n30 DAYS = 600</pre>\n"
        "⚠️ Confirm করার পর এই তালিকার মিল থাকা দাম <b>সব Reseller</b>-এর জন্য একইভাবে সেট হবে। সাধারণ কাস্টমারের দাম পরিবর্তন হবে না।\n"
        "Product-এর নাম, Category এবং Duration Catalog-এর সঙ্গে মিলতে হবে।"
    )
    await callback.message.answer(sample, parse_mode="HTML", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data.startswith("resbp_user_"))
async def cb_resbp_user(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    rid = int(callback.data.rsplit("_", 1)[1])
    admin_states[ADMIN_ID] = {"step": "res_bulk_input", "reseller_id": rid}
    sample = ("<b>Bulk Reseller Price Format</b>\nনির্বাচিত Reseller-এর জন্য পুরো তালিকা পাঠাও।\n\n"
              "<pre>PRODUCT: TEST PANEL 1\nCATEGORY: NON_ROOT\n1 DAY = 50\n7 DAYS = 150\n15 DAYS = 250\n30 DAYS = 400\n\n"
              "PRODUCT: TEST PANEL 2\nCATEGORY: ROOT\n1 DAY = 60\n7 DAYS = 180\n30 DAYS = 450</pre>\n"
              "শুধু ওই Reseller-এর দাম আপডেট হবে; সাধারণ দাম অপরিবর্তিত থাকবে। PRODUCT নাম ও Duration আগের Catalog-এর সঙ্গে মিলতে হবে।")
    await callback.message.answer(sample, parse_mode="HTML", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "resbulk_save")
async def cb_resbulk_save(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    state = admin_states.get(ADMIN_ID, {})
    if state.get("step") != "res_bulk_confirm":
        await callback.answer("এই Preview আর সক্রিয় নেই। আবার শুরু করো।", show_alert=True)
        return
    updated, missing_products, missing_plans = save_reseller_price_sheet(state["reseller_id"], state["products"])
    admin_states.pop(ADMIN_ID, None)
    report = f"✅ Reseller <code>{state['reseller_id']}</code>-এর {updated}টি দাম আপডেট হয়েছে।"
    if missing_products:
        report += "\n\n❗ Product পাওয়া যায়নি: " + ", ".join(html.escape(x) for x in missing_products[:15])
    if missing_plans:
        report += "\n\n❗ Plan পাওয়া যায়নি: " + ", ".join(html.escape(x) for x in missing_plans[:20])
    await callback.message.edit_text(report, parse_mode="HTML", reply_markup=reseller_menu_kb())
    await callback.answer("Bulk update complete")


@dp.callback_query(F.data == "resallbulk_save")
async def cb_resallbulk_save(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    state = admin_states.get(ADMIN_ID, {})
    if state.get("step") != "res_all_bulk_confirm":
        await callback.answer("এই Preview আর সক্রিয় নেই। আবার শুরু করো।", show_alert=True)
        return
    updated, reseller_count, missing_products, missing_plans = save_reseller_price_sheet_all(state["products"])
    admin_states.pop(ADMIN_ID, None)
    report = (f"✅ সব <b>{reseller_count}</b> জন Reseller-এর জন্য মোট <b>{updated}</b>টি price entry আপডেট হয়েছে।\n"
              "সাধারণ কাস্টমারের দাম অপরিবর্তিত আছে।")
    if missing_products:
        report += "\n\n❗ Product পাওয়া যায়নি: " + ", ".join(html.escape(x) for x in missing_products[:15])
    if missing_plans:
        report += "\n\n❗ Plan পাওয়া যায়নি: " + ", ".join(html.escape(x) for x in missing_plans[:20])
    await callback.message.edit_text(report, parse_mode="HTML", reply_markup=reseller_menu_kb())
    await callback.answer("All reseller prices updated")


@dp.callback_query(F.data == "resallbulk_cancel")
async def cb_resallbulk_cancel(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states.pop(ADMIN_ID, None)
    await callback.message.edit_text("ALL Resellers Bulk Price Update বাতিল হয়েছে।", reply_markup=reseller_menu_kb())
    await callback.answer()


@dp.callback_query(F.data == "resbulk_cancel")
async def cb_resbulk_cancel(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states.pop(ADMIN_ID, None)
    await callback.message.edit_text("Bulk Price Update বাতিল হয়েছে।", reply_markup=reseller_menu_kb())
    await callback.answer()


@dp.callback_query(F.data == "res_remove")
async def cb_res_remove(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        rows = conn.execute("SELECT user_id FROM resellers ORDER BY user_id").fetchall()
    if not rows:
        await callback.answer("কোনো Reseller নেই।", show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"➖ Remove {r['user_id']}", callback_data=f"res_del_{r['user_id']}")] for r in rows] + [[InlineKeyboardButton(text="⬅️ Back", callback_data="adm_resellers")]])
    await callback.message.edit_text("কাকে Reseller থেকে বাদ দেবে?", reply_markup=kb)
    await callback.answer()


@dp.callback_query(F.data.startswith("res_del_"))
async def cb_res_del(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    rid = int(callback.data.rsplit("_", 1)[1])
    with get_conn() as conn:
        conn.execute("DELETE FROM reseller_prices WHERE user_id=?", (rid,))
        conn.execute("DELETE FROM resellers WHERE user_id=?", (rid,))
        conn.commit()
    await callback.answer("Reseller removed", show_alert=True)
    await cb_resellers(callback)


@dp.callback_query(F.data == "adm_quickadd")
async def cb_quickadd(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states[ADMIN_ID] = {"step": "quickadd_preview"}
    sample = (
        "এক মেসেজে একাধিক প্রোডাক্ট যোগ করুন। নিচের ফরম্যাট কপি করে তথ্য বদলান:\n\n"
        "<pre>PRODUCT: PANEL ONE\nCATEGORY: ROOT\n1 DAY = 50\n7 DAYS = 150\n30 DAYS = 350\n\n"
        "PRODUCT: PANEL TWO\nCATEGORY: PC\n1 DAY = 80\n30 DAYS = 400</pre>\n"
        "CATEGORY ঐচ্ছিক; না দিলে ALL হবে। একই নাম থাকলে নতুন Product না বানিয়ে তার category/plan আপডেট হবে।"
    )
    await callback.message.answer(sample, parse_mode="HTML", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_export_seed")
async def cb_export_seed(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    await callback.answer("Export হচ্ছে...")
    seed, pc, plc = build_catalog_seed_text()
    for i, chunk in enumerate(split_text_chunks(seed), 1):
        await callback.message.answer(f"📋 <b>Catalog Seed ({i})</b> — 📦 {pc} products | ⏱ {plc} plans\n<pre>{html.escape(chunk)}</pre>", parse_mode="HTML")
    await callback.message.answer_document(BufferedInputFile(seed.encode(), f"catalog_seed_{datetime.now():%Y%m%d_%H%M%S}.py"), caption=f"📄 {pc} products, {plc} plans", reply_markup=back_to_admin_kb())


@dp.callback_query(F.data == "adm_reseed")
async def cb_reseed(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    seed_default_catalog(True)
    await callback.answer("Default catalogue পুনরায় সেট হয়েছে", show_alert=True)


@dp.callback_query(F.data == "adm_addplan")
async def cb_addplan(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        products = conn.execute("SELECT id,name FROM products ORDER BY name").fetchall()
    rows = [[InlineKeyboardButton(text=f"📦 {p['name'][:50]}", callback_data=f"planprod_{p['id']}")] for p in products]
    rows.append([InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")])
    await callback.message.edit_text("প্ল্যান যোগ করতে প্রোডাক্ট বাছুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()


@dp.callback_query(F.data.startswith("planprod_"))
async def cb_planprod(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    pid = int(callback.data.split("_", 1)[1])
    admin_states[ADMIN_ID] = {"step": "addplan_raw", "pid": pid}
    await callback.message.answer("লিখুন: <code>7 DAYS 300</code>", parse_mode="HTML", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_editplan")
async def cb_editplan(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        plans = conn.execute("SELECT pl.id,p.name,pl.duration,pl.price FROM plans pl JOIN products p ON p.id=pl.product_id ORDER BY p.name,pl.id LIMIT 80").fetchall()
    rows = [[InlineKeyboardButton(text=f"✏️ {p['name'][:22]} {p['duration']} ৳{p['price']:.0f}", callback_data=f"edp_{p['id']}")] for p in plans]
    rows.append([InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")])
    await callback.message.edit_text("দাম বদলাতে প্ল্যান বাছুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()


@dp.callback_query(F.data.startswith("edp_"))
async def cb_edp(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states[ADMIN_ID] = {"step": "edit_price", "plid": int(callback.data.split("_", 1)[1])}
    await callback.message.answer("নতুন দাম লিখুন:", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_delmenu")
async def cb_delmenu(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        products = conn.execute("SELECT id,name FROM products ORDER BY name LIMIT 80").fetchall()
    rows = [[InlineKeyboardButton(text=f"🗑 {p['name'][:50]}", callback_data=f"delp_{p['id']}")] for p in products]
    rows.append([InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")])
    await callback.message.edit_text("ডিলিট করতে প্রোডাক্ট বাছুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()


@dp.callback_query(F.data.startswith("delp_"))
async def cb_delp(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    pid = int(callback.data.split("_", 1)[1])
    with get_conn() as conn:
        conn.execute("DELETE FROM plans WHERE product_id=?", (pid,))
        conn.execute("DELETE FROM products WHERE id=?", (pid,))
        conn.commit()
    await callback.message.edit_text("🗑 প্রোডাক্ট ও তার প্ল্যান ডিলিট হয়েছে।", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_resetall")
async def cb_resetall(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    await send_backup_file_to_admin(ADMIN_ID, "BACKUP BEFORE RESET ALL")
    with get_conn() as conn:
        conn.execute("DELETE FROM orders")
        conn.execute("DELETE FROM plans")
        conn.execute("DELETE FROM products")
        conn.commit()
    seed_default_catalog(True)
    await callback.message.answer("💥 রিসেট হয়ে ডিফল্ট ক্যাটালগ আবার লোড হয়েছে!", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_backup")
async def cb_backup(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    await send_backup_file_to_admin(ADMIN_ID, "MANUAL BACKUP")
    await callback.answer("ব্যাকআপ পাঠানো হয়েছে")


@dp.callback_query(F.data == "adm_restore")
async def cb_restore(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states[ADMIN_ID] = {"step": "wait_restore_file"}
    await callback.message.answer("♻️ ব্যাকআপ .json ফাইলটি পাঠান।", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_paynums")
async def cb_paynums(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    bk, ng = get_payment_numbers()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Set bKash", callback_data="sp_bkash"), InlineKeyboardButton(text="📱 Set Nagad", callback_data="sp_nagad")],
        [InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")],
    ])
    await callback.message.edit_text(f"bKash: <code>{html.escape(bk)}</code>\nNagad: <code>{html.escape(ng)}</code>", parse_mode="HTML", reply_markup=kb)
    await callback.answer()


@dp.callback_query(F.data.in_({"sp_bkash", "sp_nagad"}))
async def cb_sp(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states[ADMIN_ID] = {"step": "set_pay", "method": "bkash" if callback.data == "sp_bkash" else "nagad"}
    await callback.message.answer("নতুন পেমেন্ট নম্বর লিখুন:", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_report")
async def cb_report(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        sales = conn.execute("SELECT COUNT(*),COALESCE(SUM(final_amount),0) FROM orders WHERE status='approved'").fetchone()
    await callback.message.answer(f"📊 Approved: <b>{sales[0]}</b> | Total: <b>৳{sales[1]:.0f}</b>", parse_mode="HTML", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_broadcast")
async def cb_broadcast(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states[ADMIN_ID] = {"step": "broadcast"}
    await callback.message.answer("Broadcast মেসেজ লিখুন:", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data == "adm_orders")
async def cb_orders(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    with get_conn() as conn:
        rows = conn.execute("""SELECT o.id,o.user_id,p.name,pl.duration,o.final_amount,o.trx_id,o.proof_photo_id
            FROM orders o JOIN plans pl ON pl.id=o.plan_id JOIN products p ON p.id=pl.product_id
            WHERE o.status='pending' ORDER BY o.id DESC LIMIT 10""").fetchall()
    if not rows:
        await callback.message.edit_text("Pending অর্ডার নেই।", reply_markup=back_to_admin_kb())
    else:
        for r in rows:
            caption = f"📥 <b>Order #{r['id']}</b> | ID: <code>{r['user_id']}</code>\n📦 {html.escape(r['name'])} ({html.escape(r['duration'])}) — <b>৳{r['final_amount']:.0f}</b>\n💳 {html.escape(r['trx_id'] or 'Screenshot')}"
            if r["proof_photo_id"]:
                await callback.message.answer_photo(r["proof_photo_id"], caption=caption, parse_mode="HTML", reply_markup=order_approve_kb(r["id"]))
            else:
                await callback.message.answer(caption, parse_mode="HTML", reply_markup=order_approve_kb(r["id"]))
        await callback.message.answer("⬆️ উপরের অর্ডারগুলো চেক করুন:", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data.startswith("reqapp_"))
async def cb_reqapp(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states[ADMIN_ID] = {"step": "approve_key", "oid": int(callback.data.split("_", 1)[1])}
    await callback.message.answer(f"🔑 Order #{admin_states[ADMIN_ID]['oid']} এর Key লিখে পাঠান:", reply_markup=back_to_admin_kb())
    await callback.answer()


@dp.callback_query(F.data.startswith("rej_"))
async def cb_rej(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    oid = int(callback.data.split("_", 1)[1])
    with get_conn() as conn:
        row = conn.execute("SELECT user_id FROM orders WHERE id=?", (oid,)).fetchone()
        conn.execute("UPDATE orders SET status='rejected' WHERE id=?", (oid,))
        conn.commit()
    if row and bot:
        try:
            await bot.send_message(row["user_id"], f"❌ অর্ডার #{oid} রিজেক্ট করা হয়েছে।")
        except Exception:
            pass
    await callback.answer("Rejected")


@dp.message(F.text.in_({"🌐 ভাষা পরিবর্তন", "🌐 Change Language"}))
async def btn_lang(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇧🇩 বাংলা", callback_data="lang_bn"), InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en")],
        [InlineKeyboardButton(text="❌ Close", callback_data="close_menu")],
    ])
    await message.answer("ভাষা বেছে নিন:", reply_markup=kb)


@dp.callback_query(F.data == "close_menu")
async def cb_close_menu(callback: CallbackQuery):
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.answer()


@dp.callback_query(F.data.in_({"lang_bn", "lang_en"}))
async def cb_lang(callback: CallbackQuery):
    lang = callback.data.split("_", 1)[1]
    uid = callback.from_user.id
    with get_conn() as conn:
        conn.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, uid))
        conn.commit()
    await callback.message.edit_text("✅ আপডেট হয়েছে!")
    if bot:
        await bot.send_message(uid, "মেনু রেডি:", reply_markup=main_menu(uid, lang))
    await callback.answer()


@dp.message(F.text.in_({"📞 সাপোর্ট", "📞 Support"}))
async def btn_support(message: Message):
    tg, wa = build_tg_support_url(SUPPORT_HANDLE), build_wa_url(WHATSAPP_NUMBER)
    await message.answer(f"📞 <b>Support</b>\n💬 <a href='{html.escape(tg)}'>Telegram</a> | 📱 <a href='{html.escape(wa)}'>WhatsApp</a>", parse_mode="HTML", link_preview_options=NO_PREVIEW, reply_markup=support_kb())


@dp.message(F.text.in_({"📦 আমার অর্ডার", "📦 My Orders"}))
async def btn_orders(message: Message):
    with get_conn() as conn:
        rows = conn.execute("""SELECT o.id,p.name,pl.duration,o.status,o.delivered_key
            FROM orders o JOIN plans pl ON pl.id=o.plan_id JOIN products p ON p.id=pl.product_id
            WHERE o.user_id=? ORDER BY o.id DESC LIMIT 10""", (message.from_user.id,)).fetchall()
    if not rows:
        await message.answer("কোনো অর্ডার নেই।")
        return
    lines = [f"#{r['id']} | <b>{html.escape(r['name'])}</b> ({html.escape(r['duration'])}) — <b>{html.escape(r['status'])}</b>" + (f"\n🔑 <code>{html.escape(r['delivered_key'])}</code>" if r["delivered_key"] else "") for r in rows]
    await message.answer("\n\n".join(lines), parse_mode="HTML")


@dp.message(F.text.in_({"🛒 পাসওয়ার্ড কিনুন", "🛒 Buy Keys"}))
async def btn_buy(message: Message):
    if is_reseller(message.from_user.id):
        heading = "🤝 <b>RESELLER DASHBOARD</b>\n🗂 <b>ক্যাটাগরি সিলেক্ট করুন:</b>"
    else:
        heading = "🗂 <b>ক্যাটাগরি সিলেক্ট করুন:</b>"
    await message.answer(heading, parse_mode="HTML", reply_markup=build_category_kb(get_categories()))


@dp.callback_query(F.data == "back_cats")
async def cb_back_cats(callback: CallbackQuery):
    user_states.pop(callback.from_user.id, None)
    if is_reseller(callback.from_user.id):
        heading = "🤝 <b>RESELLER DASHBOARD</b>\n🗂 <b>ক্যাটাগরি সিলেক্ট করুন:</b>"
    else:
        heading = "🗂 <b>ক্যাটাগরি সিলেক্ট করুন:</b>"
    await callback.message.edit_text(heading, parse_mode="HTML", reply_markup=build_category_kb(get_categories()))
    await callback.answer()


@dp.callback_query(F.data.startswith("cat_"))
async def cb_category(callback: CallbackQuery):
    cat = callback.data.split("_", 1)[1].upper()
    with get_conn() as conn:
        if cat == "ALL":
            products = conn.execute("SELECT id,name FROM products ORDER BY id").fetchall()
        else:
            products = conn.execute("SELECT id,name FROM products WHERE UPPER(COALESCE(category,'ALL'))=? ORDER BY id", (cat,)).fetchall()
    if not products:
        await callback.answer("এই ক্যাটাগরিতে প্রোডাক্ট নেই", show_alert=True)
        return
    rows = [[InlineKeyboardButton(text=f"🔹 {p['name'][:55]}", callback_data=f"prod_{p['id']}")] for p in products]
    rows.append([InlineKeyboardButton(text="⬅️ Back to Categories", callback_data="back_cats")])
    label = CATEGORY_LABELS.get(cat, f"📂 {cat.replace('_',' ')}")
    if is_reseller(callback.from_user.id):
        heading = "🤝 <b>RESELLER DASHBOARD</b>\n"
    else:
        heading = ""
    await callback.message.edit_text(f"{heading}{html.escape(label)}\n🛒 <b>প্রোডাক্ট সিলেক্ট করুন:</b>", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()


@dp.callback_query(F.data.startswith("prod_"))
async def cb_prod(callback: CallbackQuery):
    pid = int(callback.data.split("_", 1)[1])
    with get_conn() as conn:
        product = conn.execute("SELECT name FROM products WHERE id=?", (pid,)).fetchone()
        plans = conn.execute("SELECT id,duration,price,stock,bonus FROM plans WHERE product_id=? ORDER BY id", (pid,)).fetchall()
    if not product or not plans:
        await callback.answer("এই প্রোডাক্টে কোনো প্ল্যান নেই", show_alert=True)
        return
    rows = []
    reseller = is_reseller(callback.from_user.id)
    for plan in plans:
        stock_tag = " • STOCK OUT" if int(plan["stock"] or 0) <= 0 else ""
        bonus = f" • {plan['bonus']}" if plan["bonus"] else ""
        shown_price = get_user_plan_price(callback.from_user.id, plan["id"], plan["price"]) if reseller else float(plan["price"])
        rows.append([InlineKeyboardButton(text=f"⏱ {plan['duration']} | ৳{shown_price:.0f}{bonus}{stock_tag}", callback_data=f"plan_{plan['id']}")])
    # Requested UI change: no category label and no Categories button here.
    # Only one Back button is shown beneath the product plans.
    rows.append([InlineKeyboardButton(text="⬅️ Back", callback_data="back_cats")])
    await callback.message.edit_text(f"📦 <b>{html.escape(product['name'])}</b>\n\nপছন্দের প্ল্যান বাছুন:", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()


@dp.callback_query(F.data.startswith("plan_"))
async def cb_plan(callback: CallbackQuery):
    plan_id = int(callback.data.split("_", 1)[1])
    uid = callback.from_user.id
    with get_conn() as conn:
        row = conn.execute("""SELECT p.id AS pid,p.name,pl.duration,pl.price,pl.stock
            FROM plans pl JOIN products p ON p.id=pl.product_id WHERE pl.id=?""", (plan_id,)).fetchone()
        if not row:
            await callback.answer("প্ল্যান পাওয়া যায়নি", show_alert=True)
            return
        if int(row["stock"] or 0) <= 0:
            await callback.answer("এই প্ল্যানটি এখন Stock Out", show_alert=True)
            return
        base_amount = float(row["price"])
        price_row = conn.execute("SELECT price FROM reseller_prices WHERE user_id=? AND plan_id=?", (uid, plan_id)).fetchone() if conn.execute("SELECT 1 FROM resellers WHERE user_id=?", (uid,)).fetchone() else None
        amount = float(price_row["price"]) if price_row else base_amount
        cur = conn.execute("INSERT INTO orders(user_id,plan_id,final_amount,status,created_at) VALUES(?,?,?,'pending_payment',?)", (uid, plan_id, amount, now_str()))
        order_id = cur.lastrowid
        conn.commit()
    user_states[uid] = {"step": "wait_proof", "oid": order_id, "pname": row["name"], "duration": row["duration"], "amount": amount}
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Back to Plans", callback_data=f"prod_{row['pid']}")]])
    await callback.message.edit_text(f"🛒 <b>অর্ডার #{order_id}</b>\n📦 {html.escape(row['name'])} ({html.escape(row['duration'])})\n\n{build_bd_payment_block(amount)}", parse_mode="HTML", link_preview_options=NO_PREVIEW, reply_markup=kb)
    await callback.answer()


@dp.message()
async def handle_all(message: Message):
    uid = message.from_user.id
    text = (message.text or "").strip()

    if uid == ADMIN_ID and uid in admin_states:
        state = admin_states[uid]
        step = state.get("step")

        if step == "res_add_id" and text:
            try:
                reseller_id = int(text)
                if reseller_id <= 0:
                    raise ValueError
                with get_conn() as conn:
                    cur = conn.execute("INSERT OR IGNORE INTO resellers(user_id,added_at) VALUES(?,?)", (reseller_id, now_str()))
                    newly_added = cur.rowcount > 0
                    conn.commit()
                admin_states.pop(uid, None)
                await message.answer(f"✅ <code>{reseller_id}</code> এখন Reseller।", parse_mode="HTML", reply_markup=back_to_admin_kb())
                if newly_added and bot:
                    reseller_notice = (
                        "🎉 অভিনন্দন! আপনাকে আমাদের Reseller Program-এ যুক্ত করা হয়েছে।\n\n"
                        "এখন থেকে বটের ক্যাটাগরি সিলেকশন পেজে <b>RESELLER DASHBOARD</b> দেখতে পাবেন। "
                        "আপনার জন্য নির্ধারিত Reseller Price-এ প্রোডাক্ট ও প্ল্যান দেখতে পারবেন।\n\n"
                        "Welcome! You have been added to our Reseller Program.\n\n"
                        "You will now see <b>RESELLER DASHBOARD</b> when selecting product categories and can view the reseller prices assigned to your account.\n\n"
                        "ধন্যবাদ / Thank you!"
                    )
                    try:
                        await bot.send_message(reseller_id, reseller_notice, parse_mode="HTML")
                    except Exception:
                        logger.info("Reseller %s was added, but notification could not be delivered (user may not have started the bot).", reseller_id)
            except ValueError:
                await message.answer("❌ সঠিক Telegram numeric ID পাঠাও।", reply_markup=back_to_admin_kb())
            return

        if step == "res_all_bulk_input" and text:
            products, errors = parse_reseller_price_sheet(text)
            if errors or not products:
                detail = "\n".join(f"• {html.escape(e)}" for e in errors[:12])
                await message.answer("❌ Format-এ সমস্যা আছে:\n" + (detail or "কোনো Product পাওয়া যায়নি।") + "\nফরম্যাট ঠিক করে আবার পাঠাও।", parse_mode="HTML", reply_markup=back_to_admin_kb())
                return
            preview_lines = []
            for name, category, plans in products:
                cat_text = f" [{html.escape(category)}]" if category else ""
                prices = ", ".join(f"{html.escape(d)}: ৳{price:.0f}" for d, price in plans)
                preview_lines.append(f"📦 <b>{html.escape(name)}</b>{cat_text}\n   {prices}")
            with get_conn() as conn:
                reseller_count = conn.execute("SELECT COUNT(*) FROM resellers").fetchone()[0]
            state["step"] = "res_all_bulk_confirm"
            state["products"] = products
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Confirm: Update ALL Resellers", callback_data="resallbulk_save")],
                [InlineKeyboardButton(text="❌ Cancel", callback_data="resallbulk_cancel")],
            ])
            await message.answer(
                f"🌐 <b>ALL RESELLERS PREVIEW</b>\nমোট Reseller: <b>{reseller_count}</b>\n\n"
                + "\n\n".join(preview_lines)
                + "\n\n⚠️ Confirm করলে এই দাম সব Reseller-এর জন্য একসঙ্গে আপডেট হবে। Retail price অপরিবর্তিত থাকবে।",
                parse_mode="HTML", reply_markup=kb,
            )
            return

        if step == "res_all_bulk_confirm":
            await message.answer("আগের Preview-এর Confirm অথবা Cancel বাটন চাপো।")
            return

        if step == "res_bulk_input" and text:
            products, errors = parse_reseller_price_sheet(text)
            if errors or not products:
                detail = "\n".join(f"• {html.escape(e)}" for e in errors[:12])
                await message.answer("❌ Format-এ সমস্যা আছে:\n" + (detail or "কোনো Product পাওয়া যায়নি।") + "\nফরম্যাট ঠিক করে আবার পাঠাও।", parse_mode="HTML", reply_markup=back_to_admin_kb())
                return
            preview_lines = []
            for name, category, plans in products:
                cat_text = f" [{html.escape(category)}]" if category else ""
                prices = ", ".join(f"{html.escape(d)}: ৳{price:.0f}" for d, price in plans)
                preview_lines.append(f"📦 <b>{html.escape(name)}</b>{cat_text}\n   {prices}")
            state["step"] = "res_bulk_confirm"
            state["products"] = products
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Confirm Bulk Update", callback_data="resbulk_save")],
                [InlineKeyboardButton(text="❌ Cancel", callback_data="resbulk_cancel")],
            ])
            await message.answer(f"Reseller ID: <code>{state['reseller_id']}</code>\nশুধু এই Reseller-এর দামগুলো আপডেট হবে:\n\n" + "\n\n".join(preview_lines), parse_mode="HTML", reply_markup=kb)
            return

        if step == "res_bulk_confirm":
            await message.answer("আগের Preview-এর Confirm অথবা Cancel বাটন চাপো।")
            return

        if step == "res_set_price" and text:
            price = parse_clean_price(text)
            if price <= 0:
                await message.answer("❌ সঠিক দাম লিখো, যেমন 250।")
                return
            with get_conn() as conn:
                exists = conn.execute("SELECT 1 FROM resellers WHERE user_id=?", (state["reseller_id"],)).fetchone()
                plan_exists = conn.execute("SELECT 1 FROM plans WHERE id=?", (state["plan_id"],)).fetchone()
                if not exists or not plan_exists:
                    admin_states.pop(uid, None)
                    await message.answer("❌ Reseller বা Plan পাওয়া যায়নি।", reply_markup=back_to_admin_kb())
                    return
                conn.execute("INSERT INTO reseller_prices(user_id,plan_id,price) VALUES(?,?,?) ON CONFLICT(user_id,plan_id) DO UPDATE SET price=excluded.price", (state["reseller_id"], state["plan_id"], price))
                conn.commit()
            admin_states.pop(uid, None)
            await message.answer(f"✅ Reseller <code>{state['reseller_id']}</code>-এর Plan Price ৳{price:.0f} সেট হয়েছে।", parse_mode="HTML", reply_markup=back_to_admin_kb())
            return

        if step == "quickadd_preview" and text:
            products, errors = parse_bulk_products(text)
            if errors or not products:
                detail = "\n".join(f"• {html.escape(e)}" for e in errors[:15])
                await message.answer("❌ ইনপুটে সমস্যা আছে:\n" + (detail or "কোনো Product পাওয়া যায়নি।") + "\n\nফরম্যাট ঠিক করে আবার পাঠান।", parse_mode="HTML", reply_markup=back_to_admin_kb())
                return
            state["step"] = "quickadd_confirm"
            state["products"] = products
            preview = []
            for name, category, plans in products:
                plan_lines = ", ".join(f"{d}: ৳{p:.0f}" for d, p, _, _ in plans)
                preview.append(f"📦 <b>{html.escape(name)}</b> [{html.escape(category)}]\n   {html.escape(plan_lines)}")
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Confirm & Save", callback_data="quickadd_save")],
                [InlineKeyboardButton(text="❌ Cancel", callback_data="quickadd_cancel")],
            ])
            await message.answer("নিচের তথ্যগুলো যোগ/আপডেট হবে:\n\n" + "\n\n".join(preview), parse_mode="HTML", reply_markup=kb)
            return

        if step == "quickadd_confirm":
            await message.answer("আগে Preview-এর Confirm অথবা Cancel বাটন চাপুন।")
            return

        if step == "wait_restore_file" and message.document and bot:
            buf = io.BytesIO()
            try:
                await send_backup_file_to_admin(uid, "PRE-RESTORE SAFETY BACKUP")
                await bot.download(message.document, destination=buf)
                restored = import_full_backup_payload(json.loads(buf.getvalue().decode("utf-8")))
                admin_states.pop(uid, None)
                await message.answer(f"✅ Restore Done! Users: {restored['users']} | Products: {restored['products']} | Plans: {restored['plans']} | Orders: {restored['orders']}", reply_markup=back_to_admin_kb())
            except Exception:
                logger.exception("Restore failed")
                await message.answer("❌ Restore ব্যর্থ হয়েছে। সঠিক backup JSON দিন।", reply_markup=back_to_admin_kb())
            return

        if step == "addplan_raw" and text:
            parts = text.rsplit(" ", 1)
            price = parse_clean_price(parts[-1]) if len(parts) == 2 else 0
            if len(parts) == 2 and price > 0:
                duration, price = canon_duration(parts[0]), round_to_zero(price)
                with get_conn() as conn:
                    conn.execute("INSERT INTO plans(product_id,duration,price,stock) VALUES(?,?,?,50)", (state["pid"], duration, price))
                    conn.commit()
                admin_states.pop(uid, None)
                await message.answer(f"✅ {html.escape(duration)} — <b>৳{price:.0f}</b>", parse_mode="HTML", reply_markup=back_to_admin_kb())
            else:
                await message.answer("❌ ফরম্যাট: <code>7 DAYS 300</code>", parse_mode="HTML", reply_markup=back_to_admin_kb())
            return

        if step == "edit_price" and text:
            price = round_to_zero(parse_clean_price(text))
            if price > 0:
                with get_conn() as conn:
                    conn.execute("UPDATE plans SET price=? WHERE id=?", (price, state["plid"]))
                    conn.commit()
                admin_states.pop(uid, None)
                await message.answer(f"✅ দাম আপডেট: <b>৳{price:.0f}</b>", parse_mode="HTML", reply_markup=back_to_admin_kb())
            else:
                await message.answer("❌ সঠিক দাম লিখুন।", reply_markup=back_to_admin_kb())
            return

        if step == "set_pay" and text and len(text) >= 4:
            update_payment_number(state["method"], text)
            admin_states.pop(uid, None)
            await message.answer(f"✅ নম্বর আপডেট: <code>{html.escape(text)}</code>", parse_mode="HTML", reply_markup=back_to_admin_kb())
            return

        if step == "approve_key" and text and bot:
            oid = state["oid"]
            with get_conn() as conn:
                order = conn.execute("SELECT user_id,plan_id,final_amount,status FROM orders WHERE id=?", (oid,)).fetchone()
                if order and order["status"] == "pending":
                    conn.execute("UPDATE orders SET status='approved',delivered_key=? WHERE id=?", (text, oid))
                    conn.execute("UPDATE plans SET stock=CASE WHEN stock>0 THEN stock-1 ELSE 0 END WHERE id=?", (order["plan_id"],))
                    conn.execute("UPDATE users SET total_spent=total_spent+? WHERE user_id=?", (float(order["final_amount"] or 0), order["user_id"]))
                    conn.commit()
                    try:
                        await bot.send_message(order["user_id"], f"✅ অর্ডার #{oid} এপ্রুভ!\n🔑 <code>{html.escape(text)}</code>", parse_mode="HTML")
                    except Exception:
                        logger.exception("Could not deliver key to user")
            admin_states.pop(uid, None)
            await message.answer(f"✅ Order #{oid} approved / processed.", reply_markup=back_to_admin_kb())
            return

        if step == "broadcast" and text and bot:
            with get_conn() as conn:
                user_ids = [r[0] for r in conn.execute("SELECT user_id FROM users")]
            admin_states.pop(uid, None)
            sent = 0
            for user_id in user_ids:
                try:
                    await bot.send_message(user_id, f"📢 <b>{html.escape(text)}</b>", parse_mode="HTML")
                    sent += 1
                    await asyncio.sleep(0.05)
                except Exception:
                    pass
            await message.answer(f"✅ Sent to {sent}/{len(user_ids)}", reply_markup=back_to_admin_kb())
            return

    if uid in user_states and user_states[uid].get("step") == "wait_proof" and bot:
        state = user_states[uid]
        has_photo = bool(message.photo)
        if not has_photo and not text:
            await message.answer("❌ TrxID অথবা স্ক্রিনশট দিন।")
            return
        photo_id = message.photo[-1].file_id if has_photo else ""
        oid = state["oid"]
        with get_conn() as conn:
            conn.execute("UPDATE orders SET trx_id=?,proof_photo_id=?,status='pending' WHERE id=?", (text, photo_id, oid))
            conn.commit()
        user_states.pop(uid, None)
        await message.answer(f"⏳ অর্ডার #{oid} ভেরিফিকেশনে পাঠানো হয়েছে।")
        caption = f"⚡ <b>Order #{oid}</b> | ID: <code>{uid}</code>\n📦 {html.escape(state['pname'])} ({html.escape(state['duration'])})\n💵 <b>৳{state['amount']:.0f}</b>\n💳 {html.escape(text or 'Screenshot')}"
        if photo_id:
            await bot.send_photo(ADMIN_ID, photo_id, caption=caption, parse_mode="HTML", reply_markup=order_approve_kb(oid))
        else:
            await bot.send_message(ADMIN_ID, caption, parse_mode="HTML", reply_markup=order_approve_kb(oid))


@dp.callback_query(F.data == "quickadd_save")
async def cb_quickadd_save(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    state = admin_states.get(ADMIN_ID, {})
    if state.get("step") != "quickadd_confirm":
        await callback.answer("এই Preview আর সক্রিয় নেই।", show_alert=True)
        return
    try:
        created, updated, plans = save_products_batch(state["products"])
        admin_states.pop(ADMIN_ID, None)
        await callback.message.edit_text(f"✅ <b>Bulk Add Complete</b>\nনতুন Product: {created}\nআপডেট Product: {updated}\nPlan যোগ/আপডেট: {plans}", parse_mode="HTML", reply_markup=back_to_admin_kb())
        await callback.answer("Saved")
    except Exception:
        logger.exception("Bulk product save failed")
        await callback.answer("Save ব্যর্থ হয়েছে", show_alert=True)


@dp.callback_query(F.data == "quickadd_cancel")
async def cb_quickadd_cancel(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    admin_states.pop(ADMIN_ID, None)
    await callback.message.edit_text("❌ Bulk Add বাতিল করা হয়েছে।", reply_markup=back_to_admin_kb())
    await callback.answer()


async def setup_commands():
    if not bot:
        return
    await bot.set_my_commands([BotCommand(command="start", description="মেনু খুলুন")], scope=BotCommandScopeDefault())
    await bot.set_my_commands([BotCommand(command="start", description="মেনু খুলুন"), BotCommand(command="admin", description="অ্যাডমিন প্যানেল")], scope=BotCommandScopeChat(chat_id=ADMIN_ID))


async def health_handler(request):
    return web.Response(text="OK")


async def start_health_server():
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()


async def main():
    init_db()
    await start_health_server()
    if not bot:
        raise RuntimeError("BOT_TOKEN environment variable is missing. Set a NEW token from BotFather.")
    await setup_commands()
    await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
    logger.info("ZORO404 bot running")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
