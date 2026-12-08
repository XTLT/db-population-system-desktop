"""保存"上次连的是哪个村"。"""
from .._imports import *
from .._consts import *
from .get_last_village import LAST_VILLAGE_FILE


def save_last_village(url, info):
    data = {
        'url': (url or '').strip(),
        'village_code': (info or {}).get('village_code', ''),
        'village_name': (info or {}).get('village_name', ''),
        'town_name': (info or {}).get('town_name', ''),
        'display_name': (info or {}).get('display_name', ''),
    }
    try:
        os.makedirs(os.path.dirname(LAST_VILLAGE_FILE), exist_ok=True)
        with open(LAST_VILLAGE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass