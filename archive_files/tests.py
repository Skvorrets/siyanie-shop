"""Автоматические тесты АИС «Сияние».
Запуск:  python tests.py   (база пересоздаётся заново!)
Выводит таблицу: №, описание, ожидаемый результат, фактический, статус,
и сохраняет её в test_results.json для страницы 2.
"""
import json
import os
import re
import sqlite3
from datetime import datetime, timedelta

os.environ["SHOP_HTTP"] = "1"     # тесты идут без HTTPS
import init_db
init_db.main()
from app import app  # noqa: E402

results = []
con = sqlite3.connect(init_db.DB_PATH)


def check(text, expected, ok, actual):
    results.append((len(results) + 1, text, expected, actual, "пройден" if ok else "НЕ пройден"))


def token_from(html):
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return m.group(1) if m else ""


def login(c, user, pwd):
    t = token_from(c.get("/").text)
    return c.post("/login", data={"login": user, "password": pwd, "csrf_token": t})


def stock(pid):
    return con.execute("SELECT stock FROM products WHERE id = ?", (pid,)).fetchone()[0]


# ---------- Авторизация ----------
ca = app.test_client()
r = login(ca, "admin", "Admin2026")
check("Вход администратора с верными данными", "переход на главную, видны отчёты",
      r.status_code == 302 and "Отчёт 1" in ca.get("/").text, "код 302, отчёты показаны")
ta = token_from(ca.get("/").text)

c = app.test_client()
r = login(c, "admin", "wrong")
check("Вход с неверным паролем", "сообщение об ошибке", r.status_code == 401 and "Неверный логин" in r.text,
      "код %d, сообщение об ошибке" % r.status_code)
r = login(app.test_client(), "", "")
check("Вход с пустыми полями", "«Введите логин и пароль»", "Введите логин и пароль" in r.text, "показано сообщение")

c = app.test_client()
for i in range(5):
    login(c, "client2", "bad")
r = login(c, "client2", "Client2026")
check("5 неверных паролей подряд, затем верный", "вход заблокирован на 5 минут", "заблокирован" in r.text,
      "показано сообщение о блокировке")
con.execute("UPDATE users SET locked_until = NULL WHERE login = 'client2'")
con.commit()

g = app.test_client()
r = g.get("/about")
check("Прямой переход на /about без входа", "переадресация на страницу 1", r.status_code == 302, "код 302 → /")
r = g.get("/archive")
check("Прямой переход на /archive без входа", "переадресация на страницу 1", r.status_code == 302, "код 302 → /")
r = g.get("/files/app.py")
check("Скачивание файла по прямой ссылке без входа", "файл не выдан", r.status_code == 302, "код 302 → /")
r = ca.get("/files/../instance/shop.db")
check("Попытка скачать базу через ../", "ошибка 404", r.status_code == 404, "код %d" % r.status_code)
r = ca.get("/static/")
check("Листинг каталога /static/", "ошибка 404", r.status_code == 404, "код %d" % r.status_code)

cf = app.test_client()
cf.set_cookie("sid", "attacker_fixed_id")
login(cf, "admin", "Admin2026")
check("Фиксация сессии: до входа подставлен чужой sid", "после входа выдан новый sid",
      cf.get_cookie("sid").value != "attacker_fixed_id", "sid заменён на новый случайный")
r = ca.get("/")
check("Заголовки безопасности", "CSP и nosniff установлены",
      "default-src 'self'" in r.headers.get("Content-Security-Policy", "") and
      r.headers.get("X-Content-Type-Options") == "nosniff", "заголовки есть")

c = app.test_client()
login(c, "client1", "Client2026")
old = (datetime.now() - timedelta(minutes=25)).strftime("%Y-%m-%d %H:%M:%S")
con.execute("UPDATE sessions SET last_seen = ? WHERE id = ?", (old, c.get_cookie("sid").value))
con.commit()
r = c.get("/about")
check("Бездействие 25 минут, затем запрос", "сессия завершена", r.status_code == 302 and "timeout" in r.headers["Location"],
      "302, msg=timeout")

c = app.test_client()
login(c, "client1", "Client2026")
c.post("/logout", data={"csrf_token": token_from(c.get("/").text)})
check("Кнопка «Выход», затем /about", "переадресация на вход", c.get("/about").status_code == 302, "код 302")

# ---------- Роли и CSRF ----------
cc = app.test_client()
login(cc, "client1", "Client2026")
tc = token_from(cc.get("/").text)
r = cc.post("/admin/user/add", data={"csrf_token": tc, "login": "hack", "password": "Hack2026a", "role": "admin",
                                     "full_name": "Взлом", "phone": "+7 900 000-00-00"})
check("Покупатель вызывает функцию администратора", "ошибка 403", r.status_code == 403, "код %d" % r.status_code)
r = cc.post("/manager/product/1/edit", data={"csrf_token": tc, "name": "Дёшево", "brand_id": "1", "category_id": "1",
                                             "price": "1", "stock": "1"})
