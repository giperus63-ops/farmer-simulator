"""Процедурный звук: синтез SFX, шум дождя, птицы/сверчки, генеративная музыка."""
import math
import random
from array import array
import pygame
from .utils import clamp

SR = 44100


def _sound(fn, dur, vol=0.6):
    n = int(SR * dur)
    buf = array("h")
    for i in range(n):
        p = i / n
        v = clamp(fn(i / SR, p), -1.0, 1.0) * vol
        s = int(v * 32767)
        buf.append(s)
        buf.append(s)
    return pygame.mixer.Sound(buffer=buf.tobytes())


def _sin(f, t): return math.sin(2 * math.pi * f * t)


def _glide(f1, f2, t, p):  # линейный глиссандо, фаза = интеграл частоты
    return math.sin(2 * math.pi * (f1 * t + (f2 - f1) * t * p / 2))


def _env(p, decay=2.0, attack=0.02):
    return min(1.0, p / max(attack, 1e-6)) * (1 - p) ** decay


def _noise_fn(k=0.2, seed=1):
    r = random.Random(seed)
    state = [0.0]
    def fn(t, p):
        state[0] += (r.uniform(-1, 1) - state[0]) * k
        return state[0]
    return fn


def _seq(notes, step):
    def fn(t, p):
        idx = min(int(t / step), len(notes) - 1)
        lt = t - idx * step
        lp = lt / step
        return _sin(notes[idx], lt) * _env(lp, 2.4, 0.01)
    return fn


