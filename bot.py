import asyncio
from datetime import datetime
import html
import io
import json
import logging
import os
import re
import sqlite3
import aiohttp
from aiohttp import web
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

# Dolphin Reseller API Config
DOLPHIN_BASE_URL = (
    os.getenv("DOLPHIN_BASE_URL", "https://dolphinbot.catchmeifyoucan.org")
    .strip()
    .rstrip("/")
)
DOLPHIN_RESELLER_KEY = os.getenv("DOLPHIN_RESELLER_KEY", "").strip()
DOLPHIN_USER_AGENT = os.getenv(
    "DOLPHIN_USER_AGENT", "paymentdolphin0234432"
).strip()

NO_PREVIEW = LinkPreviewOptions(is_disabled=True)

DEFAULT_BKASH = "01862849299"
DEFAULT_NAGAD = "01778879676"

DEFAULT_CATALOG_SEED = [
    {
        "name": "DOLPHIN PLUS",
        "category": "ROOT",
        "plans": [
            ("1 DAY", 120.0, "INSTANT"),
            ("7 DAYS", 500.0, "POPULAR"),
            ("15 DAYS", 900.0, ""),
            ("30 DAYS", 1500.0, "BEST VALUE"),
        ],
    },
    {
        "name": "BR MODS ROOT",
        "category": "ROOT",
        "plans": [
            ("1 DAY", 50.0, ""),
            ("7 DAYS", 220.0, ""),
            ("15 DAYS", 420.0, ""),
            ("30 DAYS", 700.0, ""),
        ],
    },
    {
        "name": "ANGRY ROOT",
        "category": "ROOT",
        "plans": [
            ("1 DAY", 80.0, ""),
            ("7 DAYS", 320.0, ""),
            ("30 DAYS", 850.0, ""),
        ],
    },
    {
        "name": "NON ROOT SAFE",
        "category": "NON_ROOT",
        "plans": [
            ("1 DAY", 70.0, ""),
            ("7 DAYS", 280.0, ""),
            ("30 DAYS", 750.0, ""),
        ],
    },
    {
        "name": "IOS VIP PANEL",
        "category": "IOS",
        "plans": [
            ("1 DAY", 150.0, ""),
            ("7 DAYS", 600.0, ""),
            ("30 DAYS", 1600.0, ""),
        ],
    },
    {
        "name": "PC BYPASS PRO",
        "category": "PC_LAPTOP",
        "plans": [
            ("1 DAY", 130.0, ""),
            ("7 DAYS", 520.0, ""),
            ("30 DAYS", 1350.0, ""),
        ],
    },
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
  conn.execute("PRAGMA temp_store=MEMORY;")
  conn.execute("PRAGMA cache_size=-16000;")
  conn.execute("PRAGMA busy_timeout=15000;")
  return conn


bot = Bot(token=BOT_TOKEN) if BOT_TOKEN else None
dp = Dispatcher()


async def enforce_clean_menu_button():
  if not bot:
    return
  try:
    await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
  except Exception as exc:
    logger.warning("Failed to enforce MenuButtonCommands: %s", exc)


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
  tg_url = build_tg_support_url(SUPPORT_HANDLE)
  wa_url = build_wa_url(WHATSAPP_NUMBER)
  return InlineKeyboardMarkup(
      inline_keyboard=[
          [InlineKeyboardButton(text="💬 Telegram Support", url=tg_url)],
          [InlineKeyboardButton(text="📱 WhatsApp Support", url=wa_url)],
          [InlineKeyboardButton(text="JOIN UPDATE CHANNEL 🗣️", url=CHANNEL_URL)],
      ]
  )


async def safe_delete_message(chat_id: int, message_id: int | None):
  if not message_id or not bot:
    return
  try:
    await bot.delete_message(chat_id=chat_id, message_id=message_id)
  except Exception:
    pass


async def safe_delete_messages(chat_id: int, message_ids: list[int | None]):
  for mid in message_ids:
    await safe_delete_message(chat_id, mid)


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


def round_to_0_or_5(amount: float) -> float:
  if amount <= 0:
    return 0.0
  return float(max(5.0, round(float(amount) / 5.0) * 5.0))


def is_dolphin_product(pname: str) -> bool:
  return "dolphin" in (pname or "").strip().lower()


def is_angry_product(pname: str) -> bool:
  return "angry" in (pname or "").strip().lower()


def parse_days_count(duration: str) -> int:
  s = (duration or "").strip().lower()
  if "hour" in s or "hr" in s:
    return 0
  m = re.search(r"(\d+)\s*day", s)
  return int(m.group(1)) if m else 0


def calc_brand_price(
    site_price: float, pname: str = "", duration: str = ""
) -> float:
  sp = float(site_price)
  if sp <= 0:
    return 0.0
  if is_dolphin_product(pname):
    return round_to_0_or_5(sp)

  days = parse_days_count(duration)
  if days == 0:
    cut = 0.0 if sp <= 25 else 10.0
  elif days <= 1:
    cut = 10.0 if abs(sp - 60.0) < 1e-6 else (20.0 if sp >= 100 else 10.0)
  elif days <= 3:
    cut = 20.0
  elif days <= 10:
    cut = 30.0 if sp >= 250 else 20.0
  elif days <= 15:
    cut = 40.0 if sp >= 300 else 30.0
  else:
    cut = 60.0 if sp >= 500 else 40.0

  if is_angry_product(pname):
    if days <= 1:
      cut += 10.0
    elif days <= 7:
      cut = max(cut, 60.0)
    elif days <= 15:
      cut = 20.0
    else:
      cut = 60.0

  return round_to_zero(max(10.0, sp - cut))


def get_vip_discount_pct(total_spent: float) -> float:
  spent = float(total_spent or 0.0)
  if spent >= 5000.0:
    return 30.0
  if spent >= 2000.0:
    return 20.0
  return 0.0


def calc_vip_price_details(
    pname: str, base_price: float, total_spent: float
) -> tuple[float, float, float]:
  price = round_to_zero(float(base_price))
  if price <= 0 or is_dolphin_product(pname):
    return 0.0, 0.0, price
  pct = get_vip_discount_pct(total_spent)
  if pct <= 0:
    return 0.0, 0.0, price
  final_price = round_to_zero(price * (1.0 - pct / 100.0))
  if final_price >= price:
    return 0.0, 0.0, price
  return pct, round(price - final_price, 2), final_price


def calc_discount_details(
    pname: str,
    duration: str,
    base_price: float,
    user_disc_pct: float = 0.0,
    total_spent: float = 0.0,
) -> tuple[float, float, float]:
  _ = (duration, user_disc_pct)
  return calc_vip_price_details(pname, base_price, total_spent)


def normalize_bd_mobile(text: str) -> str | None:
  cleaned = re.sub(r"[\s\-\+]", "", text or "")
  if cleaned.startswith("880"):
    cleaned = "0" + cleaned[3:]
  return cleaned if re.fullmatch(r"01[3-9]\d{8}", cleaned) else None


def get_payment_numbers() -> tuple[str, str]:
  conn = get_conn()
  cur = conn.cursor()
  cur.execute("SELECT bkash, nagad FROM payment_settings WHERE id = 1")
  row = cur.fetchone()
  conn.close()
  if not row:
    return DEFAULT_BKASH, DEFAULT_NAGAD
  return (row["bkash"] or DEFAULT_BKASH).strip(), (
      row["nagad"] or DEFAULT_NAGAD
  ).strip()


def update_payment_number(method: str, number: str):
  conn = get_conn()
  cur = conn.cursor()
  if method == "bkash":
    cur.execute("UPDATE payment_settings SET bkash = ? WHERE id = 1", (number,))
  elif method == "nagad":
    cur.execute("UPDATE payment_settings SET nagad = ? WHERE id = 1", (number,))
  conn.commit()
  conn.close()


def build_wallet_verification_message(
    sender_number: str = "", trx_id: str = "", proof_photo_id: str = ""
) -> str:
  bkash_num, nagad_num = get_payment_numbers()
  norm_bk = normalize_bd_mobile(bkash_num) or bkash_num
  norm_ng = normalize_bd_mobile(nagad_num) or nagad_num
  num = normalize_bd_mobile(sender_number or "") or (sender_number or "").strip()
  trx = (trx_id or "").strip().upper()
  has_photo = bool((proof_photo_id or "").strip())

  if num and norm_bk and num == norm_bk:
    return f"এটা বিকাশ: {norm_bk}"
  if num and norm_ng and num == norm_ng:
    return f"এটা নগদ: {norm_ng}"
  if trx:
    if trx.startswith("BK") or "BKASH" in trx:
      return f"এটা বিকাশ: {norm_bk}"
    if trx.startswith("NG") or "NAGAD" in trx:
      return f"এটা নগদ: {norm_ng}"
    return f"TrxID: {trx} (বিকাশ {norm_bk} / নগদ {norm_ng} যাচাই করুন)"
  if num:
    return f"নম্বর: {num} (বিকাশ {norm_bk} / নগদ {norm_ng} যাচাই করুন)"
  if has_photo:
    return f"স্ক্রিনশট (বিকাশ {norm_bk} / নগদ {norm_ng} যাচাই করুন)"
  return f"এটা বিকাশ: {norm_bk} | এটা নগদ: {norm_ng}"


def build_bd_payment_block(amount: float) -> str:
  bkash_num, nagad_num = get_payment_numbers()
  proof_link = f'<a href="{html.escape(PAYMENT_PROOF_CHANNEL_URL)}">Click Here👈</a>'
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
        ("key_ownership", "id"),
    ]:
      cur.execute(f"SELECT * FROM {tbl} ORDER BY {order_col}")
      rows = [dict(r) for r in cur.fetchall()]
      tables[tbl] = rows
      counts[tbl] = len(rows)
    cur.execute("SELECT * FROM payment_settings WHERE id = 1")
    pay_row = cur.fetchone()
    tables["payment_settings"] = [dict(pay_row)] if pay_row else []
    return {
        "version": "zoro404_backup_v10_exact",
        "exported_at": now_str(),
        "counts": counts,
        "tables": tables,
    }
  finally:
    conn.close()


