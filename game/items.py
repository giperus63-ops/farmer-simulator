from .crops import CROPS


class ItemDef:
    def __init__(self, id, name, kind, sell, desc, buy=None, energy=0, color=(200, 200, 200), crop=None):
        self.id = id
        self.name = name
        self.kind = kind      # seed / crop / fish / animal / material / feed
        self.sell = sell
        self.buy = buy
        self.energy = energy
        self.desc = desc
        self.color = color
        self.crop = crop


ITEMS = {}
for cd in CROPS.values():
    ITEMS["seed_" + cd.id] = ItemDef(
        "seed_" + cd.id, f"Семена: {cd.name.lower()}", "seed", max(4, cd.seed_price // 4),
        f"Растёт {cd.grow} дн. при поливе." + (f" плодоносит снова каждые {cd.regrow} дн." if cd.regrow else ""),
        buy=cd.seed_price, color=cd.color, crop=cd.id)
    ITEMS[cd.id] = ItemDef(
        cd.id, cd.name, "crop", cd.sell, "Свежий урожай с вашей фермы.",
        energy=cd.energy, color=cd.color)

ITEMS.update({
    "fish_crucian": ItemDef("fish_crucian", "Карась", "fish", 35, "Обычный обитатель пруда.", energy=10, color=(150, 170, 190)),
    "fish_perch":   ItemDef("fish_perch", "Окунь", "fish", 60, "Полосатый хищник.", energy=14, color=(120, 160, 90)),
    "fish_pike":    ItemDef("fish_pike", "Щука", "fish", 150, "Редкий трофей! Гордость рыбака.", energy=22, color=(90, 120, 80)),
    "egg":          ItemDef("egg", "Яйцо", "animal", 55, "Снесено счастливой курицей.", energy=12, color=(244, 238, 220)),
    "feed":         ItemDef("feed", "Корм для кур", "feed", 5, "Насыпьте в кормушку — утром будут яйца.", buy=15, color=(220, 190, 110)),
    "wood":         ItemDef("wood", "Древесина", "material", 8, "Ветки после уборки поля.", color=(150, 110, 70)),
    "stone":        ItemDef("stone", "Камень", "material", 6, "Разбит киркой на грядках.", color=(150, 150, 150)),
    "fiber":        ItemDef("fiber", "Волокно", "material", 4, "Срезанная трава. Пойдёт на заказы.", color=(120, 170, 90)),
})

KIND_NAMES = {"seed": "Семена", "crop": "Урожай", "fish": "Рыба",
              "animal": "Продукт", "material": "Материал", "feed": "Корм"}
SELLABLE_KINDS = ("crop", "fish", "animal", "material")


class Inventory:
    def __init__(self, data=None):
        self.d = dict(data or {})

    def count(self, id): return self.d.get(id, 0)

    def add(self, id, n=1):
        self.d[id] = self.d.get(id, 0) + n

    def remove(self, id, n=1):
        if self.d.get(id, 0) < n:
            return False
        self.d[id] -= n
        if self.d[id] <= 0:
            del self.d[id]
        return True

    def items_sorted(self):
        order = {"seed": 0, "crop": 1, "fish": 2, "animal": 3, "feed": 4, "material": 5}
        return sorted(self.d.items(), key=lambda kv: (order[ITEMS[kv[0]].kind], ITEMS[kv[0]].name))

    def sellable(self):
        return [(id, n) for id, n in self.items_sorted() if ITEMS[id].kind in SELLABLE_KINDS]

    def serialize(self): return dict(self.d)