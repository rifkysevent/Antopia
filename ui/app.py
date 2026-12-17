"""Pengatur layar menu, pilih level, panduan, leaderboard, dan preview map."""
import pygame
import json
from pathlib import Path
from settings import COLORS, PANEL_WIDTH
from world.assets import AssetStore
from world.map_renderer import MapRenderer
from levels.level_data import LEVELS
from levels.simulation import LevelSimulation
from ui.widgets import draw_text, button

class GameApp:
    def __init__(self):
        self.font = pygame.font.SysFont("arial", 22, bold=True)
        self.small = pygame.font.SysFont("arial", 20, bold=True)
        self.title = pygame.font.SysFont("arial", 48, bold=True)
        self.assets = AssetStore()
        self.map_renderer = MapRenderer(self.assets)
        self.screen = "menu"
        self.selected_level = 0
        self.buttons = []
        self.simulation = None
        self.data_dir = Path(__file__).resolve().parent.parent / "data"
        self.score_path = self.data_dir / "leaderboard.json"
        self._recorded_simulation = None
        self.records = []
        self._load_progress()

    def _load_progress(self):
        """Membaca progres lokal dengan validasi agar JSON rusak tidak menghentikan game."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(self.score_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, TypeError):
            data = {}

        raw_records = data.get("records", []) if isinstance(data, dict) else []
        self.records = []
        if isinstance(raw_records, list):
            for item in raw_records:
                if not isinstance(item, dict):
                    continue
                try:
                    self.records.append({
                        "player": str(item.get("player", "Pemain"))[:20],
                        "level": int(item.get("level", 1)),
                        "level_name": str(item.get("level_name", "Level")),
                        "time_seconds": max(0.0, float(item.get("time_seconds", 0))),
                        "food_delivered": int(item.get("food_delivered", 0)),
                        "crabs_defeated": int(item.get("crabs_defeated", 0)),
                        "ants_born": int(item.get("ants_born", 0)),
                        "ants_dead": int(item.get("ants_dead", 0)),
                    })
                except (TypeError, ValueError):
                    continue
        self.records.sort(key=lambda item: (item["time_seconds"], -item["level"]))
        self.records = self.records[:50]

        unlocked = data.get("unlocked_levels", [1]) if isinstance(data, dict) else [1]
        if not isinstance(unlocked, list):
            unlocked = [1]
        unlocked_numbers = set()
        for value in unlocked:
            try:
                number = int(value)
            except (TypeError, ValueError):
                continue
            if 1 <= number <= len(LEVELS):
                unlocked_numbers.add(number)
        unlocked_numbers.add(1)
        for level in LEVELS:
            level["unlocked"] = level["number"] in unlocked_numbers

    def _save_progress(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        data = {
            "unlocked_levels": [level["number"] for level in LEVELS if level["unlocked"]],
            "records": self.records[:50],
        }
        temp_path = self.score_path.with_suffix(".tmp")
        temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp_path.replace(self.score_path)

    def _record_win(self, sim):
        """Simpan hasil sekali saja ketika sebuah simulasi menang."""
        if self._recorded_simulation is sim:
            return
        self._recorded_simulation = sim
        level_number = sim.level["number"]
        if level_number < len(LEVELS):
            LEVELS[level_number]["unlocked"] = True
        record = {
            "player": "Pemain",
            "level": level_number,
            "level_name": sim.level["name"],
            "time_seconds": round(sim.elapsed, 2),
            "food_delivered": sim.delivered,
            "crabs_defeated": sim.crabs_defeated,
            "ants_born": sim.ants_born,
            "ants_dead": sim.ants_dead,
        }
        self.records.append(record)
        self.records.sort(key=lambda item: (item.get("time_seconds", 10**9), -item.get("level", 0)))
        self.records = self.records[:50]
        self._save_progress()

    def update(self, dt):
        if self.screen == "game" and self.simulation:
            self.simulation.update(dt)
            if self.simulation.state == "won":
                self._record_win(self.simulation)

    def handle_event(self, event, size):
        pos = self._logical_mouse(getattr(event, "pos", (0, 0)), size)
        if event.type == pygame.KEYDOWN and self.screen == "game" and self.simulation:
            if event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                self.simulation.paused = not self.simulation.paused
            elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.simulation.speed_multiplier = int(event.unicode)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and self.screen == "game" and self.simulation:
            
            if (
                event.button in (1, 2, 3)
                and pos[0] < 980
                and self.simulation.state == "playing"
                and not any(
                    rect.collidepoint(pos)
                    for rect, action in self.buttons
                )
            ):

                if event.button == 1:
                    self.simulation.pheromones.tambah(pos, "food", 0.95, 2)
                    self.simulation.pheromones.tambah(pos, "home", 0.45, 1)
                elif event.button == 2:
                    self.simulation.deposit_danger(pos)
                elif event.button == 3:
                    self.simulation.pheromones.hapus_area(pos, 3)
                return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        for rect, action in self.buttons:
            if rect.collidepoint(pos):
                if action == "quit": pygame.event.post(pygame.event.Event(pygame.QUIT))
                elif action == "play": self.screen = "levels"
                elif action == "how": self.screen = "how"
                elif action == "scores": self.screen = "scores"
                elif action == "back": self.screen = "menu"
                elif action == "levels": self.screen = "levels"
                elif action.startswith("level:"):
                    index = int(action.split(":")[1])
                    if index == 0 or LEVELS[index]["unlocked"]:
                        self.selected_level = index
                        self.simulation = LevelSimulation(LEVELS[index], self.assets)
                        self.screen = "game"
                elif action == "hatch_worker":
                    if not self.simulation.hatch("worker"):
                        self.simulation.ui_message = "Makanan belum cukup (butuh 10)."
                    else:
                        self.simulation.ui_message = "Pekerja baru bergabung!"
                elif action == "hatch_soldier":
                    if not self.simulation.hatch("soldier"):
                        self.simulation.ui_message = "Makanan belum cukup (butuh 15)."
                    else:
                        self.simulation.ui_message = "Prajurit baru bergabung!"
                elif action == "pause": self.simulation.paused = not self.simulation.paused
                elif action == "speed": self.simulation.speed_multiplier = self.simulation.speed_multiplier % 3 + 1
                elif action == "restart":
                    self.simulation = LevelSimulation(LEVELS[self.selected_level], self.assets)
                elif action == "next":
                    if self.selected_level < len(LEVELS)-1:
                        self.selected_level += 1
                        self.simulation = LevelSimulation(LEVELS[self.selected_level], self.assets)
                    self.screen = "game"
                break

    def _logical_mouse(self, pos, size):
        return (pos[0] * 1280 / max(1,size[0]), pos[1] * 720 / max(1,size[1]))

    def draw(self, target):
        canvas = pygame.Surface((1280,720))
        canvas.fill(COLORS["cream"]); self.buttons = []
        if self.screen == "menu": self._draw_menu(canvas)
        elif self.screen == "levels": self._draw_levels(canvas)
        elif self.screen == "how": self._draw_how(canvas)
        elif self.screen == "scores": self._draw_scores(canvas)
        else: self._draw_game_preview(canvas)
        scaled = pygame.transform.smoothscale(canvas, target.get_size())
        target.blit(scaled, (0,0))

    def _add_button(self, surface, rect, label, action):
        button(surface, rect, label, self.font)
        self.buttons.append((rect, action))

    
    
    def _draw_menu(self, s):
        # ==========================================
        # BACKGROUND
        # ==========================================

        # MASUKKAN NAMA GAMBAR BACKGROUND DISINI
        bg = self.assets.get("background.png")

        if bg:
            bg = pygame.transform.smoothscale(
                bg, s.get_size()
            )
            s.blit(bg, (0, 0))
        else:
            # Background default jika gambar belum tersedia
            s.fill((116, 157, 86))

        # ==========================================
        # LOGO ANTOPIA
        # ==========================================

        # MASUKKAN NAMA GAMBAR LOGO DISINI
        logo = self.assets.get("logo antopia.png")

        if logo:
            # Ukuran logo (lebar, tinggi)
            logo_width = 400
            logo_height = 200

            logo = pygame.transform.smoothscale(
                logo, (logo_width, logo_height)
            )

            # Posisi logo di tengah atas
            logo_x = (s.get_width() - logo_width) // 2
            logo_y = 35

            s.blit(logo, (logo_x, logo_y))

        # ==========================================
        # JUDUL DAN SUBTITLE
        # ==========================================

        center_x = s.get_width() // 2


        draw_text(
            s,
            "Bangun koloni. Kumpulkan makanan. Lindungi ratu!",
            self.small,
            COLORS["white"],
            (center_x, 320),
            True
        )

        # ==========================================
        # BUTTON MENU
        # ==========================================
            
        # ==========================================
        # BUTTON MENU - LAYOUT 2 KIRI, 2 KANAN
        # ==========================================

        button_width = 320
        button_height = 55
        gap_x = 40
        gap_y = 20

        center_x = s.get_width() // 2

        # Total lebar kedua kolom
        total_width = (button_width * 2) + gap_x

        # Posisi awal kolom kiri
        left_x = (s.get_width() - total_width) // 2

        # Posisi kolom kanan
        right_x = left_x + button_width + gap_x

        # Posisi baris
        row1_y = 400
        row2_y = row1_y + button_height + gap_y

        # ==========================================
        # KIRI ATAS - MAIN
        # ==========================================

        self._add_button(
            s,
            pygame.Rect(left_x, row1_y, button_width, button_height),
            "MAIN",
            "play"
        )

        # ==========================================
        # KANAN ATAS - LEADERBOARD
        # ==========================================

        self._add_button(
            s,
            pygame.Rect(right_x, row1_y, button_width, button_height),
            "LEADERBOARD",
            "scores"
        )

        # ==========================================
        # KIRI BAWAH - CARA BERMAIN
        # ==========================================

        self._add_button(
            s,
            pygame.Rect(left_x, row2_y, button_width, button_height),
            "CARA BERMAIN",
            "how"
        )

        # ==========================================
        # KANAN BAWAH - KELUAR
        # ==========================================

        self._add_button(
            s,
            pygame.Rect(right_x, row2_y, button_width, button_height),
            "KELUAR",
            "quit"
        )



    def _draw_levels(self, s):
        # BACKGROUND MENU UTAMA
        background = self.assets.get("background.png")

        if background:
            background = pygame.transform.smoothscale(
                background, s.get_size()
            )
            s.blit(background, (0, 0))
        else:
            s.fill((116, 157, 86))
        draw_text(s, "PILIH LEVEL", self.title, COLORS["ink"], (640,55), True)
        unlocked_count = sum(1 for level in LEVELS if level["unlocked"])
        draw_text(s, f"Progres: {unlocked_count}/{len(LEVELS)} level terbuka",
                  self.small, COLORS["white"], (640, 100), True)
        for i, level in enumerate(LEVELS):
            col=i%2; row=i//2; x=210+col*450; y=145+row*155
            rect=pygame.Rect(x,y,390,125)
            unlocked = level["unlocked"] or i == 0
            color=(224,235,205) if unlocked else (220,216,202)
            pygame.draw.rect(s,color,rect,border_radius=16); pygame.draw.rect(s,COLORS["green_dark"],rect,2,border_radius=16)
            draw_text(s,f"LEVEL {level['number']} — {level['name']}",self.font,COLORS["ink"],(x+18,y+15))
            draw_text(s,f"Makanan: {level['food']}   Kepiting: {level['crabs']}",self.small,COLORS["ink"],(x+18,y+52))
            draw_text(s,level["challenge"] if unlocked else "Terkunci — menangkan level sebelumnya",self.small,COLORS["ink"],(x+18,y+82))
            if unlocked: self.buttons.append((rect,f"level:{i}"))
        self._add_button(s,pygame.Rect(30,645,150,48),"KEMBALI","back")

    def _draw_how(self, s):
        # BACKGROUND MENU UTAMA
        background = self.assets.get("background.png")

        if background:
            background = pygame.transform.smoothscale(
                background, s.get_size()
            )
            s.blit(background, (0, 0))
        else:
            s.fill((116, 157, 86))
        draw_text(s,"CARA BERMAIN",self.title,COLORS["white"],(640,70),True)
        lines=["• Pekerja mencari makanan dan membawanya ke sarang.","• Klik kiri: letakkan jejak feromon makanan / jalur.","• Klik tengah: tandai lokasi bahaya untuk memanggil prajurit.","• Klik kanan: hapus feromon di area yang dipilih.","• Prajurit mengejar kepiting di sekitar sarang atau tanda bahaya.","• Tetaskan pekerja atau prajurit menggunakan makanan di sarang.","• Menang jika semua makanan terkumpul dan ratu tetap hidup.","• Kalah jika HP ratu mencapai 0."]
        for i,line in enumerate(lines): draw_text(s,line,self.font,COLORS["white"],(190,190+i*48))
        self._add_button(s,pygame.Rect(30,645,150,48),"KEMBALI","back")

    def _draw_scores(self, s):
        # BACKGROUND MENU UTAMA
        background = self.assets.get("background.png")

        if background:
            background = pygame.transform.smoothscale(
                background, s.get_size()
            )
            s.blit(background, (0, 0))
        else:
            s.fill((116, 157, 86))
        draw_text(s, "LEADERBOARD", self.title, COLORS["ink"], (640, 65), True)
        draw_text(s, "Catatan kemenangan tersimpan di perangkat ini", self.small,
                  COLORS["white"], (640, 112), True)
        headers = [("NO", 170), ("PEMAIN", 255), ("LEVEL", 480), ("WAKTU", 690),
                   ("KEPITING", 850), ("SEMUT MATI", 1040)]
        for label, x in headers:
            draw_text(s, label, self.small, COLORS["green_dark"], (x, 165), True)
        if not self.records:
            draw_text(s, "Belum ada kemenangan. Selesaikan level untuk masuk leaderboard.",
                      self.font, COLORS["white"], (640, 360), True)
        else:
            for i, record in enumerate(self.records[:10]):
                y = 205 + i * 39
                if i % 2 == 0:
                    pygame.draw.rect(s, (235, 232, 211), (130, y-17, 1020, 34), border_radius=7)
                seconds = int(record.get("time_seconds", 0))
                values = [
                    (str(i+1), 170), (record.get("player", "Pemain")[:15], 255),
                    (f"{record.get('level', '-')}: {record.get('level_name', '-')[:17]}", 480),
                    (f"{seconds//60:02d}:{seconds%60:02d}", 690),
                    (str(record.get("crabs_defeated", 0)), 850),
                    (str(record.get("ants_dead", 0)), 1040),
                ]
                for value, x in values:
                    draw_text(s, value, self.small, COLORS["ink"], (x, y), True)
        self._add_button(s, pygame.Rect(30,645,150,48), "KEMBALI", "back")

    
    def _draw_game_preview(self, s):
        level = LEVELS[self.selected_level]
        sim = self.simulation

        # ==========================================
        # AREA GAMEPLAY
        # ==========================================
        # Area gameplay tidak termasuk toolbar bawah
        map_rect = pygame.Rect(0, 0, 1280, 625)
        self.map_renderer.draw(s, map_rect, level)

        if sim:
            sim.draw_entities(s)

        # ==========================================
        # TOMBOL KEMBALI - PANAH KECIL KANAN ATAS
        # ==========================================
        back_rect = pygame.Rect(1225, 15, 40, 40)

        pygame.draw.rect(
            s,
            (247, 241, 221),
            back_rect,
            border_radius=10
        )

        pygame.draw.rect(
            s,
            (202, 192, 164),
            back_rect,
            width=2,
            border_radius=10
        )

        # Ikon panah ke kiri
        pygame.draw.lines(
            s,
            COLORS["ink"],
            False,
            [
                (1250, 25),
                (1237, 35),
                (1250, 45)
            ],
            3
        )

        pygame.draw.line(
            s,
            COLORS["ink"],
            (1237, 35),
            (1257, 35),
            3
        )

        # Area klik tombol
        self.buttons.append((back_rect, "levels"))

       
        # ==========================================
        # ==========================================
        # PANEL STATISTIK - KIRI ATAS
        # ==========================================
        sidebar_rect = pygame.Rect(10, 10, 200, 220)

        pygame.draw.rect(
            s,
            (247, 241, 221),
            sidebar_rect,
            border_radius=15
        )

        pygame.draw.rect(
            s,
            (202, 192, 164),
            sidebar_rect,
            width=2,
            border_radius=15
        )

        # Judul level
        draw_text(
            s,
            level["name"],
            self.font,
            COLORS["ink"],
            (40, 20)
        )

        draw_text(
            s,
            f"LEVEL {level['number']}",
            self.small,
            COLORS["muted"],
            (40, 45)
        )

        # Statistik
        if sim:
            elapsed = int(sim.elapsed)

            stats = [
                f"Waktu       {elapsed // 60:02d}:{elapsed % 60:02d}",
                f"Makanan     {sim.delivered}/{level['food']}",
                f"Stok sarang {sim.stored_food}",
                f"HP Ratu     {sim.queen.hp}/100",
                f"Pekerja     {len(sim.workers)}",
                f"Prajurit    {len(sim.soldiers)}",
                f"Kepiting    {len(sim.crabs)} + {sim.crabs_remaining}"
            ]
        else:
            stats = [
                "Waktu       00:00",
                f"Makanan     0/{level['food']}",
                "Stok sarang 0",
                "HP Ratu     100/100",
                "Pekerja     0",
                "Prajurit    0",
                f"Kepiting    {level['crabs']}"
            ]

        for i, line in enumerate(stats):
            draw_text(
                s,
                line,
                self.small,
                COLORS["ink"],
                (40, 70 + i * 20)
            )
        # ==========================================
        # TOOLBAR BAWAH
        # ==========================================
        toolbar_rect = pygame.Rect(0, 625, 1280, 95)

        pygame.draw.rect(
            s,
            (225, 218, 195),
            toolbar_rect
        )

        pygame.draw.line(
            s,
            (202, 192, 164),
            (0, 625),
            (1280, 625),
            3
        )

        toolbar_y = 642
        toolbar_height = 55

        # Summon pekerja
        self._add_button(
            s,
            pygame.Rect(20, toolbar_y, 260, toolbar_height),
            "+ SUMMON PEKERJA",
            "hatch_worker"
        )

        # Summon prajurit
        self._add_button(
            s,
            pygame.Rect(300, toolbar_y, 260, toolbar_height),
            "+ SUMMON PRAJURIT",
            "hatch_soldier"
        )

        # Pause / lanjut
        pause_label = "LANJUT" if sim and sim.paused else "JEDA"

        self._add_button(
            s,
            pygame.Rect(580, toolbar_y, 300, toolbar_height),
            f"{pause_label} / LANJUT",
            "pause"
        )

        # Kecepatan
        speed = sim.speed_multiplier if sim else 1

        self._add_button(
            s,
            pygame.Rect(900, toolbar_y, 360, toolbar_height),
            f"UP KECEPATAN {speed}X",
            "speed"
        )

        # ==========================================
        # STATUS PAUSE
        # ==========================================
        if sim and sim.paused:
            draw_text(
                s,
                "DIJEDA",
                self.font,
                COLORS["red"],
                (640, 330),
                True
            )

        # ==========================================
        # OVERLAY MENANG / KALAH
        # ==========================================
        
        # ==========================================
        # OVERLAY MENANG / KALAH - CENTER SCREEN
        # ==========================================
        if sim and sim.state in ("won", "lost"):

            overlay = pygame.Surface(
                (1280, 625),
                pygame.SRCALPHA
            )
            overlay.fill((30, 35, 25, 165))
            s.blit(overlay, (0, 0))

            title = (
                "LEVEL SELESAI!"
                if sim.state == "won"
                else "KOLONI KALAH"
            )

            # Judul tepat di tengah
            draw_text(
                s,
                title,
                self.title,
                COLORS["white"],
                (640, 200),
                True
            )

            detail = (
                f"Waktu: {int(sim.elapsed) // 60:02d}:"
                f"{int(sim.elapsed) % 60:02d}"
                if sim.state == "won"
                else "HP ratu mencapai 0"
            )

            # Detail tepat di tengah
            draw_text(
                s,
                detail,
                self.font,
                COLORS["white"],
                (640, 265),
                True
            )

            # Dua tombol berjejer dan terpusat
            self._add_button(
                s,
                pygame.Rect(480, 320, 150, 48),
                "ULANGI",
                "restart"
            )

            self._add_button(
                s,
                pygame.Rect(650, 320, 150, 48),
                "LEVEL",
                "levels"
            )

            # Tombol level berikutnya
            if (
                sim.state == "won"
                and self.selected_level < len(LEVELS) - 1
            ):
                LEVELS[self.selected_level + 1]["unlocked"] = True

                self._add_button(
                    s,
                    pygame.Rect(555, 390, 170, 48),
                    "BERIKUTNYA",
                    "next"
                )
