import math
import pygame
from . import config as C
from . import fonts
from . import sprites as spr
from .items import ITEMS, KIND_NAMES, SELLABLE_KINDS
from .crops import CROPS
from .utils import clamp, fmt_money, fmt_time, round_rect, alpha_rect, ease_out

SP = None  # заполняется при первом обращении


def _sp():
    global SP
    if SP is None:
        SP = spr.SP
    return SP


def icon(surf, name, pos, size=None, group="ui"):
    img = _sp()[group][name]
    if size:
        img = pygame.transform.scale(img, (size, size))
    surf.blit(img, pos)
    return img.get_size()


class Button:
    def __init__(self, rect, label, cb, style="primary", enabled=True, small=False, scrolled=False):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.cb = cb
        self.style = style
        self.enabled = enabled
        self.small = small
        self.scrolled = scrolled
        self.base_y = self.rect.y
        self.visible = True

    def draw(self, surf, mouse):
        if not self.visible:
            return
        hov = self.enabled and self.rect.collidepoint(mouse)
        styles = {"primary": (C.C["amber"], C.C["ink"], C.C["amber_dark"]),
                  "ghost": (C.C["panel_btn"], C.C["cream"], C.C["leaf_dark"]),
                  "danger": (C.C["danger"], C.C["cream"], (150, 50, 42)),
                  "success": (C.C["leaf"], C.C["ink"], C.C["leaf_dark"])}
        bg, fg, bd = styles[self.style]
        if not self.enabled:
            bg, fg, bd = (70, 78, 66), (140, 140, 128), (54, 60, 50)
        round_rect(surf, self.rect, bg, 9, border=bd, bw=2)
        if hov:
            alpha_rect(surf, self.rect, (255, 255, 255, 30), 9)
        fonts.draw(surf, self.label, 13 if self.small else 16, fg,
                   self.rect.center, "center", bold=True)


class Slider:
    def __init__(self, rect, get, set, label):
        self.rect = pygame.Rect(rect)
        self.get, self.set, self.label = get, set, label
        self.drag = False

    def hit(self, pos): return self.rect.inflate(0, 16).collidepoint(pos)

    def set_from(self, x):
        self.set(clamp((x - self.rect.x - 10) / (self.rect.w - 20), 0, 1))

    def draw(self, surf):
        fonts.draw(surf, self.label, 14, C.C["cream_dim"], (self.rect.x, self.rect.y - 2))
        tr = pygame.Rect(self.rect.x, self.rect.centery + 6, self.rect.w, 8)
        round_rect(surf, tr, C.C["panel_dark"], 4)
        v = self.get()
        fill = pygame.Rect(tr.x, tr.y, int(tr.w * v), tr.h)
        if fill.w > 4:
            round_rect(surf, fill, C.C["amber"], 4)
        kx = tr.x + int(tr.w * v)
        pygame.draw.circle(surf, C.C["cream"], (kx, tr.centery), 9)
        pygame.draw.circle(surf, C.C["wood_dark"], (kx, tr.centery), 9, 2)
        fonts.draw(surf, f"{int(v * 100)}%", 13, C.C["cream"], (tr.right + 10, tr.y - 3))


