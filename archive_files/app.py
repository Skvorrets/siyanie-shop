"""АИС «Сияние» — интернет-магазин косметики и парфюмерии.
Серверная часть на Flask. Запуск: python app.py
"""
import csv
import io
import json
import os
import re
import sqlite3
from datetime import datetime, timedelta

from flask import (Flask, render_template, request, redirect, url_for, g,
                   abort, send_file, make_response)

import crypto_utils as cu
from archive_list import ARCHIVE, FILES_DIR

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "instance", "shop.db")

# ---------- Настройки (одинаковые для всего сайта) ----------
SITE = {
    "system": "АИС «Сияние» — интернет-магазин косметики",
    "student": "Скворцова Анастасия Дмитриевна",
    "group": "НБИбд-01-24",
    "topic": "Индивидуальная тема № __: «Магазин косметики»",   # впишите свой номер темы
}
SESSION_MINUTES = 20        # тайм-аут бездействия
MAX_ATTEMPTS = 5            # неудачных попыток входа до блокировки
LOCK_MINUTES = 5            # на сколько минут блокировать вход
LOW_STOCK = 5               # «мало на складе», если остаток меньше
# Флаг Secure у cookie. Для запуска без HTTPS на своём компьютере: SHOP_HTTP=1
COOKIE_SECURE = os.environ.get("SHOP_HTTP") != "1"

STATUSES = ["новый", "собирается", "передан в доставку", "выдан", "отменён"]
# Какие переходы статуса разрешены менеджеру
NEXT_STATUS = {
    "новый": ["собирается", "отменён"],
    "собирается": ["передан в доставку", "отменён"],
    "передан в доставку": ["выдан"],
}

MESSAGES = {
    "logout": "Вы вышли из системы.",
    "timeout": "Сессия завершена из-за бездействия. Войдите снова.",
    "need_login": "Эта страница доступна только после входа.",
    "user_added": "Пользователь создан.",
    "user_saved": "Изменения сохранены.",
    "user_deleted": "Пользователь удалён.",
    "user_toggled": "Доступ пользователя изменён.",
    "user_has_data": "Нельзя удалить: у пользователя есть заказы. Отключите его вместо удаления.",
    "product_added": "Товар добавлен.",
    "product_saved": "Товар сохранён.",
    "product_deleted": "Товар удалён.",
    "product_used": "Нельзя удалить: товар есть в заказах. Поставьте остаток 0.",
    "cart_added": "Товар добавлен в корзину.",
    "cart_saved": "Корзина обновлена.",
    "ordered": "Заказ оформлен! Он появился в списке «Мои заказы».",
    "cancelled": "Заказ отменён, товары вернулись на склад.",
    "status_saved": "Статус заказа изменён.",
}

app = Flask(__name__)
app.config["DEBUG"] = False          # отладочные сообщения в рабочем режиме выключены
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


# ---------- База данных ----------

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        # LIKE в SQLite не различает регистр только для латиницы, поэтому
        # добавляем свою функцию lower_ru для поиска по-русски без учёта регистра
        g.db.create_function("lower_ru", 1, lambda s: s.lower() if s else s)
    return g.db


@app.teardown_appcontext
def close_db(error):
    con = g.pop("db", None)
    if con is not None:
        con.close()


def now():
    return datetime.now()


def ts(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


# ---------- Сессии (хранятся на сервере в таблице sessions) ----------

@app.before_request
def load_session():
    g.user = None
    g.csrf = None
    g.timeout = False
    sid = request.cookies.get("sid")
    if not sid:
        return
    row = db().execute(
        "SELECT s.*, u.login, u.full_name, u.phone_enc, u.is_active, r.code AS role, r.name AS role_name "
        "FROM sessions s JOIN users u ON u.id = s.user_id JOIN roles r ON r.id = u.role_id "
        "WHERE s.id = ?", (sid,)).fetchone()
    if row is None:
        return
    last = datetime.strptime(row["last_seen"], "%Y-%m-%d %H:%M:%S")
    if now() - last > timedelta(minutes=SESSION_MINUTES) or not row["is_active"]:
        db().execute("DELETE FROM sessions WHERE id = ?", (sid,))
        db().commit()
        g.timeout = True
        return
    db().execute("UPDATE sessions SET last_seen = ? WHERE id = ?", (ts(now()), sid))
    db().commit()
    g.user = row
    g.csrf = row["csrf_token"]


@app.before_request
def check_csrf():
    """Каждая форма, которая что-то меняет (POST), должна прислать верный токен."""
    if request.method != "POST":
        return
    sent = request.form.get("csrf_token", "")
    if request.endpoint == "login":
        expected = request.cookies.get("csrf_pre", "")
    else:
        expected = g.csrf or ""
    if not expected or sent != expected:
        abort(403)


@app.after_request
def security_headers(resp):
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
        "frame-ancestors 'none'; form-action 'self'")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    if COOKIE_SECURE:
        resp.headers["Strict-Transport-Security"] = "max-age=31536000"
    return resp


