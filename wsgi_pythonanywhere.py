# Содержимое WSGI-файла для PythonAnywhere (вкладка Web -> WSGI configuration file)
# Замените ВАШ_ЛОГИН на свой логин PythonAnywhere.
import sys

path = "/home/ВАШ_ЛОГИН/shop"
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application  # noqa: E402,F401
