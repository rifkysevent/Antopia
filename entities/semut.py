"""Kelas induk semut."""
from entities.entitas import Entitas

class Semut(Entitas):
    """Entitas semut dengan arah dan gerak dasar."""
    def __init__(self, x, y, hp=10, speed=55, image=None, size=(28, 28)):
        super().__init__(x, y, hp, speed, image, size)
        self.target = None
        self.carrying = False

    
    def _move_to(self, target, dt, multiplier=1.0, world=None):
        return self.gerak_halus(
            target,
            dt,
            multiplier,
            world
        )


    def update(self, dt, world):
        raise NotImplementedError("Kelas Semut harus diimplementasikan oleh jenis semut turunannya.")
