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

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("zoro404_bot")

EXAMPLE_BOT_TOKEN = "9211572979:AAEH8LPkOQ8c2DPUhW3s3-z422PqgWqbyj8"
BOT_TOKEN = (os.getenv("BOT_TOKEN") or EXAMPLE_BOT_TOKEN).strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "8524854849"))
SUPPORT_HANDLE = os.getenv("SUPPORT_HANDLE", "@ZORO_BROTHER").strip()
WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "01778878676").strip()
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/SORDAR100").strip()
PAYMENT_PROOF_CHANNEL_URL = (
    os.getenv("PAYMENT_PROOF_CHANNEL_URL", CHANNEL_URL).strip() or CHANNEL_URL
)
DB_PATH = os.getenv("DB_PATH", "store_v9.db").strip()
PORT = int(os.getenv("PORT", "8080"))

NO_PREVIEW = LinkPreviewOptions(is_disabled=True)
DEFAULT_BKASH = "01862849299"
DEFAULT_NAGAD = "01778879676"

CATEGORY_LABELS = {
    "ROOT": "📱 ROOT PANELS",
    "NON_ROOT": "🛡 NON ROOT",
    "IOS": "🍏 IOS PANELS",
    "PC": "💻 PC PANELS",
    "ALL": "📦 OTHER / ALL",
}

DEFAULT_CATALOG_SEED = [
    (
        "LUNOX AIMKILL - PC",
        "PC",
        [
            ("1 DAY", 95, 50, ""),
            ("7 DAYS", 320, 50, ""),
            ("15 DAYS", 500, 50, ""),
            ("30 DAYS", 690, 50, "Best Value"),
        ],
    ),
    (
        "BR MODS - PC",
        "PC",
        [
            ("1 DAY", 95, 50, ""),
            ("10 DAYS", 365, 50, ""),
            ("30 DAYS", 640, 50, "Best Value"),
        ],
    ),
    (
        "GBOX / ESING - IOS",
        "IOS",
        [
            ("365 DAYS", 600, 50, "Best Value"),
        ],
    ),
    (
        "FLUORITE FF - IOS",
        "IOS",
        [
            ("1 DAY", 290, 50, ""),
            ("7 DAYS", 760, 50, ""),
            ("30 DAYS", 1420, 50, "Best Value"),
        ],
    ),
    (
        "FLUORITE MAGIC - IOS",
        "IOS",
        [
            ("1 DAY", 190, 50, ""),
            ("7 DAYS", 710, 50, ""),
            ("30 DAYS", 1420, 50, "Best Value"),
        ],
    ),
    (
        "FLASH - IOS",
        "IOS",
        [
            ("1 DAY", 145, 50, ""),
            ("7 DAYS", 470, 50, ""),
            ("30 DAYS", 1320, 50, "Best Value"),
        ],
    ),
    (
        "MIGUL PRO AIMKILL",
        "IOS",
        [
            ("1 DAY", 80, 50, ""),
            ("7 DAYS", 235, 50, ""),
            ("31 DAYS", 470, 50, "Best Value"),
        ],
    ),
    (
        "HEX BLADE - ROOT",
        "ROOT",
        [
            ("1 DAY", 65, 50, ""),
            ("3 DAYS", 170, 50, ""),
            ("7 DAYS", 300, 50, ""),
            ("15 DAYS", 500, 50, ""),
            ("30 DAYS", 790, 50, "Best Value"),
        ],
    ),
    (
        "SPIDER PANEL - ROOT",
        "ROOT",
        [
            ("1 DAY", 35, 50, ""),
            ("7 DAYS", 165, 50, ""),
            ("15 DAYS", 320, 50, ""),
            ("30 DAYS", 500, 50, "Best Value"),
        ],
    ),
    (
        "TITAN MODS - ROOT",
        "ROOT",
        [
            ("1 DAY", 35, 50, ""),
            ("7 DAYS", 185, 50, ""),
            ("15 DAYS", 350, 50, ""),
            ("30 DAYS", 520, 50, "Best Value"),
        ],
    ),
    (
        "ZYTRON PRO - ROOT",
        "ROOT",
        [
            ("1 DAY", 65, 50, ""),
            ("7 DAYS", 280, 50, ""),
            ("15 DAYS", 460, 50, ""),
            ("30 DAYS", 640, 50, "Best Value"),
        ],
    ),
    (
        "HIJI DIDI ROOT",
        "ROOT",
        [
            ("1 DAY", 65, 50, ""),
            ("7 DAYS", 65, 50, ""),
        ],
    ),
    (
        "DELTA MODZ",
        "ROOT",
        [
            ("1 DAY", 45, 50, ""),
            ("7 DAYS", 190, 50, ""),
            ("15 DAYS", 330, 50, ""),
            ("30 DAYS", 460, 50, "Best Value"),
        ],
    ),
    (
        "PRIME MOD-NON ROOT",
        "NON_ROOT",
        [
            ("1 DAY", 40, 0, ""),
            ("3 DAYS", 125, 50, ""),
            ("7 DAYS", 255, 50, ""),
            ("10 DAYS", 255, 50, "Best Value"),
        ],
    ),
    (
        "BR MOD APK MOD",
        "NON_ROOT",
        [
            ("1 DAY", 25, 50, ""),
            ("10 DAYS", 240, 50, ""),
            ("30 DAYS", 400, 50, "Best Value"),
        ],
    ),
    (
        "PHANTOM ANDROID-IOS",
        "NON_ROOT",
        [
            ("1 HOUR", 20, 0, ""),
            ("3 HOURS", 40, 0, ""),
            ("6 HOURS", 70, 0, ""),
            ("1 DAY", 80, 50, ""),
            ("12 HOURS", 155, 50, ""),
            ("3 DAYS", 290, 50, ""),
            ("7 DAYS", 440, 0, ""),
            ("30 DAYS", 995, 50, "Best Value"),
        ],
    ),
    (
        "MYTH PANEL ANDROID & IOS",
        "NON_ROOT",
        [
            ("1 HOUR", 15, 0, ""),
            ("3 HOURS", 25, 0, ""),
            ("6 HOURS", 35, 0, ""),
            ("12 HOURS", 90, 50, ""),
            ("24 HOURS", 115, 50, ""),
            ("3 DAYS", 165, 50, ""),
            ("7 DAYS", 290, 50, ""),
            ("15 DAYS", 405, 50, ""),
            ("30 DAYS", 405, 50, "Best Value"),
        ],
    ),
    (
        "HG CHEATS APK",
        "NON_ROOT",
        [
            ("1 DAY", 55, 0, ""),
            ("7 DAYS", 140, 0, ""),
            ("10 DAYS", 200, 0, ""),
            ("30 DAYS", 280, 0, "Best Value"),
        ],
    ),
]

