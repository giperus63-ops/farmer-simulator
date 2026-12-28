class CropDef:
    def __init__(self, id, name, seed_price, sell, grow, seasons, xp, unlock,
                 energy, color, regrow=0):
        self.id = id
        self.name = name
        self.seed_price = seed_price
        self.sell = sell
        self.grow = grow
        self.seasons = seasons
        self.xp = xp
        self.unlock = unlock
        self.energy = energy
        self.color = color
        self.regrow = regrow


CROPS = {
    "carrot":     CropDef("carrot", "Морковь", 20, 45, 4, (0, 1, 2), 8, 1, 12, (238, 130, 44)),
    "potato":     CropDef("potato", "Картофель", 30, 70, 6, (0, 1), 12, 1, 16, (196, 156, 100)),
    "tomato":     CropDef("tomato", "Помидор", 50, 95, 7, (0, 1), 14, 2, 14, (224, 66, 52), regrow=3),
    "strawberry": CropDef("strawberry", "Клубника", 80, 120, 8, (0,), 18, 3, 18, (232, 62, 88), regrow=3),
    "pumpkin":    CropDef("pumpkin", "Тыква", 100, 260, 10, (2,), 30, 4, 26, (238, 140, 40)),
}


class Crop:
    __slots__ = ("id", "progress", "withered")

    def __init__(self, id, progress=0.0, withered=False):
        self.id = id
        self.progress = progress
        self.withered = withered

    @property
    def d(self): return CROPS[self.id]

    @property
    def mature(self): return not self.withered and self.progress >= self.d.grow

    @property
    def stage(self):
        if self.withered:
            return -1
        if self.progress >= self.d.grow:
            return 4
        return int(self.progress / self.d.grow * 4)

    def serialize(self):
        return {"id": self.id, "p": round(self.progress, 2), "w": self.withered}

    @staticmethod
    def load(d):
        return Crop(d["id"], d.get("p", 0), d.get("w", False))