"""Komponen gambar UI sederhana."""
import pygame
from settings import COLORS

def draw_text(surface, text, font, color, pos, center=False):
    image = font.render(str(text), True, color)
    rect = image.get_rect()
    if center: rect.center = pos
    else: rect.topleft = pos
    surface.blit(image, rect)
    return rect

def button(surface, rect, label, font, active=True):
    color = COLORS["green"] if active else (155, 153, 139)
    pygame.draw.rect(surface, color, rect, border_radius=13)
    pygame.draw.rect(surface, (255,255,255), rect, 2, border_radius=13)
    draw_text(surface, label, font, COLORS["white"], rect.center, center=True)