admin_states: dict[int, dict] = {}
user_states: dict[int, dict] = {}


def now_str() -> str:
  return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_conn() -> sqlite3.Connection:
  db_dir = os.path.dirname(os.path.abspath(DB_PATH))
  if db_dir and not os.path.exists(db_dir):
    os.makedirs(db_dir, exist_ok=True)
  conn = sqlite3.connect(DB_PATH, timeout=30.0)
  conn.row_factory = sqlite3.Row
  conn.execute("PRAGMA journal_mode=WAL;")
  conn.execute("PRAGMA synchronous=NORMAL;")
  conn.execute("PRAGMA busy_timeout=15000;")
  return conn


bot = Bot(token=BOT_TOKEN) if BOT_TOKEN else None
dp = Dispatcher()


def build_tg_support_url(handle: str) -> str:
  clean = re.sub(r"^https?://t\.me/", "", (handle or "").strip(), flags=re.I)
  clean = clean.lstrip("@").strip()
  return f"https://t.me/{clean or 'ZORO_BROTHER'}"


def build_wa_url(number: str) -> str:
  digits = re.sub(r"\D", "", number or "")
  if digits.startswith("0"):
    digits = "88" + digits
  return f"https://wa.me/{digits}" if digits else "https://wa.me/"


def support_kb() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(
                  text="💬 Telegram Support",
                  url=build_tg_support_url(SUPPORT_HANDLE),
              )
          ],
          [
              InlineKeyboardButton(
                  text="📱 WhatsApp Support", url=build_wa_url(WHATSAPP_NUMBER)
              )
          ],
          [InlineKeyboardButton(text="JOIN UPDATE CHANNEL 🗣️", url=CHANNEL_URL)],
      ]
  )


def back_to_admin_kb() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[[
          InlineKeyboardButton(
              text="⬅️ Back to Admin", callback_data="back_adm_panel"
          )
      ]]
  )


def canon_duration(dur: str) -> str:
  s = re.sub(r"\s+", " ", (dur or "").strip())
  m = re.fullmatch(r"(\d+)\s*(hours?|hrs?|ঘণ্টা|ঘন্টা|h)", s, flags=re.I)
  if m:
    n = int(m.group(1))
    return f"{n} HOUR" if n == 1 else f"{n} HOURS"
  m = re.fullmatch(r"(\d+)\s*(days?|দিন|d)", s, flags=re.I)
  if m:
    n = int(m.group(1))
    return f"{n} DAY" if n == 1 else f"{n} DAYS"
  return s.upper()


def parse_clean_price(raw_val: str) -> float:
  s = re.sub(r"[^\d.]", "", (raw_val or "").strip())
  if not s:
    return 0.0
  try:
    return float(s)
  except ValueError:
    return 0.0


def round_to_zero(amount: float) -> float:
  if amount <= 0:
    return 0.0
  return float(max(10.0, round(float(amount) / 10.0) * 10.0))


def get_payment_numbers() -> tuple[str, str]:
  conn = get_conn()
  row = conn.execute(
      "SELECT bkash, nagad FROM payment_settings WHERE id = 1"
  ).fetchone()
  conn.close()
  if not row:
    return DEFAULT_BKASH, DEFAULT_NAGAD
  return (row["bkash"] or DEFAULT_BKASH).strip(), (
      row["nagad"] or DEFAULT_NAGAD
  ).strip()


def update_payment_number(method: str, number: str):
  conn = get_conn()
  col = "bkash" if method == "bkash" else "nagad"
  conn.execute(f"UPDATE payment_settings SET {col} = ? WHERE id = 1", (number,))
  conn.commit()
  conn.close()


def build_bd_payment_block(amount: float) -> str:
  bkash_num, nagad_num = get_payment_numbers()
  proof_link = (
      f'<a href="{html.escape(PAYMENT_PROOF_CHANNEL_URL)}">Click Here👈</a>'
  )
  return (
      f"🇧🇩<b>𝗕𝗗 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗠𝗘𝗧𝗛𝗢𝗗</b> 💰\n"
      f"💵 <b>Amount:</b> <b>৳{amount:.0f}</b>\n\n"
      f"👉 <b>𝗕𝗞𝗮𝘀𝗵 :</b> <code>{html.escape(bkash_num)}</code> 👈\n"
      f"👉 <b>𝗡𝗮𝗴𝗮𝗱 :</b> <code>{html.escape(nagad_num)}</code>👈\n\n"
      f"✅<b>PAYMENT PROOF CHANNEL</b>\n"
      f"{proof_link}\n\n"
      f"Send money allow⚠️\n"
      f"Send Screenshot After Payment ⚠️"
  )


def split_text_chunks(text: str, limit: int = 3500) -> list[str]:
  lines = (text or "").splitlines()
  chunks: list[str] = []
  buf: list[str] = []
  cur_len = 0

  for line in lines:
    add_len = len(line) + (1 if buf else 0)
    if buf and cur_len + add_len > limit:
      chunks.append("\n".join(buf))
      buf = [line]
      cur_len = len(line)
    else:
      buf.append(line)
      cur_len += add_len

  if buf:
    chunks.append("\n".join(buf))
  return chunks or [""]


def build_catalog_seed_text() -> tuple[str, int, int]:
  conn = get_conn()
  prods = conn.execute(
      "SELECT id, name, category FROM products ORDER BY id"
  ).fetchall()
  lines = ["DEFAULT_CATALOG_SEED = ["]
  total_plans = 0

  for p in prods:
    cat = (p["category"] or "ALL").strip().upper()
    pname = (p["name"] or "").strip()
    plans = conn.execute(
        "SELECT duration, price, stock, bonus FROM plans WHERE product_id=? ORDER BY id",
        (p["id"],),
    ).fetchall()
    total_plans += len(plans)

    lines.append("    (")
    lines.append(f"        {pname!r},")
    lines.append(f"        {cat!r},")
    lines.append("        [")
    for pl in plans:
      dur = (pl["duration"] or "").strip()
      price = int(round(float(pl["price"] or 0)))
      stock = int(pl["stock"] or 0)
      bonus = (pl["bonus"] or "").strip()
      lines.append(f"            ({dur!r}, {price}, {stock}, {bonus!r}),")
    lines.append("        ],")
    lines.append("    ),")

  lines.append("]")
  conn.close()
  return "\n".join(lines), len(prods), total_plans


