import os, re, html, json, asyncio, logging, sqlite3, hashlib
from datetime import datetime, timedelta
from contextlib import contextmanager
import httpx
from telegram import (Update, InlineKeyboardButton, InlineKeyboardMarkup,
                      ReplyKeyboardMarkup, KeyboardButton)
from telegram.constants import ParseMode
from telegram.ext import (Application, CommandHandler, CallbackQueryHandler,
                           MessageHandler, filters, ContextTypes)

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
log = logging.getLogger(__name__)

# ═══════════════ CONFIG ═══════════════
BOT_TOKEN = os.getenv("BOT_TOKEN", "9200532670:AAETYPoiBmiF86zUshfS5v4j9ywacoIbac4")
OTP_CHANNEL_ID = int(os.getenv("OTP_CHANNEL_ID", "-1005903821637"))
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "6803331007").split(",") if x.strip()]
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "8"))
NUMBERS_PER_USER = int(os.getenv("NUMBERS_PER_USER", "5"))
BOT_MODE = os.getenv("BOT_MODE", "polling")
PORT = int(os.getenv("PORT", "8080"))
RAILWAY_DOMAIN = os.getenv("RAILWAY_PUBLIC_DOMAIN", "")
FAIL_COOLDOWN = 60
LIVE_WINDOW_MIN = 5

DB = "otp_bot.db"

# ═══════════════ EMOJI ═══════════════
EMOJIS = {
    "lock":("5368324170671202286","🔒"), "key":("5368324170671202290","🔑"),
    "star":("5368324170671202287","⭐"), "fire":("5368324170671202288","🔥"),
    "check":("5368324170671202291","✅"), "cross":("5368324170671202292","❌"),
    "phone":("5368324170671202293","📱"), "clock":("5368324170671202294","⏰"),
    "globe":("5368324170671202295","🌍"), "shield":("5368324170671202296","🛡️"),
    "gear":("5368324170671202297","⚙️"), "info":("5368324170671202298","ℹ️"),
    "signal":("5368324170671202299","📡"), "building":("5368324170671202300","🏢"),
    "card":("5368324170671202301","💳"), "user":("5368324170671202302","👤"),
    "chart":("5368324170671202303","📊"), "menu":("5368324170671202304","☰"),
    "crown":("5368324170671202305","👑"),
}
def e(n):
    cid, fb = EMOJIS.get(n, (None, n))
    return f'<tg-emoji emoji-id="{cid}">{fb}</tg-emoji>' if cid else fb

# ═══════════════ TRANSLATIONS ═══════════════
LANGS = {
    "en": {"name": "English",      "flag": "🇬🇧"},
    "ur": {"name": "Roman Urdu",   "flag": "🇵🇰"},
    "ar": {"name": "العربية",       "flag": "🇸🇦"},
    "hi": {"name": "हिन्दी",         "flag": "🇮🇳"},
}

TRANS = {
"en": {
"welcome":            "👋 <b>Welcome, {name}!</b>",
"welcome_desc":       "Select a category and get your numbers.\nOTPs arrive automatically in channel.",
"join_first":         "🔒 <b>Join Required</b>\n\nJoin our OTP channel first to use this bot.",
"join_btn":           "📢 Join Channel",
"verify_btn":         "✅ I've Joined — Verify",
"not_joined":         "❌ You haven't joined yet.\n\nJoin the channel first, then press Verify.",
"verified":           "✅ Verified!",
"cannot_verify":      "⚠️ Cannot verify right now. Try again in a moment.",
"select_lang":        "🌐 <b>Select your language</b>",
"lang_set":           "✅ Language set to English",
"menu_categories":    "⭐ Categories",
"menu_help":          "ℹ️ Help",
"menu_lang":          "🌐 Change Language",
"menu_admin":         "⚙️ Admin Panel",
"help_text":          "ℹ️ <b>Help</b>\n\n1. Select a category\n2. Get {n} numbers\n3. 🔄 = change | 🗑 = delete\n4. OTP arrives automatically in channel",
"cat_type_title":     "Choose category type:",
"cat_country":        "🌍 Country",
"cat_range":          "🔥 Range",
"cat_name":           "⭐ Name",
"cat_service":        "⚙️ Service",
"back":               "« Back",
"refresh":            "🔄 Refresh",
"retry":              "🔄 Retry",
"your_numbers":       "Your numbers ({c}/{n}):",
"numbers_hint":       "🔄 = change | 🗑 = delete",
"no_numbers":         "❌ No numbers available right now. Try later.",
"num_changed":        "✅ New: {num}",
"num_no_available":   "❌ No numbers available",
"num_deleted":        "🗑 Deleted",
"not_your_number":    "This is not your number",
"try_again":          "⏳ Try again",
"profile_nums":       "Numbers",
"profile_ranges":     "Ranges",
"profile_otps":       "OTPs received",
},
"ur": {
"welcome":            "👋 <b>Khush Amdeed, {name}!</b>",
"welcome_desc":       "Category select karo aur numbers paao.\nOTP khud channel pe aayega.",
"join_first":         "🔒 <b>Join Zaroori</b>\n\nBot use karne ke liye pehle channel join karo.",
"join_btn":           "📢 Channel Join",
"verify_btn":         "✅ Join kiya — Verify",
"not_joined":         "❌ Aap ne join nahi kiya.\n\nPehle channel join karo, phir Verify dabao.",
"verified":           "✅ Verified!",
"cannot_verify":      "⚠️ Abhi verify nahi ho sakta. Thodi der baad try karo.",
"select_lang":        "🌐 <b>Apni language select karo</b>",
"lang_set":           "✅ Language set: Roman Urdu",
"menu_categories":    "⭐ Categories",
"menu_help":          "ℹ️ Help",
"menu_lang":          "🌐 Language Change",
"menu_admin":         "⚙️ Admin Panel",
"help_text":          "ℹ️ <b>Help</b>\n\n1. Category select karo\n2. {n} numbers milenge\n3. 🔄 = change | 🗑 = delete\n4. OTP khud channel pe aayega",
"cat_type_title":     "Category type choose karo:",
"cat_country":        "🌍 Country",
"cat_range":          "🔥 Range",
"cat_name":           "⭐ Name",
"cat_service":        "⚙️ Service",
"back":               "« Wapas",
"refresh":            "🔄 Refresh",
"retry":              "🔄 Dobara",
"your_numbers":       "Aapke numbers ({c}/{n}):",
"numbers_hint":       "🔄 = change | 🗑 = delete",
"no_numbers":         "❌ Abhi koi number available nahi. Baad mein try karo.",
"num_changed":        "✅ Naya: {num}",
"num_no_available":   "❌ Koi number available nahi",
"num_deleted":        "🗑 Delete ho gaya",
"not_your_number":    "Ye aapka number nahi",
"try_again":          "⏳ Dobara try karo",
"profile_nums":       "Numbers",
"profile_ranges":     "Ranges",
"profile_otps":       "OTPs",
},
"ar": {
"welcome":            "👋 <b>أهلاً وسهلاً، {name}!</b>",
"welcome_desc":       "اختر فئة واحصل على أرقامك.\nOTP يصل تلقائياً في القناة.",
"join_first":         "🔒 <b>الانضمام مطلوب</b>\n\nانضم إلى قناتنا أولاً لاستخدام البوت.",
"join_btn":           "📢 انضم للقناة",
"verify_btn":         "✅ انضممت — تحقق",
"not_joined":         "❌ لم تنضم بعد.\n\nانضم للقناة أولاً ثم اضغط تحقق.",
"verified":           "✅ تم التحقق!",
"cannot_verify":      "⚠️ لا يمكن التحقق الآن. حاول بعد قليل.",
"select_lang":        "🌐 <b>اختر لغتك</b>",
"lang_set":           "✅ تم تعيين اللغة العربية",
"menu_categories":    "⭐ الفئات",
"menu_help":          "ℹ️ مساعدة",
"menu_lang":          "🌐 تغيير اللغة",
"menu_admin":         "⚙️ لوحة الإدارة",
"help_text":          "ℹ️ <b>مساعدة</b>\n\n1. اختر فئة\n2. احصل على {n} أرقام\n3. 🔄 = تغيير | 🗑 = حذف\n4. OTP يصل تلقائياً في القناة",
"cat_type_title":     "اختر نوع الفئة:",
"cat_country":        "🌍 البلد",
"cat_range":          "🔥 النطاق",
"cat_name":           "⭐ الاسم",
"cat_service":        "⚙️ الخدمة",
"back":               "« رجوع",
"refresh":            "🔄 تحديث",
"retry":              "🔄 إعادة",
"your_numbers":       "أرقامك ({c}/{n}):",
"numbers_hint":       "🔄 = تغيير | 🗑 = حذف",
"no_numbers":         "❌ لا توجد أرقام متاحة الآن.",
"num_changed":        "✅ جديد: {num}",
"num_no_available":   "❌ لا توجد أرقام متاحة",
"num_deleted":        "🗑 تم الحذف",
"not_your_number":    "هذا ليس رقمك",
"try_again":          "⏳ حاول مرة أخرى",
"profile_nums":       "أرقام",
"profile_ranges":     "فئات",
"profile_otps":       "OTPs",
},
"hi": {
"welcome":            "👋 <b>स्वागत है, {name}!</b>",
"welcome_desc":       "श्रेणी चुनें और अपने नंबर प्राप्त करें।\nOTP चैनल पर स्वतः आएगा।",
"join_first":         "🔒 <b>शामिल होना ज़रूरी</b>\n\nबॉट का उपयोग करने के लिए पहले चैनल जॉइन करें।",
"join_btn":           "📢 चैनल जॉइन",
"verify_btn":         "✅ जॉइन किया — सत्यापित",
"not_joined":         "❌ आपने जॉइन नहीं किया।\n\nपहले चैनल जॉइन करें, फिर सत्यापित दबाएं।",
"verified":           "✅ सत्यापित!",
"cannot_verify":      "⚠️ अभी सत्यापित नहीं कर सकते। कुछ देर बाद कोशिश करें।",
"select_lang":        "🌐 <b>अपनी भाषा चुनें</b>",
"lang_set":           "✅ भाषा हिन्दी पर सेट",
"menu_categories":    "⭐ श्रेणियाँ",
"menu_help":          "ℹ️ सहायता",
"menu_lang":          "🌐 भाषा बदलें",
"menu_admin":         "⚙️ एडमिन पैनल",
"help_text":          "ℹ️ <b>सहायता</b>\n\n1. श्रेणी चुनें\n2. {n} नंबर मिलेंगे\n3. 🔄 = बदलें | 🗑 = हटाएं\n4. OTP चैनल पर स्वतः आएगा",
"cat_type_title":     "श्रेणी प्रकार चुनें:",
"cat_country":        "🌍 देश",
"cat_range":          "🔥 रेंज",
"cat_name":           "⭐ नाम",
"cat_service":        "⚙️ सेवा",
"back":               "« वापस",
"refresh":            "🔄 रीफ़्रेश",
"retry":              "🔄 पुनः",
"your_numbers":       "आपके नंबर ({c}/{n}):",
"numbers_hint":       "🔄 = बदलें | 🗑 = हटाएं",
"no_numbers":         "❌ अभी कोई नंबर उपलब्ध नहीं।",
"num_changed":        "✅ नया: {num}",
"num_no_available":   "❌ कोई नंबर उपलब्ध नहीं",
"num_deleted":        "🗑 हटा दिया",
"not_your_number":    "यह आपका नंबर नहीं है",
"try_again":          "⏳ पुनः प्रयास करें",
"profile_nums":       "नंबर",
"profile_ranges":     "श्रेणियाँ",
"profile_otps":       "OTPs",
},
}

