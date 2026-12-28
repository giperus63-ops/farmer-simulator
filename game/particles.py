import math
import random
import pygame
from . import config as C
from . import fonts
from .utils import clamp, rnd


class Particles:
    def __init__(self):
        self.list = []
        self.floats = []
        self.drops = []
        self.flakes = []
        self.shake_mag = 0.0
        self.shake_off = (0, 0)
        self.full = True

    def cap(self): return 520 if self.full else 220

    def emit(self, kind, x, y, n=6, **kw):
        n = n if self.full else max(1, n // 2)
        for _ in range(n):
            if len(self.list) >= self.cap():
                self.list.pop(0)
            p = {"kind": kind, "x": x + rnd(-6, 6), "y": y + rnd(-4, 4),
                 "t": 0.0, "life": kw.get("life", rnd(0.4, 0.8)),
                 "vx": rnd(-40, 40), "vy": rnd(-70, -20),
                 "size": kw.get("size", rnd(2, 4)), "col": kw.get("col")}
            if kind == "dust":
                p["col"] = p["col"] or (150, 116, 80); p["vy"] = rnd(-50, -10)
            elif kind == "splash":
                p["col"] = p["col"] or (140, 195, 240); p["vy"] = rnd(-120, -50); p["life"] = rnd(0.3, 0.55)
            elif kind == "sparkle":
                p["col"] = p["col"] or (255, 232, 140); p["vx"] = rnd(-24, 24); p["vy"] = rnd(-46, -12); p["life"] = rnd(0.5, 0.9)
            elif kind == "heart":
                p["col"] = (236, 96, 110); p["vx"] = rnd(-14, 14); p["vy"] = rnd(-46, -26); p["life"] = rnd(0.7, 1.1)
            elif kind == "leaf":
                p["col"] = p["col"] or (150, 180, 80); p["vx"] = rnd(-30, 10); p["vy"] = rnd(14, 34); p["life"] = rnd(2.4, 4.0)
            elif kind == "petal":
                p["col"] = (244, 168, 190); p["vx"] = rnd(-24, 8); p["vy"] = rnd(12, 26); p["life"] = rnd(2.6, 4.2)
            elif kind == "pop":
                p["col"] = p["col"] or (255, 255, 255); p["vx"] = p["vy"] = 0; p["life"] = 0.4; p["size"] = kw.get("size", 6)
            elif kind == "feather":
                p["col"] = (248, 246, 240); p["vx"] = rnd(-20, 20); p["vy"] = rnd(8, 22); p["life"] = rnd(0.8, 1.4)
            elif kind == "butterfly":
                p["col"] = random.choice([(250, 200, 80), (170, 160, 245), (245, 140, 160)])
                p["vx"] = rnd(-16, 16); p["vy"] = rnd(-12, 4); p["life"] = rnd(5, 8)
            elif kind == "firefly":
                p["col"] = (220, 255, 150); p["vx"] = rnd(-10, 10); p["vy"] = rnd(-8, 8); p["life"] = rnd(3, 5)
            self.list.append(p)

    def text(self, txt, x, y, col=(255, 255, 255)):
        self.floats.append({"txt": txt, "x": x, "y": y, "t": 0.0, "col": col})

    def shake(self, mag):
        self.shake_mag = max(self.shake_mag, mag)

    def update(self, dt):
        for p in self.list:
            p["t"] += dt
            k = p["kind"]
            if k in ("leaf", "petal", "feather"):
                p["x"] += (p["vx"] + math.sin(p["t"] * 3 + p["y"] * 0.05) * 22) * dt
                p["y"] += p["vy"] * dt
            elif k in ("butterfly", "firefly"):
                p["x"] += (p["vx"] + math.sin(p["t"] * 2.2) * 26) * dt
                p["y"] += (p["vy"] + math.cos(p["t"] * 1.7) * 18) * dt
            else:
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                if k in ("dust", "splash"):
                    p["vy"] += 240 * dt
        self.list = [p for p in self.list if p["t"] < p["life"]]
        for f in self.floats:
            f["t"] += dt
            f["y"] -= 34 * dt
        self.floats = [f for f in self.floats if f["t"] < 1.15]
        self.shake_mag = max(0.0, self.shake_mag - 14 * dt)
        if self.shake_mag > 0.1:
            self.shake_off = (rnd(-1, 1) * self.shake_mag, rnd(-1, 1) * self.shake_mag)
        else:
            self.shake_off = (0, 0)

    def draw(self, surf, ox, oy):
        for p in self.list:
            x, y = int(p["x"] - ox), int(p["y"] - oy)
            if not (-20 < x < C.W + 20 and -20 < y < C.H + 20):
                continue
            pr = p["t"] / p["life"]
            a = int(255 * (1 - pr))
            k = p["kind"]
            if k == "sparkle":
                r = p["size"] * (1 + math.sin(p["t"] * 18) * 0.4)
                tmp = pygame.Surface((14, 14), pygame.SRCALPHA)
                pygame.draw.line(tmp, (*p["col"], a), (7, 7 - r), (7, 7 + r), 2)
                pygame.draw.line(tmp, (*p["col"], a), (7 - r, 7), (7 + r, 7), 2)
                surf.blit(tmp, (x - 7, y - 7))
            elif k == "heart":
                tmp = pygame.Surface((14, 12), pygame.SRCALPHA)
                pygame.draw.circle(tmp, (*p["col"], a), (4, 4), 3)
                pygame.draw.circle(tmp, (*p["col"], a), (10, 4), 3)
                pygame.draw.polygon(tmp, (*p["col"], a), [(1, 5), (13, 5), (7, 11)])
                surf.blit(tmp, (x - 7, y - 6))
            elif k == "pop":
                r = int(p["size"] + pr * 22)
                tmp = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(tmp, (*p["col"], a // 2), (r + 2, r + 2), r, 2)
                surf.blit(tmp, (x - r - 2, y - r - 2))
            elif k in ("butterfly",):
                flap = abs(math.sin(p["t"] * 14))
                tmp = pygame.Surface((16, 12), pygame.SRCALPHA)
                w = max(1, int(6 * flap))
                pygame.draw.ellipse(tmp, (*p["col"], a), (8 - w - 2, 2, w, 8))
                pygame.draw.ellipse(tmp, (*p["col"], a), (10, 2, w, 8))
                pygame.draw.line(tmp, (60, 50, 40, a), (8, 2), (8, 10), 1)
                surf.blit(tmp, (x - 8, y - 6))
            elif k == "firefly":
                gl = int(a * (0.4 + 0.6 * abs(math.sin(p["t"] * 3))))
                tmp = pygame.Surface((12, 12), pygame.SRCALPHA)
                pygame.draw.circle(tmp, (*p["col"], gl // 3), (6, 6), 5)
                pygame.draw.circle(tmp, (*p["col"], gl), (6, 6), 2)
                surf.blit(tmp, (x - 6, y - 6))
            else:
                r = max(1, int(p["size"] * (1 - pr * 0.5)))
                tmp = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(tmp, (*p["col"], a), (r + 1, r + 1), r)
                surf.blit(tmp, (x - r - 1, y - r - 1))
        for f in self.floats:
            a = 1 - f["t"] / 1.15
            s = fonts.render(f["txt"], 16, f["col"], True)
            sh = fonts.render(f["txt"], 16, (20, 24, 18), True)
            tmp = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            tmp.blit(sh, (1, 2))
            tmp.blit(s, (0, 0))
            tmp.set_alpha(int(255 * min(1, a * 2)))
            surf.blit(tmp, (int(f["x"] - ox - s.get_width() / 2), int(f["y"] - oy)))

    # --- экранная погода ---
    def weather_update(self, dt, weather):
        if weather in ("rain", "storm"):
            want = 210 if self.full else 110
            while len(self.drops) < want:
                self.drops.append([rnd(0, C.W), rnd(-C.H, 0), rnd(880, 1250), rnd(13, 22)])
            for d in self.drops:
                d[0] -= 130 * dt
                d[1] += d[2] * dt
                if d[1] > C.H:
                    d[0] = rnd(0, C.W + 100); d[1] = rnd(-60, -5); d[2] = rnd(880, 1250)
        else:
            self.drops.clear()
        if weather == "snow":
            want = 140 if self.full else 70
            while len(self.flakes) < want:
                self.flakes.append([rnd(0, C.W), rnd(-C.H, 0), rnd(36, 80), rnd(0, 6.28), rnd(1.5, 3)])
            for f in self.flakes:
                f[3] += dt
                f[0] += math.sin(f[3]) * 24 * dt - 10 * dt
                f[1] += f[2] * dt
                if f[1] > C.H:
                    f[0] = rnd(0, C.W); f[1] = rnd(-40, -5)
        else:
            self.flakes.clear()

    def draw_weather(self, surf):
        if self.drops:
            tmp = pygame.Surface((C.W, C.H), pygame.SRCALPHA)
            for d in self.drops:
                pygame.draw.line(tmp, (170, 200, 245, 110), (d[0], d[1]), (d[0] - 3, d[1] + d[3]), 2)
            surf.blit(tmp, (0, 0))
        if self.flakes:
            tmp = pygame.Surface((C.W, C.H), pygame.SRCALPHA)
            for f in self.flakes:
                pygame.draw.circle(tmp, (245, 250, 255, 190), (int(f[0]), int(f[1])), int(f[4]))
            surf.blit(tmp, (0, 0))