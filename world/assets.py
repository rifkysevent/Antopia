"""Pemuatan dan penskalaan aset PNG."""
from pathlib import Path
import pygame

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "images"

class AssetStore:
    def __init__(self):
        self.images = {}
        for path in ASSET_DIR.glob("*.png"):
            try:
                self.images[path.name] = pygame.image.load(str(path)).convert_alpha()
            except pygame.error:
                pass

    def get(self, filename, size=None):
        image = self.images.get(filename)
        if image is None:
            return None
        if size:
            return pygame.transform.smoothscale(image, size)
        return image