def t(key, lang="en", **kw):
    lang = lang if lang in TRANS else "en"
    txt = TRANS[lang].get(key) or TRANS["en"].get(key, key)
    return txt.format(**kw) if kw else txt

# ═══════════════ DB ═══════════════
@contextmanager
def conn():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row
    try: yield c; c.commit()
    finally: c.close()

PRESET_PANELS = [
    ("enterprisesms", "Enterprise SMS", "https://official.enterprisesms.site/api/v1/sms", "bearer"),
    ("global1tel",    "Global1Tel",     "https://global1tel.org/crapi/viewstats",           "bearer"),
    ("ivasms",        "IVASMS",         "https://www.ivasms.com/api/v1",                   "cookie"),
    ("rezsms",        "RezSMS",         "https://rezsms.org/api/cdr.php",                  "query"),
    ("smspro",        "SMSPro",         "https://smspro.tel/api/v1/sms-logs",              "bearer"),
]

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS panels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
            base_url TEXT NOT NULL, auth_style TEXT DEFAULT 'bearer',
            api_key TEXT, active INTEGER DEFAULT 1, status TEXT DEFAULT 'unknown',
            last_error TEXT, last_polled TIMESTAMP, fail_count INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT, panel_id INTEGER NOT NULL,
            type TEXT NOT NULL, country TEXT, label TEXT NOT NULL, value TEXT NOT NULL,
            emoji TEXT DEFAULT '', active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS numbers_pool (
            id INTEGER PRIMARY KEY AUTOINCREMENT, category_id INTEGER NOT NULL,
            panel_id INTEGER, number TEXT NOT NULL, available INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, UNIQUE(category_id, number));
        CREATE TABLE IF NOT EXISTS user_numbers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL, number TEXT NOT NULL, panel_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS seen_otps (
            otp_id TEXT PRIMARY KEY, seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ref_code TEXT, panel_name TEXT);
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, first_name TEXT, username TEXT,
            total_otps INTEGER DEFAULT 0, joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            language TEXT, verified INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY, added_by INTEGER,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        """)
        for k, n, u, a in PRESET_PANELS:
            c.execute("INSERT OR IGNORE INTO panels (key,name,base_url,auth_style) VALUES (?,?,?,?)", (k, n, u, a))
    migrate()

def migrate():
    try:
        with conn() as c:
            cols = [r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()]
            if "language" not in cols:
                c.execute("ALTER TABLE users ADD COLUMN language TEXT")
            if "verified" not in cols:
                c.execute("ALTER TABLE users ADD COLUMN verified INTEGER DEFAULT 0")
            if "last_seen" not in cols:
                c.execute("ALTER TABLE users ADD COLUMN last_seen TIMESTAMP")
            cols = [r[1] for r in c.execute("PRAGMA table_info(seen_otps)").fetchall()]
            if "ref_code" not in cols:
                c.execute("ALTER TABLE seen_otps ADD COLUMN ref_code TEXT")
            if "panel_name" not in cols:
                c.execute("ALTER TABLE seen_otps ADD COLUMN panel_name TEXT")
            cols = [r[1] for r in c.execute("PRAGMA table_info(categories)").fetchall()]
            if "emoji" not in cols:
                c.execute("ALTER TABLE categories ADD COLUMN emoji TEXT DEFAULT ''")
    except Exception as ex:
        log.warning("Migration: %s", ex)

# ---------- Admins ----------
def is_admin(uid):
    if uid in ADMIN_IDS: return True
    with conn() as c:
        return c.execute("SELECT 1 FROM admins WHERE user_id=?", (uid,)).fetchone() is not None

def get_extra_admins():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM admins ORDER BY added_at DESC").fetchall()]

def add_extra_admin(uid, by):
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO admins (user_id, added_by) VALUES (?,?)", (uid, by))

def remove_extra_admin(uid):
    with conn() as c:
        c.execute("DELETE FROM admins WHERE user_id=?", (uid,))

# ---------- Settings ----------
def get_setting(key, default=None):
    with conn() as c:
        r = c.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

def set_setting(key, value):
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO app_settings (key,value) VALUES (?,?)", (key, str(value)))

def get_numbers_per_user():
    v = get_setting("numbers_per_user")
    if v:
        try: return int(v)
        except: pass
    return NUMBERS_PER_USER

# ---------- Users ----------
def upsert_user(uid, fn, un):
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO users (user_id,first_name,username,last_seen) VALUES (?,?,?,CURRENT_TIMESTAMP)", (uid, fn, un))
        c.execute("UPDATE users SET first_name=?, username=?, last_seen=CURRENT_TIMESTAMP WHERE user_id=?", (fn, un, uid))

def touch_user(uid):
    try:
        with conn() as c:
            c.execute("UPDATE users SET last_seen=CURRENT_TIMESTAMP WHERE user_id=?", (uid,))
    except Exception: pass

def get_user_lang(uid):
    with conn() as c:
        r = c.execute("SELECT language FROM users WHERE user_id=?", (uid,)).fetchone()
        return r["language"] if r and r["language"] else None

def set_user_lang(uid, lang):
    with conn() as c:
        c.execute("UPDATE users SET language=? WHERE user_id=?", (lang, uid))

def set_user_verified(uid):
    with conn() as c:
        c.execute("UPDATE users SET verified=1 WHERE user_id=?", (uid,))

def is_user_verified(uid):
    with conn() as c:
        r = c.execute("SELECT verified FROM users WHERE user_id=?", (uid,)).fetchone()
        return bool(r and r["verified"])

def get_user_stats(uid):
    with conn() as c:
        r = c.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()
        user = dict(r) if r else {}
        user["numbers_count"] = c.execute("SELECT COUNT(*) n FROM user_numbers WHERE user_id=?", (uid,)).fetchone()["n"]
        user["ranges_count"] = c.execute("SELECT COUNT(*) n FROM categories WHERE active=1").fetchone()["n"]
        return user

def get_global_otp_count():
    with conn() as c:
        return c.execute("SELECT COUNT(*) n FROM seen_otps").fetchone()["n"]

def get_dashboard():
    with conn() as c:
        now = datetime.now()
        live_cut = (now - timedelta(minutes=LIVE_WINDOW_MIN)).strftime("%Y-%m-%d %H:%M:%S")
        day_cut = now.strftime("%Y-%m-%d 00:00:00")
        week_cut = (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        s = {}
        s["total_users"] = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        s["live"] = c.execute("SELECT COUNT(*) n FROM users WHERE last_seen >= ?", (live_cut,)).fetchone()["n"]
        s["today"] = c.execute("SELECT COUNT(*) n FROM users WHERE last_seen >= ?", (day_cut,)).fetchone()["n"]
        s["week"] = c.execute("SELECT COUNT(*) n FROM users WHERE last_seen >= ?", (week_cut,)).fetchone()["n"]
        s["new_today"] = c.execute("SELECT COUNT(*) n FROM users WHERE joined_at >= ?", (day_cut,)).fetchone()["n"]
        s["otps_total"] = c.execute("SELECT COUNT(*) n FROM seen_otps").fetchone()["n"]
        s["otps_today"] = c.execute("SELECT COUNT(*) n FROM seen_otps WHERE seen_at >= ?", (day_cut,)).fetchone()["n"]
        s["numbers_given"] = c.execute("SELECT COUNT(*) n FROM user_numbers").fetchone()["n"]
        s["numbers_pool"] = c.execute("SELECT COUNT(*) n FROM numbers_pool WHERE available=1").fetchone()["n"]
        s["ranges"] = c.execute("SELECT COUNT(*) n FROM categories WHERE active=1").fetchone()["n"]
        s["p_online"] = c.execute("SELECT COUNT(*) n FROM panels WHERE status='online'").fetchone()["n"]
        s["p_error"] = c.execute("SELECT COUNT(*) n FROM panels WHERE status='error'").fetchone()["n"]
        s["p_unknown"] = c.execute("SELECT COUNT(*) n FROM panels WHERE status NOT IN ('online','error')").fetchone()["n"]
        s["p_total"] = c.execute("SELECT COUNT(*) n FROM panels").fetchone()["n"]
    return s

def get_users_page(page=0, per_page=10):
    with conn() as c:
        total = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        rows = c.execute("SELECT * FROM users ORDER BY last_seen DESC LIMIT ? OFFSET ?",
                         (per_page, page*per_page)).fetchall()
        return [dict(r) for r in rows], total

def get_live_users(limit=20):
    with conn() as c:
        cut = (datetime.now() - timedelta(minutes=LIVE_WINDOW_MIN)).strftime("%Y-%m-%d %H:%M:%S")
        return [dict(r) for r in c.execute(
            "SELECT * FROM users WHERE last_seen >= ? ORDER BY last_seen DESC LIMIT ?",
            (cut, limit)).fetchall()]

def _time_ago(ts):
    try:
        tm = datetime.strptime(str(ts)[:19], "%Y-%m-%d %H:%M:%S")
        d = int((datetime.now() - tm).total_seconds())
        if d < 60: return f"{d}s ago"
        if d < 3600: return f"{d//60}m ago"
        if d < 86400: return f"{d//3600}h ago"
        return f"{d//86400}d ago"
    except Exception: return "?"

# ---------- Panels ----------
def get_panels(active_only=True, with_key=False):
    with conn() as c:
        q = "SELECT * FROM panels" + (" WHERE active=1" if active_only else "")
        rows = [dict(r) for r in c.execute(q).fetchall()]
        if not with_key:
            for r in rows: r["api_key"] = "•••" if r["api_key"] else None
        return rows

def get_panel(pid):
    with conn() as c:
        r = c.execute("SELECT * FROM panels WHERE id=?", (pid,)).fetchone()
        return dict(r) if r else None

def set_panel_key(pid, k):
    with conn() as c:
        c.execute("UPDATE panels SET api_key=?, active=1, fail_count=0, status='unknown', last_error=NULL WHERE id=?", (k, pid))

def set_panel_status(pid, s, err=None):
    with conn() as c:
        c.execute("""UPDATE panels SET status=?, last_error=?, last_polled=CURRENT_TIMESTAMP,
                     fail_count = CASE WHEN ?='online' THEN 0 ELSE fail_count+1 END WHERE id=?""",
                  (s, err, s, pid))

# ---------- Ranges ----------
def add_range(pid, tp, country, label, emoji=""):
    with conn() as c:
        c.execute("INSERT INTO categories (panel_id,type,country,label,value,emoji) VALUES (?,?,?,?,?,?)",
                  (pid, tp, country, label, label.lower().replace(" ", "_"), emoji))

def get_ranges(tp=None, active_only=True):
    with conn() as c:
        q, p = "SELECT * FROM categories WHERE 1=1", []
        if tp: q += " AND type=?"; p.append(tp)
        if active_only: q += " AND active=1"
        return [dict(r) for r in c.execute(q, p).fetchall()]

def get_range(rid):
    with conn() as c:
        r = c.execute("SELECT * FROM categories WHERE id=?", (rid,)).fetchone()
        return dict(r) if r else None

def delete_range(rid):
    with conn() as c: c.execute("DELETE FROM categories WHERE id=?", (rid,))

# ---------- Numbers ----------
def add_numbers(cat_id, nums, pid=None):
    with conn() as c:
        for n in nums:
            c.execute("INSERT OR IGNORE INTO numbers_pool (category_id,panel_id,number) VALUES (?,?,?)", (cat_id, pid, n))

def pop_number(cat_id):
    with conn() as c:
        r = c.execute("SELECT * FROM numbers_pool WHERE category_id=? AND available=1 LIMIT 1", (cat_id,)).fetchone()
        if not r: return None
        c.execute("UPDATE numbers_pool SET available=0 WHERE id=?", (r["id"],))
        return dict(r)

def release_number(cat_id, num):
    with conn() as c:
        c.execute("UPDATE numbers_pool SET available=1 WHERE category_id=? AND number=?", (cat_id, num))

def get_user_numbers(uid, cid):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM user_numbers WHERE user_id=? AND category_id=? ORDER BY id", (uid, cid)).fetchall()]

def get_user_number(uid):
    with conn() as c:
        r = c.execute("SELECT * FROM user_numbers WHERE id=?", (uid,)).fetchone()
        return dict(r) if r else None

def add_user_number(uid, cid, num, pid=None):
    with conn() as c:
        c.execute("INSERT INTO user_numbers (user_id,category_id,number,panel_id) VALUES (?,?,?,?)", (uid, cid, num, pid))

def delete_user_number(uid):
    n = get_user_number(uid)
    if n: release_number(n["category_id"], n["number"])
    with conn() as c: c.execute("DELETE FROM user_numbers WHERE id=?", (uid,))
    return n

def otp_seen(oid):
    with conn() as c:
        return c.execute("SELECT 1 FROM seen_otps WHERE otp_id=?", (oid,)).fetchone() is not None

def mark_otp(oid, ref=None, panel=None):
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO seen_otps (otp_id,ref_code,panel_name) VALUES (?,?,?)", (oid, ref, panel))

# ═══════════════ SMART PARSER ═══════════════
CONTAINER_KEYS = ["data","sms","otp_messages","messages","records","results","logs","items","rows","cdr","list"]
FIELD_MAP = {
    "id":["id","_id","sms_id","message_id","uuid","uid"],
    "number":["phone","number","msisdn","phone_number","to","sender","mobile","recipient","dest","dest_addr"],
    "otp":["otp","code","otp_code","verification_code"],
    "message":["message","otp_message","text","body","content","sms","msg","sms_text"],
    "service":["service","app","service_name","application","client"],
    "country":["country","country_code","country_name","region"],
    "range":["range","operator","carrier","network"],
    "time":["time","timestamp","created_at","date","received_at","datetime","sent_at","sent"],
}
def _pick(it, key, d=""):
    for k in FIELD_MAP[key]:
        if k in it and it[k] not in (None, ""): return it[k]
    return d
def _extract_otp(txt):
    if not txt: return ""
    m = re.search(r'\b(\d{4,8})\b', str(txt)); return m.group(1) if m else ""
def _find_items(data):
    if isinstance(data, list): return data
    if isinstance(data, dict):
        for k in CONTAINER_KEYS:
            v = data.get(k)
            if isinstance(v, list) and v: return v
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict): return v
    return []
def smart_parse(data, pkey):
    out = []
    for it in _find_items(data):
        if not isinstance(it, dict): continue
        num = _pick(it, "number")
        if not num: continue
        otp = _pick(it, "otp") or _extract_otp(_pick(it, "message"))
        if not otp: continue
        out.append({"id": f"{pkey}:{_pick(it,'id') or num+':'+str(otp)}",
            "number": str(num), "otp": str(otp), "service": str(_pick(it,"service")),
            "country": str(_pick(it,"country")), "range": str(_pick(it,"range")),
            "received_at": str(_pick(it,"time"))})
    return out

# ═══════════════ PANEL CLIENTS ═══════════════
class BasePanel:
    key = ""; auth_style = "bearer"
    def __init__(self, base, api_key): self.base = base.rstrip("/"); self.key = api_key
    def headers(self):
        if self.auth_style == "bearer": return {"Authorization": f"Bearer {self.key}"}
        if self.auth_style == "cookie": return {"Cookie": self.key}
        if self.auth_style == "x-api-key": return {"X-API-Key": self.key}
        return {}
    def params(self): return {}
    def extra_params(self): return {}
    async def fetch_raw(self):
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.get(self.base, headers=self.headers(), params={**self.params(), **self.extra_params()})
            r.raise_for_status(); return r.json()
    async def fetch_otps(self): return smart_parse(await self.fetch_raw(), self.key)

class EnterpriseSMS(BasePanel): key = "enterprisesms"
class Global1Tel(BasePanel):
    key = "global1tel"
    def params(self): return {"limit": 50}
class IVASMS(BasePanel):
    key = "ivasms"; auth_style = "cookie"
    async def fetch_raw(self):
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.get(f"{self.base}/sms", headers=self.headers(),
                            params={"date": datetime.now().strftime("%d/%m/%Y"), "limit": 50})
            r.raise_for_status(); return r.json()
class RezSMS(BasePanel):
    key = "rezsms"; auth_style = "query"
    def extra_params(self): return {"key": self.key}
    def params(self): return {"limit": 50}
    def headers(self): return {}
class SMSPro(BasePanel):
    key = "smspro"
    def params(self): return {"limit": 50}

ADAPTERS = {"enterprisesms":EnterpriseSMS,"global1tel":Global1Tel,"ivasms":IVASMS,"rezsms":RezSMS,"smspro":SMSPro}
def make_client(p):
    cls = ADAPTERS.get(p["key"])
    if not cls: raise ValueError(f"Unknown panel {p['key']}")
    return cls(p["base_url"], p.get("api_key", ""))

# ═══════════════ RANGE TEXT PARSER ═══════════════
def parse_ranges_text(text):
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        parts = [p.strip() for p in line.split("|")]
        emoji, name, rtype = "", "", "range"
        if len(parts) == 1:
            v = parts[0]
            if len(v) > 1 and not v[0].isascii(): emoji, name = v[0], v[1:].strip()
            else: name = v
        elif len(parts) == 2: emoji, name = parts
        else:
            emoji, name = parts[0], parts[1]
            if parts[2] in ("country","range","name","service"): rtype = parts[2]
        if name: out.append({"emoji": emoji, "name": name, "type": rtype})
    return out

# ═══════════════ CHANNEL MEMBERSHIP ═══════════════
async def check_member(bot, user_id):
    """Returns True (member), False (not member), None (can't check)."""
    if not OTP_CHANNEL_ID: return None
    try:
        m = await bot.get_chat_member(OTP_CHANNEL_ID, user_id)
        return m.status in ("member", "administrator", "creator")
    except Exception as ex:
        log.warning("check_member(%s): %s", user_id, ex)
        return None

async def get_channel_link(bot):
    link = get_setting("channel_link")
    if link: return link
    if not OTP_CHANNEL_ID: return None
    try:
        chat = await bot.get_chat(OTP_CHANNEL_ID)
        if chat.username:
            link = f"https://t.me/{chat.username}"
            set_setting("channel_link", link); return link
        inv = await bot.create_chat_invite_link(OTP_CHANNEL_ID, member_limit=0)
        set_setting("channel_link", inv.invite_link); return inv.invite_link
    except Exception as ex:
        log.warning("get_channel_link: %s", ex); return None

# ═══════════════ KEYBOARDS ═══════════════
def hamburger_kb():
    return ReplyKeyboardMarkup([[KeyboardButton("☰ Menu")]], resize_keyboard=True, is_persistent=True)

def main_menu(uid, lang="en"):
    rows = [[InlineKeyboardButton(t("menu_categories", lang), callback_data="menu:categories")],
            [InlineKeyboardButton(t("menu_help", lang),       callback_data="menu:help")],
            [InlineKeyboardButton(t("menu_lang", lang),       callback_data="menu:lang")]]
    if is_admin(uid):
        rows.append([InlineKeyboardButton(t("menu_admin", lang), callback_data="admin:main")])
    return InlineKeyboardMarkup(rows)

def lang_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🇬🇧 English",     callback_data="lang:en"),
         InlineKeyboardButton("🇵🇰 Roman Urdu",  callback_data="lang:ur")],
        [InlineKeyboardButton("🇸🇦 العربية",      callback_data="lang:ar"),
         InlineKeyboardButton("🇮🇳 हिन्दी",         callback_data="lang:hi")],
    ])

