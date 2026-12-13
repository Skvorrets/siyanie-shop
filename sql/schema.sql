-- АИС «Сияние» — интернет-магазин косметики и парфюмерии
-- Скрипт создания таблиц и ограничений целостности (SQLite)

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS sessions;
DROP TABLE IF EXISTS cart_items;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS brands;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS roles;

-- Роли пользователей (справочник)
CREATE TABLE roles (
    id    INTEGER PRIMARY KEY,
    code  TEXT NOT NULL UNIQUE,          -- admin / client / manager
    name  TEXT NOT NULL                  -- Администратор / Покупатель / Менеджер
);

-- Учётные записи
CREATE TABLE users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    login           TEXT NOT NULL UNIQUE CHECK (length(login) BETWEEN 3 AND 30),
    password_hash   TEXT NOT NULL,       -- PBKDF2-SHA256 + соль, не пароль!
    role_id         INTEGER NOT NULL REFERENCES roles(id),
    full_name       TEXT NOT NULL CHECK (length(full_name) BETWEEN 2 AND 100),
    phone_enc       TEXT NOT NULL,       -- телефон, зашифрованный AES-256-GCM
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    TEXT,                -- до какого времени вход заблокирован
    created_at      TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Категории товаров
CREATE TABLE categories (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE
);

-- Бренды
CREATE TABLE brands (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE,
    country  TEXT NOT NULL
);

-- Товары
CREATE TABLE products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL CHECK (length(name) BETWEEN 2 AND 100),
    brand_id    INTEGER NOT NULL REFERENCES brands(id),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    price       INTEGER NOT NULL CHECK (price > 0),
    stock       INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),   -- остаток на складе
    volume      TEXT NOT NULL DEFAULT '',                        -- например «50 мл»
    description TEXT NOT NULL DEFAULT '',
    UNIQUE (name, brand_id)
);

-- Заказы
CREATE TABLE orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES users(id),
    created_at  TEXT NOT NULL,
    address_enc TEXT NOT NULL,           -- адрес доставки, зашифрованный AES-256-GCM
    status      TEXT NOT NULL DEFAULT 'новый'
                CHECK (status IN ('новый', 'собирается', 'передан в доставку', 'выдан', 'отменён'))
);

-- Состав заказа
CREATE TABLE order_items (
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity   INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 20),
    price      INTEGER NOT NULL CHECK (price > 0),  -- цена на момент заказа
    PRIMARY KEY (order_id, product_id)
);

-- Корзина покупателя
CREATE TABLE cart_items (
    client_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    quantity   INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 20),
    PRIMARY KEY (client_id, product_id)
);

-- Серверные сессии
CREATE TABLE sessions (
    id         TEXT PRIMARY KEY,         -- случайный идентификатор (secrets)
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf_token TEXT NOT NULL,
    last_seen  TEXT NOT NULL
);

CREATE INDEX idx_products_cat ON products(category_id);
CREATE INDEX idx_orders_client ON orders(client_id);
