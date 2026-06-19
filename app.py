import os, sys, json, hashlib, urllib.request, urllib.parse, io, logging, hmac, base64
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import db

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHANNEL_ID = os.getenv("CHANNEL_ID", "")

db.init_db()

app = Flask(__name__)
app.secret_key = os.urandom(24).hex()

VALID_STATUSES = ["قيد المراجعة", "قيد الطباعة", "تم الشحن", "تم التوصيل", "ملغي"]
STATUS_ICONS = {"قيد المراجعة": "🟡", "قيد الطباعة": "🔵", "تم الشحن": "🟢", "تم التوصيل": "✅", "ملغي": "🔴"}

ADMIN_USERNAME = "za_c10"
WEBHOOK_PATH = "/webhook"
BASE_URL = os.getenv("BASE_URL", "")  # set this in .env on PythonAnywhere

def fromjson_filter(val):
    try: return json.loads(val) if val else []
    except: return []
app.jinja_env.filters["fromjson"] = fromjson_filter

def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def login_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("user_id") or session.get("username") != ADMIN_USERNAME:
            return redirect(url_for("home"))
        return f(*a, **kw)
    return wrapper

def send_telegram(chat_id, text, parse_mode="HTML"):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": parse_mode}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try: urllib.request.urlopen(req, timeout=15)
    except: pass

def send_invoice_to_channel(order_num, order_data, total, items):
    try:
        import invoice
        pdf_path = invoice.generate_invoice(order_num, items, total,
            name=order_data.get("name",""), phone=order_data.get("phone",""), address=order_data.get("address",""))
        oid = str(order_num)
        caption = f"🛒 طلب جديد من الموقع!\n👤 {order_data.get('name','')}\n📞 {order_data.get('phone','')}\n📍 {order_data.get('address','')}\n💰 {total:,} دينار"
        with open(pdf_path, "rb") as f:
            files = {"document": (f"invoice_{oid}.pdf", f, "application/pdf")}
            data = {"chat_id": CHANNEL_ID, "caption": caption}
            boundary = "----" + os.urandom(16).hex()
            body = []
            for k, v in data.items():
                body.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n")
            body.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"invoice_{oid}.pdf\"\r\nContent-Type: application/pdf\r\n\r\n")
            body_bytes = b"".join(p.encode() if isinstance(p, str) else p for p in body)
            fdata = f.read()
            body_bytes += fdata
            body_bytes += f"\r\n--{boundary}--\r\n".encode()
            req = urllib.request.Request(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument",
                data=body_bytes,
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
            )
            urllib.request.urlopen(req, timeout=30)
        return True
    except Exception as e:
        logging.error(f"send_invoice: {e}")
        return False

# ---- Web Routes ----
@app.route("/")
def home():
    sections = db.get_sections()
    return render_template("index.html", sections=sections)

@app.route("/section/<int:section_id>")
def section(section_id):
    fabrics = db.get_fabrics_by_section(section_id)
    sections = db.get_sections()
    current_section = None
    for s in sections:
        if s["id"] == section_id:
            current_section = s
            break
    if not current_section:
        return redirect(url_for("home"))
    return render_template("section.html", fabrics=fabrics, section=current_section, sections=sections)

@app.route("/cart")
def cart():
    cart_items = session.get("cart", [])
    total = sum(item.get("line_total", 0) for item in cart_items)
    return render_template("cart.html", items=cart_items, total=total)

@app.route("/api/cart/add", methods=["POST"])
def cart_add():
    data = request.get_json()
    cart = session.get("cart", [])
    cart.append({
        "fabric_key": data["fabric_key"], "fabric_name": data["fabric_name"],
        "color": data["color"], "printing": data["printing"],
        "price": data.get("price", 0), "size": data.get("size", "L"),
        "quantity": data.get("quantity", 1),
        "line_total": data.get("price", 0) * data.get("quantity", 1),
    })
    session["cart"] = cart
    return jsonify({"ok": True, "count": len(cart)})

