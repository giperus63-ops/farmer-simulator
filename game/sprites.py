"""Вся графика рисуется кодом при старте и кэшируется в словаре SP."""
import math
import random
import pygame
from . import config as C
from . import fonts
from .crops import CROPS

SP = {}
T = C.TILE


def _s(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def _grass(base, tuft, rng, snow=False):
    s = _s(T, T)
    s.fill(base)
    for _ in range(7):
        x, y = rng.randint(3, T - 4), rng.randint(4, T - 3)
        pygame.draw.line(s, tuft, (x, y), (x - 1, y - 4), 1)
        pygame.draw.line(s, tuft, (x + 2, y), (x + 3, y - 3), 1)
    if snow:
        for _ in range(4):
            pygame.draw.circle(s, (255, 255, 255), (rng.randint(4, 44), rng.randint(4, 44)), 2)
    return s


def _water(frame, winter=False):
    s = _s(T, T)
    s.fill((88, 138, 178) if winter else C.C["water"])
    col = (120, 170, 205) if winter else (96, 168, 226)
    for i in range(3):
        y = 8 + i * 16 + frame * 5
        pygame.draw.arc(s, col, (4 + frame * 6, y, 22, 8), 0.2, 2.6, 2)
        pygame.draw.arc(s, col, (26 - frame * 6, y + 7, 18, 7), 0.2, 2.6, 2)
    return s


def _soil(wet):
    s = _s(T, T)
    base = C.C["soil_wet"] if wet else C.C["soil"]
    pygame.draw.rect(s, base, (1, 1, T - 2, T - 2), border_radius=6)
    dark = tuple(max(0, v - 22) for v in base)
    for i in range(3):
        pygame.draw.line(s, dark, (6, 10 + i * 13), (T - 6, 10 + i * 13), 2)
    light = tuple(min(255, v + 16) for v in base)
    pygame.draw.rect(s, light, (1, 1, T - 2, T - 2), 1, border_radius=6)
    return s


def _tree(season, big, rng):
    w, h = (92, 112) if big else (76, 96)
    s = _s(w, h)
    cx = w // 2
    pygame.draw.rect(s, (104, 74, 48), (cx - 6, h - 30, 12, 30), border_radius=3)
    pygame.draw.line(s, (78, 54, 34), (cx - 2, h - 26), (cx - 2, h - 4), 2)
    colors = {0: [(74, 158, 82), (96, 182, 96), (128, 208, 116)],
              1: [(56, 138, 66), (74, 160, 78), (100, 186, 92)],
              2: [(198, 118, 52), (222, 148, 58), (176, 92, 48)],
              3: [(206, 218, 230), (224, 234, 244), (188, 202, 218)]}[season]
    r = w // 2 - 4
    blobs = [(cx, h - 62, r), (cx - r // 2, h - 48, r * 2 // 3), (cx + r // 2, h - 50, r * 2 // 3), (cx, h - 84, r * 2 // 3)]
    for i, (bx, by, br) in enumerate(blobs):
        pygame.draw.circle(s, colors[i % 3], (int(bx), int(by)), int(br))
    pygame.draw.circle(s, colors[2], (cx - r // 3, h - 78), r // 3)
    if season == 3:
        for _ in range(5):
            pygame.draw.line(s, (110, 90, 70), (cx + rng.randint(-14, 14), h - 44),
                             (cx + rng.randint(-22, 22), h - 58), 2)
    return s


def _house(winter):
    w, h = 4 * T, 3 * T + 44
    s = _s(w, h)
    pygame.draw.rect(s, (232, 214, 178), (8, 52, w - 16, h - 52), border_radius=4)
    for x in (8, w // 2 - 3, w - 14):
        pygame.draw.rect(s, (146, 108, 70), (x, 52, 6, h - 52))
    pygame.draw.rect(s, (146, 108, 70), (8, h - 10, w - 16, 6))
    roof = (200, 210, 222) if winter else (178, 84, 58)
    pygame.draw.polygon(s, roof, [(0, 60), (w // 2, 4), (w, 60)])
    pygame.draw.polygon(s, tuple(max(0, v - 30) for v in roof), [(0, 60), (w // 2, 4), (w, 60)], 4)
    if winter:
        pygame.draw.polygon(s, (246, 250, 255), [(10, 54), (w // 2, 8), (w - 10, 54), (w - 24, 54), (w // 2, 16), (24, 54)])
    pygame.draw.rect(s, (120, 84, 52), (w - 52, 14, 18, 34))
    pygame.draw.rect(s, (90, 62, 40), (w - 55, 10, 24, 8))
    # дверь
    pygame.draw.rect(s, (120, 82, 50), (52, h - 62, 36, 62), border_radius=6)
    pygame.draw.rect(s, (86, 58, 36), (52, h - 62, 36, 62), 3, border_radius=6)
    pygame.draw.circle(s, (240, 200, 90), (80, h - 30), 3)
    # окно
    pygame.draw.rect(s, (120, 82, 50), (124, h - 78, 46, 40), border_radius=4)
    pygame.draw.rect(s, (255, 216, 120), (129, h - 73, 36, 30), border_radius=3)
    pygame.draw.line(s, (120, 82, 50), (147, h - 73), (147, h - 43), 3)
    pygame.draw.line(s, (120, 82, 50), (129, h - 58), (165, h - 58), 3)
    return s


def _stall():
    w, h = 3 * T, 2 * T + 26
    s = _s(w, h)
    pygame.draw.rect(s, (150, 110, 70), (6, 44, 8, h - 44))
    pygame.draw.rect(s, (150, 110, 70), (w - 14, 44, 8, h - 44))
    pygame.draw.rect(s, (176, 134, 86), (4, h - 46, w - 8, 46), border_radius=5)
    pygame.draw.rect(s, (120, 86, 54), (4, h - 46, w - 8, 8))
    for i in range(6):
        col = (244, 178, 62) if i % 2 == 0 else (244, 232, 206)
        pygame.draw.rect(s, col, (2 + i * (w - 4) // 6, 6, (w - 4) // 6, 26))
        pygame.draw.circle(s, col, (2 + i * (w - 4) // 6 + (w - 4) // 12, 32), (w - 4) // 12)
    pygame.draw.rect(s, (120, 86, 54), (2, 4, w - 4, 5))
    # ящики с товаром
    for bx, col in ((16, (224, 66, 52)), (58, (238, 130, 44)), (100, (126, 206, 112))):
        pygame.draw.rect(s, (140, 100, 62), (bx, h - 66, 34, 22), border_radius=3)
        for k in range(3):
            pygame.draw.circle(s, col, (bx + 8 + k * 9, h - 58), 4)
    sign = fonts.render("МАГАЗИН", 15, (70, 46, 26), True)
    pygame.draw.rect(s, (244, 232, 206), (w // 2 - 44, 40, 88, 20), border_radius=5)
    s.blit(sign, (w // 2 - sign.get_width() // 2, 42))
    return s


def _coop():
    w, h = 3 * T, 2 * T + 16
    s = _s(w, h)
    pygame.draw.rect(s, (176, 74, 54), (8, 40, w - 16, h - 40), border_radius=4)
    pygame.draw.polygon(s, (120, 52, 40), [(0, 46), (w // 2, 4), (w, 46)])
    pygame.draw.rect(s, (244, 232, 206), (w // 2 - 24, h - 56, 48, 56), border_radius=4)
    pygame.draw.line(s, (176, 74, 54), (w // 2 - 24, h - 56), (w // 2 + 24, h), 4)
    pygame.draw.line(s, (176, 74, 54), (w // 2 + 24, h - 56), (w // 2 - 24, h), 4)
    pygame.draw.circle(s, (255, 216, 120), (w // 2, 30), 9)
    pygame.draw.circle(s, (120, 52, 40), (w // 2, 30), 9, 2)
    pygame.draw.rect(s, (150, 110, 70), (w // 2 - 30, h - 4, 60, 4))
    return s


def _bin():
    s = _s(T, 58)
    pygame.draw.rect(s, (150, 110, 70), (4, 12, 40, 44), border_radius=5)
    pygame.draw.rect(s, (96, 66, 42), (4, 12, 40, 44), 3, border_radius=5)
    pygame.draw.rect(s, (176, 134, 86), (2, 6, 44, 12), border_radius=4)
    pygame.draw.rect(s, (110, 110, 116), (8, 24, 32, 4))
    pygame.draw.rect(s, (110, 110, 116), (8, 42, 32, 4))
    coin = fonts.render("%", 16, (244, 232, 206), True)
    s.blit(coin, (24 - coin.get_width() // 2, 27))
    return s


def _board():
    s = _s(T, 66)
    pygame.draw.rect(s, (120, 86, 54), (20, 30, 8, 36))
    pygame.draw.rect(s, (176, 134, 86), (2, 2, 44, 36), border_radius=4)
    pygame.draw.rect(s, (96, 66, 42), (2, 2, 44, 36), 3, border_radius=4)
    for i, (x, y) in enumerate(((7, 8), (24, 6), (14, 20))):
        pygame.draw.rect(s, (244, 238, 220), (x, y, 16, 12))
        pygame.draw.circle(s, (216, 84, 66), (x + 8, y + 2), 2)
    return s


def _trough():
    s = _s(2 * T, 32)
    pygame.draw.rect(s, (140, 100, 62), (2, 6, 92, 24), border_radius=5)
    pygame.draw.rect(s, (96, 66, 42), (2, 6, 92, 24), 3, border_radius=5)
    pygame.draw.rect(s, (226, 196, 116), (8, 10, 80, 9), border_radius=4)
    for x in range(12, 84, 9):
        pygame.draw.line(s, (188, 152, 78), (x, 11), (x + 3, 17), 1)
    return s


def _lamp():
    s = _s(26, 66)
    pygame.draw.rect(s, (70, 62, 56), (10, 18, 6, 48))
    pygame.draw.rect(s, (70, 62, 56), (4, 62, 18, 4))
    pygame.draw.rect(s, (255, 216, 120), (5, 4, 16, 18), border_radius=4)
    pygame.draw.rect(s, (70, 62, 56), (5, 4, 16, 18), 2, border_radius=4)
    pygame.draw.rect(s, (70, 62, 56), (3, 0, 20, 5), border_radius=2)
    return s


def _fence(snow):
    s = _s(T, T)
    col = (150, 110, 70)
    pygame.draw.rect(s, col, (2, 14, 8, 30), border_radius=2)
    pygame.draw.rect(s, (128, 92, 58), (0, 20, T, 6))
    pygame.draw.rect(s, (128, 92, 58), (0, 33, T, 6))
    pygame.draw.rect(s, (96, 66, 42), (2, 14, 8, 30), 1, border_radius=2)
    if snow:
        pygame.draw.rect(s, (244, 248, 252), (0, 18, T, 3))
        pygame.draw.rect(s, (244, 248, 252), (2, 12, 8, 3))
    return s


def _flower(col):
    s = _s(T, T)
    rng = random.Random(col[0])
    for _ in range(3):
        x, y = rng.randint(8, 40), rng.randint(10, 40)
        pygame.draw.line(s, (70, 130, 60), (x, y + 6), (x, y), 1)
        for a in range(5):
            dx, dy = math.cos(a * 1.256) * 3, math.sin(a * 1.256) * 3
            pygame.draw.circle(s, col, (int(x + dx), int(y + dy)), 2)
        pygame.draw.circle(s, (255, 230, 120), (x, y), 2)
    return s


def _reeds():
    s = _s(T, T)
    for x in (10, 20, 34):
        pygame.draw.line(s, (74, 120, 56), (x, 44), (x - 2, 12), 2)
        pygame.draw.ellipse(s, (120, 86, 50), (x - 5, 8, 6, 14))
    return s


def _leaf(s, x, y, dx, dy, col, w=3):
    pygame.draw.ellipse(s, col, (min(x, x + dx) - 2, min(y, y + dy) - 2, abs(dx) + 4, abs(dy) + 4))


def _crop_surf(cd, stage):
    s = _s(T, 60)
    cx, by = T // 2, 56
    g1, g2 = (86, 156, 70), (116, 196, 96)
    if stage == 0:
        pygame.draw.line(s, g1, (cx, by), (cx, by - 8), 2)
        _leaf(s, cx, by - 8, -6, -4, g2)
        _leaf(s, cx, by - 8, 6, -4, g2)
        return s
    if stage == 1:
        pygame.draw.line(s, g1, (cx, by), (cx, by - 16), 2)
        for dy in (-6, -12):
            _leaf(s, cx, by + dy, -8, -4, g2)
            _leaf(s, cx, by + dy, 8, -4, g1)
        return s
    # общие «куст» стадии 2..4
    bush_r = 10 if stage == 2 else 13
    pygame.draw.line(s, (70, 120, 56), (cx, by), (cx, by - 14), 3)
    pygame.draw.circle(s, g1, (cx - 7, by - 14), bush_r - 3)
    pygame.draw.circle(s, g1, (cx + 7, by - 15), bush_r - 3)
    pygame.draw.circle(s, g2, (cx, by - 20), bush_r - 2)
    id = cd.id
    if id == "carrot":
        for k in (-8, 0, 8):
            pygame.draw.line(s, g2, (cx + k, by - 12), (cx + k + 3, by - 26), 2)
        if stage >= 3:
            n = 3 if stage == 4 else 2
            for k in range(n):
                x = cx - 10 + k * 10
                col = cd.color if stage == 4 else (196, 160, 110)
                pygame.draw.polygon(s, col, [(x - 4, by - 2), (x + 4, by - 2), (x, by + 4)])
    elif id == "potato":
        if stage >= 3:
            n = 3 if stage == 4 else 2
            for k in range(n):
                col = cd.color if stage == 4 else (170, 150, 110)
                pygame.draw.ellipse(s, col, (cx - 14 + k * 10, by - 5, 10, 7))
    elif id == "tomato":
        pygame.draw.line(s, (150, 110, 70), (cx + 10, by), (cx + 10, by - 30), 2)
        if stage >= 3:
            pts = [(cx - 8, by - 16), (cx + 6, by - 22), (cx - 1, by - 28)] if stage == 4 else [(cx - 6, by - 16), (cx + 5, by - 22)]
            for x, y in pts:
                col = cd.color if stage == 4 else (150, 190, 90)
                pygame.draw.circle(s, col, (x, y), 5)
                if stage == 4:
                    pygame.draw.circle(s, (255, 150, 130), (x - 1, y - 2), 1)
    elif id == "strawberry":
        if stage >= 3:
            pts = [(cx - 10, by - 8), (cx + 9, by - 9), (cx - 2, by - 5), (cx + 3, by - 14)] if stage == 4 else [(cx - 8, by - 8), (cx + 7, by - 9)]
            for x, y in pts:
                col = cd.color if stage == 4 else (200, 220, 160)
                pygame.draw.circle(s, col, (x, y), 4)
                pygame.draw.polygon(s, col, [(x - 4, y), (x + 4, y), (x, y + 5)])
                if stage == 4:
                    pygame.draw.circle(s, (255, 230, 180), (x - 1, y), 1)
                    _leaf(s, x, y - 4, 0, -2, g1, 2)
    elif id == "pumpkin":
        pygame.draw.line(s, g1, (cx - 12, by - 6), (cx - 20, by - 12), 2)
        if stage >= 3:
            r = 13 if stage == 4 else 8
            col = cd.color if stage == 4 else (170, 180, 90)
            pygame.draw.ellipse(s, col, (cx - r, by - r - 2, r * 2, r * 2 - 2))
            dark = tuple(max(0, v - 36) for v in col)
            pygame.draw.arc(s, dark, (cx - r + 3, by - r - 2, r * 2 - 6, r * 2 - 2), 1.8, 4.4, 2)
            pygame.draw.rect(s, (90, 120, 60), (cx - 2, by - r - 8, 5, 7), border_radius=2)
    if stage == 4:
        pygame.draw.circle(s, (255, 255, 210), (cx + 12, by - 30), 2)
    return s


def _withered():
    s = _s(T, 60)
    cx, by = T // 2, 56
    for k, bend in ((-6, -8), (0, 3), (6, 9)):
        pygame.draw.lines(s, (140, 110, 70), False, [(cx + k, by), (cx + k, by - 14), (cx + k + bend, by - 10)], 2)
    pygame.draw.circle(s, (120, 94, 60), (cx, by - 6), 5)
    return s


def _debris(kind):
    s = _s(T, 44)
    cx, by = 24, 40
    if kind == "weed":
        for k in range(-3, 4):
            pygame.draw.line(s, (74, 128, 60) if k % 2 else (94, 152, 72), (cx + k * 3, by), (cx + k * 5, by - 22 - abs(k)), 2)
    elif kind == "stone":
        pts = [(cx - 14, by), (cx - 10, by - 14), (cx + 2, by - 18), (cx + 13, by - 10), (cx + 14, by)]
        pygame.draw.polygon(s, (148, 148, 150), pts)
        pygame.draw.polygon(s, (108, 108, 112), pts, 2)
        pygame.draw.line(s, (188, 188, 190), (cx - 6, by - 12), (cx + 2, by - 14), 2)
    else:
        pygame.draw.lines(s, (140, 100, 62), False, [(cx - 16, by - 2), (cx - 2, by - 8), (cx + 16, by - 4)], 4)
        pygame.draw.line(s, (110, 76, 46), (cx - 2, by - 8), (cx + 6, by - 16), 3)
    return s


def _tool(id):
    s = _s(38, 38)
    wood, metal = (150, 110, 70), (176, 180, 188)
    if id == "hoe":
        pygame.draw.line(s, wood, (8, 32), (28, 8), 4)
        pygame.draw.polygon(s, metal, [(26, 4), (34, 10), (28, 16), (22, 10)])
    elif id == "can":
        pygame.draw.rect(s, (110, 150, 190), (8, 14, 18, 16), border_radius=4)
        pygame.draw.line(s, (110, 150, 190), (26, 18), (34, 10), 4)
        pygame.draw.arc(s, (110, 150, 190), (10, 6, 14, 14), 0.4, 2.8, 3)
        pygame.draw.circle(s, (150, 200, 240), (34, 8), 3)
    elif id == "scythe":
        pygame.draw.line(s, wood, (12, 34), (22, 10), 4)
        pygame.draw.arc(s, metal, (6, 2, 28, 22), 0.2, 2.4, 4)
    elif id == "pick":
        pygame.draw.line(s, wood, (10, 32), (26, 10), 4)
        pygame.draw.arc(s, metal, (8, 2, 28, 18), 0.3, 2.8, 5)
    else:  # rod
        pygame.draw.line(s, (170, 120, 70), (6, 34), (32, 6), 3)
        pygame.draw.circle(s, (90, 90, 96), (14, 26), 4)
        pygame.draw.line(s, (220, 220, 220), (32, 6), (32, 18), 1)
        pygame.draw.circle(s, (216, 84, 66), (32, 20), 3)
    return s


def _mini_crop(s, id, cx, cy, r=5):
    col = CROPS[id].color
    if id == "carrot":
        pygame.draw.polygon(s, col, [(cx - r, cy - r), (cx + r, cy - r), (cx, cy + r)])
        pygame.draw.line(s, (116, 196, 96), (cx, cy - r), (cx, cy - r - 4), 2)
    elif id == "pumpkin":
        pygame.draw.ellipse(s, col, (cx - r, cy - r + 1, r * 2, r * 2 - 2))
        pygame.draw.rect(s, (90, 120, 60), (cx - 1, cy - r - 2, 2, 4))
    elif id == "strawberry":
        pygame.draw.circle(s, col, (cx, cy), r - 1)
        pygame.draw.polygon(s, col, [(cx - r + 1, cy), (cx + r - 1, cy), (cx, cy + r)])
    elif id == "potato":
        pygame.draw.ellipse(s, col, (cx - r, cy - r + 2, r * 2, r * 2 - 4))
    else:
        pygame.draw.circle(s, col, (cx, cy), r - 1)
        pygame.draw.circle(s, (116, 196, 96), (cx, cy - r + 1), 2)


def _item_icon(id):
    s = _s(32, 32)
    if id.startswith("seed_"):
        crop = id[5:]
        pygame.draw.rect(s, (244, 232, 206), (5, 3, 22, 27), border_radius=4)
        pygame.draw.rect(s, CROPS[crop].color, (5, 3, 22, 9), border_radius=4)
        pygame.draw.rect(s, (150, 110, 70), (5, 3, 22, 27), 2, border_radius=4)
        _mini_crop(s, crop, 16, 20, 6)
        return s
    if id in CROPS:
        _mini_crop(s, id, 16, 17, 10)
        return s
    if id.startswith("fish_"):
        cols = {"fish_crucian": (150, 170, 195), "fish_perch": (120, 165, 90), "fish_pike": (95, 125, 85)}
        col = cols[id]
        long = id == "fish_pike"
        body = pygame.Rect(3 if long else 6, 11, 24 if long else 18, 10)
        pygame.draw.ellipse(s, col, body)
        pygame.draw.polygon(s, col, [(body.right - 2, 16), (body.right + 5, 10), (body.right + 5, 22)])
        pygame.draw.circle(s, (30, 30, 30), (body.x + 4, 14), 2)
        if id == "fish_perch":
            for k in range(3):
                pygame.draw.line(s, (70, 100, 50), (11 + k * 5, 12), (11 + k * 5, 20), 2)
        return s
    if id == "egg":
        pygame.draw.ellipse(s, (246, 240, 224), (8, 6, 16, 22))
        pygame.draw.ellipse(s, (210, 200, 180), (8, 6, 16, 22), 1)
        pygame.draw.circle(s, (255, 255, 255), (13, 12), 2)
        return s
    if id == "feed":
        pygame.draw.rect(s, (220, 190, 110), (6, 8, 20, 20), border_radius=4)
        pygame.draw.rect(s, (150, 110, 70), (6, 8, 20, 20), 2, border_radius=4)
        pygame.draw.line(s, (150, 110, 70), (10, 8), (22, 8), 3)
        pygame.draw.line(s, (188, 140, 60), (16, 14), (16, 24), 2)
        pygame.draw.line(s, (188, 140, 60), (12, 17), (16, 14), 2)
        pygame.draw.line(s, (188, 140, 60), (20, 17), (16, 14), 2)
        return s
    if id == "wood":
        pygame.draw.rect(s, (150, 110, 70), (4, 12, 24, 10), border_radius=5)
        pygame.draw.ellipse(s, (200, 160, 110), (22, 12, 8, 10))
        pygame.draw.ellipse(s, (120, 86, 54), (24, 14, 4, 6))
        return s
    if id == "stone":
        pygame.draw.polygon(s, (150, 150, 152), [(5, 25), (8, 12), (18, 8), (27, 15), (26, 25)])
        pygame.draw.line(s, (190, 190, 192), (11, 13), (18, 11), 2)
        return s
    pygame.draw.arc(s, (120, 170, 90), (6, 6, 20, 20), 0, 4.5, 3)
    pygame.draw.arc(s, (94, 142, 70), (10, 10, 12, 12), 1, 5.5, 2)
    return s


def _ui_icon(name):
    s = _s(22, 22)
    if name == "coin":
        pygame.draw.circle(s, (244, 178, 62), (11, 11), 9)
        pygame.draw.circle(s, (188, 122, 34), (11, 11), 9, 2)
        pygame.draw.circle(s, (255, 224, 140), (8, 8), 3)
    elif name == "bolt":
        pygame.draw.polygon(s, (255, 214, 90), [(12, 2), (5, 12), (10, 12), (8, 20), (17, 9), (12, 9)])
    elif name == "star":
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = 9 if i % 2 == 0 else 4
            pts.append((11 + math.cos(a) * r, 11 + math.sin(a) * r))
        pygame.draw.polygon(s, (255, 208, 90), pts)
    elif name == "drop":
        pygame.draw.circle(s, (110, 176, 236), (11, 13), 7)
        pygame.draw.polygon(s, (110, 176, 236), [(11, 2), (5, 12), (17, 12)])
        pygame.draw.circle(s, (190, 224, 250), (8, 12), 2)
    elif name == "heart":
        pygame.draw.circle(s, (232, 84, 96), (7, 8), 5)
        pygame.draw.circle(s, (232, 84, 96), (15, 8), 5)
        pygame.draw.polygon(s, (232, 84, 96), [(2, 10), (20, 10), (11, 20)])
    elif name == "leaf":
        pygame.draw.ellipse(s, (116, 196, 96), (3, 5, 16, 12))
        pygame.draw.line(s, (56, 122, 62), (5, 15), (17, 7), 2)
    elif name in ("spk_on", "spk_off"):
        pygame.draw.rect(s, (244, 232, 206), (3, 8, 5, 7))
        pygame.draw.polygon(s, (244, 232, 206), [(8, 8), (14, 3), (14, 19), (8, 14)])
        if name == "spk_on":
            pygame.draw.arc(s, (244, 232, 206), (12, 5, 9, 12), -0.9, 0.9, 2)
        else:
            pygame.draw.line(s, (222, 84, 72), (15, 7), (21, 15), 3)
    elif name == "lock":
        pygame.draw.rect(s, (200, 190, 160), (5, 10, 12, 9), border_radius=2)
        pygame.draw.arc(s, (200, 190, 160), (6, 3, 10, 12), 0, math.pi, 2)
    elif name == "close":
        pygame.draw.line(s, (244, 232, 206), (5, 5), (17, 17), 3)
        pygame.draw.line(s, (244, 232, 206), (17, 5), (5, 17), 3)
    return s


def _weather_icon(kind):
    s = _s(30, 30)
    sun = (255, 208, 90)
    cloud = (226, 232, 240)
    if kind == "sun":
        pygame.draw.circle(s, sun, (15, 15), 8)
        for i in range(8):
            a = i * math.pi / 4
            pygame.draw.line(s, sun, (15 + math.cos(a) * 11, 15 + math.sin(a) * 11),
                             (15 + math.cos(a) * 14, 15 + math.sin(a) * 14), 2)
    elif kind == "moon":
        pygame.draw.circle(s, (230, 234, 250), (15, 15), 9)
        pygame.draw.circle(s, (0, 0, 0, 0), (19, 12), 8)
        pygame.draw.circle(s, (200, 208, 236), (11, 17), 2)
    else:
        if kind in ("sun",):
            pass
        if kind == "cloud":
            pygame.draw.circle(s, cloud, (11, 16), 7)
            pygame.draw.circle(s, cloud, (19, 14), 8)
            pygame.draw.rect(s, cloud, (6, 16, 20, 7), border_radius=3)
        else:
            pygame.draw.circle(s, (188, 198, 212), (11, 12), 6)
            pygame.draw.circle(s, (188, 198, 212), (19, 10), 7)
            pygame.draw.rect(s, (188, 198, 212), (6, 12, 20, 6), border_radius=3)
            if kind == "rain":
                for k in range(3):
                    pygame.draw.line(s, (110, 176, 236), (9 + k * 6, 20), (7 + k * 6, 26), 2)
            elif kind == "storm":
                pygame.draw.polygon(s, sun, [(15, 18), (11, 24), (14, 24), (12, 29), (19, 22), (15, 22)])
            elif kind == "snow":
                for k in range(3):
                    x = 9 + k * 6
                    pygame.draw.line(s, (240, 246, 255), (x - 2, 22), (x + 2, 26), 1)
                    pygame.draw.line(s, (240, 246, 255), (x + 2, 22), (x - 2, 26), 1)
    return s


def _chicken(frame):
    s = _s(30, 28)
    body = (246, 244, 238)
    pygame.draw.ellipse(s, body, (3, 8, 20, 14))
    pygame.draw.ellipse(s, (222, 218, 208), (1, 10, 8, 8))
    hx, hy = (22, 6) if frame != 2 else (25, 14)
    pygame.draw.circle(s, body, (hx, hy), 6)
    pygame.draw.circle(s, (216, 60, 50), (hx - 2, hy - 6), 2)
    pygame.draw.circle(s, (216, 60, 50), (hx + 1, hy - 7), 2)
    pygame.draw.polygon(s, (240, 160, 50), [(hx + 5, hy - 1), (hx + 10, hy + 1), (hx + 5, hy + 3)])
    pygame.draw.circle(s, (30, 30, 30), (hx + 2, hy - 2), 1)
    off = 2 if frame == 1 else 0
    pygame.draw.line(s, (240, 160, 50), (10, 21), (10 - off, 27), 2)
    pygame.draw.line(s, (240, 160, 50), (16, 21), (16 + off, 27), 2)
    return s


def _cat(frame):
    s = _s(38, 26)
    fur, dark = (232, 150, 70), (196, 112, 44)
    if frame == 2:  # сидит
        pygame.draw.ellipse(s, fur, (10, 6, 16, 18))
        pygame.draw.circle(s, fur, (18, 7), 7)
        pygame.draw.polygon(s, fur, [(13, 3), (15, -1 + 2), (17, 3)])
        pygame.draw.polygon(s, fur, [(19, 3), (21, 1), (23, 3)])
        pygame.draw.arc(s, dark, (2, 12, 14, 12), 1.2, 4.2, 3)
        pygame.draw.circle(s, (40, 40, 40), (16, 7), 1)
        pygame.draw.circle(s, (40, 40, 40), (21, 7), 1)
    else:
        pygame.draw.ellipse(s, fur, (6, 8, 22, 12))
        pygame.draw.circle(s, fur, (28, 9), 7)
        pygame.draw.polygon(s, fur, [(24, 4), (25, 0), (28, 4)])
        pygame.draw.polygon(s, fur, [(29, 4), (31, 0), (33, 4)])
        pygame.draw.arc(s, dark, (0, 2 + frame * 2, 14, 14), 1.4, 4.0, 3)
        for k in range(3):
            pygame.draw.arc(s, dark, (9 + k * 5, 8, 6, 10), 3.4, 6.0, 2)
        off = 2 if frame == 1 else 0
        pygame.draw.line(s, fur, (11, 18), (11 - off, 25), 3)
        pygame.draw.line(s, fur, (23, 18), (23 + off, 25), 3)
        pygame.draw.circle(s, (40, 40, 40), (30, 8), 1)
    return s


def _keeper(frame):
    s = _s(40, 64)
    b = frame
    pygame.draw.rect(s, (56, 122, 62), (8, 26 - b, 24, 30), border_radius=6)
    pygame.draw.rect(s, (244, 232, 206), (10, 20 - b, 20, 10), border_radius=4)
    pygame.draw.rect(s, (244, 196, 150), (4, 28 - b, 5, 16), border_radius=2)
    pygame.draw.rect(s, (244, 196, 150), (31, 28 - b, 5, 16), border_radius=2)
    pygame.draw.circle(s, (244, 196, 150), (20, 12 - b), 9)
    pygame.draw.rect(s, (244, 178, 62), (10, 2 - b, 20, 7), border_radius=3)
    pygame.draw.rect(s, (188, 122, 34), (8, 7 - b, 24, 4), border_radius=2)
    if frame == 0:
        pygame.draw.circle(s, (40, 30, 20), (16, 12 - b), 1)
        pygame.draw.circle(s, (40, 30, 20), (24, 12 - b), 1)
    else:
        pygame.draw.line(s, (40, 30, 20), (14, 12 - b), (18, 12 - b), 1)
        pygame.draw.line(s, (40, 30, 20), (22, 12 - b), (26, 12 - b), 1)
    pygame.draw.arc(s, (150, 90, 60), (16, 13 - b, 8, 6), 3.4, 6.0, 1)
    pygame.draw.rect(s, (96, 66, 42), (12, 56, 6, 8))
    pygame.draw.rect(s, (96, 66, 42), (22, 56, 6, 8))
    return s


def make_light(r, strength):
    key = (r, strength)
    if key in SP["lights"]:
        return SP["lights"][key]
    s = _s(r * 2, r * 2)
    for i in range(r, 0, -2):
        v = int(strength * (1 - i / r) ** 1.7)
        pygame.draw.circle(s, (v, v, v, v), (r, r), i)
    SP["lights"][key] = s
    return s


def _glow(r, col, a):
    s = _s(r * 2, r * 2)
    for i in range(r, 0, -2):
        v = int(a * (1 - i / r) ** 2)
        pygame.draw.circle(s, (*col, v), (r, r), i)
    return s


def _cloud(seed, dark=False):
    rng = random.Random(seed)
    s = _s(340, 130)
    col = (30, 40, 36) if dark else (255, 255, 255)
    a = 26 if dark else 46
    tmp = _s(340, 130)
    for _ in range(7):
        x, y = rng.randint(50, 290), rng.randint(40, 90)
        r = rng.randint(28, 52)
        pygame.draw.circle(tmp, (*col, a), (x, y), r)
    s.blit(tmp, (0, 0))
    return s


def init():
    rng = random.Random(11)
    SP.clear()
    grass_cols = [(108, 190, 94), (88, 172, 76), (148, 152, 74), (226, 234, 242)]
    tuft_cols = [(88, 164, 76), (70, 148, 62), (124, 128, 58), (204, 216, 228)]
    SP["grass"] = [[_grass(grass_cols[s], tuft_cols[s], rng, s == 3) for _ in range(3)] for s in range(4)]
    path_n = _s(T, T); path_n.fill((198, 170, 118))
    for _ in range(6):
        pygame.draw.circle(path_n, (176, 148, 100), (rng.randint(5, 43), rng.randint(5, 43)), 2)
    path_w = _s(T, T); path_w.fill((208, 206, 200))
    for _ in range(5):
        pygame.draw.circle(path_w, (188, 186, 182), (rng.randint(5, 43), rng.randint(5, 43)), 2)
    SP["path"] = [path_n, path_w]
    sand = _s(T, T); sand.fill((222, 202, 150))
    for _ in range(5):
        pygame.draw.circle(sand, (204, 182, 130), (rng.randint(5, 43), rng.randint(5, 43)), 2)
    sand_w = _s(T, T); sand_w.fill((216, 220, 226))
    SP["sand"] = [sand, sand_w]
    SP["water"] = [_water(0), _water(1)]
    SP["water_w"] = [_water(0, True), _water(1, True)]
    SP["soil"] = _soil(False)
    SP["soil_wet"] = _soil(True)
    SP["tree"] = [[_tree(s, big, rng) for big in (True, False)] for s in range(4)]
    SP["house"] = [_house(False), _house(True)]
    SP["stall"] = _stall()
    SP["coop"] = _coop()
    SP["bin"] = _bin()
    SP["board"] = _board()
    SP["trough"] = _trough()
    SP["lamp"] = _lamp()
    SP["fence"] = [_fence(False), _fence(True)]
    SP["flower"] = [_flower(c) for c in ((240, 120, 150), (250, 200, 70), (150, 140, 240))]
    SP["reeds"] = _reeds()
    SP["crop"] = {(cd.id, st): _crop_surf(cd, st) for cd in CROPS.values() for st in range(5)}
    SP["withered"] = _withered()
    SP["debris"] = {k: _debris(k) for k in ("weed", "stone", "branch")}
    SP["tool"] = {k: _tool(k) for k in ("hoe", "can", "scythe", "pick", "rod")}
    from .items import ITEMS
    SP["item"] = {id: _item_icon(id) for id in ITEMS}
    SP["ui"] = {n: _ui_icon(n) for n in ("coin", "bolt", "star", "drop", "heart", "leaf", "spk_on", "spk_off", "lock", "close")}
    SP["weather"] = {k: _weather_icon(k) for k in ("sun", "cloud", "rain", "storm", "snow", "moon")}
    SP["chicken"] = [_chicken(i) for i in range(3)]
    SP["cat"] = [_cat(i) for i in range(3)]
    SP["keeper"] = [_keeper(i) for i in range(2)]
    egg = _s(22, 26)
    pygame.draw.ellipse(egg, (248, 242, 226), (3, 3, 16, 21))
    pygame.draw.ellipse(egg, (214, 204, 184), (3, 3, 16, 21), 1)
    pygame.draw.circle(egg, (255, 255, 255), (8, 9), 2)
    SP["egg"] = egg
    bob = _s(12, 12)
    pygame.draw.circle(bob, (222, 60, 50), (6, 6), 5)
    pygame.draw.rect(bob, (246, 244, 238), (1, 6, 10, 5))
    pygame.draw.circle(bob, (222, 60, 50), (6, 6), 5, 1)
    SP["bobber"] = bob
    SP["lights"] = {}
    SP["glow"] = _glow(64, (255, 190, 90), 42)
    SP["cloud"] = [_cloud(i) for i in range(3)]
    SP["shadow"] = _cloud(9, True)
    sh = _s(30, 10)
    pygame.draw.ellipse(sh, (10, 16, 10, 70), (0, 0, 30, 10))
    SP["char_shadow"] = sh
    vig = _s(C.W, C.H)
    for i, a in ((0, 46), (14, 30), (28, 16)):
        pygame.draw.rect(vig, (200, 40, 40, a), (i, i, C.W - 2 * i, C.H - 2 * i), 16, border_radius=30)
    SP["vignette"] = vig