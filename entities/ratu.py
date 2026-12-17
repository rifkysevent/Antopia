"""Ratu menjadi pusat koloni dan menetaskan semut."""
from entities.semut import Semut

class Ratu(Semut):
    def __init__(self, x, y, image=None):
        super().__init__(x, y, hp=100, speed=0, image=image, size=(58, 58))

    def update(self, dt, world):
        pass
