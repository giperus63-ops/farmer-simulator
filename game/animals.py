import math
import random
import pygame
from . import sprites as spr
from .utils import rnd, clamp


class Chicken:
    def __init__(self, yard, x=None, y=None):
        self.yard = yard
        self.x = x if x is not None else rnd(yard.left + 20, yard.right - 20)
        self.y = y if y is not None else rnd(yard.top + 20, yard.bottom - 14)
        self.tx, self.ty = self.x, self.y
        self.state = "idle"
        self.timer = rnd(0.5, 2)
        self.dir = 1
        self.fed = False
        self.petted = False
        self.happiness = 0.6

    def update(self, dt):
        self.timer -= dt
        if self.state == "walk":
            dx, dy = self.tx - self.x, self.ty - self.y
            d = math.hypot(dx, dy)
            if d < 4 or self.timer <= 0:
                self.state = "idle"; self.timer = rnd(1, 3.2)
            else:
                sp = 42 * dt
                self.x += dx / d * sp; self.y += dy / d * sp
                if abs(dx) > 2:
                    self.dir = 1 if dx > 0 else -1
        elif self.timer <= 0:
            if random.random() < 0.6:
                self.state = "walk"
                self.tx = rnd(self.yard.left + 16, self.yard.right - 16)
                self.ty = rnd(self.yard.top + 16, self.yard.bottom - 10)
                self.timer = rnd(2, 5)
            else:
                self.state = "peck"; self.timer = rnd(0.6, 1.2)
        elif self.state == "peck" and self.timer <= 0:
            self.state = "idle"; self.timer = rnd(0.8, 2)

    def draw(self, surf, ox, oy, t):
        SP = spr.SP
        if self.state == "walk":
            frame = int(t * 6) % 2
        elif self.state == "peck":
            frame = 2
        else:
            frame = 0
        img = SP["chicken"][frame]
        if self.dir < 0:
            img = pygame.transform.flip(img, True, False)
        surf.blit(SP["char_shadow"], (self.x - ox - 15, self.y - oy - 4))
        surf.blit(img, (self.x - ox - 15, self.y - oy - 25))

    def serialize(self):
        return {"x": self.x, "y": self.y, "fed": self.fed, "petted": self.petted, "h": self.happiness}

    @staticmethod
    def load(d, yard):
        c = Chicken(yard, d["x"], d["y"])
        c.fed, c.petted, c.happiness = d["fed"], d["petted"], d["h"]
        return c


class Cat:
    def __init__(self):
        self.home = pygame.Rect(4 * 48, 8 * 48, 8 * 48, 4 * 48)
        self.x, self.y = 8 * 48, 9.5 * 48
        self.tx, self.ty = self.x, self.y
        self.state = "sit"
        self.timer = rnd(2, 5)
        self.dir = 1
        self.pet_cd = 0.0

    def update(self, dt):
        self.pet_cd = max(0, self.pet_cd - dt)
        self.timer -= dt
        if self.state == "walk":
            dx, dy = self.tx - self.x, self.ty - self.y
            d = math.hypot(dx, dy)
            if d < 4 or self.timer <= 0:
                self.state = "sit"; self.timer = rnd(3, 8)
            else:
                sp = 55 * dt
                self.x += dx / d * sp; self.y += dy / d * sp
                if abs(dx) > 2:
                    self.dir = 1 if dx > 0 else -1
        elif self.timer <= 0:
            self.state = "walk"
            self.tx = rnd(self.home.left, self.home.right)
            self.ty = rnd(self.home.top, self.home.bottom)
            self.timer = rnd(2, 5)

    def draw(self, surf, ox, oy, t):
        SP = spr.SP
        frame = 2 if self.state == "sit" else int(t * 7) % 2
        img = SP["cat"][frame]
        if self.dir < 0:
            img = pygame.transform.flip(img, True, False)
        surf.blit(SP["char_shadow"], (self.x - ox - 15, self.y - oy - 4))
        surf.blit(img, (self.x - ox - 19, self.y - oy - 23))


class Keeper:
    def __init__(self):
        self.x, self.y = 31.5 * 48, 6.05 * 48
        self.blink = 0.0

    def update(self, dt):
        self.blink += dt
        if self.blink > 3.4:
            self.blink = 0.0

    def draw(self, surf, ox, oy, t):
        frame = 1 if self.blink > 3.15 else 0
        img = spr.SP["keeper"][frame]
        surf.blit(img, (self.x - ox - 20, self.y - oy - 60 + math.sin(t * 1.6) * 1.2))