def cat_type_kb(lang="en"):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t("cat_country", lang), callback_data="type:country")],
        [InlineKeyboardButton(t("cat_range",   lang), callback_data="type:range")],
        [InlineKeyboardButton(t("cat_name",    lang), callback_data="type:name")],
        [InlineKeyboardButton(t("cat_service", lang), callback_data="type:service")],
        [InlineKeyboardButton(t("back", lang), callback_data="menu:main")],
    ])

def cat_list_kb(tp, lang="en"):
    rows = []
    for c in get_ranges(tp):
        em = c.get("emoji") or ""
        rows.append([InlineKeyboardButton(f"{em} {c['label']}".strip(), callback_data=f"cat:open:{c['id']}")])
    rows.append([InlineKeyboardButton(t("back", lang), callback_data="menu:categories")])
    return InlineKeyboardMarkup(rows)

def numbers_kb(nums, cid, lang="en"):
    rows = []
    for n in nums:
        rows.append([
            InlineKeyboardButton(f"{e('phone')} {n['number']}", callback_data="noop"),
            InlineKeyboardButton("🔄", callback_data=f"num:change:{n['id']}"),
            InlineKeyboardButton("🗑", callback_data=f"num:delete:{n['id']}"),
        ])
    rows.append([InlineKeyboardButton(t("refresh", lang), callback_data=f"cat:open:{cid}")])
    rows.append([InlineKeyboardButton(t("back", lang), callback_data="menu:categories")])
    return InlineKeyboardMarkup(rows)