def set_cookie(resp, name, value):
    resp.set_cookie(name, value, httponly=True, secure=COOKIE_SECURE, samesite="Strict")


def login_required(role=None):
    """Проверка прав на сервере при каждом запросе."""
    if g.user is None:
        return redirect(url_for("index", msg="timeout" if g.timeout else "need_login"))
    if role and g.user["role"] != role:
        abort(403)
    return None


def page_with_errors(errors):
    """Показать главную страницу роли со списком ошибок (данные не сохранены)."""
    return render_template("index.html", msg="", errors=errors, **role_data())


# ---------- Проверка введённых данных ----------

LOGIN_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
PHONE_RE = re.compile(r"^\+7 \d{3} \d{3}-\d{2}-\d{2}$")


def password_ok(p):
    return (len(p) >= 8 and re.search(r"[a-zа-я]", p) and re.search(r"[A-ZА-Я]", p)
            and re.search(r"\d", p))


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def check_user_form(form, new=True):
    errors = []
    if new and not LOGIN_RE.match(form.get("login", "")):
        errors.append("Логин: 3–30 символов, латинские буквы, цифры, _.")
    if not (2 <= len(form.get("full_name", "").strip()) <= 100):
        errors.append("ФИО: от 2 до 100 символов.")
    if not PHONE_RE.match(form.get("phone", "").strip()):
        errors.append("Телефон в формате +7 999 123-45-67.")
    pwd = form.get("password", "")
    if (new or pwd) and not password_ok(pwd):
        errors.append("Пароль: не меньше 8 символов, заглавные и строчные буквы, цифра.")
    if new and form.get("role") not in ("admin", "client", "manager"):
        errors.append("Выберите роль.")
    return errors


def check_product_form(form):
    errors = []
    if not (2 <= len(form.get("name", "").strip()) <= 100):
        errors.append("Название: от 2 до 100 символов.")
    if not db().execute("SELECT 1 FROM brands WHERE id = ?", (to_int(form.get("brand_id")),)).fetchone():
        errors.append("Выберите бренд.")
    if not db().execute("SELECT 1 FROM categories WHERE id = ?", (to_int(form.get("category_id")),)).fetchone():
        errors.append("Выберите категорию.")
    price = to_int(form.get("price"))
    stock = to_int(form.get("stock"))
    if price is None or not (1 <= price <= 500000):
        errors.append("Цена: целое число от 1 до 500 000 ₽.")
    if stock is None or not (0 <= stock <= 10000):
        errors.append("Остаток: целое число от 0 до 10 000.")
    return errors


# ---------- Страница 1: главная ----------

def role_data():
    if g.user is None:
        return {}
    role = g.user["role"]
    if role == "admin":
        data = admin_data()
    elif role == "client":
        data = client_data()
    else:
        data = manager_data()
    data["my_phone"] = cu.decrypt(g.user["phone_enc"])
    return data


@app.route("/")
def index():
    msg = MESSAGES.get(request.args.get("msg", ""), "")
    if g.timeout:
        msg = MESSAGES["timeout"]
    if g.user:
        return render_template("index.html", msg=msg, errors=[], **role_data())
    # Гость: токен для формы входа (до входа сессии ещё нет)
    pre = request.cookies.get("csrf_pre") or cu.new_token()
    resp = make_response(render_template("index.html", msg=msg, errors=[], csrf_pre=pre))
    set_cookie(resp, "csrf_pre", pre)
    return resp


