"""Kepiting menyerang semut terdekat; kepiting boss lebih kuat dan lambat."""
from entities.entitas import Entitas


class Kepiting(Entitas):
    def __init__(self, x, y, image=None, boss=False):
        super().__init__(x, y, hp=55 if boss else 22, speed=31 if boss else 39,
                         image=image, size=(54, 54) if boss else (37, 37))
        self.damage = 14 if boss else 8
        self.cooldown = 0.0
        self.boss = boss
        self.target_refresh = 0.0
        self.cached_target = None
        self.trap_cooldowns = {}

    def update(self, dt, world):
        if not self.alive:
            return
        self.cooldown = max(0.0, self.cooldown - dt)
        self.target_refresh -= dt
        if self.target_refresh <= 0 or self.cached_target is None or not self.cached_target.alive:
            self.cached_target = world.nearest_ant(self.pos, 75 if self.boss else 58)
            self.target_refresh = 0.35
        target = self.cached_target if self.cached_target is not None else world.queen
        distance = self.pos.distance_to(target.pos)
        attack_range = 34 if self.boss else 27
        if distance < attack_range:
            if self.cooldown <= 0:
                target.terima_damage(self.damage)
                world.deposit_danger(self.pos)
                self.cooldown = 1.15 if self.boss else 1.0
        else:
            
            self._move_to(
                target.pos,
                dt,
                world.movement_multiplier(self.pos),
                world
            )


    
    def _move_to(self, target, dt, multiplier=1.0, world=None):
        return self.gerak_halus(
            target,
            dt,
            multiplier,
            world
        )

