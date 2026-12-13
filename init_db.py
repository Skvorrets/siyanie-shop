"""Создание базы данных и заполнение тестовыми данными.
Запуск:  python init_db.py
ВНИМАНИЕ: старая база shop.db будет удалена и создана заново.
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta

from crypto_utils import hash_password, encrypt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "instance", "shop.db")
SCHEMA = os.path.join(BASE_DIR, "sql", "schema.sql")
SEED_OUT = os.path.join(BASE_DIR, "sql", "seed.sql")

ROLES = [(1, "admin", "Администратор"), (2, "client", "Покупатель"), (3, "manager", "Менеджер")]

# логин, пароль, роль, ФИО, телефон
USERS = [
    ("admin",    "Admin2026",   1, "Администратор магазина", "+7 495 100-00-01"),
    ("manager1", "Manager2026", 3, "Ольга Смирнова",         "+7 903 200-00-01"),
    ("manager2", "Manager2026", 3, "Игорь Кузнецов",         "+7 903 200-00-02"),
    ("client1",  "Client2026",  2, "Анна Соколова",          "+7 916 300-00-01"),
    ("client2",  "Client2026",  2, "Мария Попова",           "+7 916 300-00-02"),
    ("client3",  "Client2026",  2, "Елена Лебедева",         "+7 916 300-00-03"),
    ("client4",  "Client2026",  2, "Наталья Козлова",        "+7 916 300-00-04"),
    ("client5",  "Client2026",  2, "Ксения Новикова",        "+7 916 300-00-05"),
    ("client6",  "Client2026",  2, "Татьяна Фёдорова",       "+7 916 300-00-06"),
    ("client7",  "Client2026",  2, "Дмитрий Павлов",         "+7 916 300-00-07"),
    ("client8",  "Client2026",  2, "Светлана Егорова",       "+7 916 300-00-08"),
    ("client9",  "Client2026",  2, "Юлия Орлова",            "+7 916 300-00-09"),
    ("client10", "Client2026",  2, "Виктория Белова",        "+7 916 300-00-10"),
]

CATEGORIES = ["Уход за лицом", "Макияж", "Парфюмерия", "Уход за телом", "Уход за волосами"]

BRANDS = [("La Roche-Posay", "Франция"), ("CeraVe", "США"), ("Vivienne Sabo", "Франция"),
          ("Maybelline", "США"), ("Lancôme", "Франция"), ("Zielinski & Rozen", "Израиль"),
          ("Natura Siberica", "Россия"), ("Kérastase", "Франция"), ("Holika Holika", "Корея"),
          ("Clarins", "Франция")]

# название, бренд (№ с 1), категория (№ с 1), цена, остаток, объём, описание
PRODUCTS = [
    ("Крем для лица увлажняющий Toleriane", 1, 1, 2190, 25, "40 мл", "Для чувствительной кожи"),
    ("Флюид солнцезащитный SPF 50", 1, 1, 2590, 18, "50 мл", "Защита от UVA/UVB"),
    ("Пенка для умывания", 2, 1, 1290, 40, "236 мл", "Мягкое очищение с керамидами"),
    ("Лосьон увлажняющий для тела", 2, 4, 1690, 30, "473 мл", "Для сухой кожи тела"),
    ("Тушь для ресниц Cabaret", 3, 2, 590, 60, "9 мл", "Объём и подкручивание"),
    ("Тональный крем Fit Me", 4, 2, 790, 35, "30 мл", "Матирующий, 12 оттенков"),
    ("Помада Color Sensational", 4, 2, 690, 3, "4,2 г", "Кремовая текстура"),
    ("Парфюмерная вода La Vie Est Belle", 5, 3, 11900, 7, "50 мл", "Цветочный гурманский аромат"),
    ("Сыворотка Advanced Génifique", 5, 1, 9800, 4, "30 мл", "Восстанавливающая сыворотка"),
    ("Парфюм Vetiver & Grapefruit", 6, 3, 8900, 9, "50 мл", "Свежий цитрусовый аромат"),
    ("Скраб для тела «Облепиха»", 7, 4, 450, 50, "370 мл", "Сахарный скраб"),
    ("Шампунь для объёма", 7, 5, 390, 70, "400 мл", "Для тонких волос"),
    ("Маска для волос Nutritive", 8, 5, 4200, 12, "200 мл", "Питание сухих волос"),
    ("Масло для волос Elixir Ultime", 8, 5, 4600, 2, "100 мл", "Блеск и защита"),
    ("Гель алоэ универсальный", 9, 4, 690, 45, "250 мл", "Для лица и тела"),
    ("Тканевая маска с гиалуроном", 9, 1, 150, 100, "1 шт", "Увлажнение за 20 минут"),
    ("Крем для рук", 10, 4, 2300, 15, "100 мл", "Питание и смягчение"),
    ("Тинт для губ", 9, 2, 650, 25, "4 г", "Стойкий цвет"),
    ("Мицеллярная вода", 1, 1, 1450, 33, "400 мл", "Для снятия макияжа"),
    ("Сухое масло для тела", 10, 4, 4500, 6, "100 мл", "С растительными маслами"),
]

ADDRESSES = ["Москва, ул. Тверская, 10, кв. 5", "Москва, пр. Мира, 48, кв. 12",
             "Москва, ул. Арбат, 20, кв. 3", "Москва, Ленинский пр., 6, кв. 40",
             "Москва, ул. Покровка, 17, кв. 8"]
STATUSES = ["новый", "собирается", "передан в доставку", "выдан", "выдан", "выдан", "отменён"]


def main():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA foreign_keys = ON")
    with open(SCHEMA, encoding="utf-8") as f:
        con.executescript(f.read())

    con.executemany("INSERT INTO roles (id, code, name) VALUES (?, ?, ?)", ROLES)
    user_ids = {}
    for login, password, role_id, name, phone in USERS:
        cur = con.execute(
            "INSERT INTO users (login, password_hash, role_id, full_name, phone_enc) VALUES (?, ?, ?, ?, ?)",
            (login, hash_password(password), role_id, name, encrypt(phone)))
        user_ids[login] = cur.lastrowid
    for c in CATEGORIES:
        con.execute("INSERT INTO categories (name) VALUES (?)", (c,))
    con.executemany("INSERT INTO brands (name, country) VALUES (?, ?)", BRANDS)
    con.executemany("INSERT INTO products (name, brand_id, category_id, price, stock, volume, description) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)", PRODUCTS)

    # 30 заказов по 1–3 товара
    random.seed(5)
    clients = [user_ids["client%d" % i] for i in range(1, 11)]
    now = datetime.now()
    for _ in range(30):
        created = now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 10))
        cur = con.execute("INSERT INTO orders (client_id, created_at, address_enc, status) VALUES (?, ?, ?, ?)",
                          (random.choice(clients), created.strftime("%Y-%m-%d %H:%M"),
                           encrypt(random.choice(ADDRESSES)), random.choice(STATUSES)))
        for pid in random.sample(range(1, len(PRODUCTS) + 1), random.randint(1, 3)):
            con.execute("INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                        (cur.lastrowid, pid, random.randint(1, 2), PRODUCTS[pid - 1][3]))
    con.commit()

    with open(SEED_OUT, "w", encoding="utf-8") as f:
        f.write("-- АИС «Сияние»: скрипт заполнения БД тестовыми данными\n")
        f.write("-- Пароли хранятся как хеш PBKDF2, телефоны и адреса — как шифротекст AES-256-GCM\n")
        for line in con.iterdump():
            if line.startswith("INSERT"):
                f.write(line + "\n")
    con.close()
    print("База создана:", DB_PATH)


if __name__ == "__main__":
    main()
