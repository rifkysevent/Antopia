"""Renderer latar map 2D; tema dan tantangan mengikuti data SRS."""
import random
import pygame
from settings import COLORS
from world.environment import TRAP_POSITIONS

PALETTES = {
    "grass": ((112, 157, 83), (91, 137, 71), (144, 177, 99)),
    "beach": ((220, 190, 132), (205, 170, 111), (238, 211, 158)),
    "swamp": ((100, 126, 76), (75, 105, 68), (132, 143, 83)),
    "cave": ((83, 82, 76), (60, 64, 61), (112, 103, 88)),
    "storm": ((90, 119, 128), (65, 94, 107), (126, 145, 143)),
}

class MapRenderer:
    def __init__(self, assets):
        self.assets = assets

    def draw(self, surface, rect, level):
        theme = level["theme"]
        base, patch, accent = PALETTES[theme]
        surface.fill(base, rect)
        # Pola tekstur sederhana yang konsisten dan tidak mengganggu keterbacaan.
        rng = random.Random(level["number"] * 91)
        for _ in range(520):
            x = rng.randint(rect.left, rect.right - 1)
            y = rng.randint(rect.top, rect.bottom - 1)
            radius = rng.choice((1, 2, 3, 4))
            color = rng.choice((patch, accent))
            pygame.draw.circle(surface, color, (x, y), radius)
        self._draw_theme_features(surface, rect, theme, rng)
        # Sarang selalu menjadi titik pusat koloni.
        nest = self.assets.get("Top-Down Rocky Anthill Nest.png", (142, 130))
        if nest:
            surface.blit(nest, (rect.left + 55, rect.centery - 65))

    def _draw_theme_features(self, surface, rect, theme, rng):
        if theme in ("swamp", "storm"):
            pond = self.assets.get("Cartoon Pond Tile with Rocks and Leaves.png", (150, 138))
            if pond:
                positions = [(rect.left + 330, rect.top + 80), (rect.left + 610, rect.top + 350)]
                if theme == "storm":
                    positions += [(rect.left + 730, rect.top + 95)]
                for pos in positions:
                    surface.blit(pond, pos)
        if theme == "grass":
            self._scatter_traps(surface, rect, "grass")
        elif theme == "beach":
            for _ in range(14):
                x = rng.randint(rect.left + 220, rect.right - 30); y = rng.randint(rect.top + 20, rect.bottom - 25)
                pygame.draw.ellipse(surface, (235, 220, 177), (x, y, 17, 9))
        elif theme == "swamp":
            self._scatter_traps(surface, rect, "swamp")
        elif theme == "cave":
            # Batu besar membentuk lorong berliku/labirin sederhana.
            for x, y, w, h in [(250, 35, 190, 35), (470, 145, 35, 190), (650, 300, 220, 35), (300, 500, 210, 32)]:
                pygame.draw.rect(surface, (48, 51, 49), (rect.left+x, rect.top+y, w, h), border_radius=12)
            fog = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            fog.fill((190, 190, 185, 42)); surface.blit(fog, rect.topleft)
        elif theme == "storm":
            for y in range(rect.top + 25, rect.bottom, 85):
                pygame.draw.arc(surface, (157, 184, 188), (rect.left+210, y, rect.width-250, 34), 0, 3.14, 2)

    
    def _scatter_traps(self, surface, rect, theme):
        trap = self.assets.get("thorn_trap.png", (48, 44))

        if not trap:
            return

        positions = TRAP_POSITIONS.get(theme, [])

        for x, y in positions:
            trap_rect = trap.get_rect(
                center=(rect.left + x, rect.top + y)
            )

            surface.blit(trap, trap_rect)


    def _draw_food(self, surface, rect, rng, theme):
        colors = {"grass": (245, 190, 67), "beach": (224, 117, 55), "swamp": (210, 190, 82), "cave": (224, 177, 83), "storm": (235, 193, 90)}
        for _ in range(24):
            x = rng.randint(rect.left + 230, rect.right - 28); y = rng.randint(rect.top + 25, rect.bottom - 25)
            pygame.draw.circle(surface, (105, 77, 43), (x+2, y+3), 7)
            pygame.draw.circle(surface, colors[theme], (x, y), 7)
