import math
import random
import pygame
from . import config as C
from . import fonts
from . import sprites as spr
from . import save
from . import ui
from .audio import Audio
from .utils import clamp, rnd, irand, pick, weighted, dist, fmt_money, ease_io, Camera
from .particles import Particles
from .time_system import TimeSystem
from .world import World, YARD, SPAWN_PX, DOOR_PX, FIELD
from .player import Player
from .animals import Chicken, Cat, Keeper
from .crops import Crop, CROPS
from .items import ITEMS, Inventory
from .quests import Orders, Levels
from .menu import Menu

T = C.TILE
TOOL_NAMES = {"hoe": "Мотыга", "can": "Лейка", "scythe": "Серп", "pick": "Кирка", "rod": "Удочка"}
CAT_PHRASES = ["Барсик довольно мурчит.", "Барсик трётся о вашу ногу.",
               "Барсик разрешает почесать за ухом.", "Барсик показывает пузико. Доверие!"]


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.running = True
        self.audio = Audio()
        self.state = "menu"
        self.menu = Menu(self)
        self.t = 0.0
        self.playtime = 0.0
        self.keys = set()
        self.settings = {"shake": True, "particles": True}
        self.particles = Particles()
        self.toasts = ui.Toasts()
        self.panel = None
        self.transition = None
        self.banner = None
        self.mute_rect = pygame.Rect(C.W - 52, 10, 38, 38)
        self.slot_rects = []
        self.holding = False
        self.use_cd = 0.0
        self.err_cd = 0.0
        self.hint_text = ""
        self.hint_ok = True
        self.rng = random.Random()
        self._dark = pygame.Surface((C.W, C.H), pygame.SRCALPHA)
        self._scrim = pygame.Surface((C.W, C.H), pygame.SRCALPHA)
        self._scrim.fill((8, 12, 8, 150))
        self._init_play_systems()

    # ---------- создание/загрузка ----------
    def _init_play_systems(self):
        self.world = World()
        self.time = TimeSystem(self.rng)
        self.player = Player(*SPAWN_PX)
        self.cam = Camera()
        self.cam.snap(*SPAWN_PX)
        self.inv = Inventory({"seed_carrot": 6, "seed_potato": 3, "feed": 2})
        self.money = C.START_MONEY
        self.levels = Levels()
        self.orders = Orders(self.rng)
        self.orders.fill(1, True)
        self.chickens = [Chicken(YARD), Chicken(YARD)]
        self.cat = Cat()
        self.keeper = Keeper()
        self.eggs = []
        self.stats = {"earned": 0, "spent": 0, "harvests": 0, "fish": 0,
                      "eggs": 0, "orders": 0, "pets": 0, "days": 1}
        self.sel_key = "tool:hoe"
        self.rebuild_slots()
        self.minimap_surf = self.world.minimap_base(0)
        self.minimap_timer = 0.0
        self.flash = 0.0
        self.lightning_t = rnd(5, 12)
        self.ambient_t = 0.0
        self.sparkle_t = 0.0
        self.step_t = 0.0
        self.tile_flash = None
        self.warn_energy = False
        self.warn_midnight = False
        self.shop_greeted = 0

    def start_new(self):
        self._init_play_systems()
        self.state = "play"
        self.panel = None
        self.banner = {"title": "Весна · День 1", "sub": f"{C.WEATHER_NAMES[self.time.weather]} · Год 1",
                       "t": 0.0, "icon": self.time.weather}
        self.toasts.push("Добро пожаловать на ферму «Тихий Луг»!", "success")
        self.toasts.push("WASD — движение, ЛКМ — инструмент, E — действие", "info", 2.6)
        self.toasts.push("Вспахайте землю, посадите семена и полейте их", "info", 5.4)
        self.toasts.push("Ящик у дома покупает урожай. Дверь дома — сон.", "info", 8.4)
        self.audio.play("wake")

    def continue_game(self):
        d = save.load_game()
        if not d:
            return False
        try:
            self._init_play_systems()
            self.time.apply(d["time"])
            self.money = d["money"]
            self.levels.apply(d["levels"])
            self.inv = Inventory(d["inv"])
            self.player.apply(d["player"])
            self.world.apply_tiles(d["tiles"])
            self.chickens = [Chicken.load(cd, YARD) for cd in d["chickens"]]
            self.eggs = d["eggs"]
            self.orders.apply(d["orders"])
            self.stats = d["stats"]
            self.settings = d.get("settings", self.settings)
            self.particles.full = self.settings["particles"]
            self.playtime = d.get("playtime", 0)
            self.sel_key = d.get("sel", "tool:hoe")
            self.recalc()
            if "lamp2" in self.player.upgrades:
                self.world.add_field_lamp()
            self.rebuild_slots()
            self.cam.snap(self.player.x, self.player.y)
            self.minimap_surf = self.world.minimap_base(self.time.season)
            self.state = "play"
            self.panel = None
            self.banner = {"title": f"{C.SEASONS[self.time.season]} · День {self.time.dos}",
                           "sub": "С возвращением!", "t": 0.0, "icon": self.time.weather}
            self.audio.play("wake")
            return True
        except Exception:
            return False

    def serialize(self):
        return {"v": C.VERSION, "time": self.time.serialize(), "money": self.money,
                "levels": self.levels.serialize(), "inv": self.inv.serialize(),
                "player": self.player.serialize(), "tiles": self.world.serialize_tiles(),
                "chickens": [c.serialize() for c in self.chickens], "eggs": self.eggs,
                "orders": self.orders.serialize(), "stats": self.stats,
                "settings": self.settings, "playtime": self.playtime, "sel": self.sel_key}

    def quicksave(self):
        if save.save_game(self.serialize()):
            self.toasts.push("Игра сохранена", "success")
            self.audio.play("save")
        else:
            self.toasts.push("Не удалось записать сохранение", "error")

    def on_quit(self):
        if self.state == "play":
            save.save_game(self.serialize())

    def quit_game(self):
        self.audio.play("close")
        self.running = False

    def to_menu(self):
        save.save_game(self.serialize())
        self.audio.play("close")
        self.panel = None
        self.state = "menu"
        self.menu = Menu(self)

    def toggle_mute(self):
        m = self.audio.toggle_mute()
        if self.state == "play":
            self.toasts.push("Звук выключен" if m else "Звук включён", "info")

    # ---------- хотбар ----------
    def rebuild_slots(self):
        self.slots = [{"key": "tool:" + tid, "kind": "tool", "id": tid, "name": TOOL_NAMES[tid]}
                      for tid in ("hoe", "can", "scythe", "pick", "rod")]
        for cd in sorted(CROPS.values(), key=lambda c: c.unlock):
            if cd.unlock <= self.levels.level:
                self.slots.append({"key": "seed:" + cd.id, "kind": "seed", "id": cd.id, "name": cd.name})
        if self.sel_key not in [s["key"] for s in self.slots]:
            self.sel_key = "tool:hoe"

    def sel_slot(self):
        for s in self.slots:
            if s["key"] == self.sel_key:
                return s
        return self.slots[0]

    def select_idx(self, i):
        if 0 <= i < len(self.slots):
            self.sel_key = self.slots[i]["key"]
            self.audio.play("click")
            if self.player.fishing:
                self.cancel_fishing()

    def cycle_slot(self, d):
        keys = [s["key"] for s in self.slots]
        i = keys.index(self.sel_key)
        self.select_idx((i + d) % len(self.slots))

    def take_seed(self, seed_id):
        self.sel_key = "seed:" + seed_id[5:]
        self.audio.play("click")
        self.close_panel()
        self.toasts.push("Семена в руке — ЛКМ по грядке", "info")

    # ---------- панели ----------
    def open_panel(self, kind):
        self.holding = False
        kinds = {"shop": ui.ShopPanel, "bin": ui.BinPanel, "orders": ui.OrdersPanel,
                 "inv": ui.InventoryPanel, "sleep": ui.SleepPanel, "pause": ui.PausePanel,
                 "help": ui.HelpPanel}
        self.panel = kinds[kind](self)
        self.audio.play("open")
        if kind == "shop" and self.shop_greeted != self.time.day:
            self.shop_greeted = self.time.day
            self.toasts.push(pick(["Торговец: «Свежие семена, налетай!»",
                                   "Торговец: «Для своих — только лучшее!»",
                                   "Торговец: «Дождь обещают? Лейку я не продаю, ха!»"]), "info")

    def close_panel(self):
        if self.panel:
            self.panel = None
            self.audio.play("close")

    # ---------- экономика/прогресс ----------
    def recalc(self):
        u = self.player.upgrades
        self.player.speed = C.SPEED_BASE * (1.18 if "boots" in u else 1.0)
        self.player.can_max = 55 if "can3" in u else 35 if "can2" in u else C.CAN_BASE
        self.player.can = min(self.player.can, self.player.can_max)
        self.player.energy_max = C.ENERGY_BASE + (30 if "energy1" in u else 0) + (30 if "energy2" in u else 0)
        self.player.energy = min(self.player.energy, self.player.energy_max)

    def add_money(self, n, x=None, y=None):
        self.money += n
        self.stats["earned"] += max(0, n)
        if x is not None:
            self.particles.text(f"+{fmt_money(n)}", x, y, C.C["gold"])
        self.audio.play("coin")

    def spend(self, n):
        if self.money < n:
            self.toasts.push("Не хватает монет", "warn")
            self.audio.play("error")
            return False
        self.money -= n
        self.stats["spent"] += n
        return True

    def add_xp(self, n):
        for lv in self.levels.add(n):
            self.audio.play("level")
            self.particles.emit("sparkle", self.player.x, self.player.y - 30, 16)
            unlock = Levels.UNLOCKS.get(lv)
            msg = f"Уровень {lv}!" + (f" Открыто: {unlock}." if unlock else "")
            self.toasts.push(msg, "success")
            self.player.energy = self.player.energy_max
            self.rebuild_slots()
            if isinstance(self.panel, ui.ShopPanel):
                self.panel.refresh(self)

    def sell(self, id, n):
        n = min(n, self.inv.count(id))
        if n <= 0:
            return
        self.inv.remove(id, n)
        self.add_money(ITEMS[id].sell * n, 9.5 * T, 6 * T)
        self.particles.emit("sparkle", 9.5 * T, 6.3 * T, 6)
        if self.panel:
            self.panel.refresh(self)

    def sell_all(self):
        rows = self.inv.sellable()
        total = sum(ITEMS[id].sell * n for id, n in rows)
        if not rows:
            return
        for id, n in rows:
            self.inv.remove(id, n)
        self.add_money(total, 9.5 * T, 6 * T)
        self.toasts.push(f"Продано всё: +{fmt_money(total)} монет", "success")
        if self.panel:
            self.panel.refresh(self)

    def buy_seed(self, crop_id, n):
        cd = CROPS[crop_id]
        if self.levels.level < cd.unlock:
            return
        if not self.spend(cd.seed_price * n):
            return
        self.inv.add("seed_" + crop_id, n)
        self.audio.play("coin")
        self.toasts.push(f"Куплено семян: {cd.name.lower()} ×{n}", "success")
        if self.panel:
            self.panel.refresh(self)

    def buy_upgrade(self, uid):
        from .ui import UPGRADES
        u = next(x for x in UPGRADES if x[0] == uid)
        _, name, desc, price, lvl, req = u
        if uid in self.player.upgrades or self.levels.level < lvl:
            return
        if req and req not in self.player.upgrades:
            return
        if not self.spend(price):
            return
        self.player.upgrades.add(uid)
        self.recalc()
        if uid == "lamp2":
            self.world.add_field_lamp()
        self.audio.play("level")
        self.toasts.push(f"Улучшение: {name}!", "success")
        if self.panel:
            self.panel.refresh(self)

    def buy_chicken(self):
        if len(self.chickens) >= 6 or not self.spend(400):
            return
        self.chickens.append(Chicken(YARD))
        self.audio.play("cluck")
        self.toasts.push("Новая курица заселилась во двор!", "success")
        if self.panel:
            self.panel.refresh(self)

    def buy_feed(self):
        if not self.spend(75):
            return
        self.inv.add("feed", 5)
        self.audio.play("coin")
        self.toasts.push("Корм ×5 в рюкзаке", "success")
        if self.panel:
            self.panel.refresh(self)

    def eat(self, id):
        it = ITEMS[id]
        if not it.energy or not self.inv.remove(id, 1):
            return
        self.player.energy = clamp(self.player.energy + it.energy, 0, self.player.energy_max)
        self.audio.play("eat")
        self.particles.text(f"+{it.energy} энергии", self.player.x, self.player.y - 46, C.C["success"])
        if self.panel:
            self.panel.refresh(self)

    def deliver(self, idx):
        o = self.orders.list[idx]
        if self.inv.count(o["item"]) < o["qty"]:
            return
        self.inv.remove(o["item"], o["qty"])
        self.add_money(o["reward"], self.player.x, self.player.y - 40)
        self.add_xp(25)
        self.stats["orders"] += 1
        self.audio.play("order")
        self.toasts.push(f"Заказ сдан: +{fmt_money(o['reward'])} монет!", "success")
        self.orders.replace(idx, self.levels.level, bool(self.chickens))
        if self.panel:
            self.panel.refresh(self)

    # ---------- цели и инструменты ----------
    def target_tile(self):
        mx, my = pygame.mouse.get_pos()
        wx, wy = mx + self.cam.x, my + self.cam.y
        tx, ty = int(wx // T), int(wy // T)
        cx, cy = (tx + 0.5) * T, (ty + 0.5) * T
        if dist(self.player.x, self.player.y, cx, cy) <= C.REACH:
            return tx, ty
        fx, fy = self.player.facing
        return int(self.player.x // T) + fx, int(self.player.y // T) + fy

    def evaluate(self, tx, ty):
        t = self.world.at(tx, ty)
        if t is None:
            return False, "", ""
        if t.crop and t.crop.mature:
            return True, "harvest", f"ЛКМ — собрать: {t.crop.d.name}!"
        if t.crop and t.crop.withered:
            if self.sel_slot()["kind"] == "tool" and self.sel_slot()["id"] == "scythe":
                return True, "clear_withered", "ЛКМ — убрать завядшее"
            return False, "", "Завядло — уберите серпом"
        s = self.sel_slot()
        if s["kind"] == "tool":
            tid = s["id"]
            if tid == "hoe":
                if t.tilled and not t.crop:
                    return True, "untill", "ЛКМ — убрать грядку"
                if self.world.tillable(tx, ty):
                    return True, "till", "ЛКМ — вспахать землю"
                return False, "", "Здесь нельзя копать"
            if tid == "can":
                if t.terrain == "water":
                    return True, "refill", "ЛКМ — набрать воды в лейку"
                if t.tilled and not t.watered:
                    if self.player.can > 0:
                        return True, "water", f"ЛКМ — полить · лейка {self.player.can}/{self.player.can_max}"
                    return False, "", "Лейка пуста — наберите в пруду"
                if t.tilled:
                    return False, "", "Уже полито"
                return False, "", "Поливать можно только грядки"
            if tid == "scythe":
                if t.debris in ("weed", "branch"):
                    return True, "cut", "ЛКМ — срезать " + ("траву" if t.debris == "weed" else "ветки")
                return False, "", "Нечего срезать"
            if tid == "pick":
                if t.debris == "stone":
                    return True, "mine", "ЛКМ — разбить камень"
                return False, "", "Здесь нет камней"
            if tid == "rod":
                if t.terrain == "water":
                    return True, "cast", "ЛКМ — забросить удочку"
                return False, "", "Удочке нужна вода пруда"
        else:
            cd = CROPS[s["id"]]
            if not t.tilled:
                return False, "", "Нужна грядка — вспахайте мотыгой"
            if t.debris:
                return False, "", "Мешает мусор — уберите его"
            if t.crop:
                return False, "", "Грядка занята"
            if self.inv.count("seed_" + cd.id) <= 0:
                return False, "", "Нет семян — купите в магазине"
            if self.time.season not in cd.seasons:
                if self.time.season == 3:
                    return False, "", "Зимой грядки отдыхают — рыбалка и куры!"
                return False, "", f"Не сезон для культуры «{cd.name}»"
            return True, "plant", f"ЛКМ — посадить: {cd.name} ({self.inv.count('seed_' + cd.id)})"
        return False, "", ""

    def try_use(self):
        if self.transition or self.panel:
            return
        if self.player.fishing:
            self.reel()
            return
        tx, ty = self.target_tile()
        ok, action, _ = self.evaluate(tx, ty)
        if not ok:
            if self.err_cd <= 0:
                self.err_cd = 0.5
                self.audio.play("error", 0.5)
                self.tile_flash = {"tx": tx, "ty": ty, "t": 0.3}
            return
        cost = C.COSTS.get(action, 0)
        if self.player.energy < cost:
            if self.err_cd <= 0:
                self.err_cd = 0.8
                self.toasts.push("Слишком устали — поешьте или ложитесь спать", "warn")
                self.audio.play("error")
            return
        self.player.energy -= cost
        self.perform(tx, ty, action)
        if self.player.energy <= 0:
            self.player.energy = 0
            self.end_day(True)

    def perform(self, tx, ty, action):
        t = self.world.at(tx, ty)
        px, py = (tx + 0.5) * T, (ty + 0.5) * T
        s = self.sel_slot()
        tool = s["id"] if s["kind"] == "tool" else "hoe"
        self.player.swing(tool if action != "plant" else "hoe")
        if action == "till":
            t.tilled = True
            self.particles.emit("dust", px, py, 8)
            self.audio.play("till")
            self.add_xp(1)
        elif action == "untill":
            t.tilled = False
            t.watered = False
            self.particles.emit("dust", px, py, 5)
            self.audio.play("till", 0.6)
        elif action == "water":
            t.watered = True
            self.player.can -= 1
            self.particles.emit("splash", px, py - 6, 8)
            self.audio.play("water")
        elif action == "refill":
            self.player.can = self.player.can_max
            self.particles.emit("splash", px, py, 14)
            self.particles.emit("pop", px, py, 1, col=(160, 210, 250))
            self.audio.play("refill")
        elif action == "cut":
            kind = t.debris
            t.debris = None
            item = "fiber" if kind == "weed" else "wood"
            self.inv.add(item)
            self.particles.emit("leaf", px, py - 10, 6, col=(110, 170, 80))
            self.particles.text("+1 " + ITEMS[item].name, px, py - 20, C.C["leaf"])
            self.audio.play("cut")
            self.add_xp(2)
        elif action == "mine":
            t.debris = None
            self.inv.add("stone")
            self.particles.emit("dust", px, py, 10, col=(160, 160, 160))
            self.particles.text("+1 Камень", px, py - 20, (200, 200, 200))
            self.audio.play("stone")
            if self.settings["shake"]:
                self.particles.shake(3)
            self.add_xp(3)
        elif action == "clear_withered":
            t.crop = None
            self.particles.emit("dust", px, py, 6, col=(150, 120, 80))
            self.audio.play("cut")
        elif action == "harvest":
            cd = t.crop.d
            self.inv.add(cd.id)
            self.stats["harvests"] += 1
            self.particles.emit("sparkle", px, py - 16, 10)
            self.particles.text("+1 " + cd.name, px, py - 26, C.C["success"])
            self.audio.play("harvest")
            self.add_xp(cd.xp)
            if cd.regrow:
                t.crop.progress = cd.grow - cd.regrow
            else:
                t.crop = None
        elif action == "plant":
            cd = CROPS[s["id"]]
            self.inv.remove("seed_" + cd.id)
            t.crop = Crop(cd.id)
            self.particles.emit("pop", px, py, 1, col=(140, 220, 120))
            self.particles.emit("dust", px, py, 4, col=(120, 90, 60))
            self.audio.play("plant")
            self.add_xp(1)
        elif action == "cast":
            self.start_fishing(tx, ty)

    # ---------- рыбалка ----------
    def start_fishing(self, tx, ty):
        fast = "rod2" in self.player.upgrades
        dur = rnd(2.0, 4.2) if fast else rnd(2.8, 6.0)
        self.player.fishing = {"phase": "wait", "t": 0.0, "dur": dur,
                               "bx": (tx + 0.5) * T, "by": (ty + 0.5) * T,
                               "cx": self.player.x, "cy": self.player.y}
        self.player.swing("rod")
        self.particles.emit("splash", (tx + 0.5) * T, (ty + 0.5) * T, 8)
        self.particles.emit("pop", (tx + 0.5) * T, (ty + 0.5) * T, 1, col=(180, 220, 250))
        self.audio.play("splash")

    def cancel_fishing(self):
        self.player.fishing = None

    def reel(self):
        f = self.player.fishing
        if not f:
            return
        if f["phase"] == "bite":
            fast = "rod2" in self.player.upgrades
            fish = weighted([("fish_crucian", 45 if fast else 58),
                             ("fish_perch", 35 if fast else 30),
                             ("fish_pike", 20 if fast else 12)], self.rng)
            self.inv.add(fish)
            self.stats["fish"] += 1
            xp = {"fish_crucian": 6, "fish_perch": 10, "fish_pike": 18}[fish]
            self.add_xp(xp)
            self.particles.emit("splash", f["bx"], f["by"], 14)
            self.particles.text(ITEMS[fish].name + "!", f["bx"], f["by"] - 24, C.C["info"])
            self.audio.play("catch")
            if fish == "fish_pike":
                self.toasts.push("Щука! Вот это трофей!", "success")
            self.cancel_fishing()
        else:
            self.toasts.push("Слишком рано — рыба уплыла", "info")
            self.audio.play("splash", 0.5)
            self.cancel_fishing()

    def update_fishing(self, dt):
        f = self.player.fishing
        if not f:
            return
        if dist(self.player.x, self.player.y, f["cx"], f["cy"]) > 12:
            self.cancel_fishing()
            return
        f["t"] += dt
        if f["phase"] == "wait" and f["t"] >= f["dur"]:
            f["phase"] = "bite"
            f["t"] = 0.0
            self.audio.play("bite")
            self.particles.emit("pop", f["bx"], f["by"], 1, col=(255, 220, 120))
        elif f["phase"] == "bite" and f["t"] > 0.95:
            self.toasts.push("Рыба сорвалась...", "warn")
            self.audio.play("error", 0.5)
            self.cancel_fishing()

    # ---------- взаимодействия ----------
    def nearest_interact(self):
        best, bd = None, 1e9
        for it in self.world.interactables:
            d = dist(self.player.x, self.player.y, it["x"], it["y"])
            if d < it["r"] and d < bd:
                best, bd = it, d
        for c in self.chickens:
            d = dist(self.player.x, self.player.y, c.x, c.y)
            if d < 1.3 * T and d < bd:
                best, bd = {"type": "chicken", "ref": c, "x": c.x, "y": c.y, "label": "Погладить курицу"}, d
        d = dist(self.player.x, self.player.y, self.cat.x, self.cat.y)
        if d < 1.3 * T and d < bd:
            best = {"type": "cat", "x": self.cat.x, "y": self.cat.y, "label": "Погладить Барсика"}
        return best

    def interact(self):
        if self.transition or self.panel:
            return
        it = self.nearest_interact()
        if not it:
            return
        k = it["type"]
        if k == "door":
            self.open_panel("sleep")
        elif k == "bin":
            self.open_panel("bin")
        elif k == "shop":
            self.open_panel("shop")
        elif k == "board":
            self.open_panel("orders")
        elif k == "trough":
            self.feed_trough()
        elif k == "chicken":
            c = it["ref"]
            if not c.petted:
                c.petted = True
                c.happiness = clamp(c.happiness + 0.2, 0.1, 1)
                self.particles.emit("heart", c.x, c.y - 20, 4)
                self.audio.play("cluck")
                self.add_xp(2)
                self.toasts.push("Курица довольна! Завтра возможен двойной кладок.", "success")
            else:
                self.toasts.push("Эта курица уже рада вас видеть", "info")
        elif k == "cat":
            if self.cat.pet_cd <= 0:
                self.cat.pet_cd = 8
                self.stats["pets"] += 1
                self.particles.emit("heart", self.cat.x, self.cat.y - 20, 5)
                self.audio.play("purr")
                self.add_xp(1)
                self.toasts.push(pick(CAT_PHRASES), "success")
            else:
                self.toasts.push("Барсик ещё мурчит после прошлой ласки", "info")

    def feed_trough(self):
        hungry = [c for c in self.chickens if not c.fed]
        if not self.chickens:
            self.toasts.push("Во дворе пока нет кур — купите в магазине", "info")
            return
        if not hungry:
            self.toasts.push("Все куры уже сыты", "info")
            return
        feed = self.inv.count("feed")
        if feed <= 0:
            self.toasts.push("Нужен корм для кур (магазин, вкладка «Животные»)", "warn")
            self.audio.play("error")
            return
        n = min(feed, len(hungry))
        self.inv.remove("feed", n)
        for c in hungry[:n]:
            c.fed = True
        self.particles.emit("heart", 30 * T, 28 * T, 6)
        self.particles.emit("sparkle", 30 * T, 28.3 * T, 8, col=(240, 210, 120))
        self.audio.play("eat")
        self.toasts.push(f"Покормлено кур: {n}/{len(self.chickens)}", "success")

    # ---------- день ----------
    def end_day(self, passed_out):
        if self.transition:
            return
        self.cancel_fishing()
        self.holding = False
        self.panel = None
        self.audio.play("sleep")
        self.transition = {"t": 0.0, "dur": 1.6, "fired": False,
                           "cb": lambda: self._new_day(passed_out)}

    def _new_day(self, passed_out):
        old_season = self.time.season
        self.time.new_day(self.rng)
        ev = self.world.morning(self.time.season, self.time.weather, self.rng)
        laid = 0
        for c in self.chickens:
            if c.fed and c.happiness > 0.25 and len(self.eggs) < 10:
                n = 1
                if c.petted and self.rng.random() < 0.5:
                    n = 2
                for _ in range(n):
                    if len(self.eggs) >= 10:
                        break
                    ex = rnd(YARD.left + 20, YARD.right - 20)
                    ey = rnd(YARD.top + 20, YARD.bottom - 14)
                    if abs(ex - 30 * T) < 60 and abs(ey - 28.5 * T) < 40:
                        ex += 80
                    self.eggs.append({"x": ex, "y": ey, "t": rnd(0, 6)})
                    laid += 1
            c.happiness = clamp(c.happiness + (0.3 if c.fed else -0.25), 0.1, 1)
            c.fed = False
            c.petted = False
        expired = self.orders.daily_tick()
        self.orders.fill(self.levels.level, bool(self.chickens))
        self.player.energy = self.player.energy_max * (0.6 if passed_out else 1.0)
        self.player.x, self.player.y = SPAWN_PX
        self.player.vx = self.player.vy = 0
        self.cam.snap(*SPAWN_PX)
        self.stats["days"] += 1
        self.warn_energy = False
        self.warn_midnight = False
        self.minimap_surf = self.world.minimap_base(self.time.season)
        self.banner = {"title": f"{C.SEASONS[self.time.season]} · День {self.time.dos}",
                       "sub": f"{C.WEATHER_NAMES[self.time.weather]} · Год {self.time.year}",
                       "t": 0.0, "icon": self.time.weather}
        self.audio.play("wake")
        if passed_out:
            self.toasts.push("Вы вымотались и уснули в поле... Энергия лишь на 60%", "warn")
        if ev["grown"]:
            self.toasts.push(f"Ночью созрело культур: {ev['grown']}", "success")
        if ev["withered"]:
            self.toasts.push(f"Завяло от несезона: {ev['withered']} (уберите серпом)", "warn")
        if ev["rain"]:
            self.toasts.push("Дождь полил все грядки — лейка отдыхает", "info")
        if laid:
            self.toasts.push(f"Куры снесли яиц: {laid} — ищите во дворе!", "success")
        if expired:
            self.toasts.push(f"Заказов истекло: {expired}. На доске новые.", "warn")
        if self.time.season != old_season:
            self.toasts.push(f"Наступила {C.SEASONS[self.time.season].lower()}!", "info")
            if self.time.season == 3:
                self.toasts.push("Зимой грядки спят: рыбалка, куры и заказы на материалы", "info")
        if self.time.dos == C.SEASON_DAYS:
            nxt = C.SEASONS[(self.time.season + 1) % 4]
            self.toasts.push(f"Завтра {nxt}! Культуры не своего сезона завянут", "warn")
        save.save_game(self.serialize())

    # ---------- ввод ----------
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False
            return
        if e.type == pygame.KEYDOWN:
            self.keys.add(e.scancode)
        elif e.type == pygame.KEYUP:
            self.keys.discard(e.scancode)
        if hasattr(pygame, "WINDOWFOCUSLOST") and e.type == pygame.WINDOWFOCUSLOST:
            self.keys.clear()
            self.holding = False
        S = C.SCAN
        if e.type == pygame.KEYDOWN and e.scancode == S["M"]:
            self.toggle_mute()
            return
        if self.state == "menu":
            self.menu.handle(e, self)
            return
        # play
        if self.transition:
            return
        if e.type == pygame.KEYDOWN:
            sc = e.scancode
            if sc == S["F5"]:
                self.quicksave(); return
            if sc == S["ESC"]:
                if self.panel:
                    self.close_panel()
                else:
                    self.open_panel("pause")
                return
            if sc in (S["TAB"], S["I"]):
                if isinstance(self.panel, ui.InventoryPanel):
                    self.close_panel()
                elif self.panel is None:
                    self.open_panel("inv")
                return
            if sc == S["H"] and self.panel is None:
                self.open_panel("help"); return
            if self.panel is None:
                if sc == S["E"]:
                    self.interact(); return
                if sc == S["SPACE"]:
                    self.try_use(); return
                if 30 <= sc <= 39:
                    self.select_idx(9 if sc == 39 else sc - 30); return
        if self.panel:
            self.panel.handle(e, self)
            return
        if e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                if self.mute_rect.collidepoint(e.pos):
                    self.toggle_mute(); return
                for i, r in enumerate(self.slot_rects):
                    if r.collidepoint(e.pos):
                        self.select_idx(i); return
                self.holding = True
                self.use_cd = 0.32
                self.try_use()
            elif e.button == 3:
                self.interact()
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.holding = False
        elif e.type == pygame.MOUSEWHEEL:
            self.cycle_slot(-1 if e.y > 0 else 1)

    # ---------- обновление ----------
    def update(self, dt):
        self.t += dt
        self.audio.update(dt, {"scene": self.state,
                               "day": self.time.is_day() if self.state == "play" else True,
                               "weather": self.time.weather if self.state == "play" else "sun",
                               "season": self.time.season if self.state == "play" else 0})
        self.toasts.update(dt)
        self.particles.update(dt)
        if self.banner:
            self.banner["t"] += dt
            if self.banner["t"] > 3.2:
                self.banner = None
        if self.transition:
            tr = self.transition
            tr["t"] += dt
            if not tr["fired"] and tr["t"] >= tr["dur"] / 2:
                tr["fired"] = True
                tr["cb"]()
            if tr["t"] >= tr["dur"]:
                self.transition = None
        if self.state == "menu":
            self.menu.update(dt)
            return
        self.playtime += dt
        if self.panel or self.transition:
            self.hint_text = ""
            return
        self.update_play(dt)

    def update_play(self, dt):
        self.time.update(dt)
        if self.time.minutes >= C.DAY_END:
            self.end_day(True)
            return
        S = C.SCAN
        ix = (1 if S["D"] in self.keys or S["RIGHT"] in self.keys else 0) - \
             (1 if S["A"] in self.keys or S["LEFT"] in self.keys else 0)
        iy = (1 if S["S"] in self.keys or S["DOWN"] in self.keys else 0) - \
             (1 if S["W"] in self.keys or S["UP"] in self.keys else 0)
        self.player.update(dt, ix, iy, self.world)
        self.cam.update(dt, self.player.x, self.player.y)
        if self.player.moving:
            self.step_t -= dt
            if self.step_t <= 0:
                self.step_t = 0.3
                self.audio.play("step", 0.5)
        for c in self.chickens:
            c.update(dt)
        self.cat.update(dt)
        self.keeper.update(dt)
        for e in self.eggs:
            e["t"] += dt
        got = [e for e in self.eggs if dist(self.player.x, self.player.y, e["x"], e["y"]) < 26]
        for e in got:
            self.eggs.remove(e)
            self.inv.add("egg")
            self.stats["eggs"] += 1
            self.particles.emit("sparkle", e["x"], e["y"] - 10, 6)
            self.particles.text("+1 Яйцо", e["x"], e["y"] - 18, C.C["gold"])
            self.audio.play("pop")
            self.add_xp(4)
        self.update_fishing(dt)
        self.use_cd -= dt
        self.err_cd -= dt
        if self.holding and self.use_cd <= 0:
            self.use_cd = 0.32
            self.try_use()
        if self.tile_flash:
            self.tile_flash["t"] -= dt
            if self.tile_flash["t"] <= 0:
                self.tile_flash = None
        # погода: молнии
        if self.time.weather == "storm":
            self.lightning_t -= dt
            if self.lightning_t <= 0:
                self.lightning_t = rnd(6, 14)
                self.flash = 190
                self.audio.play("thunder")
                if self.settings["shake"]:
                    self.particles.shake(6)
        self.flash = max(0, self.flash - 420 * dt)
        # атмосфера: листья/лепестки/бабочки/светлячки
        self.ambient_t -= dt
        if self.ambient_t <= 0 and self.settings["particles"]:
            self.ambient_t = rnd(0.6, 1.6)
            wx = self.cam.x + rnd(0, C.W)
            wy = self.cam.y + rnd(0, C.H * 0.6)
            s = self.time.season
            if s == 2:
                self.particles.emit("leaf", wx, wy, 1, col=pick([(210, 140, 60), (190, 110, 50), (220, 170, 70)]))
            elif s == 0:
                self.particles.emit("petal", wx, wy, 1)
            elif s == 1 and self.time.is_day():
                if self.rng.random() < 0.5:
                    self.particles.emit("butterfly", wx, wy + 100, 1)
            if not self.time.is_day() and s in (0, 1) and self.time.darkness() > 90:
                self.particles.emit("firefly", wx, wy + 150, 1)
        # искры созревшего
        self.sparkle_t -= dt
        if self.sparkle_t <= 0:
            self.sparkle_t = 0.7
            x0, y0 = int(self.cam.x // T), int(self.cam.y // T)
            mature = []
            for ty in range(y0, min(C.MAP_H, y0 + 16)):
                for tx in range(x0, min(C.MAP_W, x0 + 28)):
                    t = self.world.tiles[ty][tx]
                    if t.crop and t.crop.mature:
                        mature.append((tx, ty))
            for tx, ty in self.rng.sample(mature, min(2, len(mature))):
                self.particles.emit("sparkle", (tx + 0.5) * T, ty * T + 10, 1)
        # предупреждения
        if self.player.energy <= 20 and not self.warn_energy:
            self.warn_energy = True
            self.toasts.push("Энергия на исходе — поешьте или ложитесь спать", "warn")
        if self.time.minutes >= 24 * 60 and not self.warn_midnight:
            self.warn_midnight = True
            self.toasts.push("Уже за полночь! В 02:00 вы отключитесь", "warn")
        # подсказка
        it = self.nearest_interact()
        if self.player.fishing:
            f = self.player.fishing
            self.hint_text = "Ждите поклёвку... (движение отменит заброс)" if f["phase"] == "wait" else "КЛЮЁТ! ЛКМ или пробел — подсечь!"
            self.hint_ok = f["phase"] == "bite"
        elif it:
            self.hint_text = "E — " + it["label"]
            self.hint_ok = True
        else:
            tx, ty = self.target_tile()
            ok, _, text = self.evaluate(tx, ty)
            self.hint_text = text
            self.hint_ok = ok
        # погода/миникарта
        self.particles.weather_update(dt, self.time.weather)
        self.minimap_timer -= dt
        if self.minimap_timer <= 0:
            self.minimap_timer = 1.0
            self.minimap_surf = self.world.minimap_base(self.time.season)

    # ---------- отрисовка ----------
    def draw(self, surf):
        if self.state == "menu":
            self.menu.draw(surf, self)
            ui.draw_mute(surf, self)
            self.toasts.draw(surf)
            return
        self.draw_play(surf)
        ui.draw_hud(surf, self)
        ui.draw_minimap(surf, self)
        ui.draw_mute(surf, self)
        ui.draw_hotbar(surf, self)
        ui.draw_hint(surf, self)
        self.toasts.draw(surf)
        ui.draw_banner(surf, self)
        if self.panel:
            surf.blit(self._scrim, (0, 0))
            self.panel.draw(surf, self)
        if self.transition:
            tr = self.transition
            half = tr["dur"] / 2
            a = tr["t"] / half if tr["t"] < half else 1 - (tr["t"] - half) / half
            self._dark.fill((6, 8, 6, int(255 * ease_io(a))))
            surf.blit(self._dark, (0, 0))

    def draw_play(self, surf):
        shx, shy = self.particles.shake_off
        ox, oy = self.cam.x + shx, self.cam.y + shy
        season = self.time.season
        self.world.draw_ground(surf, ox, oy, season, self.t)
        # подсветка цели
        if not self.panel and not self.transition and not self.player.fishing:
            tx, ty = self.target_tile()
            ok, action, _ = self.evaluate(tx, ty)
            r = pygame.Rect(tx * T - ox + 3, ty * T - oy + 3, T - 6, T - 6)
            pulse = 0.6 + 0.4 * math.sin(self.t * 6)
            col = (*C.C["leaf"], int(200 * pulse)) if ok else (*C.C["red"], int(130 * pulse))
            tmp = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(tmp, col, tmp.get_rect(), 3, border_radius=8)
            surf.blit(tmp, r.topleft)
            s = self.sel_slot()
            if ok and action == "plant":
                img = spr.SP["crop"][(s["id"], 4)].copy()
                img.set_alpha(100)
                surf.blit(img, (tx * T - ox, (ty + 1) * T - oy - img.get_height()))
        if self.tile_flash:
            tf = self.tile_flash
            r = pygame.Rect(tf["tx"] * T - ox, tf["ty"] * T - oy, T, T)
            tmp = pygame.Surface(r.size, pygame.SRCALPHA)
            tmp.fill((220, 70, 60, int(120 * tf["t"] / 0.3)))
            surf.blit(tmp, r.topleft)
        # собираем y-сортированные объекты
        draws = self.world.get_drawables(ox, oy, season, self.t)
        draws.append((self.keeper.y, lambda s: self.keeper.draw(s, ox, oy, self.t)))
        for c in self.chickens:
            draws.append((c.y, lambda s, c=c: c.draw(s, ox, oy, self.t)))
        draws.append((self.cat.y, lambda s: self.cat.draw(s, ox, oy, self.t)))
        for e in self.eggs:
            bob = math.sin(e["t"] * 3) * 2
            draws.append((e["y"], lambda s, e=e, b=bob: s.blit(spr.SP["egg"], (e["x"] - ox - 11, e["y"] - oy - 20 + b))))
        f = self.player.fishing
        if f:
            bob = 4 * math.sin(f["t"] * 26) if f["phase"] == "bite" else math.sin(self.t * 2.4) * 1.5
            draws.append((f["by"], lambda s: s.blit(spr.SP["bobber"], (f["bx"] - ox - 6, f["by"] - oy - 6 + bob))))
        draws.append((self.player.y, lambda s: self.player.draw(s, ox, oy, self.t,
                      self.sel_slot()["id"] if self.sel_slot()["kind"] == "seed" else None,
                      -35 if f else None)))
        draws.sort(key=lambda d: d[0])
        for _, fn in draws:
            fn(surf)
        if f:
            hx = self.player.x - ox + (12 if self.player.facing[0] >= 0 else -12)
            hy = self.player.y - oy - 24
            pygame.draw.line(surf, (235, 235, 225), (hx, hy), (f["bx"] - ox, f["by"] - oy - 4), 1)
            if f["phase"] == "bite":
                fonts.draw(surf, "!", 26, C.C["danger"],
                           (f["bx"] - ox, f["by"] - oy - 34 + math.sin(self.t * 20) * 3), "center", bold=True, shadow=True)
        # подсказка взаимодействия в мире
        it = self.nearest_interact()
        if it and not self.panel:
            ui.draw_prompt(surf, it["x"] - ox, it["y"] - oy - 26, "E · " + it["label"].split(" · ")[-1])
        # тени облаков
        if self.time.weather in ("cloud", "rain", "storm", "snow"):
            for i in range(2):
                cx = (self.t * 14 + i * 900) % (C.MAP_W * T + 500) - 250
                surf.blit(spr.SP["shadow"], (cx - ox, 200 + i * 520 - oy))
        self.particles.draw(surf, ox, oy)
        self.particles.draw_weather(surf)
        self.draw_light(surf, ox, oy)
        if self.flash > 0:
            tmp = pygame.Surface((C.W, C.H), pygame.SRCALPHA)
            tmp.fill((240, 244, 255, int(self.flash)))
            surf.blit(tmp, (0, 0))
        if self.player.energy <= 20:
            vig = spr.SP["vignette"].copy()
            vig.set_alpha(int(120 + 90 * math.sin(self.t * 4)))
            surf.blit(vig, (0, 0))

    def draw_light(self, surf, ox, oy):
        alpha = self.time.darkness()
        warm = self.time.warm_tint()
        if warm > 0:
            tmp = pygame.Surface((C.W, C.H), pygame.SRCALPHA)
            tmp.fill((255, 150, 70, warm))
            surf.blit(tmp, (0, 0))
        if alpha <= 4:
            return
        d = self._dark
        d.fill((8, 12, 40, alpha))
        lights = [(x, y, 150, 200) for x, y in self.world.lamps]
        lights.append((DOOR_PX[0] + 26, DOOR_PX[1] - 60, 90, 130))   # окно дома
        lights.append((31.5 * T, 5.4 * T, 120, 150))                 # прилавок
        lights.append((self.player.x, self.player.y - 20, 110, 140))  # фонарь игрока
        for x, y, r, st in lights:
            mask = spr.make_light(r, st)
            d.blit(mask, (x - ox - r, y - oy - r), special_flags=pygame.BLEND_RGBA_SUB)
        surf.blit(d, (0, 0))
        glow = spr.SP["glow"]
        for x, y in self.world.lamps:
            surf.blit(glow, (x - ox - 64, y - oy - 64), special_flags=pygame.BLEND_RGBA_ADD)