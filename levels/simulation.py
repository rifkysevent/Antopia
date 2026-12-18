"""Simulasi level: koloni, makanan, feromon, dan gelombang kepiting."""
import random
import pygame
import heapq
import math
from entities import Pekerja, Prajurit, Ratu, Kepiting
from world.pheromone import PetaFeromon
from world.environment import LingkunganMap, TRAP_POSITIONS

CRAB_SPAWN_END = 0.8

class LevelSimulation:
    def __init__(self, level, assets, size=(1280, 625)):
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

        # Penempatan makanan random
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

        # posisi cadangan jika makanan belum cukup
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

    def find_path(self, start, target, pheromone_kind):
        cell = 20

        cols = self.width // cell
        rows = self.height // cell

        def to_world(node):
            return pygame.Vector2(
                node[0] * cell + cell / 2,
                node[1] * cell + cell / 2
            )

        def is_walkable(node):
            x, y = node

            if not (0 <= x < cols and 0 <= y < rows):
                return False

            return not self.environment.is_blocked(
                to_world(node),
                margin=14
            )

        def nearest_open(pos):
            origin = (
                int(pos.x // cell),
                int(pos.y // cell)
            )

            for radius in range(10):
                for dy in range(-radius, radius + 1):
                    for dx in range(-radius, radius + 1):
                        node = (
                            origin[0] + dx,
                            origin[1] + dy
                        )

                        if is_walkable(node):
                            return node

            return None

        start_node = nearest_open(start)
        goal_node = nearest_open(target)

        if start_node is None or goal_node is None:
            return []

        open_list = []
        heapq.heappush(open_list, (0, start_node))

        came_from = {}
        cost_so_far = {start_node: 0}

        directions = [
            (-1, 0, 1), (1, 0, 1),
            (0, -1, 1), (0, 1, 1),
            (-1, -1, 1.414), (1, -1, 1.414),
            (-1, 1, 1.414), (1, 1, 1.414)
        ]

        while open_list:
            _, current = heapq.heappop(open_list)

            if current == goal_node:
                break

            for dx, dy, step_cost in directions:
                neighbor = (
                    current[0] + dx,
                    current[1] + dy
                )

                if not is_walkable(neighbor):
                    continue

                # Hindari memotong sudut tembok secara diagonal.
                if dx != 0 and dy != 0:
                    if (
                        not is_walkable((current[0] + dx, current[1]))
                        or not is_walkable((current[0], current[1] + dy))
                    ):
                        continue

                point = to_world(neighbor)

                scent = self.pheromones.intensitas(
                    point,
                    pheromone_kind
                )

                # Feromon menjadi preferensi ringan dalam pencarian jalur.
                scent_bonus = min(max(scent, 0), 1) * 0.15
                new_cost = cost_so_far[current] + step_cost * (
                    1 - scent_bonus
                )

                if (
                    neighbor not in cost_so_far
                    or new_cost < cost_so_far[neighbor]
                ):
                    cost_so_far[neighbor] = new_cost

                    heuristic = math.hypot(
                        goal_node[0] - neighbor[0],
                        goal_node[1] - neighbor[1]
                    )

                    priority = new_cost + heuristic

                    heapq.heappush(
                        open_list,
                        (priority, neighbor)
                    )

                    came_from[neighbor] = current

        if goal_node not in came_from and goal_node != start_node:
            return []

        path = []
        current = goal_node

        while current != start_node:
            path.append(to_world(current))
            current = came_from[current]

        path.reverse()

        # Titik akhir diarahkan ke posisi makanan atau sarang sebenarnya.
        path.append(pygame.Vector2(target))

        return path

    def move_worker(self, worker, target, pheromone_kind, dt):
        target = pygame.Vector2(target)

        if worker.pos.distance_to(target) < 13:
            worker.velocity *= 0
            return True

        # Buat jalur baru jika target berubah atau belum memiliki jalur.
        old_target = getattr(worker, "_path_target", None)

        if (
            old_target is None
            or old_target.distance_to(target) > 12
            or not getattr(worker, "_path", None)
        ):
            worker._path = self.find_path(
                worker.pos,
                target,
                pheromone_kind
            )

            worker._path_target = target.copy()
            worker._path_index = 0

        path = worker._path

        if not path:
            worker.velocity *= 0
            return False

        # Lewati titik jalur yang sudah dicapai.
        while worker._path_index < len(path):
            waypoint = path[worker._path_index]

            if worker.pos.distance_to(waypoint) < 9:
                worker._path_index += 1
            else:
                break

        if worker._path_index >= len(path):
            worker.velocity *= 0
            return worker.pos.distance_to(target) < 13

        waypoint = path[worker._path_index]

        # Gerakan halus sekaligus pemeriksaan tabrakan.
        worker.gerak_halus(
            waypoint,
            dt,
            self.movement_multiplier(worker.pos),
            world=self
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
            ant.update(dt, self)

        for crab in self.crabs:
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

        # Hitung semua kematian setelah seluruh update selesai
        for ant in self.workers + self.soldiers:
            if not ant.alive and not getattr(ant, "_counted", False):
                ant._counted = True
                self.ants_dead += 1
                if ant.carrying:
                    # Makanan yang dibawa semut mati jatuh dan dapat diambil lagi (SRS).
                    self.food_positions.append(ant.pos.copy())
                    ant.carrying = False
        for crab in self.crabs:
            if not crab.alive and not getattr(crab, "_counted", False):
                crab._counted = True
                self.crabs_defeated += 1

        self.crabs = [c for c in self.crabs if c.alive]
        self.workers = [a for a in self.workers if a.alive]
        self.soldiers = [a for a in self.soldiers if a.alive]
        self.spawn_timer -= dt
        total_crabs = self.level["crabs"]
        spawn_span = self.level["food"] * CRAB_SPAWN_END
        crabs_due = min(total_crabs, 1 + int(self.delivered / spawn_span * total_crabs))
        crabs_spawned = total_crabs - self.crabs_remaining
        if self.crabs_remaining > 0 and crabs_spawned < crabs_due and self.spawn_timer <= 0:
            x = self.rng.choice((self.width-35, self.width-70, self.width//2+120))
            y = self.rng.randint(45,self.height-45)
            self.crabs.append(Kepiting(x,y,self.crab_image))
            self.crabs_remaining -= 1
            self.spawn_timer = 1.5  # jeda kecil agar tidak muncul beruntun
        if self.crabs_remaining == 0 and not self.crabs and self.boss_pending and not self.boss_spawned:
            self.crabs.append(Kepiting(self.width-55, self.height//2, self.crab_image, boss=True))
            self.boss_spawned = True
        if self.queen.hp <= 0:
            self.state = "lost"
        elif self.delivered >= self.level["food"] and self.queen.hp > 0:
            self.state = "won"
            self.ui_message = "Seluruh target makanan berhasil dikirim!"

    def draw_entities(self, surface):
        # Efek lingkungan digambar di atas map di bawah entitas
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