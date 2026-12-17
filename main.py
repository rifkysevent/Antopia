import pygame
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE
from ui.app import GameApp

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()
    app = GameApp()
    running = True
    while running:
        # Batasi lonjakan delta-time setelah jeda/minimize agar entitas tidak teleport.
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                app.handle_event(event, screen.get_size())
        app.update(dt)
        app.draw(screen)
        pygame.display.flip()
    pygame.quit()

if __name__ == "__main__":
    main()
