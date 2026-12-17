"""Kelas abstrak dasar seluruh makhluk dalam simulasi."""
from abc import ABC, abstractmethod
import pygame

class Entitas(ABC):
    """Menyimpan posisi, HP, dan perilaku umum entitas."""
    def __init__(self, x, y, hp=10, speed=50, image=None, size=(32, 32)):
        self.x, self.y = float(x), float(y)
        self.__hp = int(hp)
        self._kecepatan = float(speed)
        self.image = image
        self.size = size
        self.alive = True
        self.velocity = pygame.Vector2(0, 0)
        self.angle = 0
        self.rotated_image = None
        self.last_angle = None
        self.rotation_offset = -90

    @property
    def hp(self):
        return self.__hp

    @hp.setter
    def hp(self, value):
        self.__hp = max(0, int(value))
        if self.__hp == 0:
            self.alive = False

    @property
    def pos(self):
        return pygame.Vector2(self.x, self.y)

    def terima_damage(self, damage):
        self.hp = self.hp - max(0, int(damage))

    
    def gerak_halus(self, target, dt, multiplier=1.0, world=None):
        direction = pygame.Vector2(target) - self.pos

        if direction.length_squared() < 1:
            self.velocity *= 0
            return True

        max_speed = self._kecepatan * multiplier

        desired_velocity = direction.normalize() * min(
            max_speed,
            direction.length() / max(dt, 0.001)
        )

        self.velocity = self.velocity.lerp(
            desired_velocity,
            min(1.0, 8.0 * dt)
        )

        if self.velocity.length_squared() > 4:
            import math

            self.angle = -math.degrees(
                math.atan2(self.velocity.y, self.velocity.x)
            ) + self.rotation_offset

        # ==========================================
        # COLLISION TEMBOK
        # ==========================================
        next_x = self.x + self.velocity.x * dt
        next_y = self.y + self.velocity.y * dt

        if world is not None:
            margin = max(self.size) // 2

            # Batas map
            next_x = max(
                margin,
                min(world.width - margin, next_x)
            )

            next_y = max(
                margin,
                min(world.height - margin, next_y)
            )

            # Cek gerakan horizontal
            horizontal_pos = pygame.Vector2(next_x, self.y)

            if world.environment.is_blocked(
                horizontal_pos,
                margin=margin
            ):
                self.velocity.x *= -0.4
                next_x = self.x

            # Cek gerakan vertikal
            vertical_pos = pygame.Vector2(next_x, next_y)

            if world.environment.is_blocked(
                vertical_pos,
                margin=margin
            ):
                self.velocity.y *= -0.4
                next_y = self.y

        self.x = next_x
        self.y = next_y

        return direction.length() < 13


    def gambar(self, surface):
        if self.image:
            if self.last_angle is None or abs(self.angle - self.last_angle) > 3:
                self.rotated_image = pygame.transform.rotate(
                    self.image, self.angle
                )
                self.last_angle = self.angle

            rect = self.rotated_image.get_rect(
                center=(round(self.x), round(self.y))
            )
            surface.blit(self.rotated_image, rect)
        else:
            pygame.draw.circle(
                surface, (90, 50, 35),
                (round(self.x), round(self.y)), 9
            )

    @abstractmethod
    def update(self, dt, world):
        """Perbarui perilaku entitas."""
        raise NotImplementedError