def admin_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Dashboard",         callback_data="admin:dash")],
        [InlineKeyboardButton("👥 All Users",         callback_data="admin:users:0"),
         InlineKeyboardButton("🟢 Live",              callback_data="admin:live")],
        [InlineKeyboardButton("👑 Admins",            callback_data="admin:admins")],
        [InlineKeyboardButton("🔑 Panel API Keys",    callback_data="admin:panel:list")],
        [InlineKeyboardButton("🧪 Test All Panels",   callback_data="admin:test:all")],
        [InlineKeyboardButton("➕ Add Category",       callback_data="admin:cat:add")],
        [InlineKeyboardButton("📦 Add Ranges (Bulk)", callback_data="admin:range:add")],
        [InlineKeyboardButton("📋 List Ranges",       callback_data="admin:range:list")],
        [InlineKeyboardButton("➕ Add Numbers",       callback_data="admin:num:add")],
        [InlineKeyboardButton("⚙️ Settings",           callback_data="admin:settings")],
        [InlineKeyboardButton("« Back",               callback_data="menu:main")],
    ])

def profile_card(uid, lang="en"):
    st = get_user_stats(uid)
    name = html.escape(st.get("first_name") or "User")
    return (f"{e('user')} <b>{name}</b>\n"
            f"{e('phone')} {t('profile_nums', lang)}: <b>{st.get('numbers_count',0)}</b>  •  "
            f"{e('star')} {t('profile_ranges', lang)}: <b>{st.get('ranges_count',0)}</b>\n"
            f"{e('chart')} {t('profile_otps', lang)}: <b>{get_global_otp_count()}</b>")

# ═══════════════ DASHBOARD VIEWS ═══════════════
def dashboard_text():
    s = get_dashboard()
    return (
        f"{e('chart')} <b>DASHBOARD</b>\n━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 <b>Users</b>\n├ Total: <b>{s['total_users']}</b>\n"
        f"├ 🟢 Live ({LIVE_WINDOW_MIN}m): <b>{s['live']}</b>\n"
        f"├ 🟡 Today: <b>{s['today']}</b>\n├ 📅 Week: <b>{s['week']}</b>\n"
        f"└ ✨ New today: <b>{s['new_today']}</b>\n\n"
        f"📱 <b>Activity</b>\n├ OTPs total: <b>{s['otps_total']}</b>\n"
        f"├ OTPs today: <b>{s['otps_today']}</b>\n"
        f"├ Numbers given: <b>{s['numbers_given']}</b>\n"
        f"├ Numbers in pool: <b>{s['numbers_pool']}</b>\n"
        f"└ Ranges: <b>{s['ranges']}</b>\n\n"
        f"⚙️ <b>Panels ({s['p_total']})</b>\n├ 🟢 Online: <b>{s['p_online']}</b>\n"
        f"├ 🔴 Error: <b>{s['p_error']}</b>\n└ ⚪ Unknown: <b>{s['p_unknown']}</b>\n\n"
        f"<i>Updated: {datetime.now().strftime('%H:%M:%S')}</i>")

def dashboard_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Refresh", callback_data="admin:dash")],
        [InlineKeyboardButton("👥 Users",   callback_data="admin:users:0"),
         InlineKeyboardButton("🟢 Live",    callback_data="admin:live")],
        [InlineKeyboardButton("« Back",     callback_data="admin:main")],
    ])

