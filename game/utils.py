import math
import random
import pygame
from . import config as C


def clamp(v, a, b): return a if v < a else b if v > b else v
def lerp(a, b, t): return a + (b - a) * t
def ease_out(t): return 1 - (1 - clamp(t, 0, 1)) ** 3
def ease_io(t):
    t = clamp(t, 0, 1)
    return t * t * (3 - 2 * t)
def rnd(a, b): return random.uniform(a, b)
def irand(a, b): return random.randint(a, b)
def pick(seq): return random.choice(seq)
def dist(x1, y1, x2, y2): return math.hypot(x2 - x1, y2 - y1)


def weighted(pairs, rng=None):
    r = (rng or random).random() * sum(w for _, w in pairs)
    acc = 0
    for item, w in pairs:
        acc += w
        if r <= acc:
            return item
    return pairs[-1][0]


def fmt_money(n): return f"{int(n):,}".replace(",", " ")


def fmt_time(m):
    m = int(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def round_rect(surf, rect, color, r=10, border=None, bw=2):
    rect = pygame.Rect(rect)
    r = min(r, rect.w // 2, rect.h // 2)
    if border:
        pygame.draw.rect(surf, border, rect, border_radius=r)
        inner = rect.inflate(-bw * 2, -bw * 2)
        pygame.draw.rect(surf, color, inner, border_radius=max(1, r - bw))
    else:
        pygame.draw.rect(surf, color, rect, border_radius=r)


def alpha_rect(surf, rect, rgba, r=10, border=None, bw=2):
    """Полупрозрачный скруглённый прямоугольник (draw.* не блендит альфу)."""
    rect = pygame.Rect(rect)
    tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
    round_rect(tmp, tmp.get_rect(), rgba, r, border, bw)
    surf.blit(tmp, rect.topleft)


class Camera:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.max_x = C.MAP_W * C.TILE - C.W
        self.max_y = C.MAP_H * C.TILE - C.H

    def snap(self, px, py):
        self.x = clamp(px - C.W / 2, 0, self.max_x)
        self.y = clamp(py - C.H / 2, 0, self.max_y)

    def update(self, dt, px, py):
        tx = clamp(px - C.W / 2, 0, self.max_x)
        ty = clamp(py - C.H / 2, 0, self.max_y)
        k = min(1.0, 7.5 * dt)
        self.x += (tx - self.x) * k
        self.y += (ty - self.y) * k