@app.route("/login", methods=["POST"])
def login():
    login_value = request.form.get("login", "").strip()
    password = request.form.get("password", "")
    if not login_value or not password:
        error = "Введите логин и пароль."
    else:
        user = db().execute("SELECT * FROM users WHERE login = ?", (login_value,)).fetchone()
        if user and user["locked_until"] and datetime.strptime(user["locked_until"], "%Y-%m-%d %H:%M:%S") > now():
            error = "Слишком много неудачных попыток. Вход заблокирован на %d минут." % LOCK_MINUTES
        elif user and user["is_active"] and cu.check_password(user["password_hash"], password):
            # Успешный вход: сбрасываем счётчик, создаём НОВЫЙ идентификатор сессии
            db().execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (user["id"],))
            old = request.cookies.get("sid")
            if old:
                db().execute("DELETE FROM sessions WHERE id = ?", (old,))
            sid = cu.new_token()
            db().execute("INSERT INTO sessions (id, user_id, csrf_token, last_seen) VALUES (?, ?, ?, ?)",
                         (sid, user["id"], cu.new_token(), ts(now())))
            db().commit()
            resp = redirect(url_for("index"))
            set_cookie(resp, "sid", sid)
            resp.delete_cookie("csrf_pre")
            return resp
        else:
            if user:
                attempts = user["failed_attempts"] + 1
                locked = None
                if attempts >= MAX_ATTEMPTS:
                    locked = ts(now() + timedelta(minutes=LOCK_MINUTES))
                    attempts = 0
                db().execute("UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                             (attempts, locked, user["id"]))
                db().commit()
            # Одинаковое сообщение, чтобы нельзя было узнать, какие логины существуют
            error = "Неверный логин или пароль, либо учётная запись отключена."
    pre = cu.new_token()
    resp = make_response(render_template("index.html", login_error=error, msg="", errors=[],
                                         csrf_pre=pre, login_value=login_value), 401)
    set_cookie(resp, "csrf_pre", pre)
    return resp


@app.route("/logout", methods=["POST"])
def logout():
    sid = request.cookies.get("sid")
    if sid:
        db().execute("DELETE FROM sessions WHERE id = ?", (sid,))
        db().commit()
    resp = redirect(url_for("index", msg="logout"))
    resp.delete_cookie("sid")
    return resp


# ---------- Страница 2 и Страница 3 ----------

@app.route("/about")
def about():
    stop = login_required()
    if stop:
        return stop
    tests = {"date": "", "rows": []}
    path = os.path.join(BASE_DIR, "test_results.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            tests = json.load(f)
    passed = sum(1 for t in tests["rows"] if t[4] == "пройден")
    return render_template("about.html", tests=tests, passed=passed)


@app.route("/archive")
def archive():
    stop = login_required()
    if stop:
        return stop
    groups = []
    for section, files in ARCHIVE:
        rows = []
        for f in files:
            path = os.path.join(FILES_DIR, f["name"])
            exists = os.path.exists(path)
            if exists:
                st = os.stat(path)
                size = st.st_size
                size_text = "%.1f КБ" % (size / 1024) if size < 1024 * 1024 else "%.1f МБ" % (size / 1024 / 1024)
                date = datetime.fromtimestamp(st.st_mtime).strftime("%d.%m.%Y %H:%M")
            else:
                size_text, date = "—", "файл не найден"
            rows.append(dict(f, size=size_text, date=date, ext=f["name"].rsplit(".", 1)[-1].upper(), exists=exists))
        groups.append((section, rows))
    return render_template("archive.html", groups=groups)


@app.route("/files/<name>")
def get_file(name):
    """Выдача файла архива только через этот обработчик и только после входа."""
    stop = login_required()
    if stop:
        return stop
    allowed = [f["name"] for _, files in ARCHIVE for f in files]
    if name not in allowed:          # белый список: защита от ../ и чужих файлов
        abort(404)
    path = os.path.join(FILES_DIR, name)
    if not os.path.exists(path):
        abort(404)
    view = request.args.get("view") == "1"
    mimetype = None
    if view and name.rsplit(".", 1)[-1] in ("py", "sql", "css", "js", "txt"):
        mimetype = "text/plain; charset=utf-8"     # код показываем как обычный текст
    return send_file(path, as_attachment=not view, download_name=name, mimetype=mimetype)


# ---------- Администратор ----------

def admin_data():
    q = request.args.get("q", "").strip()
    role = request.args.get("role", "")
    sql = ("SELECT u.*, r.code AS role, r.name AS role_name FROM users u "
           "JOIN roles r ON r.id = u.role_id WHERE (lower_ru(u.login) LIKE ? OR lower_ru(u.full_name) LIKE ?)")
    params = ["%" + q.lower() + "%", "%" + q.lower() + "%"]
    if role in ("admin", "client", "manager"):
        sql += " AND r.code = ?"
        params.append(role)
    sql += " ORDER BY r.id, u.login"
    users = []
    for u in db().execute(sql, params):
        d = dict(u)
        d["phone"] = cu.decrypt(u["phone_enc"])
        users.append(d)
    return {"users": users, "reports": all_reports(), "q": q, "role_filter": role}


@app.route("/admin/user/add", methods=["POST"])
def admin_user_add():
    stop = login_required("admin")
    if stop:
        return stop
    f = request.form
    errors = check_user_form(f, new=True)
    if not errors and db().execute("SELECT 1 FROM users WHERE login = ?", (f["login"],)).fetchone():
        errors.append("Такой логин уже есть.")
    if errors:
        return page_with_errors(errors)
    role_id = {"admin": 1, "client": 2, "manager": 3}[f["role"]]
    db().execute("INSERT INTO users (login, password_hash, role_id, full_name, phone_enc) VALUES (?, ?, ?, ?, ?)",
                 (f["login"], cu.hash_password(f["password"]), role_id, f["full_name"].strip(),
                  cu.encrypt(f["phone"].strip())))
    db().commit()
    return redirect(url_for("index", msg="user_added"))


@app.route("/admin/user/<int:uid>/edit", methods=["POST"])
def admin_user_edit(uid):
    stop = login_required("admin")
    if stop:
        return stop
    f = request.form
    errors = check_user_form(f, new=False)
    if errors:
        return page_with_errors(errors)
    db().execute("UPDATE users SET full_name = ?, phone_enc = ? WHERE id = ?",
                 (f["full_name"].strip(), cu.encrypt(f["phone"].strip()), uid))
    if f.get("password"):
        db().execute("UPDATE users SET password_hash = ? WHERE id = ?", (cu.hash_password(f["password"]), uid))
    db().commit()
    return redirect(url_for("index", msg="user_saved"))


@app.route("/admin/user/<int:uid>/toggle", methods=["POST"])
def admin_user_toggle(uid):
    stop = login_required("admin")
    if stop:
        return stop
    if uid == g.user["user_id"]:
        abort(400)
    db().execute("UPDATE users SET is_active = 1 - is_active WHERE id = ?", (uid,))
    db().execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
    db().commit()
    return redirect(url_for("index", msg="user_toggled"))


@app.route("/admin/user/<int:uid>/delete", methods=["POST"])
def admin_user_delete(uid):
    stop = login_required("admin")
    if stop:
        return stop
    if uid == g.user["user_id"]:
        abort(400)
    try:
        db().execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
        db().execute("DELETE FROM cart_items WHERE client_id = ?", (uid,))
        db().execute("DELETE FROM users WHERE id = ?", (uid,))
        db().commit()
    except sqlite3.IntegrityError:
        db().rollback()
        return redirect(url_for("index", msg="user_has_data"))
    return redirect(url_for("index", msg="user_deleted"))


# ---------- Отчёты ----------

REPORTS = {
    1: ("Выручка по категориям (выданные заказы)",
        ["Категория", "Заказов", "Продано шт.", "Выручка, ₽"],
        "SELECT c.name, COUNT(DISTINCT o.id), SUM(oi.quantity), SUM(oi.quantity * oi.price) "
        "FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id "
        "JOIN categories c ON c.id = p.category_id WHERE o.status = 'выдан' "
        "GROUP BY c.id ORDER BY 4 DESC"),
    2: ("Топ-10 товаров по продажам (кроме отменённых)",
        ["Товар", "Бренд", "Продано шт.", "Сумма, ₽"],
        "SELECT p.name, b.name, SUM(oi.quantity), SUM(oi.quantity * oi.price) "
        "FROM order_items oi JOIN orders o ON o.id = oi.order_id "
        "JOIN products p ON p.id = oi.product_id JOIN brands b ON b.id = p.brand_id "
        "WHERE o.status <> 'отменён' GROUP BY p.id ORDER BY 3 DESC, 4 DESC LIMIT 10"),
    3: ("Заказы по статусам",
        ["Статус", "Заказов", "Сумма, ₽"],
        "SELECT o.status, COUNT(DISTINCT o.id), SUM(oi.quantity * oi.price) "
        "FROM orders o JOIN order_items oi ON oi.order_id = o.id GROUP BY o.status ORDER BY 2 DESC"),
    4: ("Товары с малым остатком (меньше 5 шт.)",
        ["Товар", "Бренд", "Категория", "Остаток"],
        "SELECT p.name, b.name, c.name, p.stock FROM products p JOIN brands b ON b.id = p.brand_id "
        "JOIN categories c ON c.id = p.category_id WHERE p.stock < 5 ORDER BY p.stock"),
    5: ("Лучшие покупатели (топ-5 по сумме выданных заказов)",
        ["Покупатель", "Заказов", "Сумма, ₽"],
        "SELECT u.full_name, COUNT(DISTINCT o.id), SUM(oi.quantity * oi.price) "
        "FROM orders o JOIN users u ON u.id = o.client_id JOIN order_items oi ON oi.order_id = o.id "
        "WHERE o.status = 'выдан' GROUP BY u.id ORDER BY 3 DESC LIMIT 5"),
}


def all_reports():
    result = []
    for num, (title, columns, sql) in REPORTS.items():
        rows = [[(v if v is not None else 0) for v in r] for r in db().execute(sql).fetchall()]
        result.append({"num": num, "title": title, "columns": columns, "rows": rows})
    return result


@app.route("/admin/report/<int:num>.csv")
def admin_report_csv(num):
    stop = login_required("admin")
    if stop:
        return stop
    if num not in REPORTS:
        abort(404)
    title, columns, sql = REPORTS[num]
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    writer.writerow([title])
    writer.writerow(columns)
    for r in db().execute(sql).fetchall():
        writer.writerow([(v if v is not None else 0) for v in r])
    data = io.BytesIO(out.getvalue().encode("utf-8-sig"))   # utf-8-sig — чтобы Excel понял кириллицу
    return send_file(data, mimetype="text/csv", as_attachment=True, download_name="shop_report_%d.csv" % num)


# ---------- Покупатель ----------

def catalog(q, category, brand, max_price, in_stock):
    """Поиск товаров с фильтрами (используют покупатель и менеджер)."""
    sql = ("SELECT p.*, b.name AS brand, c.name AS category FROM products p "
           "JOIN brands b ON b.id = p.brand_id JOIN categories c ON c.id = p.category_id "
           "WHERE (lower_ru(p.name) LIKE ? OR lower_ru(b.name) LIKE ? OR lower_ru(p.description) LIKE ?)")
    params = ["%" + q.lower() + "%"] * 3
    if to_int(category):
        sql += " AND p.category_id = ?"
        params.append(int(category))
    if to_int(brand):
        sql += " AND p.brand_id = ?"
        params.append(int(brand))
    if to_int(max_price):
        sql += " AND p.price <= ?"
        params.append(int(max_price))
    if in_stock:
        sql += " AND p.stock > 0"
    sql += " ORDER BY c.name, p.price"
    return db().execute(sql, params).fetchall()


def filters():
    a = request.args
    return {"q": a.get("q", "").strip(), "category": a.get("category", ""), "brand": a.get("brand", ""),
            "max_price": a.get("max_price", "").strip(), "in_stock": a.get("in_stock") == "1",
            "categories": db().execute("SELECT * FROM categories ORDER BY name").fetchall(),
            "brands": db().execute("SELECT * FROM brands ORDER BY name").fetchall()}


def order_list(where, params):
    orders = []
    rows = db().execute(
        "SELECT o.*, u.full_name AS client, u.phone_enc FROM orders o JOIN users u ON u.id = o.client_id "
        "WHERE " + where + " ORDER BY o.created_at DESC", params).fetchall()
    for o in rows:
        d = dict(o)
        d["lines"] = db().execute(
            "SELECT oi.*, p.name FROM order_items oi JOIN products p ON p.id = oi.product_id "
            "WHERE oi.order_id = ?", (o["id"],)).fetchall()
        d["total"] = sum(i["quantity"] * i["price"] for i in d["lines"])
        d["address"] = cu.decrypt(o["address_enc"])
        d["phone"] = cu.decrypt(o["phone_enc"])
        d["next"] = NEXT_STATUS.get(o["status"], [])
        orders.append(d)
    return orders


def client_data():
    f = filters()
    f["products"] = catalog(f["q"], f["category"], f["brand"], f["max_price"], f["in_stock"])
    f["cart"] = db().execute(
        "SELECT ci.quantity, p.id, p.name, p.price, p.stock FROM cart_items ci "
        "JOIN products p ON p.id = ci.product_id WHERE ci.client_id = ?", (g.user["user_id"],)).fetchall()
    f["cart_total"] = sum(c["quantity"] * c["price"] for c in f["cart"])
    f["my_orders"] = order_list("o.client_id = ?", (g.user["user_id"],))
    return f


@app.route("/cart/add", methods=["POST"])
def cart_add():
    stop = login_required("client")
    if stop:
        return stop
    pid = to_int(request.form.get("product_id"))
    qty = to_int(request.form.get("quantity"))
    product = db().execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if product is None:
        return page_with_errors(["Товар не найден."])
    if qty is None or not (1 <= qty <= 20):
        return page_with_errors(["Количество: от 1 до 20."])
    row = db().execute("SELECT quantity FROM cart_items WHERE client_id = ? AND product_id = ?",
                       (g.user["user_id"], pid)).fetchone()
    total = qty + (row["quantity"] if row else 0)
    if total > product["stock"]:
        return page_with_errors(["На складе только %d шт. товара «%s»." % (product["stock"], product["name"])])
    if total > 20:
        return page_with_errors(["В одном заказе не больше 20 шт. одного товара."])
    db().execute("INSERT INTO cart_items (client_id, product_id, quantity) VALUES (?, ?, ?) "
                 "ON CONFLICT (client_id, product_id) DO UPDATE SET quantity = ?",
                 (g.user["user_id"], pid, total, total))
    db().commit()
    return redirect(url_for("index", msg="cart_added") + "#cart")


@app.route("/cart/update", methods=["POST"])
def cart_update():
    stop = login_required("client")
    if stop:
        return stop
    pid = to_int(request.form.get("product_id"))
    qty = to_int(request.form.get("quantity"))
    if qty is None or not (0 <= qty <= 20):
        return page_with_errors(["Количество: от 0 до 20 (0 — удалить из корзины)."])
    if qty == 0:
        db().execute("DELETE FROM cart_items WHERE client_id = ? AND product_id = ?", (g.user["user_id"], pid))
    else:
        db().execute("UPDATE cart_items SET quantity = ? WHERE client_id = ? AND product_id = ?",
                     (qty, g.user["user_id"], pid))
    db().commit()
    return redirect(url_for("index", msg="cart_saved") + "#cart")


@app.route("/order/create", methods=["POST"])
def order_create():
    stop = login_required("client")
    if stop:
        return stop
    address = request.form.get("address", "").strip()
    cart = db().execute("SELECT ci.quantity, p.id, p.name, p.price, p.stock FROM cart_items ci "
                        "JOIN products p ON p.id = ci.product_id WHERE ci.client_id = ?",
                        (g.user["user_id"],)).fetchall()
    errors = []
    if not cart:
        errors.append("Корзина пуста.")
    if not (10 <= len(address) <= 200):
        errors.append("Адрес доставки: от 10 до 200 символов.")
    for c in cart:
        if c["quantity"] > c["stock"]:
            errors.append("Товара «%s» осталось %d шт." % (c["name"], c["stock"]))
    if errors:
        return page_with_errors(errors)
    # Всё в одной транзакции: заказ, его состав, списание со склада, очистка корзины
    try:
        cur = db().execute("INSERT INTO orders (client_id, created_at, address_enc) VALUES (?, ?, ?)",
                           (g.user["user_id"], now().strftime("%Y-%m-%d %H:%M"), cu.encrypt(address)))
        for c in cart:
            db().execute("INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                         (cur.lastrowid, c["id"], c["quantity"], c["price"]))
            db().execute("UPDATE products SET stock = stock - ? WHERE id = ?", (c["quantity"], c["id"]))
        db().execute("DELETE FROM cart_items WHERE client_id = ?", (g.user["user_id"],))
        db().commit()
    except sqlite3.IntegrityError:
        db().rollback()
        return page_with_errors(["Не удалось оформить заказ: товар закончился. Обновите корзину."])
    return redirect(url_for("index", msg="ordered") + "#orders")


def return_to_stock(order_id):
    for i in db().execute("SELECT product_id, quantity FROM order_items WHERE order_id = ?", (order_id,)):
        db().execute("UPDATE products SET stock = stock + ? WHERE id = ?", (i["quantity"], i["product_id"]))


@app.route("/order/<int:oid>/cancel", methods=["POST"])
def order_cancel(oid):
    stop = login_required("client")
    if stop:
        return stop
    # Отменить можно только СВОЙ заказ и только в статусе «новый»
    cur = db().execute("UPDATE orders SET status = 'отменён' WHERE id = ? AND client_id = ? AND status = 'новый'",
                       (oid, g.user["user_id"]))
    if cur.rowcount == 0:
        db().rollback()
        abort(403)
    return_to_stock(oid)
    db().commit()
    return redirect(url_for("index", msg="cancelled") + "#orders")


# ---------- Менеджер ----------

def manager_data():
    f = filters()
    f["products"] = catalog(f["q"], f["category"], f["brand"], f["max_price"], f["in_stock"])
    status = request.args.get("status", "")
    if status in STATUSES:
        f["orders"] = order_list("o.status = ?", (status,))
    else:
        f["orders"] = order_list("1 = 1", ())
    f["status_filter"] = status
    f["statuses"] = STATUSES
    f["low_stock"] = LOW_STOCK
    return f


@app.route("/manager/product/add", methods=["POST"])
@app.route("/manager/product/<int:pid>/edit", methods=["POST"])
def manager_product_save(pid=None):
    stop = login_required("manager")
    if stop:
        return stop
    f = request.form
    errors = check_product_form(f)
    if errors:
        return page_with_errors(errors)
    values = (f["name"].strip(), int(f["brand_id"]), int(f["category_id"]), int(f["price"]), int(f["stock"]),
              f.get("volume", "").strip()[:20], f.get("description", "").strip()[:300])
    try:
        if pid is None:
            db().execute("INSERT INTO products (name, brand_id, category_id, price, stock, volume, description) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?)", values)
        else:
            db().execute("UPDATE products SET name = ?, brand_id = ?, category_id = ?, price = ?, stock = ?, "
                         "volume = ?, description = ? WHERE id = ?", values + (pid,))
        db().commit()
    except sqlite3.IntegrityError:
        db().rollback()
        return page_with_errors(["Товар с таким названием у этого бренда уже есть."])
    return redirect(url_for("index", msg="product_added" if pid is None else "product_saved"))


@app.route("/manager/product/<int:pid>/delete", methods=["POST"])
def manager_product_delete(pid):
    stop = login_required("manager")
    if stop:
        return stop
    try:
        db().execute("DELETE FROM products WHERE id = ?", (pid,))
        db().commit()
    except sqlite3.IntegrityError:
        db().rollback()
        return redirect(url_for("index", msg="product_used"))
    return redirect(url_for("index", msg="product_deleted"))


@app.route("/manager/order/<int:oid>/status", methods=["POST"])
def manager_order_status(oid):
    stop = login_required("manager")
    if stop:
        return stop
    new_status = request.form.get("status")
    order = db().execute("SELECT status FROM orders WHERE id = ?", (oid,)).fetchone()
    if order is None:
        abort(404)
    if new_status not in NEXT_STATUS.get(order["status"], []):
        abort(400)      # недопустимый переход, например «выдан» → «новый»
    db().execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, oid))
    if new_status == "отменён":
        return_to_stock(oid)
    db().commit()
    return redirect(url_for("index", msg="status_saved") + "#orders")


# ---------- Ошибки (без технических подробностей) ----------

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(405)
@app.errorhandler(413)
@app.errorhandler(500)
def error_page(e):
    code = getattr(e, "code", 500)
    texts = {400: "Некорректный запрос.", 403: "Доступ запрещён.", 404: "Страница не найдена.",
             405: "Метод не поддерживается.", 413: "Слишком большой запрос.", 500: "Внутренняя ошибка сервера."}
    return render_template("error.html", code=code, text=texts.get(code, "Ошибка.")), code


@app.context_processor
def common():
    return {"site": SITE, "user": g.get("user"), "csrf": g.get("csrf")}


if __name__ == "__main__":
    cert = os.path.join(BASE_DIR, "instance", "cert.pem")
    key = os.path.join(BASE_DIR, "instance", "key.pem")
    if os.path.exists(cert) and not os.environ.get("SHOP_HTTP"):
        # HTTPS с самоподписанным сертификатом (создать: python gen_cert.py)
        app.run(host="127.0.0.1", port=5000, ssl_context=(cert, key))
    else:
        app.run(host="127.0.0.1", port=5000)
