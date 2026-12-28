import pygame

_path = None
_fonts = {}
_cache = {}


def init():
    global _path
    for name in ("arial", "dejavusans", "verdana", "tahoma",
                 "liberationsans", "freesans", "notosans", "segoeui"):
        p = pygame.font.match_font(name)
        if p:
            _path = p
            break


def get(size, bold=False):
    key = (size, bold)
    f = _fonts.get(key)
    if f is None:
        f = pygame.font.Font(_path, size) if _path else pygame.font.Font(None, size)
        f.set_bold(bold)
        _fonts[key] = f
    return f


def render(text, size, color, bold=False):
    key = (text, size, tuple(color), bold)
    s = _cache.get(key)
    if s is None:
        if len(_cache) > 1400:
            _cache.clear()
        s = get(size, bold).render(text, True, color)
        _cache[key] = s
    return s


def measure(text, size, bold=False):
    return get(size, bold).size(text)


def draw(surf, text, size, color, pos, anchor="topleft", bold=False, shadow=False):
    s = render(text, size, color, bold)
    r = s.get_rect(**{anchor: pos})
    if shadow:
        sh = render(text, size, (16, 20, 14), bold)
        surf.blit(sh, (r.x + 1, r.y + 2))
    surf.blit(s, r)
    return r