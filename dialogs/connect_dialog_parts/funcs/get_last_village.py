"""记住"上次连的是哪个村"，连接时用来防止连错村。"""
from .._imports import *
from .._consts import *

LAST_VILLAGE_FILE = os.path.join(APPDATA_DIR, 'last_village.json')


def get_last_village():
    try:
        if os.path.exists(LAST_VILLAGE_FILE):
            with open(LAST_VILLAGE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}