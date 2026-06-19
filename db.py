import sqlite3, os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "bot.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number INTEGER UNIQUE,
            user_id INTEGER,
            name TEXT,
            phone TEXT,
            username TEXT,
            address TEXT,
            fabric_name TEXT,
            printing TEXT,
            color TEXT,
            size TEXT,
            quantity INTEGER,
            photo_id TEXT,
            total INTEGER,
            status TEXT DEFAULT 'قيد المراجعة',
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY
        )
    """)
    try:
        c.execute("ALTER TABLE orders ADD COLUMN rating INTEGER")
        c.execute("ALTER TABLE orders ADD COLUMN rating_comment TEXT")
        c.execute("ALTER TABLE orders ADD COLUMN items TEXT")
    except:
        pass
    c.execute("""
        CREATE TABLE IF NOT EXISTS fabrics (
            key TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            colors TEXT NOT NULL,
            prices TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS sections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            note TEXT DEFAULT ''
        )
    """)
    try:
        c.execute("ALTER TABLE fabrics ADD COLUMN section_id INTEGER REFERENCES sections(id)")
    except:
        pass
    try:
        c.execute("ALTER TABLE sections ADD COLUMN note TEXT DEFAULT ''")
    except:
        pass
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            phone TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now','localtime'))
        )
    """)
    try:
        c.execute("ALTER TABLE orders ADD COLUMN web_user_id INTEGER REFERENCES users(id)")
    except Exception:
        pass
    conn.commit()
    conn.close()
    _migrate_sections()
    _seed_fabrics()

def _migrate_sections():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO sections (id, name) VALUES (1, 'تيشيرتات')")
    c.execute("UPDATE fabrics SET section_id = 1 WHERE section_id IS NULL")
    conn.commit()
    conn.close()

def _seed_fabrics():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM fabrics")
    if c.fetchone()[0] > 0:
        conn.close()
        return
    import json
    defaults = [
        ("1", "تيربو - قالب هاف", ["اسود", "ابيض"],
         {"سادة بدون طباعة": 20000, "طباعة جهة واحدة (حجم متوسط او كبير)": 25000,
          "طباعة جهتين (وسط + كبير)": 27000, "طباعة جهتين (الجهتين حجم كبير)": 30000}),
        ("2", "قطني - قالب هاف", ["اسود", "ابيض"],
         {"سادة بدون طباعة": 20000, "طباعة جهة واحدة (حجم متوسط او كبير)": 23000,
          "طباعة جهتين (وسط + كبير)": 25000, "طباعة جهتين (الجهتين حجم كبير)": 28000}),
        ("3", "قطني درجة اولى - قالب عادي", ["اسود", "ابيض"],
         {"سادة بدون طباعة": 19000, "طباعة جهة واحدة (حجم متوسط او كبير)": 22000,
          "طباعة جهتين (وسط + كبير)": 24000, "طباعة جهتين (الجهتين حجم كبير)": 26000}),
        ("4", "قطني + ليگرا - مطاطية", ["اسود"],
         {"سادة بدون طباعة": 15000, "طباعة جهة واحدة (حجم متوسط او كبير)": 18000,
          "طباعة جهتين (وسط + كبير)": 20000, "طباعة جهتين (الجهتين حجم كبير)": 22000}),
    ]
    for key, name, colors, prices in defaults:
        c.execute("INSERT OR IGNORE INTO fabrics (key, name, colors, prices, section_id) VALUES (?, ?, ?, ?, ?, 1)",
                  (key, name, json.dumps(colors, ensure_ascii=False), json.dumps(prices, ensure_ascii=False)))
    conn.commit()
    conn.close()

def get_sections():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT s.*, (SELECT COUNT(*) FROM fabrics f WHERE f.section_id = s.id) as fabric_count FROM sections s ORDER BY s.id")
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_fabrics_by_section(section_id):
    import json
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM fabrics WHERE section_id = ? ORDER BY key", (section_id,))
    rows = c.fetchall()
    conn.close()
    result = {}
    for r in rows:
        result[r["key"]] = {
            "name": r["name"],
            "colors": json.loads(r["colors"]),
            "prices": json.loads(r["prices"]),
        }
    return result

