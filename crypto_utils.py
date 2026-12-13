"""Криптографические функции АИС «Сияние».

1) Хеширование паролей: PBKDF2-HMAC-SHA256, 600 000 итераций, случайная соль 16 байт.
   Пароль восстановить нельзя — можно только сравнить хеши.
2) Шифрование телефонов и адресов доставки: AES-256 в режиме GCM. Ключ 32 байта (256 бит).
   Телефон и адрес нужно показывать менеджеру и администратору, поэтому их шифруют, а не хешируют.
"""
import base64
import os
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Ключ лежит в папке instance — она не выдаётся через веб и не попадает в git
KEY_FILE = os.path.join(BASE_DIR, "instance", "secret.key")


# ---------- Пароли ----------

def hash_password(password):
    # Результат вида pbkdf2:sha256:600000$соль$хеш
    return generate_password_hash(password, method="pbkdf2:sha256:600000", salt_length=16)


def check_password(password_hash, password):
    return check_password_hash(password_hash, password)


# ---------- Ключ шифрования ----------

def load_key():
    """Берём ключ из переменной окружения SHOP_KEY (64 hex-символа),
    иначе из файла instance/secret.key. Если файла нет — создаём новый ключ."""
    key_hex = os.environ.get("SHOP_KEY")
    if key_hex:
        return bytes.fromhex(key_hex)
    if not os.path.exists(KEY_FILE):
        os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
        with open(KEY_FILE, "w") as f:
            f.write(secrets.token_hex(32))   # 32 байта = 256 бит
    with open(KEY_FILE) as f:
        return bytes.fromhex(f.read().strip())


# ---------- Шифрование AES-256-GCM ----------

def encrypt(text):
    key = load_key()
    nonce = os.urandom(12)                       # новый случайный nonce на каждое шифрование
    data = AESGCM(key).encrypt(nonce, text.encode("utf-8"), None)
    # Храним nonce + шифротекст (с тегом проверки) в одной строке base64
    return base64.b64encode(nonce + data).decode("ascii")


def decrypt(token):
    key = load_key()
    raw = base64.b64decode(token)
    nonce, data = raw[:12], raw[12:]
    return AESGCM(key).decrypt(nonce, data, None).decode("utf-8")


# ---------- Случайные идентификаторы ----------

def new_token():
    # Криптостойкий генератор (модуль secrets), 32 байта
    return secrets.token_urlsafe(32)
