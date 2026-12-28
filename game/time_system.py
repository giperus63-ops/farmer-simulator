import random
from . import config as C
from .utils import clamp, weighted


WEATHER_WEIGHTS = {
    0: [("sun", 50), ("cloud", 25), ("rain", 25)],
    1: [("sun", 55), ("cloud", 20), ("storm", 25)],
    2: [("sun", 30), ("cloud", 35), ("rain", 35)],
    3: [("snow", 50), ("cloud", 30), ("sun", 20)],
}


class TimeSystem:
    def __init__(self, rng=None):
        self.day = 1
        self.minutes = float(C.DAY_START)
        self.weather = self.roll(0, rng)
        self.tomorrow = self.roll(0, rng)

    def roll(self, season, rng=None):
        return weighted(WEATHER_WEIGHTS[season], rng or random)

    @property
    def season(self): return ((self.day - 1) // C.SEASON_DAYS) % 4

    @property
    def dos(self): return ((self.day - 1) % C.SEASON_DAYS) + 1

    @property
    def year(self): return (self.day - 1) // (C.SEASON_DAYS * 4) + 1

    @property
    def hour(self): return (self.minutes / 60) % 24

    def is_day(self): return 6 <= self.hour < 20

    def update(self, dt):
        self.minutes += C.MIN_PER_SEC * dt

    def new_day(self, rng):
        self.day += 1
        self.minutes = float(C.DAY_START)
        self.weather = self.tomorrow
        self.tomorrow = self.roll(self.season, rng)

    def darkness(self):
        m = self.minutes
        a = 0.0
        if m < 7.5 * 60:                       # рассвет
            a = 110 * (1 - (m - C.DAY_START) / 90)
        elif m >= 17.5 * 60:                   # закат → ночь
            a = 165 * clamp((m - 17.5 * 60) / (3.5 * 60), 0, 1)
        dim = {"cloud": 26, "rain": 52, "storm": 72, "snow": 22}.get(self.weather, 0)
        if self.season == 3:
            dim += 12
        return int(clamp(a + dim, 0, 200))

    def warm_tint(self):
        m = self.minutes
        if 17 * 60 <= m < 19.5 * 60:
            return int(34 * (1 - abs((m - 18.2 * 60) / (1.3 * 60))))
        if C.DAY_START <= m < 7.5 * 60:
            return int(28 * (1 - (m - C.DAY_START) / 90))
        return 0

    def serialize(self):
        return {"day": self.day, "minutes": self.minutes,
                "weather": self.weather, "tomorrow": self.tomorrow}

    def apply(self, d):
        self.day = d["day"]
        self.minutes = d["minutes"]
        self.weather = d["weather"]
        self.tomorrow = d["tomorrow"]