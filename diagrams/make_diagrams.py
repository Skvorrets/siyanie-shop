"""Построение всех диаграмм проекта (Graphviz + matplotlib).
Запуск из папки diagrams:  python make_diagrams.py
Готовые PNG попадают в ../archive_files
"""
import os
import shutil
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT1 = os.path.join("..", "archive_files")
os.makedirs(OUT1, exist_ok=True)
os.makedirs("src", exist_ok=True)

FONT = 'fontname="DejaVu Sans"'
HEAD = ('graph [%s, fontsize=12, bgcolor="white", pad=0.3, dpi=110];\n'
        'node [%s, fontsize=11];\nedge [%s, fontsize=10];\n') % (FONT, FONT, FONT)
P = "#3e3320"   # основной цвет
L = "#f4ecd9"   # светлый


def render(name, body, kind="digraph"):
    src = "%s G {\n%s%s\n}\n" % (kind, HEAD, body)
    path = os.path.join("src", name + ".dot")
    with open(path, "w", encoding="utf-8") as f:
        f.write(src)
    png = os.path.join(OUT1, name + ".png")
    subprocess.run(["dot", "-Tpng", path, "-o", png], check=True)
    print("ok", name)


def cls(name, attrs, ops, stereo=""):
    """HTML-метка класса UML: имя / атрибуты / операции."""
    st = "&laquo;%s&raquo;<br/>" % stereo if stereo else ""
    a = "<br align='left'/>".join(attrs) + "<br align='left'/>"
    o = "<br align='left'/>".join(ops) + "<br align='left'/>" if ops else " "
    return ('<<table border="0" cellborder="1" cellspacing="0" cellpadding="4" bgcolor="white">'
            '<tr><td bgcolor="%s"><b>%s%s</b></td></tr><tr><td align="left">%s</td></tr>'
            '<tr><td align="left">%s</td></tr></table>>' % (L, st, name, a, o))


# 1. Диаграмма вариантов использования
render("01_use_case", """
rankdir=LR;
node [shape=ellipse, style=filled, fillcolor="%s", color="%s"];
A [label="«actor»\\nАдминистратор", shape=box, fillcolor=white];
K [label="«actor»\\nПокупатель", shape=box, fillcolor=white];
M [label="«actor»\\nМенеджер", shape=box, fillcolor=white];
subgraph cluster_s { label="АИС «Сияние»"; style=rounded; color="%s";
  login [label="Войти в систему"];
  users [label="Управлять\\nучётными записями"]; reports [label="Смотреть отчёты"]; csv [label="Скачать отчёт CSV"];
  search [label="Искать товары\\n(поиск, фильтры)"]; cart [label="Работать с корзиной"];
  order [label="Оформить заказ"]; stock [label="Проверить остатки"]; cancel [label="Отменить заказ"];
  history [label="Смотреть свои заказы"];
  products [label="Управлять товарами\\nи остатками"]; status [label="Изменить статус заказа"];
  docs [label="Просмотреть описание\\nи файловый архив"];
}
A -> {login users reports docs} [arrowhead=none];
K -> {login search cart order cancel history docs} [arrowhead=none];
M -> {login products status search docs} [arrowhead=none];
order -> stock [style=dashed, label="«include»", arrowhead=open];
csv -> reports [style=dashed, label="«extend»", arrowhead=open];
""" % (L, P, P))

