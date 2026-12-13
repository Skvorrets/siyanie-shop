"""Копирует актуальные файлы проекта в archive_files и собирает shop_source.zip.
Запускать после любых изменений кода:  python build_archive.py
"""
import os
import shutil
import zipfile

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "archive_files")
COPY = ["app.py", "crypto_utils.py", "init_db.py", "archive_list.py", "tests.py", "gen_cert.py",
        "sql/schema.sql", "sql/seed.sql", "sql/reports.sql", "static/style.css", "static/main.js"]
for name in COPY:
    shutil.copy(os.path.join(BASE, name), OUT)

SKIP_DIRS = {"instance", "__pycache__", "backups", "node_modules"}
zpath = os.path.join(OUT, "shop_source.zip")
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(BASE):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f == "shop_source.zip":
                continue
            full = os.path.join(root, f)
            z.write(full, os.path.relpath(full, BASE))
print("Архив обновлён:", zpath)
