"""Semut pekerja mencari, membawa, dan mengantar makanan."""
from entities.semut import Semut

class Pekerja(Semut):
    def __init__(self, x, y, image=None):
        super().__init__(x, y, hp=12, speed=62, image=image, size=(27, 27))
        self.state = "mencari"
        self.food_target = None

    def update(self, dt, world):
        if not self.alive:
            return
        if self.state == "mencari":
            if self.food_target is None or self.food_target not in world.food_positions:
                self.food_target = world.nearest_food(self.pos)
            if self.food_target is not None and world.move_worker(self, self.food_target, "food", dt):
                world.food_positions.remove(self.food_target)
                self.carrying = True
                self.state = "pulang"
                self.food_target = None
        else:
            if world.move_worker(self, world.nest_pos, "home", dt):
                self.carrying = False
                self.state = "mencari"
                world.delivered += 1
                world.food_collected += 1
                world.stored_food += 1
                world.deposit_home_pheromone(self.pos)
        world.deposit_pheromone(self.pos, "food" if self.carrying else "home")
