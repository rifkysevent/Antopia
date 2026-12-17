"""Simulasi level: koloni, makanan, feromon, dan gelombang kepiting."""
import random
import pygame
from entities import Pekerja, Prajurit, Ratu, Kepiting
from world.pheromone import PetaFeromon
from world.environment import LingkunganMap, TRAP_POSITIONS

class LevelSimulation:
    def __init__(self, level, assets, size=(980, 720)):
        self.level = level
        self.width, self.height = size
        self.rng = random.Random(level["number"] * 711)
        self.nest_pos = pygame.Vector2(130, self.height // 2)
        self.queen = Ratu(*self.nest_pos, assets.get("ant_queen.png", (58, 58)))
        self.workers = [Pekerja(135+self.rng.randint(-18,18), 360+self.rng.randint(-22,22),
                                assets.get("Stylized Orange-Brown Worker Ant Sprite.png", (27,27))) for _ in range(8)]
        self.soldiers = [Prajurit(115+self.rng.randint(-20,20), 360+self.rng.randint(-25,25),
                                  assets.get("Armored Ant Warrior with Spear and Shield.png", (31,31))) for _ in range(2)]
        self.soldier_image = assets.get("Armored Ant Warrior with Spear and Shield.png", (31, 31))
        self.crab_image = assets.get("Top-Down Spiked Red Crab Sprite.png", (37,37))
        self.environment = LingkunganMap(level, self.width, self.height)
        self.food_positions = []
        max_attempts = level["food"] * 30

        # ==========================================
        # PENEMPATAN MAKANAN SECARA RANDOM
        # ==========================================
        for _ in range(max_attempts):
            if len(self.food_positions) >= level["food"]:
                break

            pos = pygame.Vector2(
                self.rng.randint(255, self.width - 45),
                self.rng.randint(45, self.height - 45)
            )

            if (
                not self.environment.is_blocked(pos, margin=20)
                and all(
                    pos.distance_to(existing) > 18
                    for existing in self.food_positions
                )
            ):
                self.food_positions.append(pos)

        # ==========================================
        # POSISI CADANGAN JIKA MAKANAN BELUM CUKUP
        # ==========================================
        candidates = []

        if len(self.food_positions) < level["food"]:
            for y in range(55, self.height - 35, 25):
                for x in range(255, self.width - 35, 25):
                    pos = pygame.Vector2(x, y)

                    if (
                        not self.environment.is_blocked(pos, margin=20)
                        and all(
                            pos.distance_to(existing) > 18
                            for existing in self.food_positions
                        )
                    ):
                        candidates.append(pos)

            self.rng.shuffle(candidates)

            remaining = level["food"] - len(self.food_positions)

            self.food_positions.extend(
                candidates[:remaining]
            )

        self.food_total = 0
        self.food_collected = 0
        self.delivered = 0
        self.stored_food = 0
        self.pheromones = PetaFeromon(self.width, self.height)
        # Pemindaian feromon bahaya dibatasi agar tidak mengulang scan grid
        # untuk setiap prajurit pada setiap frame.
        self._danger_scan_timer = 0.0
        self._cached_danger = None
        self.environment_message = ""
        self.crabs = []
        self.crabs_remaining = level["crabs"]
        self.spawn_timer = 3.0
        self.elapsed = 0.0
        self.speed_multiplier = 1
        self.paused = False
        self.state = "playing"
        self.ui_message = ""
        self.boss_spawned = False
        self.boss_pending = level.get("boss", 0)
        self.ants_born = len(self.workers) + len(self.soldiers)
        self.ants_dead = 0
        self.crabs_defeated = 0
        self.obstacles = []
        if level["theme"] == "swamp":
            self.obstacles = [(390,180,75),(650,500,85)]
        elif level["theme"] == "storm":
            self.obstacles = [(360,160,75),(650,500,90)]

    def move_worker(self, worker, target, pheromone_kind, dt):
        """Gerakan pekerja lebih halus dengan mempertimbangkan feromon dan momentum."""
        direction = pygame.Vector2(target) - worker.pos

        if direction.length() < 13:
            return True

        candidates = []

        for dx, dy in (
            (-1, 0), (1, 0), (0, -1), (0, 1),
            (-1, -1), (1, -1), (-1, 1), (1, 1)
        ):
            candidate = worker.pos + pygame.Vector2(dx, dy) * 16

            candidate.x = max(12, min(self.width - 12, candidate.x))
            candidate.y = max(12, min(self.height - 12, candidate.y))

            if self.environment.is_blocked(candidate):
                continue

            progress = worker.pos.distance_to(target) - candidate.distance_to(target)
            scent = self.pheromones.intensitas(candidate, pheromone_kind)

            move_direction = candidate - worker.pos

            if worker.velocity.length_squared() > 1:
                alignment = worker.velocity.normalize().dot(
                    move_direction.normalize()
                )
            else:
                alignment = 0

            # Mengutamakan tujuan, feromon, dan arah gerakan sebelumnya.
            score = (
                progress * 0.22
                + scent * 3.0
                + alignment * 5.0
            )

            candidates.append((candidate, score))

        if not candidates:
            return False

        # Memilih arah terbaik, bukan arah acak setiap frame.
        weighted_direction = pygame.Vector2(0, 0)

        for candidate in candidates:
            position, _ = candidate
            move_direction = position - worker.pos

            if move_direction.length_squared() == 0:
                continue

            progress = (
                worker.pos.distance_to(target)
                - position.distance_to(target)
            )

            scent = self.pheromones.intensitas(position, pheromone_kind)

            weight = max(
                0.1,
                1.0 + progress * 0.14 + scent * 3.0
            )

            weighted_direction += move_direction.normalize() * weight

        # Tetap beri prioritas pada tujuan utama.
        if direction.length_squared() > 0:
            weighted_direction += direction.normalize() * 2.5

        # Pertahankan momentum agar arah tidak mudah berubah.
        if worker.velocity.length_squared() > 1:
            weighted_direction += worker.velocity.normalize() * 1.5

        if weighted_direction.length_squared() == 0:
            return False

        steering_target = (
            worker.pos + weighted_direction.normalize() * 24
        )

        worker.gerak_halus(
            steering_target,
            dt,
            self.movement_multiplier(worker.pos),
            self
        )

        return worker.pos.distance_to(target) < 13


    def nearest_food(self, pos):
        if not self.food_positions:
            return None
        return min(self.food_positions, key=lambda p: p.distance_to(pos))

    @property
    def remaining_food(self):
        """Jumlah makanan yang masih berada di map atau sedang dibawa semut."""
        carried = sum(1 for ant in self.workers if ant.alive and ant.carrying)
        return len(self.food_positions) + carried

    def movement_multiplier(self, pos):
        return self.environment.movement_multiplier(pos)

    def nearest_crab(self, pos, radius=9999):
        candidates = [c for c in self.crabs if c.alive and c.pos.distance_to(pos) <= radius]
        return min(candidates, key=lambda c: c.pos.distance_to(pos)) if candidates else None

    def nearest_ant(self, pos, radius):
        candidates = [a for a in self.workers + self.soldiers if a.alive and a.pos.distance_to(pos) <= radius]
        return min(candidates, key=lambda a: a.pos.distance_to(pos)) if candidates else None

    def strongest_danger(self, pos):
        """Ambil titik bahaya terkuat dari cache yang diperbarui berkala."""
        if self._danger_scan_timer <= 0:
            best, best_value = None, 0
            for y in range(0, self.height, self.pheromones.cell * 2):
                for x in range(0, self.width, self.pheromones.cell * 2):
                    value = self.pheromones.intensitas((x, y), "danger")
                    if value > best_value:
                        best, best_value = pygame.Vector2(x, y), value
            self._cached_danger = best
            self._danger_scan_timer = 0.20
        if self._cached_danger is not None and self._cached_danger.distance_to(pos) < 350:
            return self._cached_danger
        return None

    def deposit_pheromone(self, pos, kind):
        self.pheromones.tambah(pos, kind, 0.08, 0)

    def deposit_home_pheromone(self, pos):
        self.pheromones.tambah(pos, "home", 0.12, 1)

    def deposit_danger(self, pos):
        self.pheromones.tambah(pos, "danger", 0.8, 2)
        self._danger_scan_timer = 0.0

    def hatch(self, kind):
        cost = 10 if kind == "worker" else 15
        if self.state != "playing" or self.stored_food < cost:
            return False
        self.stored_food -= cost
        if kind == "worker":
            image = self.workers[0].image if self.workers else None
            self.workers.append(Pekerja(self.nest_pos.x+20, self.nest_pos.y+15, image))
        else:
            image = self.soldiers[0].image if self.soldiers else None
            self.soldiers.append(Prajurit(self.nest_pos.x+20, self.nest_pos.y-15, self.soldier_image))
        self.ants_born += 1
        return True

    def update(self, dt):
        if self.paused or self.state != "playing":
            return
        
        dt *= self.speed_multiplier
        self.elapsed += dt

        # Update mekanisme lingkungan
        self.environment.update(dt)

        self._danger_scan_timer -= dt

        rate = 0.035 if self.level["number"] != 2 else 0.075
        self.pheromones.evaporasi(dt, rate)
        for ant in self.workers + self.soldiers:
            was_alive = ant.alive
            ant.update(dt, self)
            if was_alive and not ant.alive:
                self.ants_dead += 1
            if not ant.alive and getattr(ant, "carrying", False):
                # Makanan yang dibawa semut mati jatuh dan dapat diambil lagi (SRS).
                self.food_positions.append(ant.pos.copy())
                ant.carrying = False
        
        for crab in self.crabs:
            was_alive = crab.alive

            crab.update(dt, self)

            # Damage jebakan duri
            if crab.alive:
                for trap_index, trap_pos in enumerate(
                    TRAP_POSITIONS.get(self.level["theme"], [])
                ):
                    cooldown = crab.trap_cooldowns.get(
                        trap_index, 0.0
                    )

                    cooldown = max(0.0, cooldown - dt)
                    crab.trap_cooldowns[trap_index] = cooldown

                    trap_center = pygame.Vector2(trap_pos)

                    # Radius kontak kepiting + radius jebakan
                    collision_distance = (
                        crab.size[0] / 2 + 22
                    )

                    if (
                        crab.pos.distance_to(trap_center)
                        <= collision_distance
                        and cooldown <= 0
                    ):
                        crab.terima_damage(8)

                        # Jeda sebelum jebakan memberikan damage lagi
                        crab.trap_cooldowns[trap_index] = 0.8

                        if not crab.alive:
                            break

            if was_alive and not crab.alive:
                self.crabs_defeated += 1

        self.crabs = [c for c in self.crabs if c.alive]
        self.workers = [a for a in self.workers if a.alive]
        self.soldiers = [a for a in self.soldiers if a.alive]
        self.spawn_timer -= dt
        if self.crabs_remaining > 0 and self.spawn_timer <= 0:
            x = self.rng.choice((self.width-35, self.width-70, self.width//2+120))
            y = self.rng.randint(45,self.height-45)
            self.crabs.append(Kepiting(x,y,self.crab_image))
            self.crabs_remaining -= 1
            self.spawn_timer = max(1.8, 7.0 - self.level["number"]*0.6)
        if self.crabs_remaining == 0 and not self.crabs and self.boss_pending and not self.boss_spawned:
            self.crabs.append(Kepiting(self.width-55, self.height//2, self.crab_image, boss=True))
            self.boss_spawned = True
        if self.queen.hp <= 0:
            self.state = "lost"
        elif self.delivered >= self.level["food"] and self.queen.hp > 0:
            self.state = "won"
            self.ui_message = "Seluruh target makanan berhasil dikirim!"

    def draw_entities(self, surface):
        
        # Efek lingkungan digambar di atas map,
        # tetapi tetap di bawah entitas.
        self.environment.draw_effects(surface)

        self.pheromones.draw(surface)

        for pos in self.food_positions:
            pygame.draw.circle(surface, (105,75,40), (int(pos.x+2),int(pos.y+3)), 5)
            pygame.draw.circle(surface, (244,190,65), (int(pos.x),int(pos.y)), 5)
        for ant in self.workers + self.soldiers:
            ant.gambar(surface)
            if ant.carrying:
                pygame.draw.circle(surface, (250,205,75), (int(ant.x+9),int(ant.y-8)), 4)
        for crab in self.crabs:
            crab.gambar(surface)
            self._draw_health_bar(surface, crab, 30 if crab.boss else 24)
        for ant in self.workers + self.soldiers:
            self._draw_health_bar(surface, ant, 20)
        self.queen.gambar(surface)
        self._draw_health_bar(surface, self.queen, 48)

    @staticmethod
    def _draw_health_bar(surface, entity, width):
        ratio = max(0.0, min(1.0, entity.hp / (55 if getattr(entity, "boss", False) else
                                                  100 if entity.__class__.__name__ == "Ratu" else
                                                  24 if entity.__class__.__name__ == "Prajurit" else
                                                  12 if entity.__class__.__name__ == "Pekerja" else 22)))
        x, y = int(entity.x - width / 2), int(entity.y - entity.size[1] / 2 - 8)
        pygame.draw.rect(surface, (65, 45, 38), (x, y, width, 4), border_radius=2)
        if ratio > 0:
            pygame.draw.rect(surface, (72, 160, 75), (x, y, int(width * ratio), 4), border_radius=2)
