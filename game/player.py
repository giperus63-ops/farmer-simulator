import math
import pygame
from . import config as C
from . import sprites as spr
from .utils import clamp, lerp, ease_out

T = C.TILE


class Player:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.facing = (0, 1)
        self.speed = C.SPEED_BASE
        self.energy = float(C.ENERGY_BASE)
        self.energy_max = C.ENERGY_BASE
        self.can = C.CAN_BASE
        self.can_max = C.CAN_BASE
        self.upgrades = set()
        self.phase = 0.0
        self.moving = False
        self.swing_t = 1.0
        self.swing_tool = "hoe"
        self.fishing = None

    def swing(self, tool):
        self.swing_t = 0.0
        self.swing_tool = tool

    def update(self, dt, ix, iy, world):
        if ix or iy:
            self.facing = (int(clamp(ix, -1, 1)), int(clamp(iy, -1, 1))) if (ix or iy) else self.facing
            if ix and iy:
                n = math.hypot(ix, iy); ix, iy = ix / n, iy / n
        tvx, tvy = ix * self.speed, iy * self.speed
        k = min(1.0, 14 * dt)
        self.vx += (tvx - self.vx) * k
        self.vy += (tvy - self.vy) * k
        self.moving = abs(self.vx) + abs(self.vy) > 24
        if self.moving:
            self.phase += dt * 11
        # коллизии по осям (ноги)
        nx = self.x + self.vx * dt
        r = pygame.Rect(int(nx - 12), int(self.y - 9), 24, 12)
        if not world.rect_solid(r):
            self.x = nx
        ny = self.y + self.vy * dt
        r = pygame.Rect(int(self.x - 12), int(ny - 9), 24, 12)
        if not world.rect_solid(r):
            self.y = ny
        self.x = clamp(self.x, T, (C.MAP_W - 1) * T)
        self.y = clamp(self.y, T, (C.MAP_H - 1) * T)
        self.swing_t = min(1.0, self.swing_t + dt / 0.28)

    def draw(self, surf, ox, oy, t, sel_seed=None, rod_angle=None):
        SP = spr.SP
        sx, sy = self.x - ox, self.y - oy
        surf.blit(SP["char_shadow"], (sx - 15, sy - 5))
        bob = abs(math.sin(self.phase)) * 2 if self.moving else math.sin(t * 2) * 0.8
        fx, fy = self.facing
        flip = fx < 0
        leg = math.sin(self.phase) * 4 if self.moving else 0
        skin, shirt, over, straw = (244, 198, 150), (240, 178, 80), (72, 112, 190), (232, 192, 92)
        pygame.draw.rect(surf, (52, 62, 104), (sx - 8 + leg * 0.5, sy - 12, 7, 12), border_radius=2)
        pygame.draw.rect(surf, (52, 62, 104), (sx + 1 - leg * 0.5, sy - 12, 7, 12), border_radius=2)
        by = sy - 30 - bob
        pygame.draw.rect(surf, shirt, (sx - 14, by + 2, 5, 12), border_radius=2)
        pygame.draw.rect(surf, shirt, (sx + 9, by + 2, 5, 12), border_radius=2)
        pygame.draw.circle(surf, skin, (int(sx - 12), int(by + 15)), 3)
        pygame.draw.circle(surf, skin, (int(sx + 12), int(by + 15)), 3)
        pygame.draw.rect(surf, over, (sx - 11, by, 22, 20), border_radius=6)
        pygame.draw.line(surf, (50, 84, 150), (sx - 6, by), (sx - 6, by + 8), 2)
        pygame.draw.line(surf, (50, 84, 150), (sx + 6, by), (sx + 6, by + 8), 2)
        pygame.draw.rect(surf, (94, 136, 214), (sx - 5, by + 8, 10, 7), border_radius=2)
        hy = by - 9
        pygame.draw.circle(surf, skin, (int(sx), int(hy)), 9)
        if fy >= 0:
            if fx == 0:
                pygame.draw.circle(surf, (46, 34, 24), (int(sx - 3), int(hy + 1)), 1)
                pygame.draw.circle(surf, (46, 34, 24), (int(sx + 3), int(hy + 1)), 1)
            else:
                pygame.draw.circle(surf, (46, 34, 24), (int(sx + (4 if not flip else -4)), int(hy + 1)), 1)
        else:
            pygame.draw.arc(surf, (120, 82, 46), (sx - 7, hy - 4, 14, 12), 3.4, 6.0, 3)
        pygame.draw.ellipse(surf, straw, (sx - 14, hy - 8, 28, 8))
        pygame.draw.ellipse(surf, (214, 172, 74), (sx - 9, hy - 15, 18, 12))
        pygame.draw.line(surf, (196, 84, 60), (sx - 9, hy - 6), (sx + 9, hy - 6), 2)
        # инструмент в руке
        if self.fishing and rod_angle is not None:
            icon = SP["tool"]["rod"]
            rot = pygame.transform.rotozoom(icon, -35 if not flip else 35, 1.0)
            surf.blit(rot, rot.get_rect(center=(sx + (12 if not flip else -12), by + 8)))
        elif self.swing_t < 1.0:
            icon = SP["tool"].get(self.swing_tool)
            if icon:
                ang = lerp(-80, 70, ease_out(self.swing_t))
                if flip:
                    ang = -ang
                rot = pygame.transform.rotozoom(icon, ang, 1.0)
                px = sx + (12 if not flip else -12) + fx * 8
                py = by + 8 + fy * 6
                surf.blit(rot, rot.get_rect(center=(px, py)))
        elif sel_seed:
            mini = pygame.transform.scale(SP["item"]["seed_" + sel_seed], (16, 16))
            surf.blit(mini, (sx - (18 if not flip else -2), by + 8))

    def serialize(self):
        return {"x": self.x, "y": self.y, "energy": self.energy, "energy_max": self.energy_max,
                "can": self.can, "can_max": self.can_max, "upgrades": sorted(self.upgrades)}

    def apply(self, d):
        self.x, self.y = d["x"], d["y"]
        self.energy, self.energy_max = d["energy"], d["energy_max"]
        self.can, self.can_max = d["can"], d["can_max"]
        self.upgrades = set(d.get("upgrades", []))