def get_all_categories_for_shop() -> list[str]:
  conn = get_conn()
  db_cats = [
      (r["category"] or "ALL").strip().upper()
      for r in conn.execute(
          "SELECT DISTINCT category FROM products ORDER BY id"
      ).fetchall()
  ]
  conn.close()
  merged = ["ROOT", "NON_ROOT", "IOS", "PC"]
  for c in db_cats:
    if c and c not in merged:
      merged.append(c)
  return merged


def seed_default_catalog(force: bool = False):
  conn = get_conn()
  cur = conn.cursor()
  existing = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
  if existing > 0 and not force:
    conn.close()
    return
  for pname, cat, plans in DEFAULT_CATALOG_SEED:
    row = cur.execute(
        "SELECT id FROM products WHERE UPPER(name)=UPPER(?)", (pname,)
    ).fetchone()
    if row:
      pid = row["id"]
      cur.execute("UPDATE products SET category=? WHERE id=?", (cat, pid))
    else:
      cur.execute(
          "INSERT INTO products (name, category) VALUES (?, ?)", (pname, cat)
      )
      pid = cur.lastrowid
    for dur, price, stock, bonus in plans:
      ex_pl = cur.execute(
          "SELECT id FROM plans WHERE product_id=? AND duration=?", (pid, dur)
      ).fetchone()
      if ex_pl:
        cur.execute(
            "UPDATE plans SET price=?, stock=?, bonus=? WHERE id=?",
            (price, stock, bonus, ex_pl["id"]),
        )
      else:
        cur.execute(
            "INSERT INTO plans (product_id, duration, price, stock, bonus) VALUES (?, ?, ?, ?, ?)",
            (pid, dur, price, stock, bonus),
        )
  conn.commit()
  conn.close()


def init_db():
  conn = get_conn()
  cur = conn.cursor()
  cur.execute(
      """
      CREATE TABLE IF NOT EXISTS users (
          user_id INTEGER PRIMARY KEY, full_name TEXT DEFAULT '', username TEXT DEFAULT '',
          lang TEXT DEFAULT 'bn', total_spent REAL DEFAULT 0.0, joined_at TEXT DEFAULT ''
      )
      """
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT DEFAULT 'ALL')"
  )
  cur.execute(
      """
      CREATE TABLE IF NOT EXISTS plans (
          id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL, duration TEXT NOT NULL,
          price REAL NOT NULL, stock INTEGER DEFAULT 50, bonus TEXT DEFAULT ''
      )
      """
  )
  cur.execute(
      """
      CREATE TABLE IF NOT EXISTS orders (
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, plan_id INTEGER NOT NULL,
          trx_id TEXT DEFAULT '', proof_photo_id TEXT DEFAULT '', delivered_key TEXT DEFAULT '',
          final_amount REAL DEFAULT 0.0, status TEXT DEFAULT 'pending_payment', created_at TEXT DEFAULT ''
      )
      """
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS payment_settings (id INTEGER PRIMARY KEY CHECK (id = 1), bkash TEXT DEFAULT '', nagad TEXT DEFAULT '')"
  )
  if (
      cur.execute("SELECT COUNT(*) FROM payment_settings WHERE id = 1").fetchone()[
          0
      ]
      == 0
  ):
    cur.execute(
        "INSERT INTO payment_settings (id, bkash, nagad) VALUES (1, ?, ?)",
        (DEFAULT_BKASH, DEFAULT_NAGAD),
    )
  conn.commit()
  conn.close()
  seed_default_catalog(force=False)


def export_full_backup_payload() -> dict:
  conn = get_conn()
  try:
    cur = conn.cursor()
    tables = {}
    counts = {}
    for tbl, order_col in [
        ("users", "user_id"),
        ("products", "id"),
        ("plans", "id"),
        ("orders", "id"),
    ]:
      rows = [
          dict(r) for r in cur.execute(f"SELECT * FROM {tbl} ORDER BY {order_col}")
      ]
      tables[tbl] = rows
      counts[tbl] = len(rows)
    pay_row = cur.execute(
        "SELECT * FROM payment_settings WHERE id = 1"
    ).fetchone()
    tables["payment_settings"] = [dict(pay_row)] if pay_row else []
    return {
        "version": "zoro404_backup_v17",
        "exported_at": now_str(),
        "counts": counts,
        "tables": tables,
    }
  finally:
    conn.close()


def import_full_backup_payload(payload: dict) -> dict[str, int]:
  tables = payload["tables"]
  conn = get_conn()
  cur = conn.cursor()
  restored = {"users": 0, "products": 0, "plans": 0, "orders": 0}
  try:
    cur.execute("BEGIN IMMEDIATE")
    for tbl in ("orders", "plans", "products", "users"):
      cur.execute(f"DELETE FROM {tbl}")
    for p in tables.get("products", []):
      cur.execute(
          "INSERT INTO products (id, name, category) VALUES (?, ?, ?)",
          (int(p["id"]), p["name"], p.get("category") or "ALL"),
      )
      restored["products"] += 1
    for pl in tables.get("plans", []):
      cur.execute(
          "INSERT INTO plans (id, product_id, duration, price, stock, bonus) VALUES (?, ?, ?, ?, ?, ?)",
          (
              int(pl["id"]),
              int(pl["product_id"]),
              pl["duration"],
              float(pl["price"]),
              int(pl.get("stock") or 0),
              pl.get("bonus") or "",
          ),
      )
      restored["plans"] += 1
    for u in tables.get("users", []):
      cur.execute(
          "INSERT INTO users (user_id, full_name, username, lang, total_spent, joined_at) VALUES (?, ?, ?, ?, ?, ?)",
          (
              int(u["user_id"]),
              u.get("full_name") or "",
              u.get("username") or "",
              u.get("lang") or "bn",
              float(u.get("total_spent") or 0.0),
              u.get("joined_at") or now_str(),
          ),
      )
      restored["users"] += 1
    for o in tables.get("orders", []):
      cur.execute(
          "INSERT INTO orders (id, user_id, plan_id, trx_id, proof_photo_id, delivered_key, final_amount, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
          (
              int(o["id"]),
              int(o["user_id"]),
              int(o["plan_id"]),
              o.get("trx_id") or "",
              o.get("proof_photo_id") or "",
              o.get("delivered_key") or "",
              float(o.get("final_amount") or 0.0),
              o.get("status") or "pending",
              o.get("created_at") or now_str(),
          ),
      )
      restored["orders"] += 1
    pay_rows = tables.get("payment_settings", [])
    if pay_rows:
      pr = pay_rows[0]
      cur.execute(
          """
          INSERT INTO payment_settings (id, bkash, nagad) VALUES (1, ?, ?)
          ON CONFLICT(id) DO UPDATE SET bkash = excluded.bkash, nagad = excluded.nagad
          """,
          (
              (pr.get("bkash") or DEFAULT_BKASH).strip(),
              (pr.get("nagad") or DEFAULT_NAGAD).strip(),
          ),
      )
    conn.commit()
    return restored
  except Exception:
    conn.rollback()
    raise
  finally:
    conn.close()


