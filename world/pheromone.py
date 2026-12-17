"""Grid feromon makanan, rumah, dan bahaya dengan evaporasi."""
import pygame

class PetaFeromon:
    def __init__(self, width, height, cell=16):
        self.cell = cell
        self.cols = width // cell + 1
        self.rows = height // cell + 1
        self.grid = {kind: [[0.0 for _ in range(self.cols)] for _ in range(self.rows)]
                     for kind in ("food", "home", "danger")}

    def tambah(self, pos, kind="food", amount=0.45, radius=1):
        gx, gy = int(pos[0] // self.cell), int(pos[1] // self.cell)
        data = self.grid[kind]
        for y in range(max(0, gy-radius), min(self.rows, gy+radius+1)):
            for x in range(max(0, gx-radius), min(self.cols, gx+radius+1)):
                data[y][x] = min(1.0, data[y][x] + amount)

    def hapus_area(self, pos, radius=2):
        gx, gy = int(pos[0] // self.cell), int(pos[1] // self.cell)
        for data in self.grid.values():
            for y in range(max(0, gy-radius), min(self.rows, gy+radius+1)):
                for x in range(max(0, gx-radius), min(self.cols, gx+radius+1)):
                    data[y][x] = 0.0

    def intensitas(self, pos, kind):
        x = min(self.cols-1, max(0, int(pos[0] // self.cell)))
        y = min(self.rows-1, max(0, int(pos[1] // self.cell)))
        return self.grid[kind][y][x]

    def hapus_semua(self):
        for data in self.grid.values():
            for row in data:
                for i in range(len(row)):
                    row[i] = 0.0

    def evaporasi(self, dt, rate=0.035):
        factor = max(0.0, 1.0 - rate * dt)
        for data in self.grid.values():
            for row in data:
                for i, value in enumerate(row):
                    row[i] = value * factor

    def draw(self, surface, origin=(0, 0)):
        colors = {"food": (245, 190, 55), "home": (75, 145, 235), "danger": (225, 55, 45)}
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for kind, data in self.grid.items():
            color = colors[kind]
            for gy, row in enumerate(data):
                for gx, value in enumerate(row):
                    if value > 0.16:
                        alpha = min(105, int(value * 105))
                        pygame.draw.circle(overlay, (*color, alpha),
                                           (origin[0]+gx*self.cell, origin[1]+gy*self.cell), 5)
        surface.blit(overlay, (0, 0))