check("Покупатель пытается изменить цену товара", "ошибка 403", r.status_code == 403, "код %d" % r.status_code)
r = cc.get("/admin/report/1.csv")
check("Покупатель скачивает отчёт", "ошибка 403", r.status_code == 403, "код %d" % r.status_code)
r = cc.post("/cart/add", data={"product_id": "1", "quantity": "1"})
check("Запрос без CSRF-токена", "ошибка 403", r.status_code == 403, "код %d" % r.status_code)

# ---------- Корзина и заказ ----------
before = stock(1)
r = cc.post("/cart/add", data={"csrf_token": tc, "product_id": "1", "quantity": "2"})
check("Добавить товар в корзину (2 шт.)", "товар в корзине", "cart_added" in r.headers.get("Location", ""), "302, в корзине")
r = cc.post("/cart/add", data={"csrf_token": tc, "product_id": "14", "quantity": "5"})
check("Добавить больше, чем есть на складе (5 при остатке 2)", "ошибка «на складе только 2 шт.»",
      "На складе только 2" in r.text, "показано сообщение")
r = cc.post("/cart/add", data={"csrf_token": tc, "product_id": "1", "quantity": "-3"})
check("Отрицательное количество", "ошибка", "Количество: от 1 до 20" in r.text, "показано сообщение")
r = cc.post("/cart/add", data={"csrf_token": tc, "product_id": "abc", "quantity": "1"})
check("Несуществующий товар (буквы вместо номера)", "ошибка «товар не найден»", "Товар не найден" in r.text,
      "показано сообщение")
r = cc.post("/order/create", data={"csrf_token": tc, "address": "Москва"})
check("Оформление с коротким адресом", "ошибка адреса", "Адрес доставки" in r.text, "показано сообщение")
r = cc.post("/order/create", data={"csrf_token": tc, "address": "Москва, ул. Тверская, 1, кв. 1"})
oid = con.execute("SELECT MAX(id) FROM orders").fetchone()[0]
check("Оформление заказа", "заказ создан, остаток уменьшен на 2, корзина пуста",
      "ordered" in r.headers.get("Location", "") and stock(1) == before - 2 and
      con.execute("SELECT COUNT(*) FROM cart_items").fetchone()[0] == 0,
      "заказ № %d, остаток %d → %d" % (oid, before, stock(1)))
addr = con.execute("SELECT address_enc FROM orders WHERE id = ?", (oid,)).fetchone()[0]
check("Адрес в БД хранится зашифрованным", "в базе нет открытого текста адреса", "Тверская" not in addr,
      "base64-шифротекст")
r = cc.post("/order/create", data={"csrf_token": tc, "address": "Москва, ул. Тверская, 1, кв. 1"})
check("Оформление при пустой корзине", "ошибка «корзина пуста»", "Корзина пуста" in r.text, "показано сообщение")

other = con.execute("SELECT id FROM orders WHERE status = 'новый' AND client_id <> "
                    "(SELECT id FROM users WHERE login = 'client1')").fetchone()[0]
r = cc.post("/order/%d/cancel" % other, data={"csrf_token": tc})
check("Отмена ЧУЖОГО заказа (подмена номера)", "ошибка 403", r.status_code == 403, "код %d" % r.status_code)
r = cc.post("/order/%d/cancel" % oid, data={"csrf_token": tc})
check("Отмена своего нового заказа", "статус «отменён», товар вернулся на склад",
      r.status_code == 302 and stock(1) == before, "остаток снова %d" % stock(1))

# ---------- Поиск и фильтры ----------
r = cc.get("/?q=шампунь")
part = r.text[r.text.find('id="catalog"'):r.text.find('id="cart"')]     # только блок каталога
check("Поиск по слову «шампунь»", "найден шампунь, нет туши", "Шампунь для объёма" in part and "Тушь" not in part,
      "найден 1 товар")
r = cc.get("/?category=3&max_price=10000")
check("Фильтр: «Парфюмерия», цена до 10 000", "только парфюм дешевле 10 000",
      "Vetiver" in r.text and "La Vie Est Belle" not in r.text, "найден 1 товар")
r = cc.get("/?brand=8&in_stock=1")
check("Фильтр: бренд Kérastase, только в наличии", "2 товара бренда", "Nutritive" in r.text and "Elixir" in r.text,
      "найдено 2 товара")

# ---------- SQL-инъекции и XSS ----------
r = login(app.test_client(), "' OR 1=1 --", "' OR '1'='1")
check("SQL-инъекция в логине: ' OR 1=1 --", "вход не выполнен", r.status_code == 401, "код 401")
r = cc.get("/?q=' OR 1=1 --")
check("SQL-инъекция в поиске", "ничего не найдено, ошибки нет", r.status_code == 200 and "Ничего не найдено" in r.text,
      "код 200, «Ничего не найдено»")
cm = app.test_client()
login(cm, "manager1", "Manager2026")
tm = token_from(cm.get("/").text)
cm.post("/manager/product/add", data={"csrf_token": tm, "name": "<script>alert(1)</script>", "brand_id": "1",
                                      "category_id": "1", "price": "100", "stock": "1"})
r = cm.get("/?q=script")
check("XSS: товар «<script>alert(1)</script>»", "выводится как текст", "&lt;script&gt;" in r.text and
      "<script>alert" not in r.text, "экранировано: &lt;script&gt;")

# ---------- Менеджер ----------
r = cm.post("/manager/product/add", data={"csrf_token": tm, "name": "Крем", "brand_id": "1", "category_id": "1",
                                          "price": "0", "stock": "-1"})
check("Товар с ценой 0 и остатком -1", "ошибки цены и остатка", "Цена" in r.text and "Остаток" in r.text,
      "показаны 2 ошибки")
r = cm.post("/manager/product/add", data={"csrf_token": tm, "name": "Бальзам для губ", "brand_id": "7",
                                          "category_id": "2", "price": "350", "stock": "40", "volume": "4 г"})
check("Добавление корректного товара", "товар добавлен", "product_added" in r.headers.get("Location", ""), "302")
r = cm.post("/manager/product/add", data={"csrf_token": tm, "name": "Бальзам для губ", "brand_id": "7",
                                          "category_id": "2", "price": "350", "stock": "40"})
check("Повтор товара того же бренда", "ошибка «уже есть»", "уже есть" in r.text, "показано сообщение")
r = cm.post("/manager/product/1/delete", data={"csrf_token": tm})
check("Удаление товара, который есть в заказах", "отказ", "product_used" in r.headers.get("Location", ""),
      "сообщение «есть в заказах»")
new_order = con.execute("SELECT id FROM orders WHERE status = 'новый'").fetchone()[0]
r = cm.post("/manager/order/%d/status" % new_order, data={"csrf_token": tm, "status": "выдан"})
check("Недопустимый переход «новый» → «выдан»", "ошибка 400", r.status_code == 400, "код %d" % r.status_code)
r = cm.post("/manager/order/%d/status" % new_order, data={"csrf_token": tm, "status": "собирается"})
check("Переход «новый» → «собирается»", "статус изменён", r.status_code == 302 and
      con.execute("SELECT status FROM orders WHERE id = ?", (new_order,)).fetchone()[0] == "собирается", "код 302")
r = cm.get("/?status=выдан")
shown = set(re.findall(r'class="status">([^<]+)', r.text))
check("Фильтр заказов по статусу «выдан»", "только выданные", shown == {"выдан"}, "показаны статусы: " + ", ".join(shown))

# ---------- Администратор ----------
r = ca.post("/admin/user/add", data={"csrf_token": ta, "login": "weak", "password": "12345", "role": "client",
                                     "full_name": "Тест", "phone": "+7 900 111-22-33"})
check("Пользователь со слабым паролем 12345", "ошибка сложности пароля", "Пароль: не меньше 8" in r.text,
      "показано сообщение")
r = ca.post("/admin/user/add", data={"csrf_token": ta, "login": "admin", "password": "Admin2026x", "role": "client",
                                     "full_name": "Тест", "phone": "+7 900 111-22-33"})
check("Пользователь с занятым логином", "ошибка «логин уже есть»", "уже есть" in r.text, "показано сообщение")
r = ca.post("/admin/user/add", data={"csrf_token": ta, "login": "newbuyer", "password": "Newbuyer1", "role": "client",
                                     "full_name": "Новый покупатель", "phone": "+7 900 111-22-33"})
row = con.execute("SELECT password_hash, phone_enc FROM users WHERE login = 'newbuyer'").fetchone()
check("Пароль и телефон в БД не в открытом виде", "хеш pbkdf2 и шифротекст",
      row is not None and row[0].startswith("pbkdf2:sha256") and "+7" not in row[1], "pbkdf2:sha256:600000$…")
r = ca.get("/admin/report/2.csv")
check("Скачивание отчёта 2 в CSV", "файл CSV", r.status_code == 200 and r.mimetype == "text/csv", "файл получен")
r = ca.get("/nope")
check("Несуществующая страница", "страница 404 без технических деталей",
      r.status_code == 404 and "Traceback" not in r.text, "код 404")

# ---------- Итог ----------
ok = sum(1 for x in results if x[4] == "пройден")
print("№ | Описание | Ожидаемый | Фактический | Статус")
for x in results:
    print(" | ".join(str(v) for v in x))
print("\nВсего: %d, пройдено: %d, не пройдено: %d" % (len(results), ok, len(results) - ok))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_results.json"), "w", encoding="utf-8") as f:
    json.dump({"date": datetime.now().strftime("%d.%m.%Y %H:%M"), "rows": results}, f, ensure_ascii=False, indent=1)
con.close()
init_db.main()   # возвращаем чистую базу