# 2. Диаграмма классов
render("02_class", """
rankdir=TB; node [shape=plain];
User [label=%s]; Client [label=%s]; Manager [label=%s]; Admin [label=%s];
Product [label=%s]; Brand [label=%s]; Category [label=%s];
Order [label=%s]; OrderItem [label=%s]; CartItem [label=%s]; Crypto [label=%s];
Client -> User [arrowhead=empty]; Manager -> User [arrowhead=empty]; Admin -> User [arrowhead=empty];
Order -> Client [arrowhead=none, headlabel="1", taillabel="0..*"];
OrderItem -> Order [arrowhead=diamond, headlabel="1", taillabel="1..*"];
OrderItem -> Product [arrowhead=none, headlabel="1", taillabel="0..*"];
CartItem -> Client [arrowhead=none, headlabel="1", taillabel="0..*"];
CartItem -> Product [arrowhead=none, headlabel="1", taillabel="0..*"];
Product -> Brand [arrowhead=none, headlabel="1", taillabel="0..*"];
Product -> Category [arrowhead=none, headlabel="1", taillabel="0..*"];
User -> Crypto [style=dashed, arrowhead=open, label="«use»"];
""" % (cls("User", ["- id : int", "- login : str", "- password_hash : str", "- full_name : str",
                    "- phone_enc : str", "- is_active : bool"], ["+ check_password(p) : bool"], "abstract"),
       cls("Client", [" "], ["+ add_to_cart(product, qty)", "+ create_order(address)", "+ cancel(order)"]),
       cls("Manager", [" "], ["+ save_product(...)", "+ set_status(order, status)"]),
       cls("Admin", [" "], ["+ create_user(...)", "+ report(n) : table"]),
       cls("Product", ["- id : int", "- name : str", "- price : int", "- stock : int", "- volume : str"],
           ["+ in_stock() : bool"]),
       cls("Brand", ["- name : str", "- country : str"], []),
       cls("Category", ["- name : str"], []),
       cls("Order", ["- id : int", "- created_at : datetime", "- address_enc : str", "- status : Status"],
           ["+ total() : int", "+ next_statuses() : list"]),
       cls("OrderItem", ["- quantity : int", "- price : int"], []),
       cls("CartItem", ["- quantity : int"], []),
       cls("CryptoUtils", [" "], ["+ hash_password(p)", "+ encrypt(text)", "+ decrypt(token)", "+ new_token()"], "utility")))

# 3. Диаграмма объектов
def obj(title, lines):
    return ('<<table border="0" cellborder="1" cellspacing="0" cellpadding="4">'
            '<tr><td bgcolor="%s"><u>%s</u></td></tr><tr><td align="left">%s<br align="left"/></td></tr></table>>'
            % (L, title, "<br align='left'/>".join(lines)))
render("03_object", """
rankdir=LR; node [shape=plain];
c [label=%s]; o [label=%s]; i1 [label=%s]; i2 [label=%s]; p1 [label=%s]; p2 [label=%s];
c -> o [arrowhead=none]; o -> i1 [arrowhead=none]; o -> i2 [arrowhead=none];
i1 -> p1 [arrowhead=none]; i2 -> p2 [arrowhead=none];
""" % (obj("anna : Client", ["login = \"client1\"", "full_name = \"Анна Соколова\""]),
       obj("o31 : Order", ["created_at = 2026-12-12 18:40", "status = новый"]),
       obj(": OrderItem", ["quantity = 2", "price = 2190"]),
       obj(": OrderItem", ["quantity = 1", "price = 590"]),
       obj("cream : Product", ["name = \"Крем Toleriane\"", "stock = 23"]),
       obj("mascara : Product", ["name = \"Тушь Cabaret\"", "stock = 59"])))

# 4. Диаграмма пакетов
render("04_package", """
node [shape=tab, style=filled, fillcolor="%s", color="%s"];
web [label="web (templates, static)"]; routes [label="routes (app.py)"];
catalog [label="catalog (товары, поиск)"]; orders [label="orders (корзина, заказы)"];
security [label="security (crypto_utils.py)"]; data [label="data (SQLite, schema.sql)"];
web -> routes [style=dashed, label="«import»"];
routes -> {catalog orders security} [style=dashed, label="«import»"];
catalog -> data [style=dashed, label="«access»"]; orders -> data [style=dashed, label="«access»"];
orders -> security [style=dashed, label="«import»"];
""" % (L, P))

# 5. Диаграмма компонентов
render("05_component", """
rankdir=LR; node [shape=component, style=filled, fillcolor="%s", color="%s"];
Browser [label="Браузер\\n(HTML, CSS, main.js)"];
Flask [label="Веб-приложение Flask\\n(app.py)"];
Auth [label="Авторизация\\nи сессии"]; Catalog [label="Каталог\\nи поиск"]; Orders [label="Корзина\\nи заказы"];
Reports [label="Отчёты"]; Files [label="Обработчик файлов\\n/files/<имя>"]; Crypto [label="Криптомодуль\\n(crypto_utils.py)"];
DB [label="СУБД SQLite\\n(shop.db)", shape=cylinder];
Browser -> Flask [label="HTTPS"]; Flask -> {Auth Catalog Orders Reports Files};
Auth -> Crypto; Orders -> Crypto;
{Auth Catalog Orders Reports} -> DB [label="SQL"];
""" % (L, P))