def add_section(name):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO sections (name) VALUES (?)", (name,))
    affected = c.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def delete_section(section_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE fabrics SET section_id = NULL WHERE section_id = ?", (section_id,))
    c.execute("DELETE FROM sections WHERE id = ?", (section_id,))
    affected = c.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def set_section_note(section_id, note):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE sections SET note = ? WHERE id = ?", (note, section_id))
    conn.commit()
    conn.close()

def get_fabrics():
    import json
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM fabrics ORDER BY key")
    rows = c.fetchall()
    conn.close()
    result = {}
    for r in rows:
        result[r["key"]] = {
            "name": r["name"],
            "colors": json.loads(r["colors"]),
            "prices": json.loads(r["prices"]),
        }
    return result

def add_fabric(key, name, colors, prices, section_id=None):
    import json
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if section_id:
        c.execute("INSERT OR REPLACE INTO fabrics (key, name, colors, prices, section_id) VALUES (?, ?, ?, ?, ?)",
                  (key, name, json.dumps(colors, ensure_ascii=False), json.dumps(prices, ensure_ascii=False), section_id))
    else:
        c.execute("INSERT OR REPLACE INTO fabrics (key, name, colors, prices) VALUES (?, ?, ?, ?)",
                  (key, name, json.dumps(colors, ensure_ascii=False), json.dumps(prices, ensure_ascii=False)))
    conn.commit()
    conn.close()

def delete_fabric(key):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM fabrics WHERE key = ?", (key,))
    affected = c.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def get_next_order_number():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COALESCE(MAX(order_number), 0) + 1 FROM orders")
    num = c.fetchone()[0]
    conn.close()
    return num

def save_order(user_id, username, order_number, data, total, items_json="", web_user_id=0):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    first = data.get("cart", [{}])[0] if data.get("cart") else data
    sz = first.get("size", "")
    if sz == "لا اعرف":
        sz = f"لا اعرف ({first.get('custom_size', '')})"
    c.execute("""
        INSERT INTO orders (order_number, user_id, name, phone, username, address,
            fabric_name, printing, color, size, quantity, photo_id, total, created_at, items,
            web_user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        order_number, user_id, data.get("name"), data.get("phone"),
        username, data.get("address"), first.get("fabric_name"),
        first.get("printing"), first.get("color"), sz,
        first.get("quantity"), first.get("photo_id"), total,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"), items_json,
        web_user_id
    ))
    conn.commit()
    conn.close()

def get_order(order_number):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE order_number = ?", (order_number,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_orders_by_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT order_number, status, created_at FROM orders WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_recent_orders(limit=20):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT order_number, name, total, status, created_at FROM orders ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_order_status(order_number, new_status):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE orders SET status = ? WHERE order_number = ?", (new_status, order_number))
    affected = c.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def get_order_owner(order_number):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM orders WHERE order_number = ?", (order_number,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def is_admin(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row is not None

def add_admin(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (user_id,))
    conn.commit()
    conn.close()

def admin_count():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM admins")
    cnt = c.fetchone()[0]
    conn.close()
    return cnt

def save_rating(order_number, rating, comment=""):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE orders SET rating = ?, rating_comment = ? WHERE order_number = ?", (rating, comment, order_number))
    conn.commit()
    conn.close()

def format_order_id(num):
    return str(num)

def get_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*), COALESCE(SUM(total), 0) FROM orders WHERE status != 'ملغي'")
    total_orders, total_revenue = c.fetchone()
    c.execute("SELECT COUNT(*), COALESCE(AVG(rating), 0) FROM orders WHERE rating IS NOT NULL")
    total_ratings, avg_rating = c.fetchone()
    c.execute("SELECT COUNT(*) FROM orders WHERE status = 'قيد المراجعة'")
    pending = c.fetchone()[0]
    conn.close()
    return {
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "total_ratings": total_ratings,
        "avg_rating": round(avg_rating, 1),
        "pending": pending
    }

def search_orders(keyword, limit=20):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("""
        SELECT order_number, name, phone, address, total, status, created_at
        FROM orders WHERE name LIKE ? OR phone LIKE ?
        ORDER BY created_at DESC LIMIT ?
    """, (f"%{keyword}%", f"%{keyword}%", limit))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# --- User functions ---
def create_user(email, username, password_hash, phone=""):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (email, username, password_hash, phone) VALUES (?, ?, ?, ?)",
                  (email, username, password_hash, phone))
        uid = c.lastrowid
        conn.commit()
        return uid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_user_by_username(username):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_user_by_id(uid):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id = ?", (uid,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_user_by_email(email):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email = ?", (email,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_orders_by_user_id(uid):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE web_user_id = ? ORDER BY created_at DESC", (uid,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_ratings():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT order_number, name, rating, rating_comment FROM orders WHERE rating IS NOT NULL ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

STATUS_ICONS = {
    "قيد المراجعة": "🟡",
    "قيد الطباعة": "🔵",
    "تم الشحن": "🟢",
    "تم التوصيل": "✅",
    "ملغي": "🔴"
}

VALID_STATUSES = list(STATUS_ICONS.keys())