def users_page_text(page, users, total, per_page=10):
    pages = max(1, (total + per_page - 1) // per_page)
    txt = f"👥 <b>USERS</b> ({page+1}/{pages}) — Total: {total}\n━━━━━━━━━━━━━━━━━━━━\n\n"
    if not users: return txt + "<i>Koi user nahi.</i>"
    for i, u in enumerate(users, start=page*per_page+1):
        name = html.escape(u.get("first_name") or "?")
        un = f"@{u['username']}" if u.get("username") else "—"
        try:
            ls = datetime.strptime(str(u.get("last_seen"))[:19], "%Y-%m-%d %H:%M:%S")
            if (datetime.now() - ls) < timedelta(minutes=LIVE_WINDOW_MIN): badge = "🟢"
            elif (datetime.now() - ls) < timedelta(hours=24): badge = "🟡"
            else: badge = "⚪"
        except Exception: badge = "⚪"
        lang = (u.get("language") or "en").upper()
        txt += (f"{i}. {badge} <b>{name}</b> ({un}) [{lang}]\n"
                f"   <code>{u['user_id']}</code>  •  {_time_ago(u.get('last_seen'))}\n")
    return txt

def users_page_kb(page, total, per_page=10):
    pages = max(1, (total + per_page - 1) // per_page)
    nav = []
    if page > 0: nav.append(InlineKeyboardButton("« Prev", callback_data=f"admin:users:{page-1}"))
    nav.append(InlineKeyboardButton(f"{page+1}/{pages}", callback_data="noop"))
    if page < pages-1: nav.append(InlineKeyboardButton("Next »", callback_data=f"admin:users:{page+1}"))
    return InlineKeyboardMarkup([nav,
        [InlineKeyboardButton("🔄 Refresh", callback_data=f"admin:users:{page}")],
        [InlineKeyboardButton("« Back", callback_data="admin:main")]])

def live_users_text():
    users = get_live_users(limit=20)
    txt = f"🟢 <b>LIVE USERS</b> (last {LIVE_WINDOW_MIN} min) — {len(users)}\n━━━━━━━━━━━━━━━━━━━━\n\n"
    if not users: return txt + "<i>Koi live user nahi.</i>"
    for u in users:
        name = html.escape(u.get("first_name") or "?")
        un = f"@{u['username']}" if u.get("username") else "—"
        txt += f"🟢 <b>{name}</b> ({un}) — {_time_ago(u.get('last_seen'))}\n   <code>{u['user_id']}</code>\n"
    return txt

# ═══════════════ OTP CARD ═══════════════
def _service_icon(service, otp_msg=""):
    tt = ((service or "") + " " + (otp_msg or "")).lower()
    if "whatsapp" in tt: return "💚"
    if "telegram" in tt: return "✈️"
    if "facebook" in tt or " fb" in tt: return "📘"
    if "instagram" in tt or " ig" in tt: return "📸"
    if "google" in tt: return "🔍"
    if "twitter" in tt: return "🐦"
    if "tiktok" in tt: return "🎵"
    if "amazon" in tt: return "📦"
    if "paypal" in tt: return "💰"
    if "binance" in tt: return "🟡"
    if "bank" in tt: return "🏦"
    return "🏢"

def _short_ref(otp_id):
    return hashlib.md5(otp_id.encode()).hexdigest()[:6].upper()

def _fmt_time(tt):
    if not tt: return datetime.now().strftime("%H:%M:%S")
    s = str(tt).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S","%Y-%m-%dT%H:%M:%S","%d/%m/%Y %H:%M:%S","%H:%M:%S"):
        try: return datetime.strptime(s[:19], fmt).strftime("%H:%M:%S")
        except: continue
    m = re.search(r'(\d{1,2}):(\d{2})', s)
    if m: return f"{m.group(1).zfill(2)}:{m.group(2)}:00"
    return datetime.now().strftime("%H:%M:%S")

def otp_card_text(o, ref):
    number = html.escape(o.get("number", "—"))
    country = html.escape(o.get("country") or "")
    rng = html.escape(o.get("range") or "")
    service = html.escape(o.get("service") or "")
    svc_icon = _service_icon(service)
    otp = html.escape(o.get("otp", ""))
    t_show = _fmt_time(o.get("received_at"))
    loc_parts = []
    if country: loc_parts.append(f"🌍 {country}")
    if rng: loc_parts.append(f"📡 {rng}")
    loc_line = "  •  ".join(loc_parts)
    lines = ["━━━━━━━━━━━━━━━━━━━━", f"{e('lock')} <b>NEW OTP RECEIVED</b>", "━━━━━━━━━━━━━━━━━━━━", "",
             f"{e('phone')} <code>{number}</code>"]
    if loc_line: lines.append(loc_line)
    if service: lines.append(f"{svc_icon} {service}")
    lines += ["", f"{e('key')} <code>{otp}</code>", "",
              f"{e('clock')} {t_show}   •   <code>#{ref}</code>", "", "━━━━━━━━━━━━━━━━━━━━"]
    return "\n".join(lines)

# ═══════════════ VALIDATION ═══════════════
async def validate_and_send(app, pid):
    p = get_panel(pid)
    if not p or not p["api_key"]: return {"ok": False, "error": "no key"}
    try:
        cl = make_client(p)
        otps = await cl.fetch_otps()
        set_panel_status(pid, "online")
        skipped = 0
        for o in otps:
            if not otp_seen(o["id"]):
                mark_otp(o["id"], "skip-on-add", p["name"]); skipped += 1
        return {"ok": True, "total": len(otps), "skipped": skipped}
    except Exception as ex:
        set_panel_status(pid, "error", str(ex)[:200])
        return {"ok": False, "error": str(ex)[:120]}

async def _auto_delete(bot, chat_id, message_id, delay=15):
    try:
        await asyncio.sleep(delay)
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception: pass

# ═══════════════ USER FLOWS ═══════════════
async def show_join_screen(msg_or_q, c, bot):
    link = await get_channel_link(bot)
    if not link:
        return await _send(msg_or_q, "⚠️ Channel link nahi mila. Admin se contact karo.")
    text = t("join_first", "en")
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(t("join_btn", "en"), url=link)],
        [InlineKeyboardButton(t("verify_btn", "en"), callback_data="verify_join")],
    ])
    if hasattr(msg_or_q, "edit_message_text"):
        await msg_or_q.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)
    else:
        await msg_or_q.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)

async def show_lang_picker(msg_or_q, edit=False):
    txt = t("select_lang", "en")
    if edit and hasattr(msg_or_q, "edit_message_text"):
        await msg_or_q.edit_message_text(txt, parse_mode=ParseMode.HTML, reply_markup=lang_kb())
    else:
        target = msg_or_q if not hasattr(msg_or_q, "reply_text") else msg_or_q
        try:
            await target.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=lang_kb())
        except:
            await msg_or_q.edit_message_text(txt, parse_mode=ParseMode.HTML, reply_markup=lang_kb())

async def show_main_menu(msg_or_q, uid, lang, edit=False):
    txt = (f"{profile_card(uid, lang)}\n\n"
           f"{e('shield')} <b>{t('welcome', lang, name=html.escape((msg_or_q.from_user.first_name if hasattr(msg_or_q,'from_user') else 'User') or 'User'))}</b>\n"
           f"{e('info')} <i>{t('welcome_desc', lang)}</i>")
    kb = main_menu(uid, lang)
    try:
        if edit and hasattr(msg_or_q, "edit_message_text"):
            await msg_or_q.edit_message_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)
        else:
            await msg_or_q.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)
    except Exception:
        await msg_or_q.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)

async def _send(target, text, **kw):
    try: await target.reply_text(text, **kw)
    except: await target.edit_message_text(text, **kw)

# ═══════════════ /start ═══════════════
async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    user = u.effective_user
    upsert_user(user.id, user.first_name or "", user.username or "")

    # 1. Check membership
    joined = await check_member(c.bot, user.id)
    if joined is False:
        return await show_join_screen(u.message, c, c.bot)

    # 2. Check language
    lang = get_user_lang(user.id)
    if not lang:
        return await show_lang_picker(u.message)

    # 3. Main menu + hamburger
    await show_main_menu(u.message, user.id, lang)
    try:
        await u.message.reply_text("☰", reply_markup=hamburger_kb())
    except Exception: pass

async def on_menu_button(u, c):
    user = u.effective_user
    upsert_user(user.id, user.first_name or "", user.username or "")
    lang = get_user_lang(user.id) or "en"
    await show_main_menu(u.message, user.id, lang)

# ═══════════════ USER ACTIONS ═══════════════
async def open_category(q, cid, lang):
    uid = q.from_user.id
    cat = get_range(cid)
    if not cat: return
    limit = get_numbers_per_user()
    cur = get_user_numbers(uid, cid)
    for _ in range(max(0, limit - len(cur))):
        n = pop_number(cid)
        if not n:
            await fetch_numbers_for(cat); n = pop_number(cid)
        if n: add_user_number(uid, cid, n["number"], n["panel_id"])
        else: break
    nums = get_user_numbers(uid, cid)
    em = cat.get("emoji") or ""
    title = f"{em} <b>{cat['label']}</b>".strip()
    if nums:
        txt = (f"{e('phone')} {title}\n\n"
               f"{t('your_numbers', lang, c=len(nums), n=limit)}\n"
               f"{e('info')} <i>{t('numbers_hint', lang)}</i>")
        kb = numbers_kb(nums, cid, lang)
    else:
        txt = f"{e('cross')} {title}\n\n{t('no_numbers', lang)}"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(t("retry", lang), callback_data=f"cat:open:{cid}")],
            [InlineKeyboardButton(t("back", lang),  callback_data="menu:categories")]])
    await q.edit_message_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)