class Audio:
    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.muted = False
        self.master = 0.8
        self.music_vol = 0.5
        self.sounds = {}
        self.notes = {}
        self.bass = {}
        self._cd = {}
        self._mel_t = 0.6
        self._bass_t = 1.0
        self._bird_t = 3.0
        self._cricket_t = 4.0
        self._mel_idx = 4
        self._rain_vol = 0.0
        self.rain_ch = None
        if not self.ok:
            return
        try:
            pygame.mixer.set_num_channels(16)
            self._build()
            self.rain_ch = pygame.mixer.Channel(15)
            self.rain_ch.play(self.sounds["_rain"], loops=-1)
            self.rain_ch.set_volume(0)
        except Exception:
            self.ok = False

    def _build(self):
        S = self.sounds
        S["click"] = _sound(lambda t, p: (1 if _sin(880, t) > 0 else -1) * _env(p, 3), 0.05, 0.35)
        S["open"] = _sound(lambda t, p: _glide(480, 700, t, p) * _env(p, 2), 0.09, 0.4)
        S["close"] = _sound(lambda t, p: _glide(700, 460, t, p) * _env(p, 2), 0.09, 0.35)
        nz = _noise_fn(0.22, 3)
        S["till"] = _sound(lambda t, p: 0.7 * nz(t, p) * _env(p, 3) + 0.6 * _sin(88, t) * _env(p, 2.5), 0.13, 0.7)
        S["plant"] = _sound(lambda t, p: _glide(330, 170, t, p) * _env(p, 2), 0.12, 0.55)
        nw = _noise_fn(0.12, 5)
        S["water"] = _sound(lambda t, p: nw(t, p) * math.sin(math.pi * p), 0.3, 0.5)
        nb = _noise_fn(0.3, 7)
        S["refill"] = _sound(lambda t, p: (0.7 * nb(t, p) + 0.25 * _sin(300 + 120 * _sin(18, t), t)) * math.sin(math.pi * p), 0.4, 0.55)
        S["harvest"] = _sound(lambda t, p: (_sin(523, t) * (p < 0.5) + _sin(784, t) * (0.2 < p < 0.75) + _sin(1568, t) * (p > 0.45) * 0.6) * _env(p, 1.6), 0.24, 0.5)
        S["coin"] = _sound(lambda t, p: (_sin(1318, t) if p < 0.35 else _sin(1760, t)) * _env(p, 1.4), 0.2, 0.45)
        S["error"] = _sound(lambda t, p: (1 if _sin(140, t) > 0 else -1) * _env(p, 2), 0.14, 0.3)
        ne = _noise_fn(0.5, 9)
        S["eat"] = _sound(lambda t, p: ne(t, p) * ((p < 0.3) or (0.45 < p < 0.75)) * _env(p, 1.2), 0.26, 0.5)
        S["level"] = _sound(_seq([523, 659, 784, 1047], 0.12), 0.5, 0.5)
        S["sleep"] = _sound(lambda t, p: _glide(880, 440, t, p) * _env(p, 1.2, 0.05), 0.8, 0.4)
        S["wake"] = _sound(_seq([392, 523, 659], 0.13), 0.42, 0.45)
        S["cluck"] = _sound(lambda t, p: (1 if _glide(680, 940, t, min(p * 2, 1)) * (1 + 0.3 * _sin(40, t)) > 0 else -1) * _env(p, 2.5), 0.16, 0.28)
        S["purr"] = _sound(lambda t, p: _sin(85, t) * (0.5 + 0.5 * _sin(24, t)) * math.sin(math.pi * p), 0.55, 0.5)
        ns = _noise_fn(0.35, 11)
        S["splash"] = _sound(lambda t, p: ns(t, p) * _env(p, 2.2, 0.005), 0.26, 0.55)
        S["bite"] = _sound(lambda t, p: _sin(1050, t) * ((p < 0.3) or (0.5 < p < 0.8)) * _env(p, 1), 0.16, 0.5)
        S["catch"] = _sound(lambda t, p: (ns(t, p) * (p < 0.4) + (_sin(1318, t) if p < 0.7 else _sin(1760, t)) * (p > 0.35)) * _env(p, 1.3), 0.34, 0.55)
        nt = _noise_fn(0.05, 13)
        S["thunder"] = _sound(lambda t, p: nt(t, p) * (1 - p) ** 1.6, 1.5, 0.85)
        S["pop"] = _sound(lambda t, p: _glide(560, 900, t, p) * _env(p, 2.5), 0.07, 0.45)
        S["pet"] = _sound(lambda t, p: (_glide(700, 950, t, p) if p < 0.5 else _glide(900, 1150, t - 0.06, p)) * _env(p, 1.6), 0.14, 0.4)
        S["order"] = _sound(_seq([659, 880, 1109], 0.1), 0.32, 0.45)
        S["save"] = _sound(_seq([660, 990], 0.09), 0.2, 0.35)
        nst = _noise_fn(0.4, 15)
        S["step"] = _sound(lambda t, p: nst(t, p) * _env(p, 3), 0.05, 0.16)
        S["cut"] = _sound(lambda t, p: nst(t, p) * _env(p, 4, 0.004) + 0.3 * _glide(900, 500, t, p) * _env(p, 3), 0.1, 0.4)
        S["stone"] = _sound(lambda t, p: 0.8 * nst(t, p) * _env(p, 4) + 0.6 * _sin(160, t) * _env(p, 3), 0.16, 0.65)
        S["bird"] = _sound(lambda t, p: _glide(2600, 3300, t, p) * ((p < 0.35) or (0.5 < p < 0.85)) * _env(p, 1.2), 0.22, 0.25)
        S["cricket"] = _sound(lambda t, p: _sin(4300, t) * ((p * 6) % 1 < 0.5) * _env(p, 1), 0.3, 0.12)
        nr = _noise_fn(0.1, 17)
        S["_rain"] = _sound(lambda t, p: nr(t, p) * (0.85 + 0.15 * _sin(2.2, t)), 1.6, 0.6)
        # генеративная музыка: пентатоника + бас
        for m in (60, 62, 64, 67, 69, 72, 74, 76, 79, 81):
            f = 440 * 2 ** ((m - 69) / 12)
            self.notes[m] = _sound(lambda t, p, f=f: (math.sin(2 * math.pi * f * t) + 0.35 * math.sin(4 * math.pi * f * t)) * _env(p, 2.2, 0.008), 0.9, 0.5)
        for m in (36, 43, 45, 48):
            f = 440 * 2 ** ((m - 69) / 12)
            self.bass[m] = _sound(lambda t, p, f=f: math.sin(2 * math.pi * f * t) * _env(p, 1.4, 0.04), 1.1, 0.5)

    def play(self, name, vol=1.0):
        if not self.ok or self.muted:
            return
        now = pygame.time.get_ticks()
        if now - self._cd.get(name, -999) < 45:
            return
        self._cd[name] = now
        s = self.sounds.get(name)
        if s:
            s.set_volume(clamp(vol * self.master, 0, 1))
            s.play()

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted

    def update(self, dt, ctx):
        if not self.ok:
            return
        target = 0.0
        if not self.muted and ctx.get("scene") == "play" and ctx.get("weather") in ("rain", "storm"):
            target = 0.55 if ctx["weather"] == "storm" else 0.4
        self._rain_vol += (target - self._rain_vol) * min(1, 3 * dt)
        if self.rain_ch:
            self.rain_ch.set_volume(self._rain_vol * self.master)
        if self.muted:
            return
        # музыка
        self._mel_t -= dt
        if self._mel_t <= 0:
            self._mel_t = random.uniform(0.42, 0.85)
            if random.random() < 0.68:
                scale = sorted(self.notes)
                self._mel_idx = clamp(self._mel_idx + random.randint(-2, 2), 0, len(scale) - 1)
                s = self.notes[scale[self._mel_idx]]
                s.set_volume(0.16 * self.music_vol * self.master)
                s.play()
        self._bass_t -= dt
        if self._bass_t <= 0:
            self._bass_t = 2.4
            s = random.choice(list(self.bass.values()))
            s.set_volume(0.14 * self.music_vol * self.master)
            s.play()
        # птицы днём / сверчки ночью
        day = ctx.get("day", True)
        weather = ctx.get("weather", "sun")
        if day and weather in ("sun", "cloud"):
            self._bird_t -= dt
            if self._bird_t <= 0:
                self._bird_t = random.uniform(4, 9)
                self.play("bird", 0.5)
        elif not day and weather in ("sun", "cloud") and ctx.get("season") in (0, 1):
            self._cricket_t -= dt
            if self._cricket_t <= 0:
                self._cricket_t = random.uniform(3, 7)
                self.play("cricket", 0.6)