# 6. Диаграмма развёртывания
render("06_deployment", """
rankdir=LR; node [shape=box3d, style=filled, fillcolor="%s", color="%s"];
pc [label="«device»\\nПК / смартфон покупателя\\n\\n«executionEnvironment» Браузер"];
srv [label="«device»\\nСервер PythonAnywhere\\n\\n«executionEnvironment» Python 3 + WSGI\\nартефакты: app.py, templates/, static/"];
db [label="«artifact»\\nshop.db (SQLite)\\ninstance/secret.key"];
pc -> srv [label="HTTPS (TLS 1.2+)", dir=both];
srv -> db [label="файловый доступ"];
""" % (L, P))

# 7. Диаграмма композитной структуры
render("07_composite", """
subgraph cluster_app { label="Веб-приложение «Сияние»"; style=rounded; color="%s";
  node [shape=box, style=filled, fillcolor="%s"];
  r [label="router : Flask"]; s [label="sessions : SessionStore"]; o [label="orders : OrderService"];
  c [label="crypto : CryptoUtils"]; d [label="db : sqlite3.Connection"];
  r -> s [arrowhead=none, label="сессия"]; r -> o [arrowhead=none, label="заказ"];
  o -> d [arrowhead=none, label="транзакция"]; s -> d [arrowhead=none]; o -> c [arrowhead=none, label="шифр адреса"];
}
p1 [shape=square, label="", width=0.2, style=filled, fillcolor="%s"];
x [label="Браузер", shape=box];
x -> p1 [label="порт HTTPS :443", arrowhead=none]; p1 -> r [arrowhead=none];
""" % (P, L, P))

# 8. Диаграмма деятельности (оформление заказа)
render("08_activity", """
node [shape=box, style="rounded,filled", fillcolor="%s", color="%s"];
start [shape=circle, label="", width=0.25, style=filled, fillcolor=black];
s1 [label="Найти товар (поиск, фильтры)"]; s2 [label="Добавить в корзину"];
d0 [shape=diamond, label="Хватает\\nна складе?", style=filled, fillcolor=white];
s3 [label="Открыть корзину,\\nввести адрес доставки"]; s4 [label="Нажать «Оформить заказ»"];
d1 [shape=diamond, label="Данные\\nкорректны?", style=filled, fillcolor=white];
d2 [shape=diamond, label="Остатки\\nдостаточны?", style=filled, fillcolor=white];
e1 [label="Показать ошибку"];
s5 [label="Транзакция: создать заказ,\\nсписать остатки,\\nочистить корзину"];
s6 [label="Показать заказ\\nв «Мои заказы»"];
fin [shape=doublecircle, label="", width=0.2, style=filled, fillcolor=black];
start -> s1 -> s2 -> d0; d0 -> s3 [label="[да]"]; d0 -> e1 [label="[нет]"];
s3 -> s4 -> d1; d1 -> d2 [label="[да]"]; d1 -> e1 [label="[нет]"];
d2 -> s5 [label="[да]"]; d2 -> e1 [label="[нет]"]; e1 -> s1 [label="изменить выбор"];
s5 -> s6 -> fin;
""" % (L, P))

# 9. Диаграмма состояний заказа
render("09_state", """
rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="%s", color="%s"];
st [shape=circle, label="", width=0.25, style=filled, fillcolor=black];
n [label="Новый"]; c [label="Собирается"]; d [label="Передан\\nв доставку"]; v [label="Выдан"];
x [label="Отменён\\nentry / вернуть товар на склад"];
f [shape=doublecircle, label="", width=0.2, style=filled, fillcolor=black];
st -> n [label="покупатель оформил\\n[остатки есть]"];
n -> c [label="менеджер"]; c -> d [label="менеджер"]; d -> v [label="менеджер"];
n -> x [label="покупатель\\nили менеджер"]; c -> x [label="менеджер"];
v -> f; x -> f;
""" % (L, P))