async def send_backup_file_to_admin(chat_id: int, title_prefix: str = "BACKUP"):
  if not bot:
    return
  payload = export_full_backup_payload()
  raw_bytes = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
  filename = f"zoro404_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
  await bot.send_document(
      chat_id=chat_id,
      document=BufferedInputFile(raw_bytes, filename=filename),
      caption=f"💾 <b>{html.escape(title_prefix)}</b>",
      parse_mode="HTML",
      reply_markup=back_to_admin_kb(),
  )


def register_or_update_user(message: Message):
  uid = message.from_user.id
  full_name = message.from_user.full_name or "User"
  username = (
      f"@{message.from_user.username}" if message.from_user.username else "N/A"
  )
  joined = now_str()
  conn = get_conn()
  cur = conn.cursor()
  row = cur.execute(
      "SELECT lang, total_spent FROM users WHERE user_id = ?", (uid,)
  ).fetchone()
  is_new = row is None
  if is_new:
    cur.execute(
        "INSERT INTO users (user_id, full_name, username, lang, joined_at) VALUES (?, ?, ?, 'bn', ?)",
        (uid, full_name, username, joined),
    )
    lang, total_spent = "bn", 0.0
  else:
    lang = row["lang"] or "bn"
    total_spent = float(row["total_spent"] or 0.0)
    cur.execute(
        "UPDATE users SET full_name = ?, username = ? WHERE user_id = ?",
        (full_name, username, uid),
    )
  total_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
  conn.commit()
  conn.close()
  return is_new, lang, total_spent, total_users, full_name, username, joined


def main_menu(user_id: int, lang: str) -> ReplyKeyboardMarkup:
  if lang == "en":
    rows = [
        [KeyboardButton(text="🛒 Buy Keys"), KeyboardButton(text="📦 My Orders")],
        [
            KeyboardButton(text="🌐 Change Language"),
            KeyboardButton(text="📞 Support"),
        ],
    ]
  else:
    rows = [
        [
            KeyboardButton(text="🛒 পাসওয়ার্ড কিনুন"),
            KeyboardButton(text="📦 আমার অর্ডার"),
        ],
        [
            KeyboardButton(text="🌐 ভাষা পরিবর্তন"),
            KeyboardButton(text="📞 সাপোর্ট"),
        ],
    ]
  if user_id == ADMIN_ID:
    rows.append([KeyboardButton(text="🛠 Admin Panel")])
  return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def admin_panel_kb() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(
                  text="🌱 Re-Seed Default", callback_data="adm_reseed"
              ),
              InlineKeyboardButton(
                  text="✏️ Edit Price", callback_data="adm_editplan"
              ),
          ],
          [
              InlineKeyboardButton(
                  text="⏱ Add Plan", callback_data="adm_addplan"
              ),
              InlineKeyboardButton(
                  text="🗑 Del Item", callback_data="adm_delmenu"
              ),
          ],
          [
              InlineKeyboardButton(
                  text="📋 Pending Orders", callback_data="adm_orders"
              ),
              InlineKeyboardButton(
                  text="💳 Payment Nos", callback_data="adm_paynums"
              ),
          ],
          [
              InlineKeyboardButton(
                  text="📊 Sales Report", callback_data="adm_report"
              ),
              InlineKeyboardButton(
                  text="📢 Broadcast", callback_data="adm_broadcast"
              ),
          ],
          [
              InlineKeyboardButton(text="💾 Backup", callback_data="adm_backup"),
              InlineKeyboardButton(
                  text="♻️ Restore JSON", callback_data="adm_restore"
              ),
          ],
          [
              InlineKeyboardButton(
                  text="💥 Reset All", callback_data="adm_resetall"
              ),
              InlineKeyboardButton(
                  text="📋 Export Seed", callback_data="adm_export_seed"
              ),
          ],
      ]
  )


def build_category_kb(categories: list[str]) -> InlineKeyboardMarkup:
  rows: list[list[InlineKeyboardButton]] = []
  ordered = ["ROOT", "NON_ROOT", "IOS", "PC", "ALL"]
  seen = set()

  def _add_cat(cat_key: str):
    key = (cat_key or "ALL").strip().upper()
    if key in seen:
      return
    seen.add(key)
    label = CATEGORY_LABELS.get(key, f"📂 {key.replace('_', ' ')}")
    rows.append([InlineKeyboardButton(text=label, callback_data=f"cat_{key}")])

  for c in ordered:
    if c in categories:
      _add_cat(c)
  for c in categories:
    _add_cat(c)

  if not rows:
    rows.append(
        [InlineKeyboardButton(text="📦 ALL PRODUCTS", callback_data="cat_ALL")]
    )
  return InlineKeyboardMarkup(inline_keyboard=rows)


def order_approve_kb(oid: int) -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[[
          InlineKeyboardButton(
              text="🔑 Approve & Send Key", callback_data=f"reqapp_{oid}"
          ),
          InlineKeyboardButton(text="❌ Reject", callback_data=f"rej_{oid}"),
      ]]
  )


@dp.message(CommandStart())
async def cmd_start(message: Message):
  uid = message.from_user.id
  admin_states.pop(uid, None)
  user_states.pop(uid, None)
  is_new, lang, _, total_users, full_name, username, joined = (
      register_or_update_user(message)
  )
  if is_new and uid != ADMIN_ID and bot:
    try:
      await bot.send_message(
          ADMIN_ID,
          f"🎉 New User!\n👤 {full_name} ({username})\n🆔 <code>{uid}</code>\n🕒 {joined}\n👥 Total: {total_users}",
          parse_mode="HTML",
      )
    except Exception:
      pass
  await message.answer(
      f"👋 <b>স্বাগতম, {html.escape(full_name)}!</b>",
      parse_mode="HTML",
      reply_markup=main_menu(uid, lang),
  )