class Panel:
    def __init__(self, g, title, w, h, sub=None):
        self.title, self.sub = title, sub
        self.rect = pygame.Rect((C.W - w) // 2, (C.H - h) // 2, w, h)
        self.close_rect = pygame.Rect(self.rect.right - 46, self.rect.y + 14, 30, 30)
        self.buttons, self.sliders = [], []
        self.scroll, self.content_h = 0, 0
        self.drag_scroll = False
        self.refresh(g)

    def refresh(self, g):
        self.buttons, self.sliders = [], []

    def content_rect(self):
        return pygame.Rect(self.rect.x + 22, self.rect.y + 66, self.rect.w - 44, self.rect.h - 88)

    def thumb_rect(self):
        cr = self.content_rect()
        if self.content_h <= cr.h:
            return None
        h = max(34, int(cr.h * cr.h / self.content_h))
        y = cr.y + int((cr.h - h) * self.scroll / max(1, self.content_h - cr.h))
        return pygame.Rect(self.rect.right - 15, y, 7, h)

    def handle(self, e, g):
        if e.type == pygame.KEYDOWN and e.scancode == C.SCAN["ESC"]:
            g.close_panel(); return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.close_rect.collidepoint(e.pos):
                g.close_panel(); return
            for s in self.sliders:
                if s.hit(e.pos):
                    s.drag = True; s.set_from(e.pos[0]); g.audio.play("click"); return
            tb = self.thumb_rect()
            if tb and tb.collidepoint(e.pos):
                self.drag_scroll = True; return
            for b in self.buttons:
                if b.enabled and b.visible and b.rect.collidepoint(e.pos):
                    b.cb(); return
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.drag_scroll = False
            for s in self.sliders:
                s.drag = False
        elif e.type == pygame.MOUSEMOTION:
            for s in self.sliders:
                if s.drag:
                    s.set_from(e.pos[0])
            if self.drag_scroll:
                cr, tb = self.content_rect(), self.thumb_rect()
                if tb:
                    frac = clamp((e.pos[1] - cr.y - tb.h / 2) / max(1, cr.h - tb.h), 0, 1)
                    self.scroll = int(frac * (self.content_h - cr.h))
        elif e.type == pygame.MOUSEWHEEL:
            self.scroll = int(clamp(self.scroll - e.y * 46, 0, max(0, self.content_h - self.content_rect().h)))

    def sync_scroll_buttons(self):
        cr = self.content_rect()
        for b in self.buttons:
            if b.scrolled:
                b.rect.y = b.base_y - self.scroll
                b.visible = cr.top - 4 <= b.rect.y and b.rect.bottom <= cr.bottom + 4

    def draw(self, surf, g):
        mouse = pygame.mouse.get_pos()
        round_rect(surf, self.rect, C.C["panel"], 16, border=C.C["wood"], bw=3)
        round_rect(surf, pygame.Rect(self.rect.x + 4, self.rect.y + 4, self.rect.w - 8, 50), C.C["panel_head"], 12)
        fonts.draw(surf, self.title, 21, C.C["cream"], (self.rect.x + 20, self.rect.y + 13), bold=True)
        if self.sub:
            fonts.draw(surf, self.sub, 12, C.C["cream_dim"], (self.rect.x + 20, self.rect.y + 38))
        hov = self.close_rect.collidepoint(mouse)
        round_rect(surf, self.close_rect, C.C["danger"] if hov else C.C["panel_btn"], 8)
        icon(surf, "close", (self.close_rect.x + 4, self.close_rect.y + 4))
        self.sync_scroll_buttons()
        self.draw_content(surf, g, mouse)
        for b in self.buttons:
            b.draw(surf, mouse)
        for s in self.sliders:
            s.draw(surf)
        tb = self.thumb_rect()
        if tb:
            cr = self.content_rect()
            round_rect(surf, pygame.Rect(self.rect.right - 15, cr.y, 7, cr.h), C.C["panel_dark"], 4)
            round_rect(surf, tb, C.C["amber"] if tb.collidepoint(mouse) or self.drag_scroll else C.C["wood"], 4)

    def draw_content(self, surf, g, mouse):
        pass


def _row(surf, rect, mouse):
    hov = rect.collidepoint(mouse)
    round_rect(surf, rect, C.C["panel_head"] if hov else C.C["panel_dark"], 10)


def _money(surf, x, y, n, size=15, color=None):
    icon(surf, "coin", (x, y - 1), 18)
    fonts.draw(surf, fmt_money(n), size, color or C.C["gold"], (x + 23, y), bold=True)


class BinPanel(Panel):
    def __init__(self, g):
        super().__init__(g, "Ящик продажи", 700, 540, "Урожай, рыба и материалы превращаются в монеты мгновенно")

    def refresh(self, g):
        super().refresh(g)
        rows = g.inv.sellable()
        cr = self.content_rect()
        self.content_h = max(cr.h, len(rows) * 56 + 60)
        y = cr.y
        for id, n in rows:
            it = ITEMS[id]
            self.buttons.append(Button((cr.right - 196, y + 10, 92, 34), "Продать 1",
                                       lambda id=id: g.sell(id, 1), "ghost", small=True, scrolled=True))
            self.buttons.append(Button((cr.right - 98, y + 10, 90, 34), f"Всё ({n})",
                                       lambda id=id, n=n: g.sell(id, n), "primary", small=True, scrolled=True))
            y += 56
        total = sum(ITEMS[id].sell * n for id, n in rows)
        self.sell_all_btn = Button((cr.x, self.rect.bottom - 62, 260, 42),
                                   f"Продать весь урожай · {fmt_money(total)}", g.sell_all, "success", enabled=bool(rows))
        self.buttons.append(self.sell_all_btn)

    def draw_content(self, surf, g, mouse):
        cr = self.content_rect()
        surf.set_clip(cr)
        rows = g.inv.sellable()
        y = cr.y - self.scroll
        for id, n in rows:
            it = ITEMS[id]
            r = pygame.Rect(cr.x, y, cr.w - 20, 50)
            _row(surf, r, mouse)
            icon(surf, id, (r.x + 10, r.y + 9), group="item")
            fonts.draw(surf, it.name, 16, C.C["cream"], (r.x + 52, r.y + 6), bold=True)
            fonts.draw(surf, f"×{n} · по {it.sell} за шт.", 12, C.C["cream_dim"], (r.x + 52, r.y + 28))
            y += 56
        if not rows:
            fonts.draw(surf, "Ящик пуст — соберите урожай, рыбу или яйца!", 16, C.C["cream_dim"],
                       (cr.centerx, cr.y + 90), "center")
        surf.set_clip(None)


UPGRADES = [
    ("can2", "Медная лейка", "Запас воды 20 → 35", 350, 2, None),
    ("can3", "Стальная лейка", "Запас воды 35 → 55", 900, 4, "can2"),
    ("boots", "Быстрые сапоги", "Скорость передвижения +18%", 400, 2, None),
    ("energy1", "Плотный завтрак", "Максимум энергии +30", 500, 3, None),
    ("energy2", "Фермерская закалка", "Максимум энергии ещё +30", 1200, 5, "energy1"),
    ("rod2", "Карбоновая удочка", "Быстрее клёв, чаще редкая рыба", 600, 3, None),
    ("lamp2", "Фонарь у грядок", "Свет над полем ночью", 250, 1, None),
]


class ShopPanel(Panel):
    def __init__(self, g):
        self.tab = "seeds"
        super().__init__(g, "Магазин «У торговца»", 740, 560)

    def refresh(self, g):
        super().refresh(g)
        cr = self.content_rect()
        tx = cr.x
        for key, label in (("seeds", "Семена"), ("upgrades", "Улучшения"), ("animals", "Животные")):
            self.buttons.append(Button((tx, self.rect.y + 62, 130, 34), label,
                                       lambda k=key: self._tab(g, k),
                                       "primary" if self.tab == key else "ghost", small=True))
            tx += 138
        top = cr.y + 44
        y = top
        if self.tab == "seeds":
            for cd in CROPS.values():
                locked = g.levels.level < cd.unlock
                afford = g.money >= cd.seed_price and not locked
                self.buttons.append(Button((cr.right - 206, y + 12, 96, 36), f"1 · {cd.seed_price}",
                                           lambda id=cd.id: g.buy_seed(id, 1), "ghost", afford, True, True))
                self.buttons.append(Button((cr.right - 104, y + 12, 96, 36), f"5 · {cd.seed_price * 5}",
                                           lambda id=cd.id: g.buy_seed(id, 5), "primary",
                                           g.money >= cd.seed_price * 5 and not locked, True, True))
                y += 64
            self.content_h = max(cr.h, y - cr.y + 10)
        elif self.tab == "upgrades":
            for uid, name, desc, price, lvl, req in UPGRADES:
                owned = uid in g.player.upgrades
                ok = (not owned and g.money >= price and g.levels.level >= lvl
                      and (req is None or req in g.player.upgrades))
                label = "Куплено" if owned else f"{fmt_money(price)}"
                self.buttons.append(Button((cr.right - 150, y + 12, 140, 36), label,
                                           lambda id=uid: g.buy_upgrade(id), "primary", ok, True, True))
                y += 62
            self.content_h = max(cr.h, y - cr.y + 10)
        else:
            self.buttons.append(Button((cr.right - 170, y + 14, 160, 38), "Курица · 400",
                                       g.buy_chicken, "primary",
                                       g.money >= 400 and len(g.chickens) < 6, True, True))
            y += 70
            self.buttons.append(Button((cr.right - 170, y + 14, 160, 38), "Корм ×5 · 75",
                                       g.buy_feed, "ghost", g.money >= 75, True, True))
            self.content_h = cr.h

    def _tab(self, g, key):
        self.tab = key
        self.scroll = 0
        g.audio.play("click")
        self.refresh(g)

    def draw_content(self, surf, g, mouse):
        cr = self.content_rect()
        _money(surf, self.rect.right - 190, self.rect.y + 18, g.money, 17)
        clip = pygame.Rect(cr.x, cr.y + 40, cr.w, cr.h - 40)
        surf.set_clip(clip)
        y = cr.y + 44 - self.scroll
        if self.tab == "seeds":
            for cd in CROPS.values():
                r = pygame.Rect(cr.x, y, cr.w - 20, 58)
                _row(surf, r, mouse)
                icon(surf, "seed_" + cd.id, (r.x + 10, r.y + 12), group="item")
                locked = g.levels.level < cd.unlock
                name = cd.name if not locked else cd.name + "  ·  нужен ур. " + str(cd.unlock)
                fonts.draw(surf, name, 16, C.C["cream"] if not locked else C.C["cream_dim"], (r.x + 52, r.y + 7), bold=True)
                seasons = ", ".join(C.SEASONS[s] for s in cd.seasons)
                extra = f" · плодоносит снова за {cd.regrow} дн." if cd.regrow else ""
                fonts.draw(surf, f"{cd.grow} дн. роста · продажа {cd.sell} · сезоны: {seasons}{extra}",
                           12, C.C["cream_dim"], (r.x + 52, r.y + 31))
                if locked:
                    icon(surf, "lock", (r.right - 240, r.y + 18))
                y += 64
        elif self.tab == "upgrades":
            for uid, name, desc, price, lvl, req in UPGRADES:
                r = pygame.Rect(cr.x, y, cr.w - 20, 56)
                _row(surf, r, mouse)
                owned = uid in g.player.upgrades
                fonts.draw(surf, name, 16, C.C["cream"], (r.x + 14, r.y + 6), bold=True)
                sub = desc + (f" · нужен ур. {lvl}" if g.levels.level < lvl else "")
                if req and req not in g.player.upgrades:
                    sub += " · сначала предыдущая ступень"
                fonts.draw(surf, sub, 12, C.C["success"] if owned else C.C["cream_dim"], (r.x + 14, r.y + 30))
                y += 62
        else:
            r = pygame.Rect(cr.x, y, cr.w - 20, 62)
            _row(surf, r, mouse)
            icon(surf, "egg", (r.x + 12, r.y + 14), group="item")
            fonts.draw(surf, f"Курица  ·  у вас {len(g.chickens)}/6", 16, C.C["cream"], (r.x + 54, r.y + 8), bold=True)
            fonts.draw(surf, "Сытая курица несёт яйцо каждое утро. Погладьте — шанс на второе!", 12, C.C["cream_dim"], (r.x + 54, r.y + 33))
            y += 70
            r = pygame.Rect(cr.x, y, cr.w - 20, 62)
            _row(surf, r, mouse)
            icon(surf, "feed", (r.x + 12, r.y + 14), group="item")
            fonts.draw(surf, f"Корм для кур  ·  в запасе {g.inv.count('feed')}", 16, C.C["cream"], (r.x + 54, r.y + 8), bold=True)
            fonts.draw(surf, "Насыпьте в кормушку во дворе (клавиша E). 1 корм = 1 курица.", 12, C.C["cream_dim"], (r.x + 54, r.y + 33))
        surf.set_clip(None)


class OrdersPanel(Panel):
    def __init__(self, g):
        super().__init__(g, "Доска заказов", 680, 540, "Жители долины платят щедрее ящика продажи")

    def refresh(self, g):
        super().refresh(g)
        cr = self.content_rect()
        y = cr.y
        for i, o in enumerate(g.orders.list):
            have = g.inv.count(o["item"])
            self.buttons.append(Button((cr.right - 150, y + 72, 140, 38), "Сдать заказ",
                                       lambda i=i: g.deliver(i), "success", have >= o["qty"], True, True))
            y += 128
        self.content_h = max(cr.h, y - cr.y)

    def draw_content(self, surf, g, mouse):
        cr = self.content_rect()
        surf.set_clip(cr)
        y = cr.y - self.scroll
        for o in g.orders.list:
            it = ITEMS[o["item"]]
            have = g.inv.count(o["item"])
            r = pygame.Rect(cr.x, y, cr.w, 118)
            _row(surf, r, mouse)
            icon(surf, o["item"], (r.x + 14, r.y + 14), 40, "item")
            fonts.draw(surf, f"{it.name} × {o['qty']}", 18, C.C["cream"], (r.x + 66, r.y + 12), bold=True)
            fonts.draw(surf, f"У вас: {have}/{o['qty']}", 13,
                       C.C["success"] if have >= o["qty"] else C.C["cream_dim"], (r.x + 66, r.y + 40))
            _money(surf, r.x + 66, r.y + 64, o["reward"], 16)
            fonts.draw(surf, f"Осталось дней: {o['days']}", 13,
                       C.C["warning"] if o["days"] <= 1 else C.C["cream_dim"], (r.x + 66, r.y + 90))
            bar = pygame.Rect(r.right - 150, r.y + 22, 140, 8)
            round_rect(surf, bar, C.C["panel_dark"], 4)
            fw = int(bar.w * clamp(have / o["qty"], 0, 1))
            if fw > 4:
                round_rect(surf, pygame.Rect(bar.x, bar.y, fw, bar.h), C.C["leaf"], 4)
            y += 128
        surf.set_clip(None)


class InventoryPanel(Panel):
    def __init__(self, g):
        self.sel = None
        super().__init__(g, "Рюкзак", 780, 540, "Клик — выбрать предмет. Семена можно взять в руку, еду — съесть")

    def refresh(self, g):
        super().refresh(g)
        items = g.inv.items_sorted()
        if self.sel not in g.inv.d:
            self.sel = items[0][0] if items else None
        cr = self.content_rect()
        rows = (len(items) + 5) // 6
        self.content_h = max(cr.h, rows * 62)
        self._detail_buttons(g)

    def _detail_buttons(self, g):
        self.buttons = [b for b in self.buttons if not getattr(b, "_detail", False)]
        if not self.sel:
            return
        it = ITEMS[self.sel]
        dx = self.rect.x + 430
        by = self.rect.bottom - 118
        if it.energy and g.inv.count(self.sel) > 0:
            b = Button((dx, by, 150, 40), f"Съесть (+{it.energy})", lambda: g.eat(self.sel), "success")
            b._detail = True
            self.buttons.append(b)
        if it.kind == "seed":
            b = Button((dx + 160, by, 150, 40), "Взять в руку", lambda: g.take_seed(self.sel), "primary")
            b._detail = True
            self.buttons.append(b)

    def handle(self, e, g):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            cr = self.content_rect()
            grid = pygame.Rect(cr.x, cr.y, 390, cr.h)
            if grid.collidepoint(e.pos):
                items = g.inv.items_sorted()
                cx, cy = e.pos[0] - grid.x, e.pos[1] - grid.y + self.scroll
                col, row = cx // 62, cy // 62
                idx = row * 6 + col
                if col < 6 and 0 <= idx < len(items):
                    self.sel = items[idx][0]
                    g.audio.play("click")
                    self._detail_buttons(g)
                    return
        super().handle(e, g)

    def draw_content(self, surf, g, mouse):
        cr = self.content_rect()
        grid = pygame.Rect(cr.x, cr.y, 390, cr.h)
        surf.set_clip(grid)
        items = g.inv.items_sorted()
        for i, (id, n) in enumerate(items):
            x = grid.x + (i % 6) * 62
            y = grid.y + (i // 6) * 62 - self.scroll
            r = pygame.Rect(x, y, 56, 56)
            sel = id == self.sel
            round_rect(surf, r, C.C["panel_head"] if sel else C.C["panel_dark"], 9,
                       border=C.C["amber"] if sel else C.C["panel_btn"], bw=2)
            icon(surf, id, (x + 12, y + 8), group="item")
            fonts.draw(surf, str(n), 13, C.C["cream"], (x + 50, y + 50), "bottomright", bold=True, shadow=True)
        if not items:
            fonts.draw(surf, "Рюкзак пуст", 16, C.C["cream_dim"], (grid.centerx, grid.y + 80), "center")
        surf.set_clip(None)
        # деталь
        dx = self.rect.x + 430
        dr = pygame.Rect(dx - 10, cr.y, self.rect.right - dx - 14, cr.h - 60)
        round_rect(surf, dr, C.C["panel_dark"], 12)
        if self.sel:
            it = ITEMS[self.sel]
            icon(surf, self.sel, (dx + 8, cr.y + 14), 48, "item")
            fonts.draw(surf, it.name, 18, C.C["cream"], (dx + 68, cr.y + 16), bold=True)
            fonts.draw(surf, KIND_NAMES[it.kind] + f" · ×{g.inv.count(self.sel)}", 13, C.C["cream_dim"], (dx + 68, cr.y + 42))
            words = it.desc.split()
            line, yy = "", cr.y + 84
            for w in words:
                if fonts.measure(line + " " + w, 13)[0] > dr.w - 30:
                    fonts.draw(surf, line, 13, C.C["cream_dim"], (dx + 8, yy)); yy += 19; line = w
                else:
                    line = (line + " " + w).strip()
            fonts.draw(surf, line, 13, C.C["cream_dim"], (dx + 8, yy))
            _money(surf, dx + 8, cr.y + 150, it.sell, 15)
            fonts.draw(surf, "цена продажи", 12, C.C["cream_dim"], (dx + 70, cr.y + 151))
            if it.energy:
                icon(surf, "bolt", (dx + 8, cr.y + 178))
                fonts.draw(surf, f"+{it.energy} энергии, если съесть", 13, C.C["cream_dim"], (dx + 34, cr.y + 181))


class SleepPanel(Panel):
    def __init__(self, g):
        super().__init__(g, "Завершить день?", 520, 330)

    def refresh(self, g):
        super().refresh(g)
        cr = self.content_rect()
        self.buttons.append(Button((cr.x, self.rect.bottom - 70, 230, 44), "Спать до утра",
                                   lambda: g.end_day(False), "primary"))
        self.buttons.append(Button((cr.right - 230, self.rect.bottom - 70, 230, 44), "Ещё поработаю",
                                   g.close_panel, "ghost"))

    def draw_content(self, surf, g, mouse):
        cr = self.content_rect()
        crops = [t for row in g.world.tiles for t in row if t.crop and not t.crop.withered]
        wet = sum(1 for t in crops if t.watered or g.time.weather in ("rain", "storm"))
        fonts.draw(surf, f"Полито культур: {wet} из {len(crops)}", 16, C.C["cream"], (cr.x, cr.y + 8))
        fonts.draw(surf, "Энергия восстановится полностью, грядки прогресс сохранят.", 13, C.C["cream_dim"], (cr.x, cr.y + 38))
        if wet < len(crops):
            fonts.draw(surf, "Неполитые культуры сегодня не подрастут!", 14, C.C["warning"], (cr.x, cr.y + 66), bold=True)
        if g.time.dos == C.SEASON_DAYS:
            nxt = C.SEASONS[(g.time.season + 1) % 4]
            fonts.draw(surf, f"Завтра {nxt}: культуры не своего сезона завянут.", 14, C.C["warning"], (cr.x, cr.y + 92), bold=True)


HELP_LINES = [
    ("WASD / стрелки", "передвижение (работает и в русской раскладке)"),
    ("ЛКМ (удерживать)", "использовать инструмент на подсвеченном тайле"),
    ("E / ПКМ", "взаимодействие: двери, ящик, магазин, кормушка, животные"),
    ("1–0 / колесо мыши", "выбор инструмента и семян в хотбаре"),
    ("Пробел", "действие перед собой / подсечка рыбы"),
    ("Tab или I", "рюкзак (еда, семена, продажа через ящик)"),
    ("F5", "быстрое сохранение (автосохранение — каждое утро)"),
    ("M", "звук вкл/выкл"),
    ("Esc", "пауза и настройки"),
]


class HelpPanel(Panel):
    def __init__(self, g):
        super().__init__(g, "Как играть", 680, 560, "Цель: развить ферму, выполнять заказы и пережить все сезоны")

    def refresh(self, g):
        super().refresh(g)
        self.buttons.append(Button((self.rect.centerx - 100, self.rect.bottom - 64, 200, 42), "Понятно!",
                                   g.close_panel, "primary"))

    def draw_content(self, surf, g, mouse):
        cr = self.content_rect()
        y = cr.y
        for key, desc in HELP_LINES:
            kw = fonts.measure(key, 14, True)[0] + 20
            alpha_rect(surf, pygame.Rect(cr.x, y, kw, 26), (*C.C["amber"], 255), 7)
            fonts.draw(surf, key, 14, C.C["ink"], (cr.x + 10, y + 4), bold=True)
            fonts.draw(surf, desc, 14, C.C["cream"], (cr.x + kw + 12, y + 4))
            y += 34
        y += 8
        tips = ["Цикл: мотыга → семена → лейка → сон → урожай → ящик продажи.",
                "Дождь поливает грядки сам. Лейка пополняется в пруду (ЛКМ по воде).",
                "Удочка: забросьте в пруд, ждите «!» и подсеките ЛКМ/пробелом.",
                "Куры: корм из магазина в кормушку, утром яйца во дворе. Гладьте кота!"]
        for t in tips:
            fonts.draw(surf, "• " + t, 13, C.C["leaf"], (cr.x, y)); y += 24


class PausePanel(Panel):
    def __init__(self, g):
        super().__init__(g, "Пауза", 620, 600, "Ферма подождёт — время остановлено")

    def refresh(self, g):
        super().refresh(g)
        cr = self.content_rect()
        self.sliders.append(Slider((cr.x, cr.y + 16, cr.w - 90, 20),
                                   lambda: g.audio.master,
                                   lambda v: setattr(g.audio, "master", v), "Громкость"))
        y = cr.y + 66
        self.buttons.append(Button((cr.x, y, 270, 38),
                                   f"Тряска экрана: {'вкл' if g.settings['shake'] else 'выкл'}",
                                   lambda: self._toggle(g, "shake"), "ghost", small=True))
        self.buttons.append(Button((cr.x + 286, y, 270, 38),
                                   f"Частицы: {'полные' if g.settings['particles'] else 'мало'}",
                                   lambda: self._toggle(g, "particles"), "ghost", small=True))
        by = self.rect.bottom - 166
        self.buttons.append(Button((cr.x, by, 270, 44), "Продолжить", g.close_panel, "primary"))
        self.buttons.append(Button((cr.x + 286, by, 270, 44), "Сохранить (F5)", g.quicksave, "ghost"))
        self.buttons.append(Button((cr.x, by + 54, 176, 44), "Как играть", lambda: g.open_panel("help"), "ghost"))
        self.buttons.append(Button((cr.x + 190, by + 54, 176, 44), "В меню", g.to_menu, "ghost"))
        self.buttons.append(Button((cr.x + 380, by + 54, 176, 44), "Выйти", g.quit_game, "danger"))

    def _toggle(self, g, key):
        g.settings[key] = not g.settings[key]
        g.particles.full = g.settings["particles"]
        g.audio.play("click")
        self.refresh(g)

    def draw_content(self, surf, g, mouse):
        cr = self.content_rect()
        y = cr.y + 122
        fonts.draw(surf, "Статистика фермы", 16, C.C["amber"], (cr.x, y), bold=True)
        y += 30
        s = g.stats
        mins = int(g.playtime // 60)
        left = [("День", g.time.day), ("Заработано", fmt_money(s["earned"])),
                ("Потрачено", fmt_money(s["spent"])), ("Урожай собран", s["harvests"]),
                ("Рыб поймано", s["fish"])]
        right = [("Яиц собрано", s["eggs"]), ("Заказов сдано", s["orders"]),
                 ("Кот поглажен", s["pets"]), ("Уровень", g.levels.level),
                 ("В игре", f"{mins} мин")]
        for i, ((k1, v1), (k2, v2)) in enumerate(zip(left, right)):
            fonts.draw(surf, k1, 13, C.C["cream_dim"], (cr.x, y + i * 24))
            fonts.draw(surf, str(v1), 13, C.C["cream"], (cr.x + 250, y + i * 24), "topright", bold=True)
            fonts.draw(surf, k2, 13, C.C["cream_dim"], (cr.x + 296, y + i * 24))
            fonts.draw(surf, str(v2), 13, C.C["cream"], (cr.right, y + i * 24), "topright", bold=True)


class Toasts:
    def __init__(self):
        self.items = []
        self.pending = []

    def push(self, text, kind="info", delay=0.0):
        if delay > 0:
            self.pending.append([delay, text, kind])
        else:
            self.items.append({"text": text, "kind": kind, "t": 0.0})
            if len(self.items) > 4:
                self.items.pop(0)

    def update(self, dt):
        for p in self.pending:
            p[0] -= dt
        ready = [p for p in self.pending if p[0] <= 0]
        self.pending = [p for p in self.pending if p[0] > 0]
        for p in ready:
            self.push(p[1], p[2])
        for it in self.items:
            it["t"] += dt
        self.items = [it for it in self.items if it["t"] < 3.6]

    def draw(self, surf):
        cols = {"info": C.C["info"], "success": C.C["success"],
                "warn": C.C["warning"], "error": C.C["danger"]}
        y = 14
        for it in self.items:
            a_in = ease_out(min(1, it["t"] / 0.25))
            a_out = min(1, (3.6 - it["t"]) / 0.5)
            col = cols[it["kind"]]
            tw = fonts.measure(it["text"], 14, True)[0]
            w = tw + 46
            x = (C.W - w) // 2
            yy = y - int((1 - a_in) * 18)
            tmp = pygame.Surface((w, 36), pygame.SRCALPHA)
            round_rect(tmp, tmp.get_rect(), (*C.C["panel_dark"], int(215 * a_out)), 10,
                       border=(*col, int(255 * a_out)), bw=2)
            pygame.draw.circle(tmp, (*col, int(255 * a_out)), (18, 18), 5)
            s = fonts.render(it["text"], 14, C.C["cream"], True)
            s.set_alpha(int(255 * a_out))
            tmp.blit(s, (32, 9))
            surf.blit(tmp, (x, yy))
            y += 42


# ---------- HUD ----------
def draw_hud(surf, g):
    r = pygame.Rect(12, 10, 312, 138)
    alpha_rect(surf, r, (*C.C["panel_dark"], 218), 14, border=(*C.C["leaf_dark"], 255), bw=2)
    t = g.time
    pygame.draw.circle(surf, [C.C["leaf"], (90, 170, 70), (210, 150, 60), (200, 215, 235)][t.season], (30, 28), 6)
    fonts.draw(surf, f"{C.SEASONS[t.season]} · День {t.dos}/{C.SEASON_DAYS}", 17, C.C["cream"], (44, 18), bold=True)
    icon(surf, t.weather, (r.right - 66, 14), 28, "weather")
    icon(surf, t.tomorrow, (r.right - 32, 20), 18, "weather")
    fonts.draw(surf, "завтра", 9, C.C["cream_dim"], (r.right - 36, 40))
    day_icon = "sun" if t.is_day() else "moon"
    icon(surf, day_icon, (24, 52), 22, "weather")
    fonts.draw(surf, fmt_time(t.minutes), 21, C.C["cream"], (52, 50), bold=True)
    _money(surf, r.right - 130, 52, g.money, 19)
    # энергия
    icon(surf, "bolt", (22, 84))
    bar = pygame.Rect(50, 88, 190, 12)
    round_rect(surf, bar, (16, 20, 16), 6)
    pct = g.player.energy / g.player.energy_max
    col = C.C["leaf"] if pct > 0.5 else C.C["warning"] if pct > 0.25 else C.C["danger"]
    if pct > 0.02:
        round_rect(surf, pygame.Rect(bar.x, bar.y, max(6, int(bar.w * pct)), bar.h), col, 6)
    fonts.draw(surf, f"{int(g.player.energy)}/{g.player.energy_max}", 12, C.C["cream_dim"], (bar.right + 8, 86))
    # вода и опыт
    icon(surf, "drop", (22, 110))
    wb = pygame.Rect(50, 115, 110, 8)
    round_rect(surf, wb, (16, 20, 16), 4)
    wp = g.player.can / g.player.can_max
    if wp > 0.03:
        round_rect(surf, pygame.Rect(wb.x, wb.y, max(4, int(wb.w * wp)), wb.h), C.C["blue"], 4)
    fonts.draw(surf, f"{g.player.can}/{g.player.can_max}", 11, C.C["cream_dim"], (wb.right + 6, 111))
    lv = g.levels
    pygame.draw.circle(surf, C.C["amber"], (208, 119), 12)
    fonts.draw(surf, str(lv.level), 13, C.C["ink"], (208, 119), "center", bold=True)
    xb = pygame.Rect(226, 115, 84, 8)
    round_rect(surf, xb, (16, 20, 16), 4)
    xp = 1.0 if lv.level >= 10 else lv.xp / lv.need()
    if xp > 0.03:
        round_rect(surf, pygame.Rect(xb.x, xb.y, max(4, int(xb.w * xp)), xb.h), C.C["gold"], 4)
    fonts.draw(surf, "опыт" if lv.level < 10 else "МАКС", 10, C.C["cream_dim"], (226, 126))


def draw_minimap(surf, g):
    base = g.minimap_surf
    r = pygame.Rect(C.W - base.get_width() - 26, 56, base.get_width() + 12, base.get_height() + 12)
    alpha_rect(surf, r, (*C.C["panel_dark"], 210), 10, border=(*C.C["wood"], 255), bw=2)
    surf.blit(base, (r.x + 6, r.y + 6))
    sc = 3 / C.TILE
    ox, oy = r.x + 6, r.y + 6
    for e in g.eggs:
        pygame.draw.circle(surf, C.C["gold"], (int(ox + e["x"] * sc), int(oy + e["y"] * sc)), 2)
    for c in g.chickens:
        pygame.draw.circle(surf, (250, 250, 250), (int(ox + c.x * sc), int(oy + c.y * sc)), 2)
    pulse = 3 + math.sin(g.t * 5) * 1
    pygame.draw.circle(surf, (255, 255, 255), (int(ox + g.player.x * sc), int(oy + g.player.y * sc)), int(pulse))
    pygame.draw.circle(surf, C.C["amber"], (int(ox + g.player.x * sc), int(oy + g.player.y * sc)), int(pulse), 1)


def draw_mute(surf, g):
    r = pygame.Rect(C.W - 52, 10, 38, 38)
    g.mute_rect = r
    hov = r.collidepoint(pygame.mouse.get_pos())
    alpha_rect(surf, r, (*C.C["panel_dark"], 220), 10,
               border=(*(C.C["amber"] if hov else C.C["wood"]), 255), bw=2)
    icon(surf, "spk_off" if g.audio.muted else "spk_on", (r.x + 8, r.y + 8))


def slot_list(g):
    return g.slots


def draw_hotbar(surf, g):
    slots = g.slots
    n = len(slots)
    size, gap = 54, 6
    total = n * (size + gap) - gap
    x0 = (C.W - total) // 2
    y0 = C.H - size - 14
    mouse = pygame.mouse.get_pos()
    rects = []
    tip = None
    for i, s in enumerate(slots):
        sel = s["key"] == g.sel_key
        r = pygame.Rect(x0 + i * (size + gap), y0 - (6 if sel else 0), size, size)
        rects.append(r)
        hov = r.collidepoint(mouse)
        alpha_rect(surf, r.inflate(6, 6) if sel else r, (*C.C["panel_dark"], 225), 10,
                   border=(*(C.C["amber"] if sel else (C.C["leaf_dark"] if hov else C.C["wood"])), 255),
                   bw=3 if sel else 2)
        if s["kind"] == "tool":
            img = _sp()["tool"][s["id"]]
            surf.blit(img, img.get_rect(center=r.center))
            if s["id"] == "can":
                wb = pygame.Rect(r.x + 8, r.bottom - 9, r.w - 16, 4)
                pygame.draw.rect(surf, (16, 20, 16), wb, border_radius=2)
                fw = int(wb.w * g.player.can / g.player.can_max)
                if fw > 0:
                    pygame.draw.rect(surf, C.C["blue"], (wb.x, wb.y, fw, wb.h), border_radius=2)
            name = s["name"]
        else:
            img = _sp()["item"]["seed_" + s["id"]]
            cnt = g.inv.count("seed_" + s["id"])
            if cnt == 0:
                img = img.copy()
                img.set_alpha(90)
            surf.blit(img, img.get_rect(center=r.center))
            fonts.draw(surf, str(cnt), 13, C.C["cream"] if cnt else C.C["danger"],
                       (r.right - 5, r.bottom - 4), "bottomright", bold=True, shadow=True)
            name = CROPS[s["id"]].name + f" · {cnt} семян"
        key = str((i + 1) % 10)
        fonts.draw(surf, key, 11, C.C["cream_dim"], (r.x + 5, r.y + 3), bold=True)
        if hov:
            tip = (name, r.centerx, r.y - 12)
    g.slot_rects = rects
    if tip and not g.panel:
        tw = fonts.measure(tip[0], 13, True)[0] + 20
        tr = pygame.Rect(tip[1] - tw // 2, tip[2] - 26, tw, 24)
        alpha_rect(surf, tr, (*C.C["panel_dark"], 230), 7)
        fonts.draw(surf, tip[0], 13, C.C["cream"], tr.center, "center", bold=True)


def draw_hint(surf, g):
    text = g.hint_text
    if not text or g.panel:
        return
    tw = fonts.measure(text, 14)[0]
    r = pygame.Rect(12, C.H - 46, tw + 26, 32)
    alpha_rect(surf, r, (*C.C["panel_dark"], 200), 9)
    col = C.C["cream"] if g.hint_ok else C.C["cream_dim"]
    fonts.draw(surf, text, 14, col, (r.x + 13, r.y + 7))


def draw_prompt(surf, x, y, text):
    tw = fonts.measure(text, 13, True)[0]
    r = pygame.Rect(int(x - tw / 2 - 14), int(y - 34), tw + 28, 26)
    alpha_rect(surf, r, (*C.C["panel_dark"], 225), 8, border=(*C.C["amber"], 255), bw=2)
    fonts.draw(surf, text, 13, C.C["gold"], r.center, "center", bold=True)


def draw_banner(surf, g):
    b = g.banner
    if not b:
        return
    t = b["t"]
    a = ease_out(min(1, t / 0.4)) * min(1, (3.2 - t) / 0.5)
    if a <= 0:
        return
    w, h = 560, 92
    r = pygame.Rect((C.W - w) // 2, 150 - int((1 - ease_out(min(1, t / 0.4))) * 24), w, h)
    tmp = pygame.Surface((w, h), pygame.SRCALPHA)
    round_rect(tmp, tmp.get_rect(), (*C.C["panel_dark"], int(225 * a)), 16,
               border=(*C.C["amber"], int(255 * a)), bw=3)
    s = fonts.render(b["title"], 30, C.C["cream"], True)
    s.set_alpha(int(255 * a))
    tmp.blit(s, (w // 2 - s.get_width() // 2, 14))
    s2 = fonts.render(b["sub"], 15, C.C["gold"])
    s2.set_alpha(int(255 * a))
    tmp.blit(s2, (w // 2 - s2.get_width() // 2, 56))
    icon_img = _sp()["weather"][b.get("icon", "sun")]
    icon_img = icon_img.copy()
    icon_img.set_alpha(int(255 * a))
    tmp.blit(icon_img, (24, h // 2 - 15))
    tmp.blit(icon_img, (w - 54, h // 2 - 15))
    surf.blit(tmp, r.topleft)