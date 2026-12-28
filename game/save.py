import json
import os
from . import config as C


def save_game(state):
    try:
        tmp = C.SAVE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, C.SAVE_FILE)
        return True
    except Exception:
        return False


def load_game():
    try:
        with open(C.SAVE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        if d.get("v") != C.VERSION:
            return None
        return d
    except Exception:
        return None


def has_save():
    return os.path.exists(C.SAVE_FILE)