async def change_number(q, uid, lang):
    old = get_user_number(uid)
    if not old or old["user_id"] != q.from_user.id:
        return await q.answer(t("not_your_number", lang), show_alert=True)
    cid = old["category_id"]; cat = get_range(cid)
    delete_user_number(uid)
    n = pop_number(cid)
    if not n: await fetch_numbers_for(cat); n = pop_number(cid)
    if n:
        add_user_number(q.from_user.id, cid, n["number"], n["panel_id"])
        await q.answer(t("num_changed", lang, num=n["number"]))
    else:
        add_user_number(q.from_user.id, cid, old["number"], old["panel_id"])
        await q.answer(t("num_no_available", lang), show_alert=True)
    await open_category(q, cid, lang)

async def delete_number(q, uid, lang):
    old = get_user_number(uid)
    if not old or old["user_id"] != q.from_user.id:
        return await q.answer(t("not_your_number", lang), show_alert=True)
    cid = old["category_id"]
    delete_user_number(uid)
    await q.answer(t("num_deleted", lang))
    await open_category(q, cid, lang)

# ═══════════════ CALLBACK ROUTER ═══════════════
async def on_button(u, c):
    q = u.callback_query; d = q.data; uid = q.from_user.id

    if d == "noop": return await q.answer()

    if d.startswith("copy:"):
        otp = d.split(":", 1)[1]
        return await q.answer(f"🔑 OTP: {otp}\n\nLong-press → Copy", show_alert=True)

    # VERIFY (from join screen)
    if d == "verify_join":
        joined = await check_member(c.bot, uid)
        if joined is False:
            return await q.answer(t("not_joined", "en"), show_alert=True)
        if joined is None:
            return await q.answer(t("cannot_verify", "en"), show_alert=True)
        set_user_verified(uid)
        lang = get_user_lang(uid)
        if not lang:
            await q.answer(t("verified", "en"))
            return await show_lang_picker(q.message, edit=True)
        await q.answer(t("verified", lang))
        return await show_main_menu(q.message, uid, lang, edit=True)

    # LANGUAGE PICK
    if d.startswith("lang:"):
        code = d.split(":")[1]
        if code not in LANGS: return await q.answer("❌")
        set_user_lang(uid, code)
        await q.answer(t("lang_set", code))
        user = q.from_user
        upsert_user(uid, user.first_name or "", user.username or "")
        return await show_main_menu(q.message, uid, code, edit=True)

    touch_user(uid)
    lang = get_user_lang(uid) or "en"

    # ═══════════ MENU ═══════════
    if d == "menu:main":
        await q.answer()
        return await show_main_menu(q.message, uid, lang, edit=True)
    if d == "menu:categories":
        await q.answer()
        await q.edit_message_text(t("cat_type_title", lang), reply_markup=cat_type_kb(lang))
        return
    if d == "menu:help":
        await q.answer()
        n = get_numbers_per_user()
        await q.edit_message_text(t("help_text", lang, n=n), parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(t("back", lang), callback_data="menu:main")]]))
        return
    if d == "menu:lang":
        await q.answer()
        await q.edit_message_text(t("select_lang", lang), parse_mode=ParseMode.HTML, reply_markup=lang_kb())
        return

    if d.startswith("type:"):
        await q.answer(); tp = d.split(":")[1]
        await q.edit_message_text(f"<b>{tp.title()}</b> — {t('cat_type_title', lang)}",
            parse_mode=ParseMode.HTML, reply_markup=cat_list_kb(tp, lang))
        return
    if d.startswith("cat:open:"):
        await q.answer(); return await open_category(q, int(d.split(":")[2]), lang)
    if d.startswith("num:change:"):
        return await change_number(q, int(d.split(":")[2]), lang)
    if d.startswith("num:delete:"):
        return await delete_number(q, int(d.split(":")[2]), lang)

    # ═══════════ ADMIN (English only) ═══════════
    if not is_admin(uid):
        return await q.answer("❌ Admin only", show_alert=True)

    if d == "admin:main":
        await q.answer()
        await q.edit_message_text(f"{e('gear')} <b>Admin Panel</b>",
            parse_mode=ParseMode.HTML, reply_markup=admin_kb())
        return
    if d == "admin:dash":
        await q.answer("🔄")
        await q.edit_message_text(dashboard_text(), parse_mode=ParseMode.HTML, reply_markup=dashboard_kb())
        return
    if d.startswith("admin:users:"):
        await q.answer(); page = int(d.split(":")[2])
        users, total = get_users_page(page)
        await q.edit_message_text(users_page_text(page, users, total),
            parse_mode=ParseMode.HTML, reply_markup=users_page_kb(page, total))
        return
    if d == "admin:live":
        await q.answer("🔄")
        await q.edit_message_text(live_users_text(), parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Refresh", callback_data="admin:live")],
                [InlineKeyboardButton("« Back",     callback_data="admin:main")]]))
        return

    # ADMINS MANAGEMENT
    if d == "admin:admins":
        await q.answer()
        extras = get_extra_admins()
        txt = (f"{e('crown')} <b>Admin Management</b>\n\n"
               f"<b>Root Admins (ENV — can't remove):</b>\n")
        for aid in ADMIN_IDS: txt += f"• <code>{aid}</code>\n"
        txt += f"\n<b>Added Admins ({len(extras)}):</b>\n"
        if not extras: txt += "<i>Koi nahi.</i>\n"
        rows = []
        for ad in extras:
            txt += f"• <code>{ad['user_id']}</code> (by <code>{ad['added_by']}</code>)\n"
            rows.append([InlineKeyboardButton(f"🗑 Remove {ad['user_id']}", callback_data=f"admin:admins:rm:{ad['user_id']}")])
        rows.append([InlineKeyboardButton("➕ Add Admin", callback_data="admin:admins:add")])
        rows.append([InlineKeyboardButton("« Back",       callback_data="admin:main")])
        await q.edit_message_text(txt, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return
    if d == "admin:admins:add":
        await q.answer()
        c.user_data["step"] = "admin_add"
        await q.edit_message_text("👑 <b>Add Admin</b>\n\nNew admin ka <b>user ID</b> bhejo:\n<i>(@userinfobot se milega)</i>",
            parse_mode=ParseMode.HTML)
        return
    if d.startswith("admin:admins:rm:"):
        await q.answer()
        target = int(d.split(":")[3])
        if target in ADMIN_IDS:
            return await q.answer("❌ ENV admin remove nahi ho sakta", show_alert=True)
        remove_extra_admin(target)
        await q.answer("🗑 Removed")
        q.data = "admin:admins"; await on_button(u, c)
        return

    if d == "admin:panel:list":
        await q.answer()
        ps = get_panels(active_only=False, with_key=True)
        txt = f"{e('gear')} <b>Panels — Key Add</b>\n\nPanel pe click karo, phir key bhejo:\n\n"; rows = []
        for p in ps:
            em = "🟢" if p["status"] == "online" else ("🔴" if p["status"] == "error" else "⚪")
            has = "✅" if p["api_key"] else "❌"
            txt += f"{em} <b>{p['name']}</b> — Key: {has}\n"
            rows.append([InlineKeyboardButton(f"{em} 🔑 {p['name']}", callback_data=f"admin:panel:key:{p['id']}")])
        rows.append([InlineKeyboardButton("« Back", callback_data="admin:main")])
        await q.edit_message_text(txt, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return
    if d.startswith("admin:panel:key:"):
        pid = int(d.split(":")[3]); p = get_panel(pid)
        c.user_data["step"] = f"panel_key:{pid}"
        await q.edit_message_text(f"🔑 <b>{p['name']}</b>\n\nAPI key / cookie bhejo:\n"
            f"{e('info')} <i>Purane OTP skip honge — sirf naye aayenge.</i>",
            parse_mode=ParseMode.HTML)
        return
    if d == "admin:test:all":
        await q.answer("Testing...")
        await q.edit_message_text("🧪 <b>Testing all panels...</b>", parse_mode=ParseMode.HTML)
        res = []
        for p in get_panels(active_only=True, with_key=True):
            if not p["api_key"]:
                res.append(f"⚪ <b>{p['name']}</b> — key nahi\n"); continue
            try:
                cl = make_client(p); data = await cl.fetch_raw()
                otps = smart_parse(data, p["key"])
                raw = html.escape(json.dumps(data, indent=2)[:300])
                if otps: res.append(f"🟢 <b>{p['name']}</b> — {len(otps)} OTP parsed\n<code>{raw}</code>\n")
                else:    res.append(f"🟡 <b>{p['name']}</b> — parse fail\n<code>{raw}</code>\n")
            except Exception as ex:
                res.append(f"🔴 <b>{p['name']}</b> — {html.escape(str(ex)[:150])}\n")
        out = "\n".join(res)[:4000]
        await q.edit_message_text(f"🧪 <b>Panel Test</b>\n\n{out}", parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back", callback_data="admin:main")]]))
        return

    # SINGLE CATEGORY ADD
    if d == "admin:cat:add":
        await q.answer()
        c.user_data["new_cat"] = {}
        c.user_data["step"] = "cat_emoji"
        await q.edit_message_text(
            "➕ <b>New Category</b>\n\n1️⃣ <b>Emoji bhejo</b> (ya <code>skip</code>)\n\n"
            "Examples: 🔥 💚 🌍 ⭐ 📱 🇵🇰",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⏭ Skip emoji", callback_data="admin:cat:skipemoji")],
                [InlineKeyboardButton("« Cancel",     callback_data="admin:main")]]))
        return
    if d == "admin:cat:skipemoji":
        await q.answer()
        c.user_data["new_cat"] = {"emoji": ""}
        c.user_data["step"] = "cat_name"
        await q.edit_message_text("2️⃣ <b>Category ka naam bhejo</b>\n\nExample: Jazz, WhatsApp, Pakistan",
            parse_mode=ParseMode.HTML)
        return
    if d.startswith("admin:cat:type:"):
        tp = d.split(":")[3]
        nc = c.user_data.get("new_cat") or {}
        nc["type"] = tp
        c.user_data["new_cat"] = nc
        ps = get_panels(active_only=True, with_key=True)
        if not ps: return await q.answer("❌ Pehle panel add karo", show_alert=True)
        await q.answer()
        rows = [[InlineKeyboardButton(p["name"], callback_data=f"admin:cat:panel:{p['id']}")] for p in ps]
        rows.append([InlineKeyboardButton("« Cancel", callback_data="admin:main")])
        await q.edit_message_text("4️⃣ <b>Kis panel ki category hai?</b>",
            reply_markup=InlineKeyboardMarkup(rows))
        return
    if d.startswith("admin:cat:panel:"):
        pid = int(d.split(":")[3])
        nc = c.user_data.get("new_cat") or {}
        if not nc.get("name"): return await q.answer("❌ Name missing", show_alert=True)
        add_range(pid, nc.get("type","range"), nc.get("country",""), nc["name"], nc.get("emoji",""))
        c.user_data["new_cat"] = None
        c.user_data["step"] = None
        p = get_panel(pid); em = nc.get("emoji") or ""
        await q.answer()
        await q.edit_message_text(
            f"✅ <b>Category add ho gayi!</b>\n\n"
            f"┌ {em} <b>{nc['name']}</b>\n├ Type: {nc.get('type','range')}\n└ Panel: {p['name']}",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ Add Another", callback_data="admin:cat:add")],
                [InlineKeyboardButton("📋 List Ranges", callback_data="admin:range:list")],
                [InlineKeyboardButton("« Back",         callback_data="admin:main")]]))
        return

    # BULK RANGE ADD
    if d == "admin:range:add":
        await q.answer()
        await q.edit_message_text(
            "📦 <b>Bulk Add Ranges</b>\n\nFormat (har line):\n<code>🔥|Jazz</code>\n"
            "<code>💚|WhatsApp</code>\n<code>🌍|Pakistan|country</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📝 Text", callback_data="admin:range:text"),
                 InlineKeyboardButton("📎 File", callback_data="admin:range:file")],
                [InlineKeyboardButton("« Back",  callback_data="admin:main")]]))
        return
    if d == "admin:range:text":
        await q.answer()
        c.user_data["step"] = "range_text"
        await q.edit_message_text("📝 <b>Ranges bhejo</b> (har line):\n\n<code>🔥|Jazz</code>\n<code>Google</code>",
            parse_mode=ParseMode.HTML)
        return
    if d == "admin:range:file":
        await q.answer()
        c.user_data["step"] = "range_file"
        await q.edit_message_text("📎 <b>.txt ya .csv bhejo</b>", parse_mode=ParseMode.HTML)
        return
    if d.startswith("admin:range:panel:"):
        pid = int(d.split(":")[3])
        ranges = c.user_data.get("pending_ranges") or []
        if not ranges: return await q.answer("❌ Pending nahi", show_alert=True)
        added = 0
        for r in ranges:
            try: add_range(pid, r.get("type","range"), "", r["name"], r.get("emoji","")); added += 1
            except Exception as ex: log.warning("add_range: %s", ex)
        c.user_data["pending_ranges"] = None
        p = get_panel(pid)
        await q.answer()
        await q.edit_message_text(f"✅ <b>{added} ranges add ho gayi!</b>\n\nPanel: <b>{p['name']}</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📋 List Ranges", callback_data="admin:range:list")],
                [InlineKeyboardButton("« Back",         callback_data="admin:main")]]))
        return
    if d == "admin:range:list":
        await q.answer()
        cats = get_ranges(active_only=False)
        if not cats: return await q.edit_message_text("Koi range nahi.", reply_markup=admin_kb())
        txt = f"{e('star')} <b>Ranges</b> ({len(cats)})\n\n"; rows = []
        for cc in cats:
            p = get_panel(cc["panel_id"]); em = cc.get("emoji") or ""
            txt += f"• {em} {cc['label']} [{cc['type']}] — {p['name'] if p else '?'}\n"
            rows.append([InlineKeyboardButton(f"🗑 {em} {cc['label']}", callback_data=f"admin:range:del:{cc['id']}")])
        rows.append([InlineKeyboardButton("« Back", callback_data="admin:main")])
        await q.edit_message_text(txt, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return
    if d.startswith("admin:range:del:"):
        delete_range(int(d.split(":")[3])); await q.answer("🗑 Deleted")
        q.data = "admin:range:list"; await on_button(u, c)
        return
    if d == "admin:num:add":
        await q.answer()
        cats = get_ranges(active_only=True)
        if not cats: return await q.answer("Pehle range add karo", show_alert=True)
        rows = [[InlineKeyboardButton(f"{cc.get('emoji','')} {cc['label']}", callback_data=f"admin:num:pick:{cc['id']}")] for cc in cats]
        rows.append([InlineKeyboardButton("« Back", callback_data="admin:main")])
        await q.edit_message_text("Category choose karo:", reply_markup=InlineKeyboardMarkup(rows))
        return
    if d.startswith("admin:num:pick:"):
        await q.answer()
        c.user_data["step"] = f"numbers:{d.split(':')[3]}"
        await q.edit_message_text("Numbers bhejo — ek line pe ek:\n+923001234567\n+923001234568")
        return
    if d == "admin:settings":
        await q.answer()
        n = get_numbers_per_user()
        link = get_setting("channel_link") or "—"
        await q.edit_message_text(
            f"⚙️ <b>Settings</b>\n\n👥 Numbers per user: <b>{n}</b>\n🔗 Channel link: <code>{html.escape(link[:50])}</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(f"✏️ Change Numbers ({n})", callback_data="admin:set:nums")],
                [InlineKeyboardButton("🔗 Set Channel Link",      callback_data="admin:set:link")],
                [InlineKeyboardButton("« Back",                   callback_data="admin:main")]]))
        return
    if d == "admin:set:nums":
        await q.answer()
        c.user_data["step"] = "set_numbers"
        await q.edit_message_text("Naya number bhejo (1-20):")
        return
    if d == "admin:set:link":
        await q.answer()
        c.user_data["step"] = "set_channel_link"
        await q.edit_message_text("Channel ka invite link bhejo:\n<code>https://t.me/+xxxxx</code>",
            parse_mode=ParseMode.HTML)
        return

    return await q.answer()