# 11. Диаграмма коммуникации
render("11_communication", """
node [shape=box, style=filled, fillcolor="%s", color="%s"];
k [label=":Покупатель"]; b [label=":Браузер"]; a [label=":Flask app"]; cr [label=":CryptoUtils"]; db [label=":SQLite"];
k -> b [label="1: нажать «Оформить заказ»"];
b -> a [label="2: POST /order/create (csrf_token, адрес)"];
a -> a [label="3: проверить сессию, роль, CSRF, адрес"];
a -> db [label="4: SELECT корзина и остатки\\n6: INSERT orders, order_items\\n7: UPDATE products.stock\\n8: DELETE cart_items"];
a -> cr [label="5: encrypt(адрес)"];
a -> b [label="9: redirect (msg=ordered)"];
""" % (L, P))

# 13. Диаграмма обзора взаимодействия
render("13_interaction_overview", """
node [shape=box, style="rounded,filled", fillcolor="%s", color="%s"];
st [shape=circle, label="", width=0.25, style=filled, fillcolor=black];
i1 [label="ref: Вход в систему\\n(диаграмма последовательности)"];
d [shape=diamond, label="роль?", style=filled, fillcolor=white];
i2 [label="ref: Оформление заказа\\n(диаграмма коммуникации)"]; i3 [label="ref: Обработка заказа\\nи ведение товаров"];
i4 [label="ref: Пользователи и отчёты"]; i5 [label="ref: Выход / тайм-аут"];
f [shape=doublecircle, label="", width=0.2, style=filled, fillcolor=black];
st -> i1 -> d; d -> i2 [label="[покупатель]"]; d -> i3 [label="[менеджер]"]; d -> i4 [label="[админ]"];
i2 -> i5; i3 -> i5; i4 -> i5; i5 -> f;
""" % (L, P))

# 14. BPMN: продажа через интернет-магазин
render("14_bpmn", """
rankdir=LR; newrank=true; node [shape=box, style="rounded,filled", fillcolor="%s", color="%s"];
subgraph cluster_k { label="Покупатель"; style=filled; fillcolor="#fbf8f1";
  ks [shape=circle, label="", width=0.3, style=filled, fillcolor="#c8e6c9"];
  k1 [label="Выбрать товары,\\nположить в корзину"]; k2 [label="Указать адрес,\\nоформить заказ"];
  k3 [label="Получить заказ"]; }
subgraph cluster_s { label="Система «Сияние»"; style=filled; fillcolor="#f7f2e7";
  g1 [shape=diamond, label="X", style=filled, fillcolor=white, width=0.4];
  s1 [label="Проверить остатки"]; s2 [label="Создать заказ,\\nсписать остатки"]; s3 [label="Сообщить:\\nнет в наличии"];
  s4 [label="Вернуть товар\\nна склад"]; }
subgraph cluster_m { label="Менеджер"; style=filled; fillcolor="#fbf8f1";
  m1 [label="Собрать заказ"]; g2 [shape=diamond, label="X", style=filled, fillcolor=white, width=0.4];
  m2 [label="Передать в доставку"]; m3 [label="Отменить заказ"]; m4 [label="Отметить «выдан»"];
  me [shape=circle, label="", width=0.3, style=filled, fillcolor="#ef9a9a", penwidth=3]; }
ks -> k1 -> k2 -> s1 -> g1; g1 -> s2 [label="хватает"]; g1 -> s3 [label="не хватает"]; s3 -> k1;
s2 -> m1 -> g2; g2 -> m2 [label="всё в наличии"]; g2 -> m3 [label="проблема"];
m3 -> s4 -> me; m2 -> k3 -> m4 -> me;
{rank=same; ks; s1; m1}
""" % (L, P))

# 15. DFD (уровень 1)
render("15_dfd", """
rankdir=LR;
node [shape=box, style=filled, fillcolor="white", color="%s"];
K [label="Покупатель"]; M [label="Менеджер"]; A [label="Администратор"];
node [shape=circle, style=filled, fillcolor="%s", width=1.6, fixedsize=true];
p1 [label="1.0\\nАвторизация"]; p2 [label="2.0\\nКаталог\\nи корзина"]; p3 [label="3.0\\nОформление\\nзаказа"];
p4 [label="4.0\\nОбработка\\nзаказов"]; p5 [label="5.0\\nУчёт\\nтоваров"]; p6 [label="6.0\\nОтчёты"];
node [shape=record, style=filled, fillcolor="#fbf8f1", width=1, fixedsize=false];
D1 [label="D1 | Пользователи"]; D2 [label="D2 | Товары"]; D3 [label="D3 | Корзины"];
D4 [label="D4 | Заказы"]; D5 [label="D5 | Сессии"];
K -> p1 [label="логин, пароль"]; M -> p1; A -> p1; D1 -> p1 [label="хеш пароля"]; p1 -> D5;
K -> p2 [label="запрос, фильтры"]; D2 -> p2; p2 -> D3 [label="товар, кол-во"];
K -> p3 [label="адрес"]; D3 -> p3; p3 -> D4 [label="заказ"]; p3 -> D2 [label="списание"];
D4 -> p4; M -> p4 [label="статус"]; p4 -> D4; p4 -> D2 [label="возврат"];
M -> p5 [label="товары, остатки"]; p5 -> D2;
D4 -> p6; D2 -> p6; p6 -> A [label="отчёты, CSV"];
""" % (P, L))

