import pygame
import math
import random


class HoseSystem:
    """Flexible hose: stored coiled on the barn -> carried -> connected to tap.
    Hold LEFT mouse (tap open) to spray toward the cursor; wet soil gates growth."""

    def __init__(self, tile_size):
        self.ts = tile_size
        self.state = "stored"
        self.holder_px = (16 * tile_size + 20, 5 * tile_size + 20)
        self.tap_tile = (14, 5)
        self.moisture = {}
        self.spray = []
        self.spraying = False

    def near_storage(self, tx, ty):
        hx, hy = self.holder_px
        return abs(tx - int(hx // self.ts)) <= 1 and abs(ty - int(hy // self.ts)) <= 1

    def near_tap(self, tx, ty):
        return abs(tx - self.tap_tile[0]) <= 1 and abs(ty - self.tap_tile[1]) <= 1

    def can_use_at_tap(self, tx, ty):
        """Player can connect/disconnect the hose at the tap."""
        if self.state not in ("carried", "connected"):
            return False
        return abs(tx - self.tap_tile[0]) <= 1 and abs(ty - self.tap_tile[1]) <= 1

    def can_use_at_storage(self, tx, ty):
        """Player can take/hang the hose at the barn holder."""
        if self.state not in ("stored", "carried"):
            return False
        hx, hy = self.holder_px
        return abs(tx - int(hx // self.ts)) <= 1 and abs(ty - int(hy // self.ts)) <= 1

    def toggle_take_hang(self):
        if self.state == "stored":
            self.state = "carried"; return "Took the hose!"
        if self.state == "carried":
            self.state = "stored"; return "Hose hung back on the barn."
        if self.state == "connected":
            self.state = "carried"; self.spraying = False; return "Hose disconnected."
        return None

    def toggle_connect(self):
        if self.state == "carried":
            self.state = "connected"; return "Hose connected to the tap!"
        if self.state == "connected":
            self.state = "carried"; self.spraying = False; return "Hose disconnected."
        return None

    def is_watered(self, x, y):
        return self.moisture.get((x, y), 0.0) >= 0.25

    def update(self, dt, world, tap, player, blocked, cam_x, cam_y, zoom):
        held = pygame.mouse.get_pressed()[0]
        self.spraying = (self.state == "connected" and tap.open and held and not blocked)
        gaining = set()
        if self.spraying:
            px, py = player.x + 12, player.y + 8
            mx, my = pygame.mouse.get_pos()
            wx = cam_x + mx / zoom
            wy = cam_y + my / zoom
            dx, dy = wx - px, wy - py
            d = math.hypot(dx, dy) or 1
            ax, ay = dx / d, dy / d
            for step in range(1, 8):
                dist = step * 0.5 * self.ts
                ttx = int((px + ax * dist) // self.ts)
                tty = int((py + ay * dist) // self.ts)
                if 0 <= ttx < world.width and 0 <= tty < world.height:
                    if world.tiles[tty][ttx].value in (1, 2):
                        gaining.add((ttx, tty))
                        m = self.moisture.get((ttx, tty), 0.0)
                        self.moisture[(ttx, tty)] = min(1.0, m + dt / 1.2)
            if len(self.spray) < 120:
                for _ in range(4):
                    ang = math.atan2(ay, ax) + random.uniform(-0.25, 0.25)
                    sp = random.uniform(120, 240)
                    self.spray.append({"x": px + ax * 10, "y": py + ay * 10,
                                       "vx": math.cos(ang) * sp, "vy": math.sin(ang) * sp,
                                       "life": random.uniform(0.25, 0.5)})
        if world.game_state and world.game_state.weather == "rainy":
            for y in range(world.height):
                for x in range(world.width):
                    if world.tiles[y][x].value in (1, 2):
                        gaining.add((x, y))
                        m = self.moisture.get((x, y), 0.0)
                        self.moisture[(x, y)] = min(1.0, m + dt / 25.0)
        for key in list(self.moisture.keys()):
            if key not in gaining:
                m = self.moisture[key] - dt / 90.0
                if m <= 0:
                    del self.moisture[key]
                else:
                    self.moisture[key] = m
        for p in self.spray[:]:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 160 * dt
            p["life"] -= dt
            if p["life"] <= 0:
                self.spray.remove(p)

    def draw(self, surf, cam_x, cam_y, zoom, player, tap):
        z = zoom
        tsz = max(1, int(self.ts * z))
        if self.moisture:
            wet = pygame.Surface((tsz, tsz), pygame.SRCALPHA)
            wet.fill((25, 18, 12, 110))
            for (x, y), m in self.moisture.items():
                if m <= 0.03:
                    continue
                sx = int((x * self.ts - cam_x) * z)
                sy = int((y * self.ts - cam_y) * z)
                if sx + tsz < 0 or sy + tsz < 0 or sx > surf.get_width() or sy > surf.get_height():
                    continue
                wet.set_alpha(int(min(1.0, m) * 255))
                surf.blit(wet, (sx, sy))
        hx = (self.holder_px[0] - cam_x) * z
        hy = (self.holder_px[1] - cam_y) * z
        hand_x = (player.x + 20 - cam_x) * z
        hand_y = (player.y + 6 - cam_y) * z
        green, green_d = (35, 110, 55), (25, 80, 40)
        if self.state == "stored":
            pygame.draw.rect(surf, (90, 70, 45), (int(hx - 2 * z), int(hy - 15 * z), int(4 * z), int(7 * z)))
            for r in (10, 7, 4):
                pygame.draw.circle(surf, green, (int(hx), int(hy)), int(r * z), max(2, int(2.5 * z)))
            pygame.draw.circle(surf, green_d, (int(hx), int(hy)), int(10 * z), max(1, int(1.5 * z)))
            return
        if self.state == "connected":
            spx = (tap.tx * self.ts - (tap.w - self.ts) // 2 + getattr(tap, "spout_x", 20) - cam_x) * z
            spy = (tap.ty * self.ts + self.ts - tap.h + getattr(tap, "spout_y", 57) - cam_y) * z
            p0 = (spx, spy)
        else:
            p0 = (hand_x - 6 * z, hand_y + 16 * z)
        p2 = (hand_x, hand_y)
        mid = ((p0[0] + p2[0]) / 2, max(p0[1], p2[1]) + 26 * z)
        pts = []
        for i in range(13):
            t = i / 12.0
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * mid[0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * mid[1] + t * t * p2[1]))
        pygame.draw.lines(surf, green_d, False, pts, max(3, int(4 * z)))
        pygame.draw.lines(surf, green, False, pts, max(2, int(2.5 * z)))
        mx, my = pygame.mouse.get_pos()
        dx, dy = mx - hand_x, my - hand_y
        d = math.hypot(dx, dy) or 1
        ax, ay = dx / d, dy / d
        pygame.draw.line(surf, (70, 75, 80), (hand_x, hand_y),
                         (hand_x + ax * 10 * z, hand_y + ay * 10 * z), max(2, int(3 * z)))
        if self.spraying:
            for fan in (-0.15, 0.0, 0.15):
                ang = math.atan2(ay, ax) + fan
                ex = hand_x + math.cos(ang) * 3.2 * self.ts * z
                ey = hand_y + math.sin(ang) * 3.2 * self.ts * z
                pygame.draw.line(surf, (170, 215, 250),
                                 (int(hand_x + ax * 10 * z), int(hand_y + ay * 10 * z)),
                                 (int(ex), int(ey)), max(1, int(1.5 * z)))
        for p in self.spray:
            pygame.draw.circle(surf, (140, 190, 235),
                               (int((p["x"] - cam_x) * z), int((p["y"] - cam_y) * z)),
                               max(1, int(1.5 * z)))