def import_full_backup_payload(payload: dict) -> dict[str, int]:
  """Exact restore: replaces DB tables with whatever is inside the JSON backup."""
  if not isinstance(payload, dict) or not isinstance(
      payload.get("tables"), dict
  ):
    raise ValueError("Invalid backup format")
  tables = payload["tables"]
  conn = get_conn()
  cur = conn.cursor()
  restored = {
      "users": 0,
      "products": 0,
      "plans": 0,
      "orders": 0,
      "key_ownership": 0,
  }
  try:
    cur.execute("BEGIN IMMEDIATE")
    # Clear existing snapshot tables so backup state is restored verbatim
    for tbl in ("key_ownership", "orders", "plans", "products", "users"):
      cur.execute(f"DELETE FROM {tbl}")

    for p in tables.get("products", []):
      pname = (p.get("name") or "").strip()
      if not pname:
        continue
      cat = (p.get("category") or "ALL").strip().upper()
      if p.get("id") is not None:
        cur.execute(
            "INSERT INTO products (id, name, category) VALUES (?, ?, ?)",
            (int(p["id"]), pname, cat),
        )
      else:
        cur.execute(
            "INSERT INTO products (name, category) VALUES (?, ?)", (pname, cat)
        )
      restored["products"] += 1

    for pl in tables.get("plans", []):
      if pl.get("product_id") is None:
        continue
      dur = canon_duration(pl.get("duration") or "")
      if not dur:
        continue
      cur.execute("SELECT id FROM products WHERE id = ?", (int(pl["product_id"]),))
      if not cur.fetchone():
        continue
      if pl.get("id") is not None:
        cur.execute(
            """
            INSERT INTO plans (id, product_id, duration, price, stock, bonus)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                int(pl["id"]),
                int(pl["product_id"]),
                dur,
                float(pl.get("price") or 0.0),
                int(pl.get("stock") or 0),
                pl.get("bonus") or "",
            ),
        )
      else:
        cur.execute(
            "INSERT INTO plans (product_id, duration, price, stock, bonus) VALUES (?, ?, ?, ?, ?)",
            (
                int(pl["product_id"]),
                dur,
                float(pl.get("price") or 0.0),
                int(pl.get("stock") or 0),
                pl.get("bonus") or "",
            ),
        )
      restored["plans"] += 1

    for u in tables.get("users", []):
      if u.get("user_id") is None:
        continue
      cur.execute(
          """
          INSERT INTO users (user_id, full_name, username, lang, balance, total_spent, discount_pct, referral_count, referred_by, joined_at)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
          """,
          (
              int(u["user_id"]),
              u.get("full_name") or "User",
              u.get("username") or "N/A",
              u.get("lang") or "bn",
              float(u.get("balance") or 0.0),
              float(u.get("total_spent") or 0.0),
              float(u.get("discount_pct") or 0.0),
              int(u.get("referral_count") or 0),
              int(u.get("referred_by") or 0),
              u.get("joined_at") or now_str(),
          ),
      )
      restored["users"] += 1

    for o in tables.get("orders", []):
      if o.get("user_id") is None or o.get("plan_id") is None:
        continue
      cur.execute("SELECT id FROM plans WHERE id = ?", (int(o["plan_id"]),))
      if not cur.fetchone():
        continue
      cur.execute(
          """
          INSERT INTO orders (id, user_id, plan_id, sender_number, trx_id, proof_photo_id, delivered_key, discount_used_pct, final_amount, status, created_at)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
          """,
          (
              int(o["id"]) if o.get("id") is not None else None,
              int(o["user_id"]),
              int(o["plan_id"]),
              o.get("sender_number") or "",
              o.get("trx_id") or "",
              o.get("proof_photo_id") or "",
              o.get("delivered_key") or "",
              float(o.get("discount_used_pct") or 0.0),
              float(o.get("final_amount") or 0.0),
              o.get("status") or "pending_payment",
              o.get("created_at") or now_str(),
          ),
      )
      restored["orders"] += 1

    for ko in tables.get("key_ownership", []):
      kval = (ko.get("key_value") or "").strip()
      if not kval:
        continue
      cur.execute(
          """
          INSERT INTO key_ownership (key_value, owner_user_id, product_name, created_at)
          VALUES (?, ?, ?, ?)
          """,
          (
              kval,
              int(ko.get("owner_user_id") or 0),
              ko.get("product_name") or "DOLPHIN",
              ko.get("created_at") or now_str(),
          ),
      )
      restored["key_ownership"] += 1

    pay_rows = tables.get("payment_settings", [])
    if pay_rows:
      pr = pay_rows[0]
      bk = (pr.get("bkash") or DEFAULT_BKASH).strip()
      ng = (pr.get("nagad") or DEFAULT_NAGAD).strip()
      cur.execute(
          """
          INSERT INTO payment_settings (id, bkash, nagad) VALUES (1, ?, ?)
          ON CONFLICT(id) DO UPDATE SET bkash = excluded.bkash, nagad = excluded.nagad
          """,
          (bk, ng),
      )

    conn.commit()
    return restored
  except Exception:
    conn.rollback()
    raise
  finally:
    conn.close()


async def send_backup_file_to_admin(
    chat_id: int, title_prefix: str = "DATABASE BACKUP READY!"
):
  if not bot:
    return
  payload = export_full_backup_payload()
  raw_bytes = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
  filename = f"zoro404_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
  c = payload["counts"]
  await bot.send_document(
      chat_id=chat_id,
      document=BufferedInputFile(raw_bytes, filename=filename),
      caption=(
          f"💾 <b>{html.escape(title_prefix)}</b>\n"
          f"👥 Users: <b>{c['users']}</b> | 📦 Products: <b>{c['products']}</b>\n"
          f"⏱ Plans: <b>{c['plans']}</b> | 🧾 Orders: <b>{c['orders']}</b>"
      ),
      parse_mode="HTML",
  )


def clean_reset_key_value(raw_text: str) -> str:
  cleaned = (raw_text or "").strip()
  if not cleaned:
    return ""
  m = re.search(r"(?:PASS|PASSWORD|PW)\s*[:=\-]?\s*(.+)$", cleaned, flags=re.I)
  if m and m.group(1).strip():
    return m.group(1).strip()
  return (
      re.sub(
          r"^(?:USER|PASS|PASSWORD|PW|KEY)\s*[:=\-]?\s*",
          "",
          cleaned,
          flags=re.I,
      ).strip()
      or cleaned
  )


def extract_key_tokens(raw_text: str) -> list[str]:
  cleaned = (raw_text or "").strip()
  if not cleaned:
    return []
  tokens = [cleaned]
  m = re.search(
      r"USER\s*[:=\-]?\s*(.+?)\s+(?:PASS|PASSWORD|PW)\s*[:=\-]?\s*(.+)$",
      cleaned,
      flags=re.I,
  )
  if m:
    for g in (m.group(1).strip(), m.group(2).strip()):
      if g and g not in tokens:
        tokens.append(g)
  return tokens


def assign_key_ownership(
    raw_key_text: str, owner_user_id: int, product_name: str = "DOLPHIN"
):
  tokens = extract_key_tokens(raw_key_text)
  if not tokens or not owner_user_id:
    return
  conn = get_conn()
  cur = conn.cursor()
  ts = now_str()
  for tok in tokens:
    cur.execute(
        """
        INSERT INTO key_ownership (key_value, owner_user_id, product_name, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(key_value) DO UPDATE SET
            owner_user_id = CASE WHEN key_ownership.owner_user_id = 0 THEN excluded.owner_user_id ELSE key_ownership.owner_user_id END,
            product_name = excluded.product_name
        """,
        (tok, int(owner_user_id), product_name, ts),
    )
  conn.commit()
  conn.close()


def verify_key_ownership(
    submitted_key: str, requester_user_id: int, lang: str = "bn"
) -> tuple[bool, str]:
  clean_k = clean_reset_key_value(submitted_key)
  if not clean_k:
    return False, "❌ পাসওয়ার্ডটি ভুল।" if lang == "bn" else "❌ Invalid password."
  if int(requester_user_id) == ADMIN_ID:
    return True, "OK"
  conn = get_conn()
  cur = conn.cursor()
  cur.execute(
      "SELECT owner_user_id FROM key_ownership WHERE LOWER(key_value) = LOWER(?) ORDER BY id DESC LIMIT 1",
      (clean_k,),
  )
  row = cur.fetchone()
  conn.close()
  if not row:
    return True, "OK"
  owner_id = int(row["owner_user_id"] or 0)
  if owner_id not in (0, int(requester_user_id)):
    return (
        False,
        "❌ এই পাসওয়ার্ডটি আপনার অ্যাকাউন্টে লক করা নেই।"
        if lang == "bn"
        else "❌ Not locked to your account.",
    )
  return True, "OK"


async def dolphin_reset_hwid_api(key_val: str, lang: str = "bn") -> tuple[bool, str]:
  clean_key = clean_reset_key_value(key_val)
  if not clean_key or not DOLPHIN_RESELLER_KEY:
    return (
        False,
        "❌ রিসেট API সেট করা নেই।"
        if lang == "bn"
        else "❌ Reset API not set.",
    )
  headers = {
      "User-Agent": DOLPHIN_USER_AGENT,
      "X-Reseller-Key": DOLPHIN_RESELLER_KEY,
      "Authorization": f"Bearer {DOLPHIN_RESELLER_KEY}",
      "Content-Type": "application/json",
  }
  endpoints = [
      f"{DOLPHIN_BASE_URL}/api/v1/reseller/reset-hwid",
      f"{DOLPHIN_BASE_URL}/api/reseller/reset-hwid",
      f"{DOLPHIN_BASE_URL}/api/v1/reset-hwid",
  ]
  timeout = aiohttp.ClientTimeout(total=12)
  async with aiohttp.ClientSession(timeout=timeout) as session:
    for url in endpoints:
      try:
        async with session.post(
            url, headers=headers, json={"key": clean_key, "password": clean_key}
        ) as resp:
          if resp.status == 404:
            continue
          if 200 <= resp.status < 300:
            return (
                True,
                "✅ পাসওয়ার্ড রিসেট সফল হয়েছে।"
                if lang == "bn"
                else "✅ Reset successful.",
            )
      except aiohttp.ClientError:
        continue
  return (
      False,
      "❌ পাসওয়ার্ড রিসেট করা যায়নি।"
      if lang == "bn"
      else "❌ Reset failed.",
  )


def is_valid_trx_or_proof_text(text: str) -> tuple[bool, str, bool]:
  raw = (text or "").strip()
  if not raw:
    return False, "", False
  mob = normalize_bd_mobile(raw)
  if mob:
    return True, mob, True
  trx = re.sub(r"[^A-Za-z0-9]", "", raw).upper()
  if 8 <= len(trx) <= 16 and any(c.isdigit() for c in trx) and any(c.isalpha() for c in trx):
    return True, trx, False
  return False, trx, False


def is_duplicate_proof(proof_val: str, is_mobile: bool = False) -> bool:
  if is_mobile or not proof_val:
    return False
  conn = get_conn()
  cur = conn.cursor()
  cur.execute(
      "SELECT COUNT(*) AS cnt FROM orders WHERE UPPER(TRIM(trx_id)) = ? AND status IN ('pending_payment', 'pending', 'approved')",
      (proof_val.upper(),),
  )
  cnt = cur.fetchone()["cnt"]
  conn.close()
  return cnt > 0


def init_db():
  conn = get_conn()
  cur = conn.cursor()
  cur.execute(
      """
      CREATE TABLE IF NOT EXISTS users (
          user_id INTEGER PRIMARY KEY, full_name TEXT DEFAULT '', username TEXT DEFAULT '',
          lang TEXT DEFAULT 'bn', balance REAL DEFAULT 0.0, total_spent REAL DEFAULT 0.0,
          discount_pct REAL DEFAULT 0.0, referral_count INTEGER DEFAULT 0, referred_by INTEGER DEFAULT 0,
          joined_at TEXT DEFAULT ''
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
          price REAL NOT NULL, stock INTEGER DEFAULT 20, bonus TEXT DEFAULT ''
      )
      """
  )
  cur.execute(
      """
      CREATE TABLE IF NOT EXISTS orders (
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, plan_id INTEGER NOT NULL,
          sender_number TEXT DEFAULT '', trx_id TEXT DEFAULT '', proof_photo_id TEXT DEFAULT '',
          delivered_key TEXT DEFAULT '', discount_used_pct REAL DEFAULT 0.0, final_amount REAL DEFAULT 0.0,
          status TEXT DEFAULT 'pending_payment', created_at TEXT DEFAULT ''
      )
      """
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS payment_settings (id INTEGER PRIMARY KEY CHECK (id = 1), bkash TEXT DEFAULT '', nagad TEXT DEFAULT '')"
  )
  cur.execute(
      """
      CREATE TABLE IF NOT EXISTS key_ownership (
          id INTEGER PRIMARY KEY AUTOINCREMENT, key_value TEXT UNIQUE NOT NULL,
          owner_user_id INTEGER NOT NULL, product_name TEXT DEFAULT 'DOLPHIN', created_at TEXT DEFAULT ''
      )
      """
  )
  cur.execute("SELECT COUNT(*) AS cnt FROM payment_settings WHERE id = 1")
  if cur.fetchone()["cnt"] == 0:
    cur.execute(
        "INSERT INTO payment_settings (id, bkash, nagad) VALUES (1, ?, ?)",
        (DEFAULT_BKASH, DEFAULT_NAGAD),
    )
  conn.commit()
  conn.close()


def seed_default_catalog(force: bool = False) -> int:
  conn = get_conn()
  cur = conn.cursor()
  existing = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
  if existing > 0 and not force:
    conn.close()
    return 0

  added_products = 0
  for item in DEFAULT_CATALOG_SEED:
    pname = item["name"].strip().upper()
    cat = item["category"].strip().upper()
    row = cur.execute(
        "SELECT id FROM products WHERE UPPER(name) = ? AND category = ?",
        (pname, cat),
    ).fetchone()
    if row:
      pid = row["id"]
    else:
      cur.execute(
          "INSERT INTO products (name, category) VALUES (?, ?)", (pname, cat)
      )
      pid = cur.lastrowid
      added_products += 1

    for dur, price, bonus in item["plans"]:
      canon_d = canon_duration(dur)
      exists_plan = cur.execute(
          "SELECT id FROM plans WHERE product_id = ? AND duration = ?",
          (pid, canon_d),
      ).fetchone()
      if not exists_plan:
        cur.execute(
            """
            INSERT INTO plans (product_id, duration, price, stock, bonus)
            VALUES (?, ?, ?, 25, ?)
            """,
            (pid, canon_d, float(price), bonus),
        )

  conn.commit()
  conn.close()
  return added_products


def register_or_update_user(message: Message):
  uid = message.from_user.id
  full_name = message.from_user.full_name or "User"
  username = f"@{message.from_user.username}" if message.from_user.username else "N/A"
  joined = now_str()
  conn = get_conn()
  cur = conn.cursor()
  cur.execute("SELECT lang, total_spent FROM users WHERE user_id = ?", (uid,))
  row = cur.fetchone()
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
    cur.execute("UPDATE users SET full_name = ?, username = ? WHERE user_id = ?", (full_name, username, uid))
  total_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
  conn.commit()
  conn.close()
  return is_new, lang, total_spent, total_users, full_name, username, joined


def get_user_info(user_id: int):
  conn = get_conn()
  row = conn.execute(
      "SELECT full_name, username, lang, total_spent FROM users WHERE user_id = ?",
      (user_id,),
  ).fetchone()
  conn.close()
  if not row:
    return "User", "N/A", "bn", 0.0
  return (
      row["full_name"] or "User",
      row["username"] or "N/A",
      row["lang"] or "bn",
      float(row["total_spent"] or 0.0),
  )


def set_lang(user_id: int, lang: str):
  conn = get_conn()
  conn.execute(
      """
      INSERT INTO users (user_id, full_name, username, lang, joined_at)
      VALUES (?, 'User', 'N/A', ?, ?)
      ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang
      """,
      (user_id, lang, now_str()),
  )
  conn.commit()
  conn.close()


def main_menu(user_id: int, lang: str) -> ReplyKeyboardMarkup:
  if lang == "en":
    rows = [
        [KeyboardButton(text="🛒 Buy Keys"), KeyboardButton(text="🔄 Reset System")],
        [KeyboardButton(text="📦 My Orders"), KeyboardButton(text="🌐 Change Language")],
        [KeyboardButton(text="📞 Support")],
    ]
  else:
    rows = [
        [KeyboardButton(text="🛒 পাসওয়ার্ড কিনুন"), KeyboardButton(text="🔄 রিসেট সিস্টেম")],
        [KeyboardButton(text="📦 আমার অর্ডার"), KeyboardButton(text="🌐 ভাষা পরিবর্তন")],
        [KeyboardButton(text="📞 সাপোর্ট")],
    ]
  if user_id == ADMIN_ID:
    rows.append([KeyboardButton(text="🛠 Admin Panel")])
  return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def admin_panel_kb() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(text="⚡ Quick Add", callback_data="adm_quickadd"),
              InlineKeyboardButton(text="➕ Add Product", callback_data="adm_addprod"),
          ],
          [
              InlineKeyboardButton(text="⏱ Add Plan", callback_data="adm_addplan"),
              InlineKeyboardButton(text="✏️ Edit Price", callback_data="adm_editplan"),
          ],
          [
              InlineKeyboardButton(text="🎁 Set Offer", callback_data="adm_setoffer"),
              InlineKeyboardButton(text="🗑 Del Item", callback_data="adm_delmenu"),
          ],
          [
              InlineKeyboardButton(text="🧹 Del All Plans", callback_data="adm_delallplans"),
              InlineKeyboardButton(text="🗑 Del All Prods", callback_data="adm_delallprods"),
          ],
          [
              InlineKeyboardButton(text="💥 Reset All (Backup)", callback_data="adm_resetall"),
              InlineKeyboardButton(text="♻️ Restore JSON", callback_data="adm_restore"),
          ],
          [
              InlineKeyboardButton(text="📋 Pending Orders", callback_data="adm_orders"),
              InlineKeyboardButton(text="🔐 Lock Key", callback_data="adm_lockkey"),
          ],
          [
              InlineKeyboardButton(text="💳 Payment Nos", callback_data="adm_paynums"),
              InlineKeyboardButton(text="🔎 User Lookup", callback_data="adm_lookup"),
          ],
          [
              InlineKeyboardButton(text="📊 Sales Report", callback_data="adm_report"),
              InlineKeyboardButton(text="📢 Broadcast", callback_data="adm_broadcast"),
          ],
          [
              InlineKeyboardButton(text="💾 Backup", callback_data="adm_backup"),
              InlineKeyboardButton(text="🛡 Lock Menu BTN", callback_data="adm_lockmenu"),
          ],
      ]
  )


def category_kb() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(text="🛡 ROOT", callback_data="cat_ROOT"),
              InlineKeyboardButton(text="🔓 NON ROOT", callback_data="cat_NON_ROOT"),
          ],
          [
              InlineKeyboardButton(text="📱 IOS", callback_data="cat_IOS"),
              InlineKeyboardButton(text="💻 PC / LAPTOP", callback_data="cat_PC_LAPTOP"),
          ],
          [InlineKeyboardButton(text="🌐 ALL PRODUCTS", callback_data="cat_ALL")],
          [InlineKeyboardButton(text="JOIN UPDATE CHANNEL 🗣️", url=CHANNEL_URL)],
      ]
  )


def easy_category_pick_kb() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(text="🛡 ROOT", callback_data="pickprodcat_ROOT"),
              InlineKeyboardButton(text="🔓 NON ROOT", callback_data="pickprodcat_NON_ROOT"),
          ],
          [
              InlineKeyboardButton(text="📱 IOS", callback_data="pickprodcat_IOS"),
              InlineKeyboardButton(text="💻 PC / LAPTOP", callback_data="pickprodcat_PC_LAPTOP"),
          ],
          [InlineKeyboardButton(text="🌐 ALL", callback_data="pickprodcat_ALL")],
          [InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")],
      ]
  )


def order_approve_start_kb(oid: int) -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(inline_keyboard=[[
      InlineKeyboardButton(text="🔑 Approve & Key", callback_data=f"reqapp_{oid}"),
      InlineKeyboardButton(text="❌ Reject", callback_data=f"rej_{oid}"),
  ]])


@dp.message(CommandStart())
async def cmd_start(message: Message):
  uid = message.from_user.id
  admin_states.pop(uid, None)
  user_states.pop(uid, None)
  is_new, lang, _, total_users, full_name, username, joined = register_or_update_user(message)
  if is_new and uid != ADMIN_ID and bot:
    try:
      await bot.send_message(
          ADMIN_ID,
          f"🎉 New User Joined!\n👤 {full_name} ({username})\n🆔 <code>{uid}</code>\n🕒 {joined}\n👥 Total: {total_users}",
          parse_mode="HTML",
      )
    except Exception:
      pass
  await message.answer(
      f"👋 <b>স্বাগতম, {html.escape(full_name)}!</b>\n📢 চ্যানেল: <a href='{html.escape(CHANNEL_URL)}'>CLICK HERE</a>"
      if lang == "bn"
      else f"👋 <b>Welcome, {html.escape(full_name)}!</b>",
      parse_mode="HTML",
      link_preview_options=NO_PREVIEW,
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
  o_cnt = conn.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
  conn.close()
  await message.answer(
      f"🛠 <b>PRO ADMIN CONTROL</b>\n👥 Users: <b>{u_cnt}</b> | 📦 Products: <b>{p_cnt}</b> | ⏱ Plans: <b>{pl_cnt}</b> | ⏳ Pending: <b>{o_cnt}</b>",
      parse_mode="HTML",
      reply_markup=admin_panel_kb(),
  )


@dp.callback_query(F.data == "back_adm_panel")
async def cb_back_adm_panel(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  admin_states.pop(ADMIN_ID, None)
  await callback.message.edit_text(
      "🛠 <b>PRO ADMIN CONTROL</b>", parse_mode="HTML", reply_markup=admin_panel_kb()
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_lockmenu")
async def cb_adm_lockmenu(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  await enforce_clean_menu_button()
  await callback.answer("Menu Button Commands মোডে লক করা হয়েছে!", show_alert=True)


@dp.callback_query(F.data == "adm_backup")
async def cb_adm_backup(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  await callback.answer("ব্যাকআপ তৈরি হচ্ছে...")
  await send_backup_file_to_admin(ADMIN_ID)


@dp.callback_query(F.data == "adm_restore")
async def cb_adm_restore(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  prompt = await callback.message.answer(
      "♻️ ব্যাকআপ <code>.json</code> ফাইলটি পাঠান (ফাইলে যা আছে ঠিক সেটাই রিস্টোর হবে):",
      parse_mode="HTML",
  )
  admin_states[ADMIN_ID] = {"step": "wait_restore_file", "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_resetall")
async def cb_adm_resetall(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  kb = InlineKeyboardMarkup(inline_keyboard=[[
      InlineKeyboardButton(text="✅ ব্যাকআপ নিয়ে সব রিসেট", callback_data="confirm_resetall"),
      InlineKeyboardButton(text="❌ বাতিল", callback_data="back_adm_panel"),
  ]])
  await callback.message.edit_text(
      "⚠️ <b>RESET ALL</b>: আগে একটি JSON ব্যাকআপ পাঠানো হবে, তারপর প্রোডাক্ট/প্ল্যান/অর্ডার/লক সব রিসেট হবে। নিশ্চিত?",
      parse_mode="HTML",
      reply_markup=kb,
  )
  await callback.answer()


@dp.callback_query(F.data == "confirm_resetall")
async def cb_confirm_resetall(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  await send_backup_file_to_admin(ADMIN_ID, title_prefix="AUTO BACKUP BEFORE RESET ALL")
  conn = get_conn()
  cur = conn.cursor()
  cur.execute("BEGIN IMMEDIATE")
  cur.execute("DELETE FROM key_ownership")
  cur.execute("DELETE FROM orders")
  cur.execute("DELETE FROM plans")
  cur.execute("DELETE FROM products")
  conn.commit()
  conn.close()
  await callback.message.edit_text(
      "💥 সব রিসেট সম্পন্ন! ব্যাকআপ JSON ফাইল পাঠানো হয়েছে—<b>♻️ Restore JSON</b> দিয়ে আবার সব ফেরত আনতে পারবেন।",
      parse_mode="HTML",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")]]),
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_quickadd")
async def cb_adm_quickadd(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  prompt = await callback.message.answer(
      "⚡ <b>QUICK ADD</b>\nলিখুন: <code>নাম | 1 DAY:100, 7 DAYS:450</code>",
      parse_mode="HTML",
  )
  admin_states[ADMIN_ID] = {"step": "quick_add_raw", "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_lockkey")
async def cb_adm_lockkey(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  prompt = await callback.message.answer("🔐 লিখুন: <code>user_id key_value</code>", parse_mode="HTML")
  admin_states[ADMIN_ID] = {"step": "lock_key", "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_addprod")
async def cb_adm_addprod(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  prompt = await callback.message.answer("➕ প্রোডাক্টের নাম লিখুন:")
  admin_states[ADMIN_ID] = {"step": "addprod_name", "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data.startswith("pickprodcat_"))
async def cb_pick_prod_cat(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  cat = callback.data.split("_", 1)[1]
  st = admin_states.pop(ADMIN_ID, {})
  pname = (st.get("pname") or "").strip()
  if not pname:
    await callback.answer("নাম পাওয়া যায়নি", show_alert=True)
    return
  conn = get_conn()
  conn.execute("INSERT INTO products (name, category) VALUES (?, ?)", (pname, cat))
  conn.commit()
  conn.close()
  await safe_delete_message(ADMIN_ID, callback.message.message_id)
  await callback.message.answer(f"✅ <b>{html.escape(pname)}</b> [{cat}] যুক্ত হয়েছে!", parse_mode="HTML")
  await callback.answer()


@dp.callback_query(F.data == "adm_addplan")
async def cb_adm_addplan(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  prods = conn.execute("SELECT id, name, category FROM products ORDER BY id").fetchall()
  conn.close()
  if not prods:
    await callback.answer("আগে প্রোডাক্ট যোগ করুন", show_alert=True)
    return
  rows = [[InlineKeyboardButton(text=f"📦 {r['name']} [{r['category']}]", callback_data=f"planprod_{r['id']}")] for r in prods]
  rows.append([InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")])
  await callback.message.edit_text("⏱ কোন প্রোডাক্টে প্ল্যান দেবেন?", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
  await callback.answer()


@dp.callback_query(F.data.startswith("planprod_"))
async def cb_plan_prod(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  pid = int(callback.data.split("_", 1)[1])
  prompt = await callback.message.answer("লিখুন: <code>1 DAY 150</code>", parse_mode="HTML")
  admin_states[ADMIN_ID] = {"step": "addplan_raw", "pid": pid, "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_editplan")
async def cb_adm_editplan(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  rows = conn.execute("SELECT pl.id, p.name, pl.duration, pl.price FROM plans pl JOIN products p ON pl.product_id=p.id ORDER BY pl.id").fetchall()
  conn.close()
  if not rows:
    await callback.answer("প্ল্যান নেই", show_alert=True)
    return
  kb = [[InlineKeyboardButton(text=f"✏️ {r['name']} {r['duration']} (৳{r['price']:.0f})", callback_data=f"edp_{r['id']}")] for r in rows]
  kb.append([InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")])
  await callback.message.edit_text("দাম বদলাতে চাপুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
  await callback.answer()


@dp.callback_query(F.data.startswith("edp_"))
async def cb_edp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  plid = int(callback.data.split("_", 1)[1])
  prompt = await callback.message.answer("নতুন দাম লিখুন:")
  admin_states[ADMIN_ID] = {"step": "edit_price", "plid": plid, "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_setoffer")
async def cb_adm_setoffer(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  rows = conn.execute("SELECT pl.id, p.name, pl.duration FROM plans pl JOIN products p ON pl.product_id=p.id ORDER BY pl.id").fetchall()
  conn.close()
  kb = [[InlineKeyboardButton(text=f"🎁 {r['name']} {r['duration']}", callback_data=f"ofp_{r['id']}")] for r in rows]
  kb.append([InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")])
  await callback.message.edit_text("অফার সেট করুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
  await callback.answer()


@dp.callback_query(F.data.startswith("ofp_"))
async def cb_ofp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  plid = int(callback.data.split("_", 1)[1])
  prompt = await callback.message.answer("অফার লিখুন (মুছতে <code>-</code>):", parse_mode="HTML")
  admin_states[ADMIN_ID] = {"step": "set_offer", "plid": plid, "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_delmenu")
async def cb_adm_delmenu(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  prods = conn.execute("SELECT id, name FROM products ORDER BY id").fetchall()
  conn.close()
  kb = [[InlineKeyboardButton(text=f"🗑 {r['name']}", callback_data=f"delp_{r['id']}")] for r in prods]
  kb.append([InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")])
  await callback.message.edit_text("ডিলিট করতে প্রোডাক্ট বাছুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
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
      "🗑 প্রোডাক্ট ডিলিট হয়েছে।",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")]]),
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_delallplans")
async def cb_adm_delallplans(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  kb = InlineKeyboardMarkup(inline_keyboard=[[
      InlineKeyboardButton(text="✅ হ্যাঁ, সব প্ল্যান ডিলিট করুন", callback_data="confirm_delallplans"),
      InlineKeyboardButton(text="❌ বাতিল", callback_data="back_adm_panel"),
  ]])
  await callback.message.edit_text(
      "⚠️ আপনি কি <b>সব প্রোডাক্টের সব প্ল্যান</b> একসাথে ডিলিট করতে চান?",
      parse_mode="HTML",
      reply_markup=kb,
  )
  await callback.answer()


@dp.callback_query(F.data == "confirm_delallplans")
async def cb_confirm_delallplans(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  await send_backup_file_to_admin(ADMIN_ID, title_prefix="AUTO BACKUP BEFORE DEL ALL PLANS")
  conn = get_conn()
  cur = conn.cursor()
  cur.execute("DELETE FROM plans")
  deleted = cur.rowcount
  conn.commit()
  conn.close()
  await callback.message.edit_text(
      f"🧹 সব প্ল্যান ডিলিট হয়েছে! (মোট <b>{deleted}</b>টি প্ল্যান মুছেছে)",
      parse_mode="HTML",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")]]),
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_delallprods")
async def cb_adm_delallprods(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  kb = InlineKeyboardMarkup(inline_keyboard=[[
      InlineKeyboardButton(text="✅ হ্যাঁ, সব প্রোডাক্ট ও প্ল্যান ডিলিট", callback_data="confirm_delallprods"),
      InlineKeyboardButton(text="❌ বাতিল", callback_data="back_adm_panel"),
  ]])
  await callback.message.edit_text(
      "⚠️ সতর্কতা: এতে <b>সব প্রোডাক্ট এবং তাদের সব প্ল্যান</b> একসাথে ডিলিট হয়ে যাবে। নিশ্চিত?",
      parse_mode="HTML",
      reply_markup=kb,
  )
  await callback.answer()


@dp.callback_query(F.data == "confirm_delallprods")
async def cb_confirm_delallprods(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  await send_backup_file_to_admin(ADMIN_ID, title_prefix="AUTO BACKUP BEFORE DEL ALL PRODS")
  conn = get_conn()
  cur = conn.cursor()
  cur.execute("DELETE FROM plans")
  deleted_plans = cur.rowcount
  cur.execute("DELETE FROM products")
  deleted_prods = cur.rowcount
  conn.commit()
  conn.close()
  await callback.message.edit_text(
      f"🗑 সব প্রোডাক্ট ডিলিট হয়েছে! (<b>{deleted_prods}</b> প্রোডাক্ট, <b>{deleted_plans}</b> প্ল্যান)",
      parse_mode="HTML",
      reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")]]),
  )
  await callback.answer()


@dp.callback_query(F.data == "adm_paynums")
async def cb_adm_paynums(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  bk, ng = get_payment_numbers()
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [
          InlineKeyboardButton(text="📱 Set bKash", callback_data="sp_bkash"),
          InlineKeyboardButton(text="📱 Set Nagad", callback_data="sp_nagad"),
      ],
      [InlineKeyboardButton(text="⬅️ Back", callback_data="back_adm_panel")],
  ])
  await callback.message.edit_text(f"bKash: <code>{bk}</code>\nNagad: <code>{ng}</code>", parse_mode="HTML", reply_markup=kb)
  await callback.answer()


@dp.callback_query(F.data.in_(["sp_bkash", "sp_nagad"]))
async def cb_sp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  m = "bkash" if callback.data == "sp_bkash" else "nagad"
  prompt = await callback.message.answer(f"নতুন {m} নম্বর লিখুন:")
  admin_states[ADMIN_ID] = {"step": "set_pay", "method": m, "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_lookup")
async def cb_adm_lookup(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  prompt = await callback.message.answer("User ID লিখুন:")
  admin_states[ADMIN_ID] = {"step": "lookup", "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_report")
async def cb_adm_report(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  sales = conn.execute(
      "SELECT COUNT(*), COALESCE(SUM(COALESCE(NULLIF(o.final_amount,0), pl.price)),0) FROM orders o JOIN plans pl ON o.plan_id=pl.id WHERE o.status='approved'"
  ).fetchone()
  conn.close()
  await callback.message.answer(f"📊 Approved: <b>{sales[0]}</b> | Total: <b>৳{sales[1]:.0f}</b>", parse_mode="HTML")
  await callback.answer()


@dp.callback_query(F.data == "adm_broadcast")
async def cb_adm_broadcast(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  prompt = await callback.message.answer("Broadcast মেসেজ লিখুন:")
  admin_states[ADMIN_ID] = {"step": "broadcast", "prompt_msg_id": prompt.message_id}
  await callback.answer()


@dp.callback_query(F.data == "adm_orders")
async def cb_adm_orders(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  conn = get_conn()
  rows = conn.execute(
      """
      SELECT o.id, o.user_id, p.name, pl.duration, pl.price, o.final_amount, o.sender_number, o.trx_id, o.proof_photo_id
      FROM orders o JOIN plans pl ON o.plan_id=pl.id JOIN products p ON pl.product_id=p.id
      WHERE o.status='pending' ORDER BY o.id DESC LIMIT 10
      """
  ).fetchall()
  conn.close()
  if not rows:
    await callback.answer("কোনো Pending অর্ডার নেই", show_alert=True)
    return
  for r in rows:
    amt = float(r["final_amount"] or r["price"] or 0.0)
    w = build_wallet_verification_message(r["sender_number"], r["trx_id"], r["proof_photo_id"])
    txt = f"📥 <b>Order #{r['id']}</b> | ID: <code>{r['user_id']}</code>\n📦 {r['name']} ({r['duration']}) — <b>৳{amt:.0f}</b>\n💳 {w}"
    if r["proof_photo_id"]:
      await callback.message.answer_photo(r["proof_photo_id"], caption=txt, parse_mode="HTML", reply_markup=order_approve_start_kb(r["id"]))
    else:
      await callback.message.answer(txt, parse_mode="HTML", reply_markup=order_approve_start_kb(r["id"]))
  await callback.answer()


@dp.callback_query(F.data.startswith("reqapp_"))
async def cb_reqapp(callback: CallbackQuery):
  if callback.from_user.id != ADMIN_ID:
    return
  oid = int(callback.data.split("_", 1)[1])
  prompt = await callback.message.answer(f"🔑 Order #{oid} এর Key/User-Pass দিন:")
  admin_states[ADMIN_ID] = {"step": "approve_key", "oid": oid, "prompt_msg_id": prompt.message_id, "alert_msg_id": callback.message.message_id}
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
  await safe_delete_message(ADMIN_ID, callback.message.message_id)
  await callback.answer("Rejected")


@dp.message(F.text.in_(["🌐 ভাষা পরিবর্তন", "🌐 Change Language"]))
async def btn_lang(message: Message):
  kb = InlineKeyboardMarkup(inline_keyboard=[[
      InlineKeyboardButton(text="🇧🇩 বাংলা", callback_data="lang_bn"),
      InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
  ]])
  await message.answer("ভাষা বেছে নিন / Choose Language:", reply_markup=kb)


@dp.callback_query(F.data.startswith("lang_"))
async def cb_lang(callback: CallbackQuery):
  lang = callback.data.split("_", 1)[1]
  uid = callback.from_user.id
  set_lang(uid, lang)
  await callback.message.edit_text("✅ ভাষা আপডেট হয়েছে!" if lang == "bn" else "✅ Language updated!")
  if bot:
    await bot.send_message(uid, "মেনু রেডি:", reply_markup=main_menu(uid, lang))
  await callback.answer()


@dp.message(F.text.in_(["📞 সাপোর্ট", "📞 Support"]))
async def btn_support(message: Message):
  tg_url = build_tg_support_url(SUPPORT_HANDLE)
  tg_label = "@" + tg_url.rsplit("/", 1)[-1]
  wa_url = build_wa_url(WHATSAPP_NUMBER)
  wa_label = html.escape(WHATSAPP_NUMBER)
  await message.answer(
      f"📞 <b>Support</b>\n"
      f"💬 Telegram: <a href=\"{html.escape(tg_url)}\">{html.escape(tg_label)}</a>\n"
      f"📱 WhatsApp: <a href=\"{html.escape(wa_url)}\">{wa_label}</a>",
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
      + (f"\n🔑 <code>{html.escape(r['delivered_key'])}</code>" if r["delivered_key"] else "")
      for r in rows
  ]
  await message.answer("\n\n".join(lines), parse_mode="HTML")


@dp.message(F.text.in_(["🔄 রিসেট সিস্টেম", "🔄 Reset System"]))
async def btn_reset(message: Message):
  uid = message.from_user.id
  user_states[uid] = {"step": "wait_reset_key"}
  await message.answer("🔄 আপনার পাসওয়ার্ড / Key লিখে পাঠান:")


@dp.message(F.text.in_(["🛒 পাসওয়ার্ড কিনুন", "🛒 Buy Keys"]))
async def btn_buy(message: Message):
  await message.answer("🛒 ক্যাটাগরি সিলেক্ট করুন:", reply_markup=category_kb())


@dp.callback_query(F.data == "back_cats")
async def cb_back_cats(callback: CallbackQuery):
  await callback.message.edit_text("🛒 ক্যাটাগরি সিলেক্ট করুন:", reply_markup=category_kb())
  await callback.answer()


@dp.callback_query(F.data.startswith("cat_"))
async def cb_cat(callback: CallbackQuery):
  cat = callback.data.split("_", 1)[1]
  conn = get_conn()
  if cat == "ALL":
    prods = conn.execute("SELECT id, name FROM products ORDER BY id").fetchall()
  else:
    prods = conn.execute("SELECT id, name FROM products WHERE category=? ORDER BY id", (cat,)).fetchall()
  conn.close()
  if not prods:
    await callback.answer("এই ক্যাটাগরিতে প্রোডাক্ট নেই", show_alert=True)
    return
  kb = [[InlineKeyboardButton(text=f"🔹 {r['name'].upper()}", callback_data=f"prod_{r['id']}")] for r in prods]
  kb.append([InlineKeyboardButton(text="⬅️ Back", callback_data="back_cats")])
  await callback.message.edit_text("📦 প্রোডাক্ট সিলেক্ট করুন:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
  await callback.answer()


@dp.callback_query(F.data.startswith("prod_"))
async def cb_prod(callback: CallbackQuery):
  pid = int(callback.data.split("_", 1)[1])
  uid = callback.from_user.id
  _, _, _, spent = get_user_info(uid)
  conn = get_conn()
  p = conn.execute("SELECT name, category FROM products WHERE id=?", (pid,)).fetchone()
  plans = conn.execute("SELECT id, duration, price, bonus FROM plans WHERE product_id=? ORDER BY id", (pid,)).fetchall()
  conn.close()
  if not p or not plans:
    await callback.answer("প্ল্যান নেই", show_alert=True)
    return
  kb = []
  for pl in plans:
    _, _, fp = calc_discount_details(p["name"], pl["duration"], float(pl["price"]), 0.0, spent)
    b = f" ({pl['bonus']})" if pl["bonus"] else ""
    kb.append([InlineKeyboardButton(text=f"⏱ {pl['duration']} | ৳{fp:.0f}{b}", callback_data=f"plan_{pl['id']}")])
  kb.append([InlineKeyboardButton(text="⬅️ Back", callback_data=f"cat_{p['category'] or 'ALL'}")])
  await callback.message.edit_text(f"📦 <b>{html.escape(p['name'].upper())}</b>", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
  await callback.answer()


@dp.callback_query(F.data.startswith("plan_"))
async def cb_plan(callback: CallbackQuery):
  plid = int(callback.data.split("_", 1)[1])
  uid = callback.from_user.id
  _, _, _, spent = get_user_info(uid)
  conn = get_conn()
  row = conn.execute(
      "SELECT p.name, pl.duration, pl.price, pl.bonus FROM plans pl JOIN products p ON pl.product_id=p.id WHERE pl.id=?",
      (plid,),
  ).fetchone()
  if not row:
    conn.close()
    return
  pct, _, fp = calc_discount_details(row["name"], row["duration"], float(row["price"]), 0.0, spent)
  created = now_str()
  cur = conn.cursor()
  cur.execute(
      "INSERT INTO orders (user_id, plan_id, discount_used_pct, final_amount, status, created_at) VALUES (?, ?, ?, ?, 'pending_payment', ?)",
      (uid, plid, pct, fp, created),
  )
  oid = cur.lastrowid
  conn.commit()
  conn.close()
  user_states[uid] = {"step": "wait_proof", "oid": oid, "pname": row["name"], "duration": row["duration"], "amount": fp}
  msg = f"🛒 <b>অর্ডার #{oid}</b>\n📦 {row['name']} ({row['duration']})\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n{build_bd_payment_block(fp)}"
  await callback.message.edit_text(msg, parse_mode="HTML", link_preview_options=NO_PREVIEW)
  await callback.answer()


@dp.message()
async def handle_all(message: Message):
  uid = message.from_user.id
  txt = (message.text or "").strip()

  if uid == ADMIN_ID and uid in admin_states:
    st = admin_states[uid]
    step = st.get("step")
    pid_msg = st.get("prompt_msg_id")

    if step == "wait_restore_file" and message.document and bot:
      buf = io.BytesIO()
      try:
        await send_backup_file_to_admin(uid, title_prefix="PRE-RESTORE SAFETY BACKUP")
        await bot.download(message.document, destination=buf)
        data = json.loads(buf.getvalue().decode("utf-8"))
        restored = import_full_backup_payload(data)
        admin_states.pop(uid, None)
        await safe_delete_messages(uid, [message.message_id, pid_msg])
        await message.answer(
            f"✅ Exact Restore Done! Users: {restored['users']} | Products: {restored['products']} | Plans: {restored['plans']} | Orders: {restored['orders']}"
        )
      except Exception as exc:
        logger.warning("Restore failed: %s", exc)
        await message.answer("❌ রিস্টোর ব্যর্থ হয়েছে। ফাইলটি চেক করুন।")
      return

    if step == "quick_add_raw" and "|" in txt:
      pname, rest = [x.strip() for x in txt.split("|", 1)]
      conn = get_conn()
      cur = conn.cursor()
      cur.execute("INSERT INTO products (name, category) VALUES (?, 'ALL')", (pname,))
      pid = cur.lastrowid
      added = 0
      for part in rest.split(","):
        if ":" in part:
          d, pr = [y.strip() for y in part.split(":", 1)]
          val = parse_clean_price(pr)
          if val > 0:
            cur.execute("INSERT INTO plans (product_id, duration, price, stock) VALUES (?, ?, ?, 20)", (pid, canon_duration(d), calc_brand_price(val, pname, d)))
            added += 1
      conn.commit()
      conn.close()
      admin_states.pop(uid, None)
      await safe_delete_messages(uid, [message.message_id, pid_msg])
      await message.answer(f"⚡ <b>{html.escape(pname)}</b> ও {added}টি প্ল্যান যুক্ত হয়েছে!", parse_mode="HTML")
      return

    if step == "addprod_name" and txt:
      admin_states[uid] = {"step": "addprod_cat", "pname": txt}
      await message.answer(f"📦 <b>{html.escape(txt)}</b> — ক্যাটাগরি বাছুন:", parse_mode="HTML", reply_markup=easy_category_pick_kb())
      return

    if step == "addplan_raw" and txt:
      parts = txt.rsplit(" ", 1)
      if len(parts) == 2 and parse_clean_price(parts[1]) > 0:
        dur = canon_duration(parts[0])
        pr = calc_brand_price(parse_clean_price(parts[1]), "", dur)
        conn = get_conn()
        conn.execute("INSERT INTO plans (product_id, duration, price, stock) VALUES (?, ?, ?, 20)", (st["pid"], dur, pr))
        conn.commit()
        conn.close()
        admin_states.pop(uid, None)
        await message.answer(f"✅ প্ল্যান যোগ হয়েছে: <b>{dur}</b> — <b>৳{pr:.0f}</b>", parse_mode="HTML")
      return

    if step == "edit_price":
      pr = parse_clean_price(txt)
      if pr > 0:
        conn = get_conn()
        conn.execute("UPDATE plans SET price=? WHERE id=?", (round_to_zero(pr), st["plid"]))
        conn.commit()
        conn.close()
        admin_states.pop(uid, None)
        await message.answer(f"✅ দাম আপডেট: <b>৳{round_to_zero(pr):.0f}</b>", parse_mode="HTML")
      return

    if step == "set_offer" and txt:
      val = "" if txt == "-" else txt
      conn = get_conn()
      conn.execute("UPDATE plans SET bonus=? WHERE id=?", (val, st["plid"]))
      conn.commit()
      conn.close()
      admin_states.pop(uid, None)
      await message.answer("✅ অফার আপডেট হয়েছে।")
      return

    if step == "lock_key" and " " in txt:
      u_s, k_s = txt.split(" ", 1)
      try:
        assign_key_ownership(k_s, int(u_s.strip()))
      except ValueError:
        await message.answer("❌ সঠিক User ID দিন।")
        return
      admin_states.pop(uid, None)
      await message.answer(f"🔐 Key locked to <code>{u_s.strip()}</code>", parse_mode="HTML")
      return

    if step == "set_pay" and len(txt) >= 4:
      update_payment_number(st["method"], txt)
      admin_states.pop(uid, None)
      await message.answer(f"✅ নম্বর আপডেট: <code>{txt}</code>", parse_mode="HTML")
      return

    if step == "lookup" and txt.isdigit():
      tuid = int(txt)
      conn = get_conn()
      u = conn.execute("SELECT full_name, username, total_spent FROM users WHERE user_id=?", (tuid,)).fetchone()
      ords = conn.execute("SELECT id, status, delivered_key FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 5", (tuid,)).fetchall()
      conn.close()
      admin_states.pop(uid, None)
      if not u:
        await message.answer("❌ ইউজার পাওয়া যায়নি।")
        return
      o_txt = "\n".join(f"#{o['id']} [{o['status']}] {o['delivered_key'] or ''}" for o in ords) or "নেই"
      await message.answer(f"👤 {u['full_name']} ({u['username']})\n💰 Spent: ৳{u['total_spent']:.0f}\n{o_txt}")
      return

    if step == "approve_key" and txt and bot:
      oid = st["oid"]
      conn = get_conn()
      row = conn.execute(
          "SELECT o.user_id, o.final_amount, p.name FROM orders o JOIN plans pl ON o.plan_id=pl.id JOIN products p ON pl.product_id=p.id WHERE o.id=?",
          (oid,),
      ).fetchone()
      if row:
        conn.execute("UPDATE orders SET status='approved', delivered_key=? WHERE id=?", (txt, oid))
        conn.execute("UPDATE users SET total_spent = total_spent + ? WHERE user_id=?", (float(row["final_amount"] or 0.0), row["user_id"]))
        conn.commit()
        assign_key_ownership(txt, row["user_id"], product_name=row["name"] or "DOLPHIN")
        try:
          await bot.send_message(row["user_id"], f"✅ অর্ডার #{oid} এপ্রুভ!\n🔑 <code>{html.escape(txt)}</code>", parse_mode="HTML")
        except Exception:
          pass
      conn.close()
      admin_states.pop(uid, None)
      await safe_delete_messages(uid, [message.message_id, pid_msg, st.get("alert_msg_id")])
      return

    if step == "broadcast" and txt and bot:
      conn = get_conn()
      users = [r[0] for r in conn.execute("SELECT user_id FROM users").fetchall()]
      conn.close()
      admin_states.pop(uid, None)
      ok = 0
      for u_id in users:
        try:
          await bot.send_message(u_id, f"📢 <b>{html.escape(txt)}</b>", parse_mode="HTML")
          ok += 1
          await asyncio.sleep(0.05)
        except Exception:
          pass
      await message.answer(f"✅ Sent to {ok}/{len(users)}")
      return

  if uid in user_states:
    ust = user_states[uid]
    step = ust.get("step")
    _, _, lang, _ = get_user_info(uid)

    if step == "wait_reset_key" and txt:
      user_states.pop(uid, None)
      allowed, lmsg = verify_key_ownership(txt, uid, lang)
      if not allowed:
        await message.answer(lmsg)
        return
      _, amsg = await dolphin_reset_hwid_api(txt, lang)
      await message.answer(amsg)
      return

    if step == "wait_proof" and bot:
      has_photo = bool(message.photo)
      valid, cleaned, is_mob = is_valid_trx_or_proof_text(txt)
      if not has_photo and not valid:
        await message.answer("❌ সঠিক TrxID, নম্বর বা স্ক্রিনশট দিন।")
        return
      if valid and is_duplicate_proof(cleaned, is_mobile=is_mob):
        await message.answer("❌ ডুপ্লিকেট TrxID!")
        return
      oid = ust["oid"]
      photo_id = message.photo[-1].file_id if has_photo else ""
      s_num = cleaned if (valid and is_mob) else ""
      trx = cleaned if (valid and not is_mob) else ""
      conn = get_conn()
      conn.execute(
          "UPDATE orders SET sender_number=?, trx_id=?, proof_photo_id=?, status='pending' WHERE id=?",
          (s_num, trx, photo_id, oid),
      )
      conn.commit()
      conn.close()
      user_states.pop(uid, None)
      await message.answer(f"⏳ অর্ডার #{oid} ভেরিফিকেশনে পাঠানো হয়েছে।")
      w = build_wallet_verification_message(s_num, trx, photo_id)
      cap = f"⚡ <b>Order #{oid}</b> | ID: <code>{uid}</code>\n📦 {ust['pname']} ({ust['duration']})\n💵 <b>৳{ust['amount']:.0f}</b>\n💳 {w}"
      if photo_id:
        await bot.send_photo(ADMIN_ID, photo_id, caption=cap, parse_mode="HTML", reply_markup=order_approve_start_kb(oid))
      else:
        await bot.send_message(ADMIN_ID, cap, parse_mode="HTML", reply_markup=order_approve_start_kb(oid))
      return


async def setup_commands():
  if not bot:
    return
  cmds = [
      BotCommand(command="start", description="মেনু খুলুন"),
      BotCommand(command="admin", description="অ্যাডমিন প্যানেল"),
  ]
  await bot.set_my_commands(cmds, scope=BotCommandScopeDefault())
  await bot.set_my_commands(cmds, scope=BotCommandScopeChat(chat_id=ADMIN_ID))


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
  seed_default_catalog(force=False)
  await start_health_server()
  if not bot or not BOT_TOKEN:
    while True:
      await asyncio.sleep(3600)
  await setup_commands()
  await enforce_clean_menu_button()
  logger.info("Bot running with exact backup/restore & bulk controls...")
  await dp.start_polling(bot)


if __name__ == "__main__":
  asyncio.run(main())
