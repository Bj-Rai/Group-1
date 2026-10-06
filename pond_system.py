"""
ZHING NOR — Natural Pond System (from-scratch)

A peaceful, irregular pond designed for a rural Bhutanese farm.
All graphics are procedural (no external image assets required).
"""

import pygame
import math
import random
from enum import Enum

TILE_SIZE = 48  # must match main game

class Pond:
    """Complete natural pond with water, shoreline, vegetation, lily pads and wildlife."""

    def __init__(self, world, center_tx=9, center_ty=30):
        """
        Place an irregular pond near (center_tx, center_ty).
        Default location is the open lower-left grassland, clear of
        house, barn, farm rows, truck, pasture and chicken area.
        """
        self.world = world
        self.center_tx = center_tx
        self.center_ty = center_ty

        # ---- irregular shoreline (world pixel coordinates) ----
        # Generated once so the shape is stable across frames.
        self.points = self._generate_irregular_shape(center_tx, center_ty)
        self.water_rect = self._compute_bounds(self.points)

        # Pre-compute which tiles are deep water (blocked) vs shallow / shore.
        self.deep_water_tiles = set()
        self.shallow_tiles = set()
        self.shore_tiles = set()
        self._classify_tiles()

        # Apply collision for deep water only (player can walk the shallow edge).
        for tx, ty in self.deep_water_tiles:
            if 0 <= tx < world.width and 0 <= ty < world.height:
                world.collision[ty][tx] = True

        # ---- decorative elements (generated once) ----
        self.reeds = self._place_reeds()
        self.cattails = self._place_cattails()
        self.shore_rocks = self._place_rocks()
        self.shore_flowers = self._place_flowers()
        self.lily_pads = self._place_lily_pads()
        self.frogs = self._place_frogs()
        self.ducks = self._place_ducks()
        self.butterflies = self._place_butterflies()
        self.dragonflies = self._place_dragonflies()
        self.fish = self._place_fish()

        # Animation state
        self.time = 0.0
        self.ripple_phase = 0.0
        self.wave_offset = 0.0

        # Cached water surface (rebuilt only when zoom changes a lot is optional;
        # for simplicity we draw procedurally every frame — it is cheap).

    # ------------------------------------------------------------------
    # Shape generation
    # ------------------------------------------------------------------
    def _generate_irregular_shape(self, ctx, cty):
        """Create a natural, asymmetrical pond outline (list of (px, py))."""
        cx = (ctx + 0.5) * TILE_SIZE
        cy = (cty + 0.5) * TILE_SIZE

        # Base radii vary around the circle to produce bays and narrow sections.
        n = 18
        points = []
        for i in range(n):
            angle = (i / n) * 2 * math.pi
            # Strong radial variation + a couple of harmonic bumps for organic feel.
            r = 95 + 38 * math.sin(angle * 2.3) + 22 * math.cos(angle * 3.7)
            r += 15 * math.sin(angle * 5.1 + 1.2)
            # Stretch slightly horizontally so it isn't circular.
            x = cx + math.cos(angle) * r * 1.25
            y = cy + math.sin(angle) * r * 0.95
            points.append((x, y))
        return points

    def _compute_bounds(self, points):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        return pygame.Rect(
            min(xs) - 20, min(ys) - 20,
            max(xs) - min(xs) + 40, max(ys) - min(ys) + 40
        )

    def _point_in_polygon(self, x, y, poly):
        """Ray-casting point-in-polygon test."""
        n = len(poly)
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
                inside = not inside
            j = i
        return inside

    def _classify_tiles(self):
        """Mark deep water (blocked), shallow and shore tiles."""
        min_tx = max(0, int(self.water_rect.left // TILE_SIZE) - 1)
        max_tx = min(self.world.width - 1, int(self.water_rect.right // TILE_SIZE) + 1)
        min_ty = max(0, int(self.water_rect.top // TILE_SIZE) - 1)
        max_ty = min(self.world.height - 1, int(self.water_rect.bottom // TILE_SIZE) + 1)

        for ty in range(min_ty, max_ty + 1):
            for tx in range(min_tx, max_tx + 1):
                # Sample several points inside the tile.
                samples = [
                    ((tx + 0.3) * TILE_SIZE, (ty + 0.3) * TILE_SIZE),
                    ((tx + 0.7) * TILE_SIZE, (ty + 0.3) * TILE_SIZE),
                    ((tx + 0.3) * TILE_SIZE, (ty + 0.7) * TILE_SIZE),
                    ((tx + 0.7) * TILE_SIZE, (ty + 0.7) * TILE_SIZE),
                    ((tx + 0.5) * TILE_SIZE, (ty + 0.5) * TILE_SIZE),
                ]
                inside_count = sum(1 for sx, sy in samples if self._point_in_polygon(sx, sy, self.points))
                if inside_count >= 4:
                    self.deep_water_tiles.add((tx, ty))
                elif inside_count >= 1:
                    self.shallow_tiles.add((tx, ty))
                else:
                    # Nearby shore?
                    cx = (tx + 0.5) * TILE_SIZE
                    cy = (ty + 0.5) * TILE_SIZE
                    dist = min(math.hypot(cx - px, cy - py) for px, py in self.points)
                    if dist < TILE_SIZE * 1.1:
                        self.shore_tiles.add((tx, ty))

    # ------------------------------------------------------------------
    # Decoration
    # ------------------------------------------------------------------
    def _place_reeds(self):
        """Groups of reeds around the shoreline (dense in some places, sparse in others)."""
        reeds = []
        for _ in range(55):
            # Prefer shore tiles
            if self.shore_tiles and random.random() < 0.7:
                tx, ty = random.choice(list(self.shore_tiles))
                x = (tx + random.uniform(0.1, 0.9)) * TILE_SIZE
                y = (ty + random.uniform(0.1, 0.9)) * TILE_SIZE
            else:
                # Fall back to perimeter sampling
                angle = random.uniform(0, 2 * math.pi)
                r = random.uniform(0.85, 1.15)
                base = self.points[random.randint(0, len(self.points) - 1)]
                x = base[0] + math.cos(angle) * 18 * r
                y = base[1] + math.sin(angle) * 18 * r

            height = random.randint(18, 36)
            lean = random.uniform(-0.25, 0.25)
            color_var = random.randint(-12, 12)
            reeds.append({
                "x": x, "y": y,
                "h": height, "lean": lean,
                "color": (55 + color_var, 110 + color_var // 2, 40 + color_var // 3),
                "sway_phase": random.uniform(0, 6.28),
                "sway_speed": random.uniform(1.2, 2.4),
            })
        return reeds

    def _place_cattails(self):
        """Tall cattails with brown seed heads — clustered."""
        cattails = []
        # Create a few dense clusters
        clusters = []
        for _ in range(5):
            if self.shore_tiles:
                tx, ty = random.choice(list(self.shore_tiles))
                clusters.append(((tx + 0.5) * TILE_SIZE, (ty + 0.5) * TILE_SIZE))
            else:
                p = random.choice(self.points)
                clusters.append(p)

        for cx, cy in clusters:
            n = random.randint(4, 9)
            for _ in range(n):
                x = cx + random.uniform(-28, 28)
                y = cy + random.uniform(-18, 18)
                h = random.randint(28, 48)
                cattails.append({
                    "x": x, "y": y, "h": h,
                    "sway_phase": random.uniform(0, 6.28),
                    "sway_speed": random.uniform(0.9, 1.8),
                    "head_size": random.randint(4, 7),
                })
        return cattails

    def _place_rocks(self):
        rocks = []
        for _ in range(22):
            if self.shore_tiles:
                tx, ty = random.choice(list(self.shore_tiles))
                x = (tx + random.uniform(0.15, 0.85)) * TILE_SIZE
                y = (ty + random.uniform(0.15, 0.85)) * TILE_SIZE
            else:
                p = random.choice(self.points)
                x = p[0] + random.uniform(-20, 20)
                y = p[1] + random.uniform(-12, 12)
            size = random.randint(5, 14)
            shade = random.randint(-20, 15)
            rocks.append({
                "x": x, "y": y, "r": size,
                "color": (95 + shade, 90 + shade, 82 + shade),
            })
        return rocks

    def _place_flowers(self):
        flowers = []
        colors = [
            (220, 80, 90), (240, 180, 60), (200, 120, 200),
            (255, 140, 160), (180, 220, 100),
        ]
        for _ in range(30):
            if self.shore_tiles:
                tx, ty = random.choice(list(self.shore_tiles))
                x = (tx + random.uniform(0.2, 0.8)) * TILE_SIZE
                y = (ty + random.uniform(0.2, 0.8)) * TILE_SIZE
            else:
                p = random.choice(self.points)
                x = p[0] + random.uniform(-25, 25)
                y = p[1] + random.uniform(-15, 15)
            flowers.append({
                "x": x, "y": y,
                "color": random.choice(colors),
                "size": random.randint(2, 4),
            })
        return flowers

    def _place_lily_pads(self):
        pads = []
        # A few clusters inside the water
        for _ in range(14):
            # Sample a random point inside the polygon
            for attempt in range(30):
                x = random.uniform(self.water_rect.left + 30, self.water_rect.right - 30)
                y = random.uniform(self.water_rect.top + 25, self.water_rect.bottom - 25)
                if self._point_in_polygon(x, y, self.points):
                    break
            else:
                continue
            size = random.randint(9, 18)
            has_flower = random.random() < 0.35
            pads.append({
                "x": x, "y": y, "r": size,
                "flower": has_flower,
                "flower_color": random.choice([(255, 180, 200), (255, 220, 100), (240, 240, 250)]),
                "bob_phase": random.uniform(0, 6.28),
            })
        return pads

    def _place_frogs(self):
        frogs = []
        for _ in range(4):
            # Prefer sitting on a lily pad or shore
            if self.lily_pads and random.random() < 0.6:
                pad = random.choice(self.lily_pads)
                x, y = pad["x"] + random.uniform(-4, 4), pad["y"] + random.uniform(-3, 3)
            else:
                p = random.choice(self.points)
                x = p[0] + random.uniform(-12, 12)
                y = p[1] + random.uniform(-8, 8)
            frogs.append({
                "x": x, "y": y,
                "idle_phase": random.uniform(0, 6.28),
                "facing": random.choice([-1, 1]),
            })
        return frogs

    def _place_ducks(self):
        ducks = []
        for i in range(3):
            # Start inside water
            for attempt in range(40):
                x = random.uniform(self.water_rect.left + 40, self.water_rect.right - 40)
                y = random.uniform(self.water_rect.top + 30, self.water_rect.bottom - 30)
                if self._point_in_polygon(x, y, self.points):
                    break
            ducks.append({
                "x": x, "y": y,
                "vx": random.uniform(-18, 18),
                "vy": random.uniform(-12, 12),
                "phase": random.uniform(0, 6.28),
                "size": random.uniform(0.85, 1.15),
            })
        return ducks

    def _place_butterflies(self):
        butts = []
        for _ in range(5):
            p = random.choice(self.points)
            butts.append({
                "x": p[0] + random.uniform(-40, 40),
                "y": p[1] + random.uniform(-50, -10),
                "phase": random.uniform(0, 6.28),
                "speed": random.uniform(1.5, 3.0),
                "color": random.choice([
                    (255, 140, 60), (200, 100, 220), (80, 160, 255), (255, 220, 80)
                ]),
            })
        return butts

    def _place_dragonflies(self):
        dfs = []
        for _ in range(3):
            for attempt in range(20):
                x = random.uniform(self.water_rect.left + 20, self.water_rect.right - 20)
                y = random.uniform(self.water_rect.top - 30, self.water_rect.bottom - 10)
                if self._point_in_polygon(x, y + 20, self.points) or random.random() < 0.3:
                    break
            dfs.append({
                "x": x, "y": y,
                "phase": random.uniform(0, 6.28),
                "speed": random.uniform(2.0, 3.5),
            })
        return dfs

    def _place_fish(self):
        fish = []
        for _ in range(6):
            for attempt in range(30):
                x = random.uniform(self.water_rect.left + 30, self.water_rect.right - 30)
                y = random.uniform(self.water_rect.top + 25, self.water_rect.bottom - 25)
                if self._point_in_polygon(x, y, self.points):
                    break
            fish.append({
                "x": x, "y": y,
                "vx": random.uniform(-25, 25),
                "vy": random.uniform(-15, 15),
                "phase": random.uniform(0, 6.28),
            })
        return fish

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt):
        self.time += dt
        self.ripple_phase += dt * 2.2
        self.wave_offset += dt * 0.8

        # Ducks swim gently, bounce off shoreline
        for d in self.ducks:
            d["x"] += d["vx"] * dt
            d["y"] += d["vy"] * dt
            d["phase"] += dt * 4.0

            # Keep inside water
            if not self._point_in_polygon(d["x"], d["y"], self.points):
                d["vx"] *= -0.7
                d["vy"] *= -0.7
                # Push back toward center
                cx = (self.center_tx + 0.5) * TILE_SIZE
                cy = (self.center_ty + 0.5) * TILE_SIZE
                d["x"] += (cx - d["x"]) * 0.05
                d["y"] += (cy - d["y"]) * 0.05

            # Occasional direction change
            if random.random() < 0.008:
                d["vx"] += random.uniform(-12, 12)
                d["vy"] += random.uniform(-8, 8)
                speed = math.hypot(d["vx"], d["vy"])
                if speed > 28:
                    d["vx"] = d["vx"] / speed * 28
                    d["vy"] = d["vy"] / speed * 28

        # Fish (subtle)
        for f in self.fish:
            f["x"] += f["vx"] * dt
            f["y"] += f["vy"] * dt
            f["phase"] += dt * 5
            if not self._point_in_polygon(f["x"], f["y"], self.points):
                f["vx"] *= -1
                f["vy"] *= -1

        # Butterflies / dragonflies wander
        for b in self.butterflies:
            b["phase"] += dt * b["speed"]
            b["x"] += math.sin(b["phase"] * 1.3) * 18 * dt
            b["y"] += math.cos(b["phase"] * 0.9) * 12 * dt
        for d in self.dragonflies:
            d["phase"] += dt * d["speed"]
            d["x"] += math.sin(d["phase"] * 2.1) * 30 * dt
            d["y"] += math.cos(d["phase"] * 1.4) * 18 * dt

        # Frogs idle bob
        for fr in self.frogs:
            fr["idle_phase"] += dt * 2.5

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------
    def _draw_water(self, surf, cam_x, cam_y, zoom):
        """Layered water with depth, highlights and gentle ripples."""
        # Transform polygon to screen space
        screen_pts = [
            ((px - cam_x) * zoom, (py - cam_y) * zoom)
            for px, py in self.points
        ]
        if len(screen_pts) < 3:
            return

        # 1) Soft outer shadow / wet soil ring
        shadow_pts = []
        cx = sum(p[0] for p in screen_pts) / len(screen_pts)
        cy = sum(p[1] for p in screen_pts) / len(screen_pts)
        for sx, sy in screen_pts:
            dx, dy = sx - cx, sy - cy
            dist = math.hypot(dx, dy) or 1
            shadow_pts.append((sx + dx / dist * 10 * zoom, sy + dy / dist * 8 * zoom))
        pygame.draw.polygon(surf, (55, 70, 40, 90), shadow_pts)

        # 2) Deep water base (darker blue-green)
        pygame.draw.polygon(surf, (28, 92, 110), screen_pts)

        # 3) Mid-tone fill
        mid_pts = []
        for sx, sy in screen_pts:
            dx, dy = sx - cx, sy - cy
            mid_pts.append((sx - dx * 0.12, sy - dy * 0.12))
        pygame.draw.polygon(surf, (42, 130, 145), mid_pts)

        # 4) Lighter center
        light_pts = []
        for sx, sy in screen_pts:
            dx, dy = sx - cx, sy - cy
            light_pts.append((sx - dx * 0.28, sy - dy * 0.28))
        pygame.draw.polygon(surf, (55, 155, 165), light_pts)

        # 5) Soft highlight streak
        hl_pts = [
            (cx - 40 * zoom, cy - 25 * zoom),
            (cx + 55 * zoom, cy - 18 * zoom),
            (cx + 30 * zoom, cy + 5 * zoom),
            (cx - 50 * zoom, cy - 5 * zoom),
        ]
        s = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
        pygame.draw.polygon(s, (140, 210, 220, 55), hl_pts)
        surf.blit(s, (0, 0))

        # 6) Gentle ripple lines
        for i in range(5):
            phase = self.ripple_phase + i * 1.1
            amp = 4 + i * 1.5
            y_base = cy - 30 * zoom + i * 18 * zoom
            pts = []
            for t in range(0, 120, 4):
                xx = cx - 55 * zoom + t * zoom
                yy = y_base + math.sin(phase + t * 0.08) * amp * zoom
                pts.append((xx, yy))
            if len(pts) > 1:
                pygame.draw.lines(surf, (90, 180, 190, 80), False, pts, max(1, int(1.2 * zoom)))

        # Small local ripples near ducks
        for d in self.ducks:
            dx = (d["x"] - cam_x) * zoom
            dy = (d["y"] - cam_y) * zoom
            for r in range(1, 4):
                rad = (6 + r * 5 + math.sin(self.time * 3 + r) * 2) * zoom
                alpha = max(20, 70 - r * 18)
                ring = pygame.Surface((int(rad * 2 + 4), int(rad * 2 + 4)), pygame.SRCALPHA)
                pygame.draw.circle(ring, (120, 200, 210, alpha), (int(rad + 2), int(rad + 2)), int(rad), 1)
                surf.blit(ring, (dx - rad - 2, dy - rad - 2))

    def _draw_lily_pads(self, surf, cam_x, cam_y, zoom):
        for pad in self.lily_pads:
            bob = math.sin(self.time * 1.8 + pad["bob_phase"]) * 1.2
            sx = (pad["x"] - cam_x) * zoom
            sy = (pad["y"] - cam_y + bob) * zoom
            r = pad["r"] * zoom
            # Shadow under pad
            pygame.draw.ellipse(surf, (20, 60, 50, 70), (sx - r * 0.9, sy + r * 0.3, r * 1.8, r * 0.6))
            # Pad body
            pygame.draw.ellipse(surf, (35, 120, 55), (sx - r, sy - r * 0.7, r * 2, r * 1.4))
            pygame.draw.ellipse(surf, (50, 150, 70), (sx - r * 0.85, sy - r * 0.55, r * 1.5, r * 1.0))
            # Notch
            pygame.draw.polygon(surf, (28, 92, 110), [
                (sx, sy),
                (sx + r * 0.9, sy - r * 0.15),
                (sx + r * 0.7, sy + r * 0.25),
            ])
            if pad["flower"]:
                fc = pad["flower_color"]
                pygame.draw.circle(surf, fc, (int(sx + r * 0.15), int(sy - r * 0.1)), max(2, int(3.5 * zoom)))
                pygame.draw.circle(surf, (255, 230, 100), (int(sx + r * 0.15), int(sy - r * 0.1)), max(1, int(1.5 * zoom)))

    def _draw_reeds_and_cattails(self, surf, cam_x, cam_y, zoom):
        # Reeds
        for reed in self.reeds:
            sway = math.sin(self.time * reed["sway_speed"] + reed["sway_phase"]) * 3.5
            sx = (reed["x"] - cam_x) * zoom
            sy = (reed["y"] - cam_y) * zoom
            top_x = sx + (sway + reed["lean"] * reed["h"]) * zoom
            top_y = sy - reed["h"] * zoom
            pygame.draw.line(surf, reed["color"], (sx, sy), (top_x, top_y), max(1, int(2 * zoom)))
            # Tiny leaf
            pygame.draw.line(surf, (70, 140, 55), (sx, sy - reed["h"] * 0.4 * zoom),
                             (sx + 6 * zoom, sy - reed["h"] * 0.55 * zoom), 1)

        # Cattails
        for ct in self.cattails:
            sway = math.sin(self.time * ct["sway_speed"] + ct["sway_phase"]) * 4
            sx = (ct["x"] - cam_x) * zoom
            sy = (ct["y"] - cam_y) * zoom
            top_x = sx + sway * zoom
            top_y = sy - ct["h"] * zoom
            # Stem
            pygame.draw.line(surf, (60, 100, 45), (sx, sy), (top_x, top_y), max(1, int(2.5 * zoom)))
            # Brown head
            hs = ct["head_size"] * zoom
            pygame.draw.ellipse(surf, (110, 70, 35), (top_x - hs * 0.4, top_y - hs * 0.2, hs * 0.8, hs * 1.6))
            pygame.draw.ellipse(surf, (140, 95, 50), (top_x - hs * 0.3, top_y - hs * 0.1, hs * 0.55, hs * 1.2))

    def _draw_rocks_and_flowers(self, surf, cam_x, cam_y, zoom):
        for rock in self.shore_rocks:
            sx = (rock["x"] - cam_x) * zoom
            sy = (rock["y"] - cam_y) * zoom
            r = rock["r"] * zoom
            pygame.draw.ellipse(surf, (40, 45, 40, 80), (sx - r * 0.9, sy + r * 0.3, r * 1.8, r * 0.7))
            pygame.draw.ellipse(surf, rock["color"], (sx - r, sy - r * 0.7, r * 2, r * 1.4))
            # Highlight
            light = tuple(min(255, c + 35) for c in rock["color"])
            pygame.draw.ellipse(surf, light, (sx - r * 0.5, sy - r * 0.5, r * 0.7, r * 0.5))

        for fl in self.shore_flowers:
            sx = (fl["x"] - cam_x) * zoom
            sy = (fl["y"] - cam_y) * zoom
            s = fl["size"] * zoom
            # Stem
            pygame.draw.line(surf, (50, 110, 45), (sx, sy + 4 * zoom), (sx, sy - 2 * zoom), 1)
            # Petals
            for ang in range(0, 360, 60):
                rad = math.radians(ang)
                px = sx + math.cos(rad) * s * 1.3
                py = sy + math.sin(rad) * s * 1.3
                pygame.draw.circle(surf, fl["color"], (int(px), int(py)), max(1, int(s * 0.7)))
            pygame.draw.circle(surf, (255, 230, 80), (int(sx), int(sy)), max(1, int(s * 0.5)))

    def _draw_wildlife(self, surf, cam_x, cam_y, zoom):
        # Fish (very subtle under-surface)
        for f in self.fish:
            sx = (f["x"] - cam_x) * zoom
            sy = (f["y"] - cam_y) * zoom
            # Only draw if roughly on screen
            if -30 < sx < surf.get_width() + 30 and -30 < sy < surf.get_height() + 30:
                wobble = math.sin(f["phase"]) * 2
                col = (40, 90, 110, 90)
                pygame.draw.ellipse(surf, col, (sx - 6 * zoom, sy - 2 * zoom + wobble, 12 * zoom, 5 * zoom))

        # Frogs
        for fr in self.frogs:
            bob = math.sin(fr["idle_phase"]) * 1.5
            sx = (fr["x"] - cam_x) * zoom
            sy = (fr["y"] - cam_y + bob) * zoom
            # Body
            pygame.draw.ellipse(surf, (55, 130, 55), (sx - 7 * zoom, sy - 5 * zoom, 14 * zoom, 10 * zoom))
            pygame.draw.ellipse(surf, (70, 160, 70), (sx - 5 * zoom, sy - 4 * zoom, 10 * zoom, 7 * zoom))
            # Eyes
            eye_dx = 3 * fr["facing"] * zoom
            pygame.draw.circle(surf, (30, 80, 30), (int(sx + eye_dx), int(sy - 5 * zoom)), max(1, int(2.5 * zoom)))
            pygame.draw.circle(surf, (20, 20, 20), (int(sx + eye_dx), int(sy - 5 * zoom)), max(1, int(1.2 * zoom)))
            # Legs
            pygame.draw.line(surf, (45, 110, 45), (sx - 5 * zoom, sy + 3 * zoom),
                             (sx - 10 * zoom, sy + 6 * zoom), max(1, int(1.5 * zoom)))
            pygame.draw.line(surf, (45, 110, 45), (sx + 5 * zoom, sy + 3 * zoom),
                             (sx + 10 * zoom, sy + 6 * zoom), max(1, int(1.5 * zoom)))

        # Ducks
        for d in self.ducks:
            sx = (d["x"] - cam_x) * zoom
            sy = (d["y"] - cam_y) * zoom
            sz = d["size"] * zoom
            bob = math.sin(d["phase"]) * 1.8 * zoom
            facing = 1 if d["vx"] >= 0 else -1

            # Body
            pygame.draw.ellipse(surf, (240, 235, 220), (sx - 10 * sz, sy - 5 * sz + bob, 20 * sz, 11 * sz))
            # Head
            pygame.draw.circle(surf, (250, 245, 230), (int(sx + 9 * sz * facing), int(sy - 6 * sz + bob)), int(5.5 * sz))
            # Bill
            pygame.draw.polygon(surf, (230, 160, 40), [
                (sx + 13 * sz * facing, sy - 6 * sz + bob),
                (sx + 19 * sz * facing, sy - 4 * sz + bob),
                (sx + 13 * sz * facing, sy - 2 * sz + bob),
            ])
            # Eye
            pygame.draw.circle(surf, (20, 20, 20), (int(sx + 11 * sz * facing), int(sy - 7 * sz + bob)), max(1, int(1.3 * sz)))
            # Wing hint
            pygame.draw.ellipse(surf, (200, 195, 180), (sx - 4 * sz, sy - 3 * sz + bob, 10 * sz, 6 * sz))

        # Butterflies
        for b in self.butterflies:
            sx = (b["x"] - cam_x) * zoom
            sy = (b["y"] - cam_y) * zoom
            flap = abs(math.sin(b["phase"] * 4)) * 4 * zoom
            col = b["color"]
            # Wings
            pygame.draw.ellipse(surf, col, (sx - 6 * zoom - flap * 0.3, sy - 3 * zoom, 5 * zoom + flap, 6 * zoom))
            pygame.draw.ellipse(surf, col, (sx + 1 * zoom, sy - 3 * zoom, 5 * zoom + flap, 6 * zoom))
            # Body
            pygame.draw.line(surf, (40, 30, 20), (sx, sy - 2 * zoom), (sx, sy + 3 * zoom), max(1, int(1.5 * zoom)))

        # Dragonflies
        for d in self.dragonflies:
            sx = (d["x"] - cam_x) * zoom
            sy = (d["y"] - cam_y) * zoom
            # Body
            pygame.draw.line(surf, (40, 80, 60), (sx - 6 * zoom, sy), (sx + 6 * zoom, sy), max(1, int(2 * zoom)))
            pygame.draw.circle(surf, (30, 60, 50), (int(sx + 6 * zoom), int(sy)), max(1, int(2 * zoom)))
            # Wings (semi-transparent)
            wing = pygame.Surface((int(14 * zoom), int(8 * zoom)), pygame.SRCALPHA)
            pygame.draw.ellipse(wing, (180, 220, 200, 110), (0, 0, int(14 * zoom), int(8 * zoom)))
            surf.blit(wing, (sx - 7 * zoom, sy - 5 * zoom))

    # ------------------------------------------------------------------
    # Public draw (called from World.draw after terrain, before tall decor)
    # ------------------------------------------------------------------
    def draw(self, surf, cam_x, cam_y, zoom):
        # Early-out if completely off-screen
        r = self.water_rect
        sx = (r.left - cam_x) * zoom
        sy = (r.top - cam_y) * zoom
        if sx > SCREEN_WIDTH + 50 or sy > SCREEN_HEIGHT + 50 or sx + r.width * zoom < -50 or sy + r.height * zoom < -50:
            return

        # Layer order:
        # 1. Water body + depth
        self._draw_water(surf, cam_x, cam_y, zoom)
        # 2. Fish (under)
        # 3. Lily pads
        self._draw_lily_pads(surf, cam_x, cam_y, zoom)
        # 4. Shore rocks & flowers
        self._draw_rocks_and_flowers(surf, cam_x, cam_y, zoom)
        # 5. Reeds & cattails
        self._draw_reeds_and_cattails(surf, cam_x, cam_y, zoom)
        # 6. Wildlife
        self._draw_wildlife(surf, cam_x, cam_y, zoom)

# Needed for the early-out check; main game defines these globals.
try:
    from __main__ import SCREEN_WIDTH, SCREEN_HEIGHT
except Exception:
    SCREEN_WIDTH, SCREEN_HEIGHT = 1280, 800