@app.route("/api/cart/update", methods=["POST"])
def cart_update():
    data = request.get_json()
    idx = data["index"]; qty = max(1, int(data["quantity"]))
    cart = session.get("cart", [])
    if 0 <= idx < len(cart):
        cart[idx]["quantity"] = qty
        cart[idx]["line_total"] = cart[idx]["price"] * qty
    session["cart"] = cart
    return jsonify({"ok": True})

@app.route("/api/cart/remove", methods=["POST"])
def cart_remove():
    data = request.get_json(); idx = data["index"]
    cart = session.get("cart", [])
    if 0 <= idx < len(cart): cart.pop(idx)
    session["cart"] = cart
    return jsonify({"ok": True})

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart_items = session.get("cart", [])
    if not cart_items: return redirect(url_for("cart"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        note = request.form.get("note", "").strip()
        if not name or not phone or not address:
            total = sum(i["line_total"] for i in cart_items)
            return render_template("checkout.html", items=cart_items, total=total, error="يرجى ملء جميع الحقول المطلوبة")
        order_num = db.get_next_order_number()
        total = sum(item["line_total"] for item in cart_items)
        data = {"name": name, "phone": phone, "address": address, "note": note, "cart": cart_items}
        items_json = json.dumps(cart_items, ensure_ascii=False)
        web_user_id = session.get("user_id", 0)
        db.save_order(0, "", order_num, data, total, items_json, web_user_id=web_user_id or 0)
        send_invoice_to_channel(order_num, data, total, cart_items)
        session.pop("cart", None)
        tracker_url = f"{BASE_URL}/track" if BASE_URL else ""
        return render_template("order.html", order_num=order_num, total=total, phone=phone, items=cart_items, tracker_url=tracker_url)
    total = sum(item["line_total"] for item in cart_items)
    return render_template("checkout.html", items=cart_items, total=total)

@app.route("/order/<int:num>")
def order_view(num):
    order = db.get_order(num)
    if not order: return render_template("order.html", not_found=True)
    tracker_url = f"{BASE_URL}/track" if BASE_URL else ""
    return render_template("order.html", order=order, tracker_url=tracker_url)

@app.route("/order/<int:num>/invoice")
def order_invoice(num):
    order = db.get_order(num)
    if not order: return render_template("order.html", not_found=True)
    items = json.loads(order["items"]) if order.get("items") else []
    import invoice
    pdf_path = invoice.generate_invoice(num, items, order["total"],
        name=order.get("name",""), phone=order.get("phone",""), address=order.get("address",""))
    return open(pdf_path, "rb").read(), 200, {"Content-Type": "application/pdf", "Content-Disposition": f"attachment; filename=Uhtred_Invoice_{num}.pdf"}

@app.route("/api/order/<int:num>")
def order_api(num):
    phone = request.args.get("phone", "")
    if not phone: return jsonify({"error": "الرجاء ادخال رقم الهاتف", "need_phone": True}), 401
    order = db.get_order(num)
    if not order: return jsonify({"error": "لا يوجد طلب بهذا الرقم"}), 404
    if order["phone"].strip() != phone.strip(): return jsonify({"error": "هذا الطلب ليس لك ❌", "not_yours": True}), 403
    order["status_icon"] = STATUS_ICONS.get(order["status"], "❓")
    return jsonify(order)

@app.route("/track")
def track():
    return render_template("track.html")

# ---- Auth ----
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        if not email or not username or not password:
            return render_template("register.html", error="يرجى ملء جميع الحقول")
        if len(password) < 4:
            return render_template("register.html", error="كلمة المرور قصيرة جداً (4 أحرف على الأقل)")
        if db.get_user_by_email(email):
            return render_template("register.html", error="البريد الإلكتروني مستخدم مسبقاً")
        if db.get_user_by_username(username):
            return render_template("register.html", error="اسم المستخدم مستخدم مسبقاً")
        uid = db.create_user(email, username, hash_password(password), phone)
        if uid:
            session["user_id"] = uid; session["username"] = username
            return redirect(url_for("home"))
        return render_template("register.html", error="حدث خطأ، حاول مرة أخرى")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.get_user_by_username(username) or db.get_user_by_email(username)
        if not user or user["password_hash"] != hash_password(password):
            return render_template("login.html", error="اسم المستخدم أو كلمة المرور خطأ")
        session["user_id"] = user["id"]; session["username"] = user["username"]
        return redirect(url_for("home"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None); session.pop("username", None)
    return redirect(url_for("home"))

@app.route("/profile")
@login_required
def profile():
    user = db.get_user_by_id(session["user_id"])
    return render_template("profile.html", user=user)

@app.route("/my-orders")
@login_required
def my_orders():
    orders = db.get_orders_by_user_id(session["user_id"])
    return render_template("my_orders.html", orders=orders, STATUS_ICONS=STATUS_ICONS)

# ---- Admin ----
@app.route("/admin")
@admin_required
def admin_dashboard():
    stats = db.get_stats(); recent = db.get_recent_orders(10)
    return render_template("admin_dashboard.html", stats=stats, recent=recent)

@app.route("/admin/orders")
@admin_required
def admin_orders():
    orders = db.get_recent_orders(100)
    return render_template("admin_orders.html", orders=orders, statuses=VALID_STATUSES, STATUS_ICONS=STATUS_ICONS)

@app.route("/admin/order/<int:num>")
@admin_required
def admin_order(num):
    order = db.get_order(num)
    if not order: return redirect(url_for("admin_orders"))
    return render_template("admin_order.html", order=order, statuses=VALID_STATUSES, STATUS_ICONS=STATUS_ICONS)

@app.route("/admin/order/<int:num>/status", methods=["POST"])
@admin_required
def admin_update_status(num):
    status = request.form.get("status", "")
    if status in VALID_STATUSES: db.update_order_status(num, status)
    return redirect(url_for("admin_order", num=num))

# ---- Telegram Webhook ----
@app.route(WEBHOOK_PATH, methods=["POST"])
def webhook():
    try:
        update = request.get_json()
        if not update: return "ok", 200
        msg = update.get("message") or update.get("callback_query", {}).get("message")
        if not msg: return "ok", 200
        chat_id = msg["chat"]["id"]
        text = msg.get("text", "")
        user = msg.get("from", {})
        user_id = user.get("id", 0)
        username = user.get("username") or user.get("first_name", "User")

        if "/start" in text:
            send_telegram(chat_id, "أهلاً بك في متجر Uhtred Store!\n"
                "أرسل /store لعرض المتجر\n"
                "أرسل /track لتتبع طلبك")
            return "ok", 200

        if "/store" in text:
            send_telegram(chat_id, f"🛍️ مرحباً بك في المتجر!\n{ BASE_URL }")
            return "ok", 200

        if "/track" in text:
            parts = text.strip().split()
            if len(parts) >= 3:
                order_num = parts[1]; phone = parts[2]
                order = db.get_order(int(order_num)) if order_num.isdigit() else None
                if not order:
                    send_telegram(chat_id, "❌ لا يوجد طلب بهذا الرقم")
                elif order["phone"].strip() != phone.strip():
                    send_telegram(chat_id, "❌ هذا الطلب ليس لك")
                else:
                    send_telegram(chat_id,
                        f"📦 طلب UHT-{order_num}\n"
                        f"الحالة: {STATUS_ICONS.get(order['status'],'❓')} {order['status']}\n"
                        f"المجموع: {order['total']:,} دينار\n"
                        f"التفاصيل: {BASE_URL}/order/{order_num}")
            else:
                send_telegram(chat_id, "📦 لتتبع طلبك:\n/track رقم_الطلب رقم_الهاتف\nمثال: /track 5 07801234567")
            return "ok", 200

        # Handle order command from bot users
        if any(cmd in text for cmd in ["أمر", "طلب", "شراء"]):
            send_telegram(chat_id, f"🛒 للطلب عبر المتجر: {BASE_URL}")
            return "ok", 200

        send_telegram(chat_id, f"مرحباً {username}!\n"
            "/store 🛍️ المتجر\n"
            "/track 📦 تتبع طلب\n"
            "/start 🔄 القائمة الرئيسية")
    except Exception as e:
        logging.error(f"Webhook error: {e}")
    return "ok", 200

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    try:
        from waitress import serve
        serve(app, host="0.0.0.0", port=port, threads=8)
    except ImportError:
        app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
