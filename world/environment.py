"""Aturan lingkungan khusus untuk setiap map."""
import math
import pygame


# Posisi jebakan duri berdasarkan koordinat map.
# Koordinat menggunakan titik tengah jebakan.

TRAP_POSITIONS = {
    "grass": [
        (330, 140),
        (520, 360),
        (760, 560),
    ],
    "swamp": [
        (330, 120),
        (520, 270),
        (720, 420),
        (830, 580),
        (450, 600),
    ],
}


class LingkunganMap:
    def __init__(self, level, width, height):
        self.theme = level["theme"]
        self.width, self.height = width, height
        self.elapsed = 0.0
        self.tide_active = False
        self.tide_cycle = 22.0
        self.tide_duration = 5.0
        self.tide_flash = 0.0
        self.blocked_rects = []
        self.slow_zones = []
        if self.theme == "swamp":
            self.slow_zones = [(390, 180, 78), (650, 500, 88), (790, 230, 55)]
        elif self.theme == "storm":
            self.slow_zones = [(360, 160, 78), (650, 500, 92)]
        elif self.theme == "cave":
            self.blocked_rects = [
                pygame.Rect(250, 35, 190, 35), pygame.Rect(470, 145, 35, 190),
                pygame.Rect(650, 300, 220, 35), pygame.Rect(300, 500, 210, 32),
            ]

    def update(self, dt):
        self.elapsed += dt
        if self.theme == "storm":
            phase = self.elapsed % self.tide_cycle
            active = phase >= self.tide_cycle - self.tide_duration
            started = active and not self.tide_active
            self.tide_active = active
            if started:
                self.tide_flash = self.tide_duration
            self.tide_flash = max(0.0, self.tide_flash - dt)
            return started
        return False

    def movement_multiplier(self, pos):
        if self.theme in ("swamp", "storm"):
            for x, y, radius in self.slow_zones:
                if pygame.Vector2(x, y).distance_to(pos) < radius:
                    return 0.48 if self.theme == "swamp" else 0.72
        if self.theme == "storm" and self.tide_active:
            return 0.62
        return 1.0

    def is_blocked(self, pos, margin=12):
        point = pygame.Vector2(pos)
        return any(rect.inflate(margin * 2, margin * 2).collidepoint(point) for rect in self.blocked_rects)

    def draw_effects(self, surface):
        if self.theme == "cave":
            veil = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            veil.fill((25, 28, 31, 42))
            surface.blit(veil, (0, 0))
        if self.theme == "storm" and self.tide_active:
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((45, 115, 160, 72))
            surface.blit(overlay, (0, 0))
            for y in range(35, self.height, 75):
                pygame.draw.arc(surface, (190, 225, 235), (15, y, self.width-30, 30), 0, math.pi, 2)