# 16. ER-диаграмма
def ent(name, rows):
    r = "".join('<tr><td align="left">%s</td><td align="left">%s</td></tr>' % (a, b) for a, b in rows)
    return ('<<table border="0" cellborder="1" cellspacing="0" cellpadding="4">'
            '<tr><td colspan="2" bgcolor="%s"><b>%s</b></td></tr>%s</table>>' % (L, name, r))
render("16_er", """
rankdir=LR; node [shape=plain];
roles [label=%s]; users [label=%s]; cats [label=%s]; brands [label=%s]; products [label=%s];
orders [label=%s]; items [label=%s]; cart [label=%s]; sess [label=%s];
users -> roles [arrowhead=teetee, arrowtail=crowodot, dir=both];
products -> brands [arrowhead=teetee, arrowtail=crowodot, dir=both];
products -> cats [arrowhead=teetee, arrowtail=crowodot, dir=both];
orders -> users [arrowhead=teetee, arrowtail=crowodot, dir=both, label="client_id"];
items -> orders [arrowhead=teetee, arrowtail=crow, dir=both];
items -> products [arrowhead=teetee, arrowtail=crowodot, dir=both];
cart -> users [arrowhead=teetee, arrowtail=crowodot, dir=both];
cart -> products [arrowhead=teetee, arrowtail=crowodot, dir=both];
sess -> users [arrowhead=teetee, arrowtail=crowodot, dir=both];
""" % (ent("roles", [("PK", "id"), ("", "code"), ("", "name")]),
       ent("users", [("PK", "id"), ("", "login (UNIQUE)"), ("", "password_hash"), ("FK", "role_id"),
                     ("", "full_name"), ("", "phone_enc"), ("", "is_active"), ("", "failed_attempts"),
                     ("", "locked_until"), ("", "created_at")]),
       ent("categories", [("PK", "id"), ("", "name (UNIQUE)")]),
       ent("brands", [("PK", "id"), ("", "name (UNIQUE)"), ("", "country")]),
       ent("products", [("PK", "id"), ("", "name"), ("FK", "brand_id"), ("FK", "category_id"),
                        ("", "price"), ("", "stock"), ("", "volume"), ("", "description")]),
       ent("orders", [("PK", "id"), ("FK", "client_id"), ("", "created_at"), ("", "address_enc"), ("", "status")]),
       ent("order_items", [("PK, FK", "order_id"), ("PK, FK", "product_id"), ("", "quantity"), ("", "price")]),
       ent("cart_items", [("PK, FK", "client_id"), ("PK, FK", "product_id"), ("", "quantity")]),
       ent("sessions", [("PK", "id"), ("FK", "user_id"), ("", "csrf_token"), ("", "last_seen")])))

# 17. Архитектура (трёхзвенная)
render("17_architecture", """
rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="%s", color="%s", width=2.6];
c [label="Звено 1. Клиент\\n\\nБраузер: HTML5, CSS3, JavaScript\\n(адаптивная вёрстка, проверка форм)"];
s [label="Звено 2. Сервер приложений\\n\\nPython 3 + Flask\\nмаршруты, роли, сессии, CSRF,\\nкорзина, заказы, отчёты,\\nPBKDF2, AES-256-GCM"];
d [label="Звено 3. Данные\\n\\nSQLite (shop.db)\\nпараметризованные запросы,\\nтранзакции", shape=cylinder];
c -> s [label="HTTPS\\nзапрос / HTML", dir=both]; s -> d [label="SQL", dir=both];
""" % (L, P))