@dp.message(Command("admin"))
@dp.message(F.text == "🛠 Admin Panel")
async def cmd_admin(message: Message):
  if message.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  u_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
  p_cnt = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
  pl_cnt = conn.execute("SELECT COUNT(*) FROM plans").fetchone()[0]
  o_cnt = conn.execute(
      "SELECT COUNT(*) FROM orders WHERE status='pending'"
  ).fetchone()[0]
  conn.close()
  await message.answer(
      f"🛠 <b>ADMIN MANAGER</b>\n👥 Users: <b>{u_cnt}</b> | 📦 Products: <b>{p_cnt}</b> | ⏱ Plans: <b>{pl_cnt}</b> | ⏳ Pending: <b>{o_cnt}</b>",
      parse_mode="HTML",
      reply_markup=admin_panel_kb(),
  )


@dp.callback_query(F.data == "back_adm_panel")
async def cb_back_adm(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  admin_states.pop(ADMIN_ID, None)
  await callback.message.edit_text(
      "🛠 <b>ADMIN MANAGER</b>",
      parse_mode="HTML",
      reply_markup=admin_panel_kb(),
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_export_seed")
async def cb_export_seed(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  await callback.answer("সব প্রোডাক্ট এক্সপোর্ট হচ্ছে...")

  seed_text, prod_count, plan_count = build_catalog_seed_text()
  chunks = split_text_chunks(seed_text, limit=3500)
  total_parts = len(chunks)

  for idx, part in enumerate(chunks, start=1):
    header = (
        f"📋 <b>Catalog Seed ({idx}/{total_parts})</b> — "
        f"📦 {prod_count} প্রোডাক্ট | ⏱ {plan_count} প্ল্যান\n"
    )
    is_last = idx == total_parts
    await callback.message.answer(
        f"{header}<pre>{html.escape(part)}</pre>",
        parse_mode="HTML",
        reply_markup=back_to_admin_kb() if is_last else None,
    )
    if total_parts > 1:
      await asyncio.sleep(0.15)

  raw = seed_text.encode("utf-8")
  fname = f"catalog_seed_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py"
  await callback.message.answer_document(
      document=BufferedInputFile(raw, filename=fname),
      caption=(
          f"📄 <b>Full Seed File</b> — মোট <b>{prod_count}</b> প্রোডাক্ট, "
          f"<b>{plan_count}</b> প্ল্যান, <b>{len(seed_text.splitlines())}</b> লাইন।"
      ),
      parse_mode="HTML",
      reply_markup=back_to_admin_kb(),
  )


@dp.callback_query(F.data == "adm_reseed")
async def cb_reseed(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  seed_default_catalog(force=True)
  await callback.answer("সব ১৮টা প্রোডাক্ট ও দাম সেট হয়েছে!", show_alert=True)


@dp.callback_query(F.data == "adm_addplan")
async def cb_addplan(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  prods = conn.execute("SELECT id, name FROM products ORDER BY id").fetchall()
  conn.close()
  kb = [
      [
          InlineKeyboardButton(
              text=f"📦 {r['name']}", callback_data=f"planprod_{r['id']}"
          )
      ]
      for r in prods
  ]
  kb.append(
      [InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")]
  )
  await callback.message.edit_text(
      "প্ল্যান যোগ করতে প্রোডাক্ট বাছুন:",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("planprod_"))
async def cb_planprod(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  pid = int(callback.data.split("_", 1)[1])
  admin_states[ADMIN_ID] = {"step": "addplan_raw", "pid": pid}
  await callback.message.answer(
      "লিখুন: <code>7 DAYS 300</code>",
      parse_mode="HTML",
      reply_markup=back_to_admin_kb(),
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_editplan")
async def cb_editplan(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  rows = conn.execute(
      "SELECT pl.id, p.name, pl.duration, pl.price FROM plans pl JOIN products p ON pl.product_id=p.id ORDER BY p.id, pl.id"
  ).fetchall()
  conn.close()
  kb = [
      [
          InlineKeyboardButton(
              text=f"✏️ {r['name']} {r['duration']} (৳{r['price']:.0f})",
              callback_data=f"edp_{r['id']}",
          )
      ]
      for r in rows
  ]
  kb.append(
      [InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")]
  )
  await callback.message.edit_text(
      "দাম বদলাতে চাপুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb)
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("edp_"))
async def cb_edp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  plid = int(callback.data.split("_", 1)[1])
  admin_states[ADMIN_ID] = {"step": "edit_price", "plid": plid}
  await callback.message.answer(
      "নতুন দাম লিখুন:", reply_markup=back_to_admin_kb()
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_delmenu")
async def cb_delmenu(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  prods = conn.execute("SELECT id, name FROM products ORDER BY id").fetchall()
  conn.close()
  kb = [
      [InlineKeyboardButton(text=f"🗑 {r['name']}", callback_data=f"delp_{r['id']}")]
      for r in prods
  ]
  kb.append(
      [InlineKeyboardButton(text="⬅️ Back to Admin", callback_data="back_adm_panel")]
  )
  await callback.message.edit_text(
      "ডিলিট করতে প্রোডাক্ট বাছুন:",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("delp_"))
async def cb_delp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  pid = int(callback.data.split("_", 1)[1])
  conn = get_conn()
  conn.execute("DELETE FROM plans WHERE product_id=?", (pid,))
  conn.execute("DELETE FROM products WHERE id=?", (pid,))
  conn.commit()
  conn.close()
  await callback.message.edit_text(
      "🗑 ডিলিট হয়েছে।", reply_markup=back_to_admin_kb()
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_resetall")
async def cb_resetall(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  await send_backup_file_to_admin(ADMIN_ID, "BACKUP BEFORE RESET ALL")
  conn = get_conn()
  conn.execute("DELETE FROM orders")
  conn.execute("DELETE FROM plans")
  conn.execute("DELETE FROM products")
  conn.commit()
  conn.close()
  seed_default_catalog(force=True)
  await callback.message.answer(
      "💥 রিসেট হয়ে ডিফল্ট ক্যাটালগ আবার লোড হয়েছে!",
      reply_markup=back_to_admin_kb(),
  )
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
  await callback.message.answer(
      "♻️ ব্যাকআপ .json ফাইলটি পাঠান।", reply_markup=back_to_admin_kb()
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_paynums")
async def cb_paynums(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  bk, ng = get_payment_numbers()
  kb = InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(text="📱 Set bKash", callback_data="sp_bkash"),
              InlineKeyboardButton(text="📱 Set Nagad", callback_data="sp_nagad"),
          ],
          [
              InlineKeyboardButton(
                  text="⬅️ Back to Admin", callback_data="back_adm_panel"
              )
          ],
      ]
  )
  await callback.message.edit_text(
      f"bKash: <code>{bk}</code>\nNagad: <code>{ng}</code>",
      parse_mode="HTML",
      reply_markup=kb,
  )
  await callback.answer()


@dp.callback_query(F.data.in_(["sp_bkash", "sp_nagad"]))
async def cb_sp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  m = "bkash" if callback.data == "sp_bkash" else "nagad"
  admin_states[ADMIN_ID] = {"step": "set_pay", "method": m}
  await callback.message.answer(
      f"নতুন {m} নম্বর লিখুন:", reply_markup=back_to_admin_kb()
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_report")
async def cb_report(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  sales = conn.execute(
      "SELECT COUNT(*), COALESCE(SUM(final_amount),0) FROM orders WHERE status='approved'"
  ).fetchone()
  conn.close()
  await callback.message.answer(
      f"📊 Approved: <b>{sales[0]}</b> | Total: <b>৳{sales[1]:.0f}</b>",
      parse_mode="HTML",
      reply_markup=back_to_admin_kb(),
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_broadcast")
async def cb_broadcast(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  admin_states[ADMIN_ID] = {"step": "broadcast"}
  await callback.message.answer(
      "Broadcast মেসেজ লিখুন:", reply_markup=back_to_admin_kb()
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_orders")
async def cb_orders(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  rows = conn.execute(
      """
      SELECT o.id, o.user_id, p.name, pl.duration, o.final_amount, o.trx_id, o.proof_photo_id
      FROM orders o JOIN plans pl ON o.plan_id=pl.id JOIN products p ON pl.product_id=p.id
      WHERE o.status='pending' ORDER BY o.id DESC LIMIT 10
      """
  ).fetchall()
  conn.close()
  if not rows:
    await callback.message.edit_text(
        "Pending অর্ডার নেই।", reply_markup=back_to_admin_kb()
    )
    await callback.answer()
    return
  for r in rows:
    txt = f"📥 <b>Order #{r['id']}</b> | ID: <code>{r['user_id']}</code>\n📦 {r['name']} ({r['duration']}) — <b>৳{r['final_amount']:.0f}</b>\n💳 {r['trx_id'] or 'Screenshot'}"
    if r["proof_photo_id"]:
      await callback.message.answer_photo(
          r["proof_photo_id"],
          caption=txt,
          parse_mode="HTML",
          reply_markup=order_approve_kb(r["id"]),
      )
    else:
      await callback.message.answer(
          txt, parse_mode="HTML", reply_markup=order_approve_kb(r["id"])
      )
  await callback.message.answer(
      "⬆️ উপরের অর্ডারগুলো চেক করুন:", reply_markup=back_to_admin_kb()
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("reqapp_"))
async def cb_reqapp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  oid = int(callback.data.split("_", 1)[1])
  admin_states[ADMIN_ID] = {"step": "approve_key", "oid": oid}
  await callback.message.answer(
      f"🔑 Order #{oid} এর পাসওয়ার্ড / Key লিখে পাঠান:",
      reply_markup=back_to_admin_kb(),
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("rej_"))
async def cb_rej(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  oid = int(callback.data.split("_", 1)[1])
  conn = get_conn()
  row = conn.execute("SELECT user_id FROM orders WHERE id=?", (oid,)).fetchone()
  conn.execute("UPDATE orders SET status='rejected' WHERE id=?", (oid,))
  conn.commit()
  conn.close()
  if row and bot:
    try:
      await bot.send_message(row["user_id"], f"❌ অর্ডার #{oid} রিজেক্ট করা হয়েছে।")
    except Exception:
      pass
  await callback.answer("Rejected")


@dp.message(F.text.in_(["🌐 ভাষা পরিবর্তন", "🌐 Change Language"]))
async def btn_lang(message: Message):
  kb = InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(text="🇧🇩 বাংলা", callback_data="lang_bn"),
              InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
          ],
          [InlineKeyboardButton(text="❌ Close", callback_data="close_menu")],
      ]
  )
  await message.answer("ভাষা বেছে নিন:", reply_markup=kb)


@dp.callback_query(F.data == "close_menu")
async def cb_close_menu(callback: CallbackQuery):
  try:
    await callback.message.delete()
  except Exception:
    pass
  await callback.answer()


@dp.callback_query(F.data.startswith("lang_"))
async def cb_lang(callback: CallbackQuery):
  lang = callback.data.split("_", 1)[1]
  uid = callback.from_user.id
  conn = get_conn()
  conn.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, uid))
  conn.commit()
  conn.close()
  await callback.message.edit_text("✅ আপডেট হয়েছে!")
  if bot:
    await bot.send_message(uid, "মেনু রেডি:", reply_markup=main_menu(uid, lang))
  await callback.answer()


@dp.message(F.text.in_(["📞 সাপোর্ট", "📞 Support"]))
async def btn_support(message: Message):
  tg_url = build_tg_support_url(SUPPORT_HANDLE)
  wa_url = build_wa_url(WHATSAPP_NUMBER)
  await message.answer(
      f"📞 <b>Support</b>\n💬 <a href='{html.escape(tg_url)}'>Telegram</a> | 📱 <a href='{html.escape(wa_url)}'>WhatsApp</a>",
      parse_mode="HTML",
      link_preview_options=NO_PREVIEW,
      reply_markup=support_kb(),
  )


@dp.message(F.text.in_(["📦 আমার অর্ডার", "📦 My Orders"]))
async def btn_orders(message: Message):
  uid = message.from_user.id
  conn = get_conn()
  rows = conn.execute(
      "SELECT o.id, p.name, pl.duration, o.status, o.delivered_key FROM orders o JOIN plans pl ON o.plan_id=pl.id JOIN products p ON pl.product_id=p.id WHERE o.user_id=? ORDER BY o.id DESC LIMIT 10",
      (uid,),
  ).fetchall()
  conn.close()
  if not rows:
    await message.answer("কোনো অর্ডার নেই।")
    return
  lines = [
      f"#{r['id']} | <b>{html.escape(r['name'])}</b> ({r['duration']}) — <b>{r['status']}</b>"
      + (
          f"\n🔑 <code>{html.escape(r['delivered_key'])}</code>"
          if r["delivered_key"]
          else ""
      )
      for r in rows
  ]
  await message.answer("\n\n".join(lines), parse_mode="HTML")


@dp.message(F.text.in_(["🛒 পাসওয়ার্ড কিনুন", "🛒 Buy Keys"]))
async def btn_buy(message: Message):
  cats = get_all_categories_for_shop()
  await message.answer(
      "🗂 <b>ক্যাটাগরি সিলেক্ট করুন:</b>",
      parse_mode="HTML",
      reply_markup=build_category_kb(cats),
  )


@dp.callback_query(F.data == "back_cats")
async def cb_back_cats(callback: CallbackQuery):
  user_states.pop(callback.from_user.id, None)
  cats = get_all_categories_for_shop()
  await callback.message.edit_text(
      "🗂 <b>ক্যাটাগরি সিলেক্ট করুন:</b>",
      parse_mode="HTML",
      reply_markup=build_category_kb(cats),
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("cat_"))
async def cb_category(callback: CallbackQuery):
  cat_key = callback.data.split("_", 1)[1].strip().upper()
  conn = get_conn()
  if cat_key == "ALL":
    prods = conn.execute(
        "SELECT id, name, category FROM products ORDER BY id"
    ).fetchall()
  else:
    prods = conn.execute(
        "SELECT id, name, category FROM products WHERE UPPER(COALESCE(category,'ALL')) = ? ORDER BY id",
        (cat_key,),
    ).fetchall()
  conn.close()
  if not prods:
    await callback.answer("এই ক্যাটাগরিতে প্রোডাক্ট নেই", show_alert=True)
    return
  label = CATEGORY_LABELS.get(cat_key, f"📂 {cat_key.replace('_', ' ')}")
  kb = [
      [
          InlineKeyboardButton(
              text=f"🔹 {r['name']}", callback_data=f"prod_{r['id']}"
          )
      ]
      for r in prods
  ]
  kb.append(
      [InlineKeyboardButton(text="⬅️ Categories", callback_data="back_cats")]
  )
  await callback.message.edit_text(
      f"{html.escape(label)}\n🛒 <b>প্রোডাক্ট সিলেক্ট করুন:</b>",
      parse_mode="HTML",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("prod_"))
async def cb_prod(callback: CallbackQuery):
  pid = int(callback.data.split("_", 1)[1])
  conn = get_conn()
  p = conn.execute(
      "SELECT name, category FROM products WHERE id=?", (pid,)
  ).fetchone()
  plans = conn.execute(
      "SELECT id, duration, price, stock, bonus FROM plans WHERE product_id=? ORDER BY id",
      (pid,),
  ).fetchall()
  conn.close()
  if not p or not plans:
    await callback.answer("প্ল্যান নেই", show_alert=True)
    return
  cat_key = (p["category"] or "ALL").strip().upper()
  kb = []
  for pl in plans:
    stock_tag = " • STOCK OUT" if int(pl["stock"] or 0) <= 0 else ""
    bonus_txt = f" • {pl['bonus']}" if pl["bonus"] else ""
    kb.append([
        InlineKeyboardButton(
            text=f"⏱ {pl['duration']} | ৳{pl['price']:.0f}{bonus_txt}{stock_tag}",
            callback_data=f"plan_{pl['id']}",
        )
    ])
  kb.append([
      InlineKeyboardButton(
          text="⬅️ Back to Category", callback_data=f"cat_{cat_key}"
      ),
      InlineKeyboardButton(text="🗂 Categories", callback_data="back_cats"),
  ])
  await callback.message.edit_text(
      f"📦 <b>{html.escape(p['name'])}</b> ({html.escape(cat_key)})",
      parse_mode="HTML",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
  )
  await callback.answer()


@dp.callback_query(F.data.startswith("plan_"))
async def cb_plan(callback: CallbackQuery):
  plid = int(callback.data.split("_", 1)[1])
  uid = callback.from_user.id
  conn = get_conn()
  row = conn.execute(
      "SELECT p.id AS pid, p.name, pl.duration, pl.price, pl.stock FROM plans pl JOIN products p ON pl.product_id=p.id WHERE pl.id=?",
      (plid,),
  ).fetchone()
  if not row:
    conn.close()
    return
  if int(row["stock"] or 0) <= 0:
    conn.close()
    await callback.answer("এই প্ল্যানটি এখন Stock Out", show_alert=True)
    return
  fp = float(row["price"])
  cur = conn.cursor()
  cur.execute(
      "INSERT INTO orders (user_id, plan_id, final_amount, status, created_at) VALUES (?, ?, ?, 'pending_payment', ?)",
      (uid, plid, fp, now_str()),
  )
  oid = cur.lastrowid
  conn.commit()
  conn.close()
  user_states[uid] = {
      "step": "wait_proof",
      "oid": oid,
      "pname": row["name"],
      "duration": row["duration"],
      "amount": fp,
  }
  pay_kb = InlineKeyboardMarkup(
      inline_keyboard=[[
          InlineKeyboardButton(
              text="⬅️ Back to Plans", callback_data=f"prod_{row['pid']}"
          ),
          InlineKeyboardButton(text="🗂 Categories", callback_data="back_cats"),
      ]]
  )
  await callback.message.edit_text(
      f"🛒 <b>অর্ডার #{oid}</b>\n📦 {row['name']} ({row['duration']})\n\n{build_bd_payment_block(fp)}",
      parse_mode="HTML",
      link_preview_options=NO_PREVIEW,
      reply_markup=pay_kb,
  )
  await callback.answer()


@dp.message()
async def handle_all(message: Message):
  uid = message.from_user.id
  txt = (message.text or "").strip()

  if uid == ADMIN_ID and uid in admin_states:
    st = admin_states[uid]
    step = st.get("step")

    if step == "wait_restore_file" and message.document and bot:
      buf = io.BytesIO()
      try:
        await send_backup_file_to_admin(uid, "PRE-RESTORE SAFETY BACKUP")
        await bot.download(message.document, destination=buf)
        data = json.loads(buf.getvalue().decode("utf-8"))
        restored = import_full_backup_payload(data)
        admin_states.pop(uid, None)
        await message.answer(
            f"✅ Restore Done! Users: {restored['users']} | Products: {restored['products']} | Plans: {restored['plans']} | Orders: {restored['orders']}",
            reply_markup=back_to_admin_kb(),
        )
      except Exception as exc:
        logger.warning("Restore failed: %s", exc)
        await message.answer(
            "❌ রিস্টোর ব্যর্থ হয়েছে।", reply_markup=back_to_admin_kb()
        )
      return

    if step == "addplan_raw" and txt:
      parts = txt.rsplit(" ", 1)
      if len(parts) == 2 and parse_clean_price(parts[1]) > 0:
        dur = canon_duration(parts[0])
        pr = round_to_zero(parse_clean_price(parts[1]))
        conn = get_conn()
        conn.execute(
            "INSERT INTO plans (product_id, duration, price, stock) VALUES (?, ?, ?, 50)",
            (st["pid"], dur, pr),
        )
        conn.commit()
        conn.close()
        admin_states.pop(uid, None)
        await message.answer(
            f"✅ {dur} — <b>৳{pr:.0f}</b>",
            parse_mode="HTML",
            reply_markup=back_to_admin_kb(),
        )
      else:
        await message.answer(
            "❌ সঠিক ফরম্যাটে দিন: <code>7 DAYS 300</code>",
            parse_mode="HTML",
            reply_markup=back_to_admin_kb(),
        )
      return

    if step == "edit_price":
      pr = round_to_zero(parse_clean_price(txt))
      if pr > 0:
        conn = get_conn()
        conn.execute("UPDATE plans SET price=? WHERE id=?", (pr, st["plid"]))
        conn.commit()
        conn.close()
        admin_states.pop(uid, None)
        await message.answer(
            f"✅ দাম আপডেট: <b>৳{pr:.0f}</b>",
            parse_mode="HTML",
            reply_markup=back_to_admin_kb(),
        )
      else:
        await message.answer(
            "❌ সঠিক দাম লিখুন।", reply_markup=back_to_admin_kb()
        )
      return

    if step == "set_pay" and len(txt) >= 4:
      update_payment_number(st["method"], txt)
      admin_states.pop(uid, None)
      await message.answer(
          f"✅ নম্বর আপডেট: <code>{txt}</code>",
          parse_mode="HTML",
          reply_markup=back_to_admin_kb(),
      )
      return

    if step == "approve_key" and txt and bot:
      oid = st["oid"]
      conn = get_conn()
      row = conn.execute(
          "SELECT user_id, plan_id, final_amount FROM orders WHERE id=?", (oid,)
      ).fetchone()
      if row:
        conn.execute(
            "UPDATE orders SET status='approved', delivered_key=? WHERE id=?",
            (txt, oid),
        )
        conn.execute(
            "UPDATE plans SET stock = CASE WHEN stock > 0 THEN stock - 1 ELSE 0 END WHERE id=?",
            (row["plan_id"],),
        )
        conn.execute(
            "UPDATE users SET total_spent = total_spent + ? WHERE user_id=?",
            (float(row["final_amount"] or 0.0), row["user_id"]),
        )
        conn.commit()
        try:
          await bot.send_message(
              row["user_id"],
              f"✅ অর্ডার #{oid} এপ্রুভ!\n🔑 <code>{html.escape(txt)}</code>",
              parse_mode="HTML",
          )
        except Exception:
          pass
      conn.close()
      admin_states.pop(uid, None)
      await message.answer(
          f"✅ Order #{oid} approved & key sent.",
          reply_markup=back_to_admin_kb(),
      )
      return

    if step == "broadcast" and txt and bot:
      conn = get_conn()
      users = [r[0] for r in conn.execute("SELECT user_id FROM users").fetchall()]
      conn.close()
      admin_states.pop(uid, None)
      ok = 0
      for u_id in users:
        try:
          await bot.send_message(
              u_id, f"📢 <b>{html.escape(txt)}</b>", parse_mode="HTML"
          )
          ok += 1
          await asyncio.sleep(0.05)
        except Exception:
          pass
      await message.answer(
          f"✅ Sent to {ok}/{len(users)}", reply_markup=back_to_admin_kb()
      )
      return

  if uid in user_states:
    ust = user_states[uid]
    if ust.get("step") == "wait_proof" and bot:
      has_photo = bool(message.photo)
      if not has_photo and not txt:
        await message.answer("❌ TrxID বা স্ক্রিনশট দিন।")
        return
      oid = ust["oid"]
      photo_id = message.photo[-1].file_id if has_photo else ""
      conn = get_conn()
      conn.execute(
          "UPDATE orders SET trx_id=?, proof_photo_id=?, status='pending' WHERE id=?",
          (txt, photo_id, oid),
      )
      conn.commit()
      conn.close()
      user_states.pop(uid, None)
      await message.answer(f"⏳ অর্ডার #{oid} ভেরিফিকেশনে পাঠানো হয়েছে।")
      cap = f"⚡ <b>Order #{oid}</b> | ID: <code>{uid}</code>\n📦 {ust['pname']} ({ust['duration']})\n💵 <b>৳{ust['amount']:.0f}</b>\n💳 {txt or 'Screenshot'}"
      if photo_id:
        await bot.send_photo(
            ADMIN_ID,
            photo_id,
            caption=cap,
            parse_mode="HTML",
            reply_markup=order_approve_kb(oid),
        )
      else:
        await bot.send_message(
            ADMIN_ID,
            cap,
            parse_mode="HTML",
            reply_markup=order_approve_kb(oid),
        )


async def setup_commands():
  if not bot:
    return
  user_cmds = [
      BotCommand(command="start", description="মেনু খুলুন"),
  ]
  admin_cmds = [
      BotCommand(command="start", description="মেনু খুলুন"),
      BotCommand(command="admin", description="অ্যাডমিন প্যানেল"),
  ]
  await bot.set_my_commands(user_cmds, scope=BotCommandScopeDefault())
  await bot.set_my_commands(
      admin_cmds, scope=BotCommandScopeChat(chat_id=ADMIN_ID)
  )


async def health_handler(request: web.Request):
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
  if not bot or not BOT_TOKEN:
    while True:
      await asyncio.sleep(3600)
  await setup_commands()
  await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
  logger.info("Bot running...")
  await dp.start_polling(bot)


if __name__ == "__main__":
  asyncio.run(main())
