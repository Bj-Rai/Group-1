import pygame
import math
import random


class WaterTap:
    """Rural concrete water tap with carryable bucket.
    Spout faces LEFT (away from the barn). Safe: all draw calls use
    ints and clamped values, so it cannot crash when it appears on screen."""

    def __init__(self, tile_x, tile_y, tile_size):
        self.tx = tile_x
        self.ty = tile_y
        self.ts = tile_size
        self.open = False
        self.time = 0.0
        self.bucket_carried = False
        self.bucket_fill = 0.3
        self.spray = []
        self.w, self.h = 72, 110
        self.static = self._build_static()
        self.bucket_x, self.bucket_y = self._bucket_home()

    # ---------------- helpers ----------------
    def _tex_origin(self):
        ox = self.tx * self.ts - (self.w - self.ts) // 2
        oy = self.ty * self.ts + self.ts - self.h
        return ox, oy

    def _bucket_home(self):
        ox, oy = self._tex_origin()
        return ox + 15, oy + 94

    def player_near(self, tx, ty):
        return abs(tx - self.tx) <= 1 and abs(ty - self.ty) <= 1

    def toggle(self):
        self.open = not self.open

    def can_bucket(self, tx, ty):
        if self.bucket_carried:
            return True
        px = tx * self.ts + self.ts // 2
        py = ty * self.ts + self.ts // 2
        dx = px - self.bucket_x
        dy = py - (self.bucket_y - 10)
        return (dx * dx + dy * dy) <= (self.ts * 1.5) ** 2

    def toggle_carry(self, player):
        if self.bucket_carried:
            self.bucket_carried = False
            if player is not None:
                self.bucket_x = player.x + self.ts * 0.65
                self.bucket_y = player.y + self.ts * 0.9
        else:
            self.bucket_carried = True

    # ---------------- simulation ----------------
    def update(self, dt, player=None):
        self.time += dt
        ox, oy = self._tex_origin()
        spout_x, spout_y = ox + 14, oy + 57
        home_x, home_y = self._bucket_home()
        bucket_here = (not self.bucket_carried) \
            and abs(self.bucket_x - home_x) < 6 and abs(self.bucket_y - home_y) < 6
        if self.open:
            for _ in range(2):
                self.spray.append({
                    "x": spout_x + random.uniform(-1, 1), "y": spout_y,
                    "vx": random.uniform(-6, 6), "vy": random.uniform(30, 70),
                    "max_y": (home_y - 4) if bucket_here else (oy + 92),
                    "life": random.uniform(0.3, 0.6)})
            if bucket_here:
                self.bucket_fill = min(1.0, self.bucket_fill + dt / 20.0)
        for p in self.spray[:]:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 260 * dt
            p["life"] -= dt
            if p["life"] <= 0 or p["y"] >= p["max_y"]:
                self.spray.remove(p)

    # ---------------- static texture (spout LEFT) ----------------
    def _build_static(self):
        s = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        conc, conc_d, conc_l = (152, 152, 146), (112, 112, 108), (178, 178, 172)
        metal, metal_d, metal_l = (72, 78, 84), (46, 50, 56), (112, 120, 126)
        rust = (122, 80, 48)
        pygame.draw.ellipse(s, (20, 30, 15, 90), (8, 96, 56, 10))
        pygame.draw.rect(s, conc, (34, 16, 26, 80), border_radius=2)
        pygame.draw.rect(s, conc_d, (34, 16, 26, 80), 2, border_radius=2)
        pygame.draw.rect(s, conc_l, (36, 18, 6, 76))
        pygame.draw.rect(s, conc_d, (54, 18, 5, 76))
        pygame.draw.rect(s, conc_l, (32, 12, 30, 7), border_radius=2)
        pygame.draw.rect(s, conc_d, (32, 12, 30, 7), 1, border_radius=2)
        pygame.draw.rect(s, conc, (8, 92, 52, 10), border_radius=2)
        pygame.draw.rect(s, conc_d, (8, 92, 52, 10), 1, border_radius=2)
        pygame.draw.line(s, conc_l, (9, 93), (58, 93), 1)
        # tap mounted on the LEFT side of the column
        pygame.draw.rect(s, metal_d, (30, 43, 4, 11), border_radius=1)
        pygame.draw.rect(s, metal, (26, 44, 8, 9), border_radius=2)
        pygame.draw.rect(s, metal, (12, 47, 15, 5), border_radius=1)
        pygame.draw.line(s, metal_l, (13, 47), (26, 47), 1)
        pygame.draw.rect(s, metal, (12, 51, 5, 6), border_radius=1)
        pygame.draw.rect(s, metal_d, (12, 56, 5, 2))
        pygame.draw.circle(s, metal_l, (30, 42), 2)
        s.set_at((28, 52), rust)
        s.set_at((15, 51), rust)
        pygame.draw.ellipse(s, (98, 106, 104, 110), (10, 60, 14, 30))
        return s

    # ---------------- bucket sprite ----------------
    def _draw_bucket(self, surf, bx, by, z, fill):
        bx, by = int(bx), int(by)
        bw_t, bw_b, hgt = int(8 * z), int(6 * z), int(12 * z)
        pts = [(bx - bw_t, by - hgt), (bx + bw_t, by - hgt),
               (bx + bw_b, by), (bx - bw_b, by)]
        pygame.draw.polygon(surf, (96, 108, 120), pts)
        pygame.draw.polygon(surf, (64, 74, 86), pts, 1)
        pygame.draw.line(surf, (132, 144, 156), (bx - bw_b, by - hgt + 2), (bx - bw_b, by - 2), 1)
        pygame.draw.line(surf, (52, 60, 70), (bx - bw_t - 1, by - hgt), (bx + bw_t + 1, by - hgt), max(1, int(1.5 * z)))
        pygame.draw.arc(surf, (64, 74, 86),
                        (bx - bw_t, by - hgt - int(7 * z), bw_t * 2, int(7 * z)),
                        math.pi, 2 * math.pi, 1)
        if fill > 0.05:
            wy = by - int(hgt * (0.3 + 0.6 * fill))
            pygame.draw.line(surf, (150, 200, 235), (bx - bw_b + 1, wy), (bx + bw_b - 1, wy), max(1, int(1.5 * z)))

    # ---------------- drawing ----------------
    def draw(self, surf, cam_x, cam_y, zoom, player=None):
        z = zoom
        ox, oy = self._tex_origin()
        sx, sy = int((ox - cam_x) * z), int((oy - cam_y) * z)
        sw, sh = int(self.w * z), int(self.h * z)
        if sx + sw < 0 or sy + sh < 0 or sx > surf.get_width() or sy > surf.get_height():
            return
        surf.blit(pygame.transform.scale(self.static, (sw, sh)), (sx, sy))
                # Only draw water stream if hose is NOT connected
        if self.open and not getattr(self, 'hose_connected', False):
            wx = sx + int(14 * z)
            wy, wy2 = sy + int(57 * z), sy + int(90 * z)
            pygame.draw.line(surf, (170, 215, 250), (wx, wy), (wx, wy2), max(1, int(2 * z)))
            pygame.draw.line(surf, (230, 245, 255), (wx, wy), (wx, wy2), 1)
            # Draw spray particles
            for p in self.spray:
                px, py = int((p["x"] - cam_x) * z), int((p["y"] - cam_y) * z)
                pygame.draw.circle(surf, (160, 205, 250), (px, py), max(1, int(1.5 * z)))
        if not self.bucket_carried:
            self._draw_bucket(surf, (self.bucket_x - cam_x) * z,
                              (self.bucket_y - cam_y) * z, z, self.bucket_fill)

    def draw_carried_bucket(self, surf, cam_x, cam_y, zoom, player):
        if not self.bucket_carried or player is None:
            return
        z = zoom
        bx = (player.x + 20 - cam_x) * z
        by = (player.y + 26 - cam_y) * z
        self._draw_bucket(surf, bx, by, z, self.bucket_fill)