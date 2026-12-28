import sys
import pygame
from game import config as C
from game import fonts, sprites
from game.game import Game

def main():
    pygame.mixer.pre_init(44100, -16, 2, 1024)
    pygame.init()
    pygame.display.set_caption("Тихий Луг — симулятор фермы")
    try:
        screen = pygame.display.set_mode((C.W, C.H), pygame.SCALED)
    except Exception:
        screen = pygame.display.set_mode((C.W, C.H))
    fonts.init()
    sprites.init()
    icon = pygame.transform.scale(sprites.SP["item"]["carrot"], (32, 32))
    pygame.display.set_icon(icon)
    game = Game(screen)
    clock = pygame.time.Clock()
    while game.running:
        dt = min(clock.tick(C.FPS) / 1000.0, 0.05)
        for e in pygame.event.get():
            game.handle(e)
        game.update(dt)
        game.draw(screen)
        pygame.display.flip()
    game.on_quit()
    pygame.quit()
    sys.exit(0)

if __name__ == "__main__":
    main()