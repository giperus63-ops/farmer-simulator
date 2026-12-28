import os

VERSION = 1
W, H, FPS = 1280, 720, 60
TILE = 48
MAP_W, MAP_H = 44, 34

SEASONS = ["Весна", "Лето", "Осень", "Зима"]
SEASON_DAYS = 10
DAY_START = 6 * 60          # 06:00
DAY_END = 26 * 60           # 02:00 следующего дня — обморок
MIN_PER_SEC = 2.0           # 1 игровая минута = 0.5 реальной секунды

START_MONEY = 300
ENERGY_BASE = 100
CAN_BASE = 20
SPEED_BASE = 215
REACH = 2.6 * TILE

COSTS = {"till": 4, "untill": 1, "water": 2, "refill": 0, "cut": 3,
         "mine": 5, "harvest": 1, "plant": 2, "cast": 4, "clear_withered": 2}

WEATHER_NAMES = {"sun": "Солнечно", "cloud": "Облачно", "rain": "Дождь",
                 "storm": "Гроза", "snow": "Снег"}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE_FILE = os.path.join(BASE_DIR, "savegame.json")

# Физические скан-коды SDL — управление не зависит от раскладки (ЦФЫВ = WASD)
SCAN = {"W": 26, "A": 4, "S": 22, "D": 7, "E": 8, "I": 12, "M": 16, "H": 11,
        "TAB": 43, "SPACE": 44, "ESC": 41, "F5": 62,
        "UP": 82, "DOWN": 81, "LEFT": 80, "RIGHT": 79}

# Палитра долины: зелень лугов, янтарь урожая, дерево, тёплый крем
C = {
    "panel":      (30, 42, 32),
    "panel_head": (44, 60, 44),
    "panel_btn":  (58, 76, 56),
    "panel_dark": (20, 28, 22),
    "cream":      (244, 232, 206),
    "cream_dim":  (196, 186, 160),
    "ink":        (44, 34, 24),
    "ink_soft":   (120, 106, 84),
    "wood":       (150, 110, 70),
    "wood_dark":  (96, 66, 42),
    "leaf":       (116, 196, 96),
    "leaf_dark":  (56, 122, 62),
    "amber":      (244, 178, 62),
    "amber_dark": (188, 122, 34),
    "gold":       (255, 210, 96),
    "red":        (216, 84, 66),
    "blue":       (92, 156, 224),
    "water":      (58, 128, 198),
    "soil":       (122, 86, 58),
    "soil_wet":   (84, 58, 40),
    "success":    (126, 206, 112),
    "warning":    (242, 172, 60),
    "danger":     (222, 84, 72),
    "info":       (126, 184, 232),
    "sky1":       (116, 188, 238),
    "sky2":       (176, 224, 246),
    "sky3":       (248, 236, 190),
}