# 18. Схема экранных форм и навигации
render("18_screens", """
node [shape=box, style="rounded,filled", fillcolor="%s", color="%s"];
p1 [label="Страница 1. Главная\\nаннотация, цель, роли, функции\\nформа входа"];
err [label="Сообщение об ошибке\\n(неверный логин/пароль,\\nблокировка)", fillcolor="#fde8e6"];
d1 [label="Демо: Администратор\\nпользователи, отчёты, CSV"];
d2 [label="Демо: Покупатель\\nкаталог → корзина → заказы"];
d3 [label="Демо: Менеджер\\nзаказы, товары и остатки"];
p2 [label="Страница 2. Описание системы\\nоглавление с якорями"];
p3 [label="Страница 3. Файловый архив\\nсписок файлов, скачивание"];
p1 -> err [label="ошибка"]; err -> p1;
p1 -> d1 [label="вход: admin"]; p1 -> d2 [label="вход: client"]; p1 -> d3 [label="вход: manager"];
{d1 d2 d3} -> p2 [label="меню"]; {d1 d2 d3} -> p3 [label="меню"];
p2 -> p3 [dir=both]; p2 -> p1 [label="Выход / тайм-аут", style=dashed];
""" % (L, P))


# 10. Диаграмма последовательности (matplotlib)
def sequence():
    fig, ax = plt.subplots(figsize=(11, 7), dpi=110)
    ax.set_xlim(0, 11); ax.set_ylim(0, 10); ax.axis("off")
    names = ["Пользователь", "Браузер", "Flask (app.py)", "crypto_utils", "SQLite"]
    xs = [1, 3.2, 5.6, 7.9, 10]
    for x, n in zip(xs, names):
        ax.add_patch(plt.Rectangle((x - 0.85, 9.2), 1.7, 0.55, fc=L, ec=P))
        ax.text(x, 9.47, n, ha="center", va="center", fontsize=10)
        ax.plot([x, x], [0.3, 9.2], ls="--", color="gray", lw=0.8)
    msgs = [
        (0, 1, "ввод логина и пароля", False), (1, 2, "POST /login (csrf_token)", False),
        (2, 4, "SELECT * FROM users WHERE login = ?", False), (4, 2, "строка пользователя", True),
        (2, 3, "check_password(hash, пароль)", False), (3, 2, "True / False", True),
        (2, 4, "alt [верно]: INSERT sessions (новый id)", False),
        (2, 1, "302 + Set-Cookie sid (HttpOnly, Secure, SameSite)", True),
        (2, 4, "alt [неверно]: UPDATE failed_attempts", False),
        (2, 1, "401 «Неверный логин или пароль»", True), (1, 0, "страница с результатом", True)]
    y = 8.6
    for a, b, text, back in msgs:
        ax.annotate("", xy=(xs[b], y), xytext=(xs[a], y),
                    arrowprops=dict(arrowstyle="->", ls="--" if back else "-", color=P))
        ax.text((xs[a] + xs[b]) / 2, y + 0.12, text, ha="center", fontsize=8.5)
        y -= 0.75
    ax.set_title("Диаграмма последовательности: вход в систему", fontsize=12)
    fig.savefig(os.path.join(OUT1, "10_sequence.png"), bbox_inches="tight")
    print("ok 10_sequence")


# 12. Временная диаграмма (состояние сессии во времени)
def timing():
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=110)
    t = [0, 2, 2, 12, 12, 32, 32, 40]
    s = [0, 0, 1, 1, 2, 2, 0, 0]
    ax.plot(t, s, color=P, lw=2)
    ax.set_yticks([0, 1, 2]); ax.set_yticklabels(["нет сессии", "активна", "бездействие"])
    ax.set_xlabel("время, минуты")
    ax.set_ylim(-0.5, 2.6)
    for x, txt in [(2, "вход"), (12, "последний запрос"), (32, "тайм-аут 20 мин:\nсессия удалена")]:
        ax.axvline(x, color="gray", ls=":", lw=1)
        ax.text(x + 0.3, 2.3, txt, fontsize=9)
    ax.set_title("Временная диаграмма: состояние сессии пользователя")
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    fig.savefig(os.path.join(OUT1, "12_timing.png"), bbox_inches="tight")
    print("ok 12_timing")


sequence()
timing()
