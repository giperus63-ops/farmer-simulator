import random
from .items import ITEMS
from .crops import CROPS
from .utils import irand, pick


class Orders:
    MAX = 3

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.list = []

    def _pool(self, level, has_chickens):
        pool = [cid for cid, cd in CROPS.items() if cd.unlock <= level]
        pool += ["fish_crucian", "wood", "stone", "fiber"]
        if has_chickens:
            pool.append("egg")
        if level >= 2:
            pool.append("fish_perch")
        return pool

    def generate(self, level, has_chickens):
        id = pick(self._pool(level, has_chickens))
        it = ITEMS[id]
        if it.kind == "material":
            qty = irand(4, 8)
        elif id == "pumpkin":
            qty = irand(1, 2)
        elif it.kind == "fish":
            qty = irand(1, 3)
        elif id == "egg":
            qty = irand(2, 4)
        else:
            qty = irand(2, 4)
        reward = int(it.sell * qty * 1.5 + 30 + level * 10)
        reward = (reward + 4) // 5 * 5
        return {"item": id, "qty": qty, "reward": reward, "days": irand(2, 4)}

    def fill(self, level, has_chickens):
        while len(self.list) < self.MAX:
            self.list.append(self.generate(level, has_chickens))

    def daily_tick(self):
        expired = 0
        for o in self.list:
            o["days"] -= 1
        keep = []
        for o in self.list:
            if o["days"] <= 0:
                expired += 1
            else:
                keep.append(o)
        self.list = keep
        return expired

    def replace(self, idx, level, has_chickens):
        self.list[idx] = self.generate(level, has_chickens)

    def serialize(self): return [dict(o) for o in self.list]
    def apply(self, data): self.list = [dict(o) for o in data]


class Levels:
    UNLOCKS = {2: "помидоры", 3: "клубнику", 4: "тыквы", 5: "заказы на окуня"}

    def __init__(self):
        self.xp = 0
        self.level = 1

    def need(self): return 70 + (self.level - 1) * 60

    def add(self, n):
        gained = []
        if self.level >= 10:
            return gained
        self.xp += n
        while self.level < 10 and self.xp >= self.need():
            self.xp -= self.need()
            self.level += 1
            gained.append(self.level)
        if self.level >= 10:
            self.xp = 0
        return gained

    def serialize(self): return {"xp": self.xp, "level": self.level}
    def apply(self, d): self.xp, self.level = d["xp"], d["level"]