import pygame
import sys


class MouseInteractionSystem:
    """Single context-sensitive mouse controller. Detects the hovered target,
    checks range + line-of-sight, then calls EXISTING functions only
    (water_tap.toggle / toggle_carry, hose.*, world.plant_crop / harvest_crop,
    vending & market via synthetic key events so their logic is never duplicated)."""

    def __init__(self, game):
        self.game = game
        self.hover = None
        self._hand = False
        self._font = pygame.font.Font(None, 18)
        main_mod = sys.modules[type(game).__module__]
        self.QuestionPopup = main_mod.QuestionPopup
        self.TILE = main_mod.TILE_SIZE

    # ---------------- helpers ----------------
    def _mouse_world(self):
        g = self.game
        mx, my = pygame.mouse.get_pos()
        z = g.game_state.zoom
        return g.camera_x + mx / z, g.camera_y + my / z, mx, my

    def _blocked(self):
        g = self.game
        return (g.game_mode != "farm" or g.barn_storage.active
                or g.active_vending_machine is not None or g.city_market.active
                or (g.current_question and g.current_question.active)
                or g.quiz.active or g.tutorial.active)

    def _near(self, tx, ty, r=1):
        p = self.game.player
        return abs(tx - p.tx) <= r and abs(ty - p.ty) <= r

    def _los(self, tx, ty):
        g = self.game
        x0, y0 = g.player.tx, g.player.ty
        steps = max(abs(tx - x0), abs(ty - y0))
        for i in range(1, steps):
            t = i / steps
            if g.world.is_collision(round(x0 + (tx - x0) * t), round(y0 + (ty - y0) * t)):
                return False
        return True

    # ---------------- targeting ----------------
    def get_target(self):
        g = self.game
        if self._blocked():
            return None
        wx, wy, mx, my = self._mouse_world()
        sh = pygame.display.get_surface().get_height()
        if my < 110 or my > sh - 80:      # ignore UI bars
            return None
        ts = self.TILE
        p = g.player
        tap = g.water_tap
        hose = getattr(g, "hose", None)

        def hit(rx, ry, rw, rh):
            return rx <= wx <= rx + rw and ry <= wy <= ry + rh

        tap_rect = (tap.tx * ts - 12, tap.ty * ts + ts - 110, 72, 110)
        hand_rect = (p.x + 2, p.y - 12, 36, 44)

        if hose is not None:
            hx, hy = hose.holder_px
            if hose.state == "stored" and hit(hx - 18, hy - 18, 36, 36) \
                    and self._near(int(hx // ts), int(hy // ts)) and self._los(int(hx // ts), int(hy // ts)):
                return {"id": "hose_take", "label": "[Click] Take Hose"}
            if hose.state == "carried" and hit(*hand_rect):
                if self._near(*hose.tap_tile):
                    return {"id": "hose_conn", "label": "[Click] Connect Hose"}
                if self._near(int(hx // ts), int(hy // ts)):
                    return {"id": "hose_hang", "label": "[Click] Hang Hose"}
            if hose.state == "connected" and self._near(*hose.tap_tile) and hit(*tap_rect):
                return {"id": "hose_disc", "label": "[Click] Disconnect Hose"}

        if tap.bucket_carried:
            if hit(*hand_rect):
                return {"id": "bucket", "label": "[Click] Put Down Bucket"}
        elif tap.can_bucket(p.tx, p.ty):
            if hit(tap.bucket_x - 12, tap.bucket_y - 34, 24, 36):
                return {"id": "bucket", "label": "[Click] Pick Up Bucket"}

        if hit(*tap_rect) and tap.player_near(p.tx, p.ty):
            return {"id": "tap", "label": "[L/R Click] Use Tap"}

        for v in g.world.vending_machines:
            if hit(v.x * ts, v.y * ts - ts, ts, ts * 2) and self._near(v.x, v.y) and self._los(v.x, v.y):
                return {"id": "vending", "label": "[Click] Vending Machine"}

        for typ, x, y in g.world.decor:
            if typ == "truck" and hit(x * ts - 18, y * ts - 20, ts * 4, int(ts * 2.2)) \
                    and self._near(x, y, 2) and self._los(x, y):
                return {"id": "truck", "label": "[Click] City Market"}

        for t in g.world.fruit_trees:
            if t.has_fruits and hit(t.x * ts - 24, t.y * ts - 45, 96, 130) \
                    and self._near(t.x, t.y) and self._los(t.x, t.y):
                return {"id": "tree", "x": t.x, "y": t.y, "label": "[Click] Harvest Fruit"}

        tx, ty = int(wx // ts), int(wy // ts)
        if 0 <= tx < g.world.width and 0 <= ty < g.world.height and self._near(tx, ty) and self._los(tx, ty):
            sel = g.inventory.get_selected_item()
            if (tx, ty) in g.world.crops:
                if g.world.crops[(tx, ty)]["growth"] >= 1.0:
                    return {"id": "harvest", "x": tx, "y": ty, "label": "[Click] Harvest"}
                if sel == "hoe":
                    return {"id": "hoe", "x": tx, "y": ty, "label": "[Click] Hoe Crop"}
            elif g.world.tiles[ty][tx].value == 1:
                if sel == "hoe":
                    return {"id": "hoe", "x": tx, "y": ty, "label": "[Click] Hoe Soil"}
                if sel and sel.endswith("_seed"):
                    return {"id": "plant", "x": tx, "y": ty, "label": "[Click] Plant"}
        return None

    # ---------------- click dispatch ----------------
    def on_click(self, pos, button):
        g = self.game
        t = self.get_target()
        if not t:
            return
        i = t["id"]
        if i == "tap" and button in (1, 3):
            g.water_tap.toggle()
        elif i == "bucket" and button == 1:
            g.water_tap.toggle_carry(g.player)
        elif i in ("hose_take", "hose_hang") and button == 1:
            m = g.hose.toggle_take_hang()
            if m:
                g.show_temporary_message(m, (100, 200, 100))
        elif i in ("hose_conn", "hose_disc") and button == 1:
            m = g.hose.toggle_connect()
            if m:
                g.show_temporary_message(m, (100, 200, 100))
        elif i == "vending" and button == 1:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_v, mod=0, unicode=""))
        elif i == "truck" and button == 1:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0, unicode=""))
        elif i == "tree" and button == 1:
            self._tree(t["x"], t["y"])
        elif i == "harvest" and button == 1:
            self._harvest(t["x"], t["y"])
        elif i == "plant" and button == 1:
            self._plant(t["x"], t["y"])
        elif i == "hoe" and button == 1:
            self._hoe(t["x"], t["y"])

    # ---- same underlying functions the keyboard uses ----
    def _tree(self, x, y):
        g = self.game
        if g.game_state.energy >= 10:
            res = g.world.harvest_fruit_tree(x, y, g.game_state, g.inventory)
            if res:
                g.show_temporary_message(res, (100, 200, 100))
                g.world.particle_system.emit(x * self.TILE + self.TILE // 2,
                                             y * self.TILE + self.TILE // 2, (255, 200, 100), 10, 0.5)
        else:
            g.show_temporary_message("Not enough energy! Need 10 energy!", (200, 100, 100))

    def _plant(self, x, y):
        g = self.game
        sel = g.inventory.get_selected_item()
        if not sel or not sel.endswith("_seed"):
            g.show_temporary_message("Select a seed first (1/2)!", (200, 200, 100)); return
        if g.inventory.items.get(sel, 0) <= 0:
            g.show_temporary_message("No seeds left for this crop!", (200, 100, 100)); return
        if g.game_state.energy < 8:
            g.show_temporary_message("Not enough energy! Need 8 energy!", (200, 100, 100)); return
        q = g.question_manager.get_question(
            f"plant_{sel}", f"Planting {sel.replace('_seed', '').capitalize()} - Quick Quiz!",
            fallback_categories=("plant_general", "general"))
        if q:
            g.pending_action = {"type": "plant", "seed": sel, "x": x, "y": y}
            g.current_question = self.QuestionPopup(q, g.on_question_complete)

    def _harvest(self, x, y):
        g = self.game
        crop = g.world.crops.get((x, y))
        if not crop or crop["growth"] < 1.0:
            return
        if g.game_state.energy < 5:
            g.show_temporary_message("Not enough energy! Need 5 energy!", (200, 100, 100)); return
        q = g.question_manager.get_question(
            f"harvest_{crop['type']}", f"Harvesting {crop['type'].capitalize()} - Quick Quiz!",
            fallback_categories=("harvest_general", "general"))
        if q:
            g.pending_action = {"type": "harvest", "crop": crop["type"], "x": x, "y": y}
            g.current_question = self.QuestionPopup(q, g.on_question_complete)

    def _hoe(self, x, y):
        g = self.game
        if (x, y) in g.world.crops:
            del g.world.crops[(x, y)]
            g.world.tiles[y][x] = g.world.tiles[y][x].__class__(1)  # back to SOIL
            g.world.particle_system.emit(x * self.TILE + 24, y * self.TILE + 24, (140, 100, 60), 8, 0.4)
            g.show_temporary_message("Hoed the crop back into soil.", (200, 200, 100))
        else:
            g.world.particle_system.emit(x * self.TILE + 24, y * self.TILE + 24, (140, 100, 60), 6, 0.3)
            g.show_temporary_message("Soil is ready for planting!", (100, 200, 100))

    # ---------------- single tiny indicator + cursor ----------------
    def draw(self, surf):
        t = None if self._blocked() else self.get_target()
        self.hover = t
        hand = t is not None
        if hand != self._hand:
            self._hand = hand
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if hand else pygame.SYSTEM_CURSOR_ARROW)
        if t:
            txt = self._font.render(t["label"], True, (255, 255, 255))
            mx, my = pygame.mouse.get_pos()
            bg = pygame.Surface((txt.get_width() + 10, 22), pygame.SRCALPHA)
            bg.fill((10, 10, 14, 170))
            surf.blit(bg, (mx + 14, my + 10))
            surf.blit(txt, (mx + 19, my + 12))