# ═══════════════ MESSAGE HANDLER ═══════════════
async def on_message(u, c):
    uid = u.effective_user.id
    txt = u.message.text.strip()
    touch_user(uid)

    if txt == "☰ Menu":
        return await on_menu_button(u, c)

    step = c.user_data.get("step")
    if not step or not is_admin(uid): return

    # ADMIN ADD
    if step == "admin_add":
        try: target = int(txt)
        except: return await u.message.reply_text("❌ Valid user ID bhejo (numbers only)")
        if target in ADMIN_IDS:
            return await u.message.reply_text("❌ Ye already ENV admin hai")
        add_extra_admin(target, uid)
        c.user_data["step"] = None
        return await u.message.reply_text(f"✅ Admin added: <code>{target}</code>", parse_mode=ParseMode.HTML)

    # KEY ADD
    if step.startswith("panel_key:"):
        pid = int(step.split(":")[1])
        set_panel_key(pid, txt)
        c.user_data["step"] = None
        chat_id = u.effective_chat.id
        deleted = False
        try: await u.message.delete(); deleted = True
        except Exception as ex: log.info("del: %s", ex)
        res = await validate_and_send(c.application, pid)
        p = get_panel(pid)
        if res["ok"]:
            body = (f"{e('check')} <b>{p['name']} — Active!</b>\n\n"
                    f"📌 Purane OTPs skip: <b>{res['skipped']}</b>\n"
                    f"🆕 Ab sirf <b>naye</b> OTPs channel pe aayenge.")
        else:
            body = (f"⚠️ <b>{p['name']} saved</b>\n\nTest: <code>{html.escape(res['error'])}</code>\n"
                    f"Auto-retry har {FAIL_COOLDOWN}s.")
        if not deleted:
            body += "\n\n⚠️ <i>Apna key wala message manually delete kar dena.</i>"
        try:
            confirm = await c.bot.send_message(chat_id=chat_id, text=body, parse_mode=ParseMode.HTML)
            asyncio.create_task(_auto_delete(c.bot, chat_id, confirm.message_id, 15))
        except Exception as ex: log.exception("confirm: %s", ex)
        return

    # SINGLE CAT — EMOJI
    if step == "cat_emoji":
        emoji = ""
        if u.message.entities:
            for ent in u.message.entities:
                if ent.type == "custom_emoji":
                    emoji = txt[:ent.length] if ent.length else ""
                    break
        if not emoji: emoji = txt.strip()
        if emoji.lower() == "skip": emoji = ""
        nc = c.user_data.get("new_cat") or {}
        nc["emoji"] = emoji
        c.user_data["new_cat"] = nc
        c.user_data["step"] = "cat_name"
        return await u.message.reply_text(
            f"2️⃣ <b>Category ka naam bhejo</b>\n\nEmoji set: {emoji or '❌ koi nahi'}\nExample: Jazz",
            parse_mode=ParseMode.HTML)

    # SINGLE CAT — NAME
    if step == "cat_name":
        name = txt.strip()
        if not name or len(name) > 40:
            return await u.message.reply_text("❌ Valid naam bhejo (max 40 chars)")
        nc = c.user_data.get("new_cat") or {}
        nc["name"] = name
        c.user_data["new_cat"] = nc
        c.user_data["step"] = None
        return await u.message.reply_text(
            f"3️⃣ <b>Category type?</b>\n\nName: {nc.get('emoji','')} <b>{name}</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🌍 Country", callback_data="admin:cat:type:country"),
                 InlineKeyboardButton("🔥 Range",   callback_data="admin:cat:type:range")],
                [InlineKeyboardButton("⭐ Name",    callback_data="admin:cat:type:name"),
                 InlineKeyboardButton("⚙️ Service", callback_data="admin:cat:type:service")],
                [InlineKeyboardButton("« Cancel",   callback_data="admin:main")]]))

    # BULK RANGE TEXT
    if step == "range_text":
        ranges = parse_ranges_text(txt)
        if not ranges: return await u.message.reply_text("❌ Koi valid range nahi\n\nFormat: 🔥|Jazz")
        c.user_data["pending_ranges"] = ranges
        c.user_data["step"] = None
        ps = get_panels(active_only=True, with_key=True)
        rows = [[InlineKeyboardButton(p["name"], callback_data=f"admin:range:panel:{p['id']}")] for p in ps]
        rows.append([InlineKeyboardButton("« Cancel", callback_data="admin:main")])
        return await u.message.reply_text(f"✅ <b>{len(ranges)} parsed</b>\n\nKis panel ka?",
            parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))

    if step == "set_numbers":
        try:
            n = int(txt)
            if not (1 <= n <= 20): raise ValueError
        except: return await u.message.reply_text("❌ 1-20 ke darmiyan number bhejo")
        set_setting("numbers_per_user", n)
        c.user_data["step"] = None
        return await u.message.reply_text(f"✅ Numbers per user: {n}")

    if step == "set_channel_link":
        if not txt.startswith("http"): return await u.message.reply_text("❌ Valid link bhejo (https://...)")
        set_setting("channel_link", txt)
        c.user_data["step"] = None
        return await u.message.reply_text("✅ Channel link set!")

    if step.startswith("numbers:"):
        cid = int(step.split(":")[1])
        nums = [n.strip() for n in txt.replace(",", "\n").splitlines() if n.strip()]
        add_numbers(cid, nums); c.user_data["step"] = None
        return await u.message.reply_text(f"{e('check')} {len(nums)} numbers add ho gaye!", parse_mode=ParseMode.HTML)

