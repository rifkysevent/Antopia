"""Prajurit melindungi koloni dan mengejar kepiting di sekitar feromon bahaya."""
from entities.semut import Semut


class Prajurit(Semut):
    def __init__(self, x, y, image=None):
        super().__init__(x, y, hp=24, speed=76, image=image, size=(31, 31))
        self.attack_cooldown = 0.0

    def update(self, dt, world):
        if not self.alive:
            return
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        danger = world.strongest_danger(self.pos)
        # Prajurit tetap menjaga radius sarang saat tidak ada ancaman yang ditandai.
        patrol_target = danger if danger is not None else world.nest_pos
        radius = 175 if danger is not None else 105
        nearest = world.nearest_crab(self.pos, radius=radius)
        if nearest is not None:
            if self.pos.distance_to(nearest.pos) < 34:
                if self.attack_cooldown <= 0:
                    nearest.terima_damage(7)
                    world.deposit_danger(nearest.pos)
                    self.attack_cooldown = 0.55
                return
            patrol_target = nearest.pos
        
        self._move_to(
            patrol_target,
            dt,
            world.movement_multiplier(self.pos),
            world
        )

