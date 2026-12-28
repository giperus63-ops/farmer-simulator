import math
import random
import pygame
from . import config as C
from . import fonts
from . import sprites as spr
from . import save
from .utils import round_rect, alpha_rect, clamp
from .ui import Button, HelpPanel


class Menu:
    def __init__(self, g):
        self.t = 0.0
        self.confirm = False
        self.help = None
        self.err = ""
        rng = random.Random(4)
        self.clouds = [[rng.uniform(0, C.W), rng.uniform(30, 190), rng.uniform(8, 20), i % 3] for i in range(4)]
        self.wheat = [[x, rng.uniform(0, 6.28), rng.uniform(46, 78)] for x in range(0, C.W + 20, 14)]
        self.pollen = [[rng.uniform(0, C.W), rng.uniform(200, 620), rng.uniform(0, 6.28)] for _ in range(26)]
        self.buttons = []
        self.refresh(g)

    def refresh(self, g):
        d = save.load_game()
        self.save_info = d
        bx, bw, bh = C.W // 2 - 160, 320, 54
        y = 396
        self.buttons = [
            Button((bx, y, bw, bh), "Новая игра", lambda: self._new(g), "primary"),
            Button((bx, y + 66, bw, bh), "Продолжить", lambda: self._continue(g), "ghost", enabled=d is not None),
            Button((bx, y + 132, bw, bh), "Как играть", lambda: self._help(g), "ghost"),
            Button((bx, y + 198, bw, bh), "Выход", g.quit_game, "danger"),
        ]
        self.confirm_buttons = [
            Button((C.W // 2 - 220, C.H // 2 + 30, 200, 46), "Начать заново", lambda: self._start(g), "danger"),
            Button((C.W // 2 + 20, C.H // 2 + 30, 200, 46), "Отмена", lambda: setattr(self, "confirm", False), "ghost"),
        ]

    def _new(self, g):
        g.audio.play("click")
        if save.has_save():
            self.confirm = True
        else:
            self._start(g)

    def _start(self, g):
        self.confirm = False
        g.start_new()

    def _continue(self, g):
        g.audio.play("click")
        if not g.continue_game():
            self.err = "Сохранение повреждено — начните новую игру"

    def _help(self, g):
        g.audio.play("open")
        self.help = HelpPanel(g)

    def handle(self, e, g):
        if self.help:
            if e.type == pygame.KEYDOWN and e.scancode == C.SCAN["ESC"]:
                self.help = None
                g.audio.play("close")
                return
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if self.help.close_rect.collidepoint(e.pos):
                    self.help = None; g.audio.play("close"); return
                for b in self.help.buttons:
                    if b.enabled and b.rect.collidepoint(e.pos):
                        self.help = None; g.audio.play("close"); return
            return
        if e.type == pygame.KEYDOWN and e.scancode == C.SCAN["ESC"] and self.confirm:
            self.confirm = False
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if g.mute_rect.collidepoint(e.pos):
                g.toggle_mute(); return
            btns = self.confirm_buttons if self.confirm else self.buttons
            for b in btns:
                if b.enabled and b.rect.collidepoint(e.pos):
                    b.cb(); return

    def update(self, dt):
        self.t += dt
        for c in self.clouds:
            c[0] += c[2] * dt
            if c[0] > C.W + 200:
                c[0] = -340
        for p in self.pollen:
            p[2] += dt
            p[0] += math.sin(p[2] * 0.7) * 12 * dt + 6 * dt
            p[1] -= 4 * dt
            if p[1] < 160:
                p[1] = 660
            if p[0] > C.W + 10:
                p[0] = -10

    def draw(self, surf, g):
        t = self.t
        # небо мультистоп-градиентом
        for y in range(0, C.H, 4):
            p = y / C.H
            if p < 0.55:
                k = p / 0.55
                col = tuple(int(a + (b - a) * k) for a, b in zip(C.C["sky1"], C.C["sky2"]))
            else:
                k = (p - 0.55) / 0.45
                col = tuple(int(a + (b - a) * k) for a, b in zip(C.C["sky2"], C.C["sky3"]))
            pygame.draw.rect(surf, col, (0, y, C.W, 4))
        # солнце с лучами
        sx, sy = C.W - 200, 130
        for i in range(12):
            a = t * 0.15 + i * math.pi / 6
            pygame.draw.line(surf, (255, 224, 130), (sx + math.cos(a) * 58, sy + math.sin(a) * 58),
                             (sx + math.cos(a) * 84, sy + math.sin(a) * 84), 4)
        pygame.draw.circle(surf, (255, 214, 100), (sx, sy), 48)
        pygame.draw.circle(surf, (255, 236, 160), (sx - 10, sy - 10), 22)
        for c in self.clouds:
            surf.blit(spr.SP["cloud"][c[3]], (c[0], c[1]))
        # холмы-параллакс
        for i, (col, base, amp, sp) in enumerate((((128, 196, 110), 430, 26, 0.10),
                                                  ((96, 172, 88), 480, 34, 0.16),
                                                  ((72, 146, 74), 540, 40, 0.24))):
            pts = [(0, C.H)]
            for x in range(0, C.W + 16, 16):
                y = base + math.sin(x * 0.006 + i * 2 + t * sp) * amp
                pts.append((x, y))
            pts.append((C.W, C.H))
            pygame.draw.polygon(surf, col, pts)
        # деревца на холмах
        for k, (tx, ty, s) in enumerate(((150, 452, 0), (980, 500, 1), (420, 470, 1))):
            img = spr.SP["tree"][0][s]
            sway = math.sin(t * 0.8 + k) * 2
            surf.blit(img, (tx + sway, ty - img.get_height()))
        # пшеница на переднем плане
        for x, ph, h in self.wheat:
            sway = math.sin(t * 1.4 + ph) * 7
            top = (x + sway, C.H - h)
            pygame.draw.line(surf, (196, 160, 60), (x, C.H), top, 3)
            pygame.draw.ellipse(surf, (238, 196, 84), (top[0] - 4, top[1] - 14, 9, 18))
        tmp = pygame.Surface((C.W, C.H), pygame.SRCALPHA)
        for p in self.pollen:
            a = int(120 + 100 * math.sin(p[2] * 2))
            pygame.draw.circle(tmp, (255, 244, 190, max(0, a)), (int(p[0]), int(p[1])), 2)
        surf.blit(tmp, (0, 0))
        # заголовок
        title = "ТИХИЙ ЛУГ"
        tw = fonts.measure(title, 86, True)[0]
        tx = C.W // 2 - tw // 2
        for dx, dy in ((4, 6), (2, 3)):
            fonts.draw(surf, title, 86, (40, 60, 36), (tx + dx, 118 + dy), bold=True)
        fonts.draw(surf, title, 86, C.C["cream"], (tx, 118), bold=True)
        fonts.draw(surf, title, 86, (255, 250, 230), (tx, 116), bold=True)
        # колосья у заголовка
        for side in (-1, 1):
            bx = C.W // 2 + side * (tw // 2 + 46)
            for k in range(5):
                a = -0.5 + k * 0.24
                gx = bx + side * math.cos(a) * 20
                gy = 176 - k * 12
                pygame.draw.ellipse(surf, (238, 196, 84), (gx - 5, gy - 8, 10, 16))
            pygame.draw.line(surf, (196, 160, 60), (bx, 196), (bx + side * 16, 118), 3)
        sub = "уютный симулятор фермы · сезоны · дождь · куры · рыбалка"
        fonts.draw(surf, sub, 18, (52, 74, 44), (C.W // 2, 226), "center", bold=True)
        if self.save_info:
            d = self.save_info
            info = f"Сохранение: день {d['day']} · {d['money']} монет · ур. {d['levels']['level']}"
            fonts.draw(surf, info, 13, (70, 92, 58), (C.W // 2, 372), "center")
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            b.draw(surf, mouse)
        if self.err:
            fonts.draw(surf, self.err, 14, C.C["danger"], (C.W // 2, 668), "center", bold=True)
        fonts.draw(surf, "Python + Pygame · вся графика и звук синтезируются кодом · F5 — сохранение",
                   12, (86, 104, 70), (C.W // 2, C.H - 22), "center")
        if self.confirm:
            alpha_rect(surf, (0, 0, C.W, C.H), (10, 16, 10, 160), 0)
            r = pygame.Rect(C.W // 2 - 260, C.H // 2 - 90, 520, 190)
            round_rect(surf, r, C.C["panel"], 16, border=C.C["wood"], bw=3)
            fonts.draw(surf, "Начать заново?", 22, C.C["cream"], (r.centerx, r.y + 26), "center", bold=True)
            fonts.draw(surf, "Существующее сохранение будет перезаписано.", 14, C.C["cream_dim"], (r.centerx, r.y + 62), "center")
            for b in self.confirm_buttons:
                b.draw(surf, mouse)
        if self.help:
            alpha_rect(surf, (0, 0, C.W, C.H), (10, 16, 10, 160), 0)
            self.help.draw(surf, g)