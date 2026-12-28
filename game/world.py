import math
import random
import pygame
from . import config as C
from . import sprites as spr
from .crops import Crop, CROPS

T = C.TILE
SOLID_OBJS = {"tree", "fence", "house", "block", "stall", "coop", "bin", "board", "trough", "lamp"}
FIELD = pygame.Rect(12, 9, 16, 12)          # x, y, w, h в тайлах
YARD = pygame.Rect(28 * T, 27 * T, 11 * T, 4 * T)
HOUSE_ANCHOR = (4, 4)
DOOR_PX = (6.5 * T, 7.3 * T)
SPAWN_PX = (6.5 * T, 8.0 * T)


class Tile:
    __slots__ = ("terrain", "variant", "tilled", "watered", "obj", "debris", "crop", "flower")

    def __init__(self, rng):
        self.terrain = "grass"
        self.variant = rng.randint(0, 2)
        self.tilled = False
        self.watered = False
        self.obj = None
        self.debris = None
        self.crop = None
        self.flower = -1


class World:
    def __init__(self):
        self.tiles = []
        self.interactables = []
        self.lamps = []
        self.build()

    def build(self):
        rng = random.Random(7)
        self.tiles = [[Tile(rng) for _ in range(C.MAP_W)] for _ in range(C.MAP_H)]
        self.interactables = []
        self.lamps = []
        g = self.tiles

        def set_obj(x, y, o): g[y][x].obj = o

        # внешнее кольцо деревьев и забор
        for x in range(C.MAP_W):
            set_obj(x, 0, "tree"); set_obj(x, C.MAP_H - 1, "tree")
        for y in range(C.MAP_H):
            set_obj(0, y, "tree"); set_obj(C.MAP_W - 1, y, "tree")
        for x in range(2, 42):
            if g[2][x].obj is None: set_obj(x, 2, "fence")
            if g[31][x].obj is None: set_obj(x, 31, "fence")
        for y in range(2, 32):
            if g[y][2].obj is None: set_obj(2, y, "fence")
            if g[y][41].obj is None: set_obj(41, y, "fence")

        # дорожки
        def path(x, y):
            if 0 <= x < C.MAP_W and 0 <= y < C.MAP_H and g[y][x].obj is None:
                g[y][x].terrain = "path"
        for x in range(5, 35): path(x, 7)
        for y in range(7, 25): path(22, y)
        for x in range(22, 35): path(x, 24)
        for y in range(7, 22): path(10, y)
        for p in ((33, 25), (34, 25)): path(*p)

        # пруд
        for y in range(20, 30):
            for x in range(3, 15):
                d = ((x + 0.5 - 8.5) / 4.3) ** 2 + ((y + 0.5 - 24.5) / 2.9) ** 2
                if d < 1:
                    g[y][x].terrain = "water"; g[y][x].obj = None
                elif d < 1.45 and g[y][x].obj is None:
                    g[y][x].terrain = "sand"

        # дом 4×3
        for y in range(4, 7):
            for x in range(4, 8):
                set_obj(x, y, "house" if (x, y) == HOUSE_ANCHOR else "block")
        # прилавок 3×2, доска, ящик
        for y in range(4, 6):
            for x in range(30, 33):
                set_obj(x, y, "stall" if (x, y) == (30, 4) else "block")
        set_obj(34, 5, "board")
        set_obj(9, 6, "bin")
        # курятник 3×2 и двор
        for y in range(22, 24):
            for x in range(30, 33):
                set_obj(x, y, "coop" if (x, y) == (30, 22) else "block")
        for x in range(27, 40):
            if x not in (33, 34) and g[26][x].obj is None:
                set_obj(x, 26, "fence")
        for y in range(26, 31):
            if g[y][27].obj is None: set_obj(27, y, "fence")
            if g[y][39].obj is None: set_obj(39, y, "fence")
        set_obj(29, 28, "trough"); set_obj(30, 28, "block")
        # фонари
        for p in ((8, 6), (29, 6)):
            set_obj(*p, "lamp")
            self.lamps.append(((p[0] + 0.5) * T, (p[1] + 0.35) * T))
        # внутренние деревья
        for p in ((12, 5), (18, 4), (25, 6), (38, 9), (3, 14), (36, 14),
                  (14, 26), (19, 28), (24, 30), (39, 20), (3, 29), (11, 30)):
            if g[p[1]][p[0]].obj is None and g[p[1]][p[0]].terrain == "grass":
                set_obj(*p, "tree")
        # стартовые грядки и мусор
        for y in range(10, 12):
            for x in range(14, 17):
                g[y][x].tilled = True
        for kind, pts in (("weed", [(13, 12), (18, 10), (22, 14), (25, 11), (15, 18), (24, 19), (20, 16)]),
                          ("stone", [(17, 13), (26, 17), (12, 15)]),
                          ("branch", [(21, 10), (16, 15), (27, 12)])):
            for x, y in pts:
                g[y][x].debris = kind
        # цветы
        n = 0
        while n < 26:
            x, y = rng.randint(3, 40), rng.randint(3, 30)
            t = g[y][x]
            if t.terrain == "grass" and t.obj is None and not t.tilled and t.debris is None \
                    and not FIELD.collidepoint(x, y) and t.flower < 0:
                t.flower = rng.randint(0, 2); n += 1

        self.interactables = [
            {"type": "door", "x": DOOR_PX[0], "y": DOOR_PX[1], "r": 1.7 * T, "label": "Дом · лечь спать"},
            {"type": "bin", "x": 9.5 * T, "y": 6.6 * T, "r": 1.7 * T, "label": "Ящик продажи"},
            {"type": "shop", "x": 31.5 * T, "y": 6.3 * T, "r": 1.9 * T, "label": "Магазин"},
            {"type": "board", "x": 34.5 * T, "y": 5.7 * T, "r": 1.7 * T, "label": "Доска заказов"},
            {"type": "trough", "x": 30.0 * T, "y": 28.6 * T, "r": 1.8 * T, "label": "Кормушка"},
        ]

    def add_field_lamp(self):
        if self.tiles[8][12].obj is None:
            self.tiles[8][12].obj = "lamp"
            self.lamps.append((12.5 * T, 8.35 * T))

    def at(self, tx, ty):
        if 0 <= tx < C.MAP_W and 0 <= ty < C.MAP_H:
            return self.tiles[ty][tx]
        return None

    def solid_tile(self, tx, ty):
        t = self.at(tx, ty)
        if t is None:
            return True
        return t.terrain == "water" or (t.obj in SOLID_OBJS)

    def rect_solid(self, r):
        x0, x1 = int(r.left // T), int((r.right - 1) // T)
        y0, y1 = int(r.top // T), int((r.bottom - 1) // T)
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                if self.solid_tile(tx, ty):
                    return True
        return False

    def tillable(self, tx, ty):
        t = self.at(tx, ty)
        return (t is not None and t.terrain == "grass" and t.obj is None
                and t.debris is None and t.crop is None and t.flower < 0
                and 3 <= tx <= 40 and 3 <= ty <= 30)

    # --- утро нового дня ---
    def morning(self, season, weather, rng):
        rain = weather in ("rain", "storm")
        grown = withered = 0
        for row in self.tiles:
            for t in row:
                if t.crop and not t.crop.withered:
                    if season not in t.crop.d.seasons:
                        t.crop.withered = True
                        withered += 1
                    elif t.watered:
                        was = t.crop.mature
                        t.crop.progress = min(t.crop.progress + 1, t.crop.d.grow)
                        if not was and t.crop.mature:
                            grown += 1
                t.watered = rain and t.tilled
        # новый мусор на поле
        spots = [(x, y) for y in range(FIELD.top, FIELD.bottom)
                 for x in range(FIELD.left, FIELD.right)
                 if self.tillable(x, y) and not self.tiles[y][x].tilled]
        rng.shuffle(spots)
        existing = sum(1 for row in self.tiles for t in row if t.debris)
        n = 0
        for kind, cnt in (("weed", rng.randint(2, 5)), ("stone", rng.randint(0, 2)), ("branch", rng.randint(0, 2))):
            for _ in range(cnt):
                if spots and existing + n < 26:
                    x, y = spots.pop()
                    self.tiles[y][x].debris = kind
                    n += 1
        return {"grown": grown, "withered": withered, "rain": rain}

    # --- отрисовка ---
    def draw_ground(self, surf, ox, oy, season, t):
        SP = spr.SP
        x0, x1 = max(0, int(ox // T)), min(C.MAP_W - 1, int((ox + C.W) // T) + 1)
        y0, y1 = max(0, int(oy // T)), min(C.MAP_H - 1, int((oy + C.H) // T) + 1)
        wf = int(t / 0.8) % 2
        winter = season == 3
        water = SP["water_w"][wf] if winter else SP["water"][wf]
        for ty in range(y0, y1 + 1):
            sy = ty * T - oy
            for tx in range(x0, x1 + 1):
                tile = self.tiles[ty][tx]
                sx = tx * T - ox
                if tile.terrain == "grass":
                    surf.blit(SP["grass"][season][tile.variant], (sx, sy))
                elif tile.terrain == "path":
                    surf.blit(SP["path"][1 if winter else 0], (sx, sy))
                elif tile.terrain == "sand":
                    surf.blit(SP["sand"][1 if winter else 0], (sx, sy))
                    if not winter and (tx * 7 + ty * 13) % 4 == 0 and self._near_water(tx, ty):
                        surf.blit(SP["reeds"], (sx, sy - 10))
                else:
                    surf.blit(water, (sx, sy))
                if tile.tilled:
                    surf.blit(SP["soil_wet"] if tile.watered else SP["soil"], (sx, sy))
                if tile.flower >= 0 and not winter and not tile.tilled:
                    surf.blit(SP["flower"][tile.flower], (sx, sy))
                if tile.crop:
                    img = SP["withered"] if tile.crop.withered else SP["crop"][(tile.crop.id, tile.crop.stage)]
                    surf.blit(img, (sx, sy + T - img.get_height()))
                if tile.debris:
                    img = SP["debris"][tile.debris]
                    surf.blit(img, (sx, sy + T - img.get_height()))

    def _near_water(self, tx, ty):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            t = self.at(tx + dx, ty + dy)
            if t and t.terrain == "water":
                return True
        return False

    def get_drawables(self, ox, oy, season, t):
        SP = spr.SP
        out = []
        x0, x1 = max(0, int(ox // T) - 2), min(C.MAP_W - 1, int((ox + C.W) // T) + 3)
        y0, y1 = max(0, int(oy // T) - 3), min(C.MAP_H - 1, int((oy + C.H) // T) + 3)
        winter = 1 if season == 3 else 0
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                o = self.tiles[ty][tx].obj
                if o is None or o == "block":
                    continue
                sx, sy = tx * T - ox, ty * T - oy
                if o == "tree":
                    img = SP["tree"][season][self.tiles[ty][tx].variant % 2]
                    sway = math.sin(t * 0.8 + tx * 1.7) * 2
                    bx, by = sx + T / 2 - img.get_width() / 2 + sway, sy + T - img.get_height()
                    base = (ty + 1) * T
                    out.append((base, lambda s, i=img, p=(bx, by): s.blit(i, p)))
                elif o == "fence":
                    img = SP["fence"][winter]
                    out.append(((ty + 1) * T, lambda s, i=img, p=(sx, sy): s.blit(i, p)))
                elif o == "house":
                    img = SP["house"][winter]
                    p = (sx, sy + 3 * T - img.get_height())
                    out.append(((ty + 3) * T, lambda s, i=img, p=p: s.blit(i, p)))
                elif o == "stall":
                    img = SP["stall"]
                    p = (sx, sy + 2 * T - img.get_height())
                    out.append(((ty + 2) * T, lambda s, i=img, p=p: s.blit(i, p)))
                elif o == "coop":
                    img = SP["coop"]
                    p = (sx, sy + 2 * T - img.get_height())
                    out.append(((ty + 2) * T, lambda s, i=img, p=p: s.blit(i, p)))
                elif o in ("bin", "board", "lamp"):
                    img = SP[o]
                    p = (sx + T / 2 - img.get_width() / 2, sy + T - img.get_height())
                    out.append(((ty + 1) * T, lambda s, i=img, p=p: s.blit(i, p)))
                elif o == "trough":
                    img = SP["trough"]
                    p = (sx, sy + T - img.get_height())
                    out.append(((ty + 1) * T, lambda s, i=img, p=p: s.blit(i, p)))
        return out

    # --- сохранение динамики тайлов ---
    def serialize_tiles(self):
        out = []
        for y, row in enumerate(self.tiles):
            for x, t in enumerate(row):
                if t.tilled or t.watered or t.debris or t.crop:
                    out.append([x, y, int(t.tilled), int(t.watered), t.debris,
                                t.crop.serialize() if t.crop else None])
        return out

    def apply_tiles(self, data):
        for x, y, tl, wt, db, cr in data:
            t = self.at(x, y)
            if t:
                t.tilled = bool(tl); t.watered = bool(wt); t.debris = db
                t.crop = Crop.load(cr) if cr else None

    def minimap_base(self, season):
        s = pygame.Surface((C.MAP_W * 3, C.MAP_H * 3))
        grass = [(108, 190, 94), (88, 172, 76), (148, 152, 74), (226, 234, 242)][season]
        for y, row in enumerate(self.tiles):
            for x, t in enumerate(row):
                col = grass
                if t.terrain == "water": col = (70, 140, 205)
                elif t.terrain == "path": col = (198, 170, 118)
                elif t.terrain == "sand": col = (222, 202, 150)
                if t.tilled: col = (122, 86, 58)
                if t.crop and not t.crop.withered: col = (60, 200, 90) if t.crop.mature else (90, 160, 70)
                if t.obj == "tree": col = (50, 110, 56) if season != 3 else (190, 205, 220)
                elif t.obj == "fence": col = (110, 82, 52)
                elif t.obj in ("house", "stall", "coop"): col = (222, 150, 70)
                elif t.obj == "bin": col = (255, 210, 96)
                elif t.obj == "board": col = (244, 232, 206)
                pygame.draw.rect(s, col, (x * 3, y * 3, 3, 3))
        return s