async def on_document(u, c):
    uid = u.effective_user.id
    if not is_admin(uid): return
    step = c.user_data.get("step")
    if step != "range_file": return
    doc = u.message.document
    if not doc: return
    name = (doc.file_name or "").lower()
    if not (name.endswith(".txt") or name.endswith(".csv")):
        return await u.message.reply_text("❌ Sirf .txt ya .csv")
    try:
        f = await doc.get_file()
        raw = await f.download_as_bytearray()
        content = bytes(raw).decode("utf-8", errors="ignore")
    except Exception as ex:
        return await u.message.reply_text(f"❌ File read: {ex}")
    ranges = parse_ranges_text(content)
    if not ranges: return await u.message.reply_text("❌ Koi valid range nahi")
    c.user_data["pending_ranges"] = ranges
    c.user_data["step"] = None
    ps = get_panels(active_only=True, with_key=True)
    rows = [[InlineKeyboardButton(p["name"], callback_data=f"admin:range:panel:{p['id']}")] for p in ps]
    rows.append([InlineKeyboardButton("« Cancel", callback_data="admin:main")])
    await u.message.reply_text(f"✅ <b>{len(ranges)} parsed</b>\n\nKis panel ka?",
        parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))

# ═══════════════ SAFE WRAPPERS ═══════════════
async def on_button_safe(u, c):
    try: await on_button(u, c)
    except Exception as ex:
        log.exception("Callback err: %s", ex)
        try: await u.callback_query.answer("⏳ Try again")
        except Exception: pass

async def on_message_safe(u, c):
    try: await on_message(u, c)
    except Exception as ex: log.exception("Message err: %s", ex)

async def on_document_safe(u, c):
    try: await on_document(u, c)
    except Exception as ex: log.exception("Doc err: %s", ex)

async def error_handler(update, context):
    log.error("Global err: %s", context.error)

# ═══════════════ POLLER ═══════════════
def should_poll(p):
    if not p["api_key"]: return False
    if p["fail_count"] < 3: return True
    if not p["last_polled"]: return True
    try:
        last = datetime.strptime(str(p["last_polled"])[:19], "%Y-%m-%d %H:%M:%S")
        return (datetime.now() - last) > timedelta(seconds=FAIL_COOLDOWN)
    except Exception: return True

async def fetch_numbers_for(cat):
    try:
        p = get_panel(cat["panel_id"])
        if not p or not p["api_key"]: return
        cl = make_client(p)
        if hasattr(cl, "fetch_numbers"):
            nums = await cl.fetch_numbers(cat["value"], 20)
            if nums: add_numbers(cat["id"], nums, p["id"])
    except Exception as ex: log.warning("Numbers fetch: %s", ex)

async def poll_panel(app, p):
    if not should_poll(p): return
    try:
        cl = make_client(p)
        otps = await cl.fetch_otps()
        set_panel_status(p["id"], "online")
        for o in otps:
            if otp_seen(o["id"]): continue
            if OTP_CHANNEL_ID == 0: continue
            try: await send_otp(app, o, OTP_CHANNEL_ID, p["name"])
            except Exception as e2: log.warning("send_otp: %s", e2)
    except Exception as ex:
        log.warning("Panel %s: %s", p["name"], str(ex)[:200])
        set_panel_status(p["id"], "error", str(ex)[:200])

async def send_otp(app, o, ch, panel_name):
    ref = _short_ref(o["id"])
    text = otp_card_text(o, ref)
    kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"{e('check')} Copy OTP", callback_data=f"copy:{o['otp']}")]])
    try:
        await app.bot.send_message(chat_id=ch, text=text, parse_mode=ParseMode.HTML, reply_markup=kb)
        mark_otp(o["id"], ref, panel_name)
    except Exception as ex: log.exception("Send fail: %s", ex)

async def poller(app):
    while True:
        try:
            ps = [p for p in get_panels(active_only=True, with_key=True) if p["api_key"]]
            if ps: await asyncio.gather(*[poll_panel(app, p) for p in ps], return_exceptions=True)
        except Exception as ex: log.exception("Poller: %s", ex)
        try: await asyncio.sleep(POLL_INTERVAL)
        except Exception: await asyncio.sleep(1)

async def post_init(app):
    try: asyncio.create_task(poller(app))
    except Exception as ex: log.exception("post_init: %s", ex)

# ═══════════════ MAIN ═══════════════
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", lambda u, c: u.message.reply_text("Admin Panel:", reply_markup=admin_kb()) if is_admin(u.effective_user.id) else u.message.reply_text("❌ Admin only")))
    app.add_handler(CallbackQueryHandler(on_button_safe))
    app.add_handler(MessageHandler(filters.Document.ALL, on_document_safe))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message_safe))
    app.add_error_handler(error_handler)

    if BOT_MODE == "webhook" and RAILWAY_DOMAIN:
        import aiohttp.web as web
        async def run():
            async def healthz(req): return web.Response(text="ok")
            wapp = web.Application(); wapp.router.add_get("/healthz", healthz)
            runner = web.AppRunner(wapp); await runner.setup()
            await web.TCPSite(runner, "0.0.0.0", PORT).start()
            await app.bot.set_webhook(f"https://{RAILWAY_DOMAIN}/webhook", secret_token="railway-secret")
            await app.initialize(); await app.start()
            await app.updater.start_webhook(listen="0.0.0.0", port=PORT, url_path="/webhook", secret_token="railway-secret")
            log.info("🚀 Webhook mode")
            await asyncio.Event().wait()
        asyncio.run(run())
    else:
        log.info("🚀 Polling mode")
        app.run_polling()

if __name__ == "__main__":
    main()
