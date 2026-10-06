"""
story_cinematic.py – ZHING NOR Bhutanese Opening Cinematic
==========================================================
Complete 6-scene animated intro that leads directly into Farm gameplay.

Reusable systems:
  AssetManager, FadeTransition, CinematicCamera, DialogueBox,
  AnimatedCharacter, EnvironmentAnimation, StoryManager

Controls during cinematic:
  SPACE / ENTER / LEFT CLICK  → advance dialogue or skip typing
  ESC                         → skip entire cinematic (dev / impatient players)

Missing assets never crash the game – procedural fallbacks are used.
"""

import pygame
import math
import random
import os
import threading
from enum import Enum, auto

# ---------------------------------------------------------------------------
# Asset paths (place real images here if you have them)
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
ARTEFACTS_DIR = os.path.join(ASSETS_DIR, "artefacts")
AUDIO_DIR = os.path.join(ASSETS_DIR, "audio")
CHARACTERS_DIR = os.path.join(ASSETS_DIR, "characters")

# Expected optional files (all optional):
#   assets/village_bg.png, farm_bg.png, house_bg.png, mountain_bg.png
#   assets/truck.png, player.png, grandfather.png, mother.png, father.png
#   assets/audio/village.ogg, farm.ogg, emotional.ogg, wind.ogg, birds.ogg, rain.ogg


# ===========================================================================
# ASSET MANAGER – loads images/sounds with safe fallbacks
# ===========================================================================
class AssetManager:
    def __init__(self):
        self.images = {}
        self.sounds = {}
        self.music_loaded = {}
        self._ensure_dirs()

    def _ensure_dirs(self):
        for d in (ASSETS_DIR, ARTEFACTS_DIR, AUDIO_DIR, CHARACTERS_DIR):
            try:
                os.makedirs(d, exist_ok=True)
            except Exception:
                pass

    def _image_candidates(self, filename):
        # Exact project structure first, then a few safe fallbacks.
        return [
            os.path.join(ARTEFACTS_DIR, filename),
            os.path.join(ASSETS_DIR, filename),
            os.path.join(CHARACTERS_DIR, filename),
        ]

    def load_image(self, key, filename, size=None, fallback_color=(80, 120, 60)):
        path = next((p for p in self._image_candidates(filename) if os.path.isfile(p)), None)
        if path:
            try:
                img = pygame.image.load(path)
                try:
                    img = img.convert_alpha()
                except Exception:
                    img = img.convert()
                if size:
                    img = pygame.transform.smoothscale(img, size)
                self.images[key] = img
                print(f"[IMAGE] Loaded {key}: {path}")
                return img
            except Exception as exc:
                print(f"[IMAGE] FAILED {key}: {path} -> {exc}")
        else:
            print(f"[IMAGE] MISSING {key}: {os.path.join(ARTEFACTS_DIR, filename)}")

        w, h = size if size else (320, 180)
        surf = pygame.Surface((max(1, int(w)), max(1, int(h))), pygame.SRCALPHA)
        surf.fill((*fallback_color, 255))
        self.images[key] = surf
        return surf

    def get(self, key, default=None):
        return self.images.get(key, default)

    def load_sound(self, key, filename):
        candidates = [os.path.join(AUDIO_DIR, filename)]
        if filename.endswith('.ogg'):
            candidates.append(os.path.join(AUDIO_DIR, filename + '.mp3'))
        path = next((p for p in candidates if os.path.isfile(p)), None)
        if path:
            try:
                self.sounds[key] = pygame.mixer.Sound(path)
                print(f"[AUDIO] Loaded {key}: {path}")
                return self.sounds[key]
            except Exception as exc:
                print(f"[AUDIO] FAILED {key}: {path} -> {exc}")
        else:
            print(f"[AUDIO] MISSING {key}: {candidates[0]}")
        self.sounds[key] = None
        return None

    def play_sound(self, key, volume=0.5):
        s = self.sounds.get(key)
        if s:
            try:
                s.set_volume(volume)
                s.play()
            except Exception:
                pass

    def play_music(self, key, filename, volume=0.35, loops=-1):
        candidates = [os.path.join(AUDIO_DIR, filename)]
        if filename.endswith('.ogg'):
            candidates.append(os.path.join(AUDIO_DIR, filename + '.mp3'))
        path = next((p for p in candidates if os.path.isfile(p)), None)
        if path:
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(volume)
                pygame.mixer.music.play(loops)
                self.music_loaded[key] = True
                print(f"[MUSIC] Playing {key}: {path}")
                return True
            except Exception as exc:
                print(f"[MUSIC] FAILED {key}: {path} -> {exc}")
        else:
            print(f"[MUSIC] MISSING {key}: {candidates[0]}")
        return False

    def stop_music(self):
        try:
            pygame.mixer.music.fadeout(500)
        except Exception:
            pass


# ===========================================================================
# FADE TRANSITION
# ===========================================================================
class FadeTransition:
    def __init__(self, duration=1.0):
        self.duration = max(0.05, duration)
        self.timer = 0.0
        self.mode = None          # "in" | "out" | None
        self.alpha = 0
        self.done = True
        self.color = (0, 0, 0)

    def start_fade_out(self, duration=None, color=(0, 0, 0)):
        if duration:
            self.duration = duration
        self.mode = "out"
        self.timer = 0.0
        self.alpha = 0
        self.done = False
        self.color = color

    def start_fade_in(self, duration=None, color=(0, 0, 0)):
        if duration:
            self.duration = duration
        self.mode = "in"
        self.timer = 0.0
        self.alpha = 255
        self.done = False
        self.color = color

    def update(self, dt):
        if self.done or self.mode is None:
            return
        self.timer += dt
        t = min(1.0, self.timer / self.duration)
        if self.mode == "out":
            self.alpha = int(255 * t)
        else:
            self.alpha = int(255 * (1.0 - t))
        if t >= 1.0:
            self.done = True
            if self.mode == "in":
                self.alpha = 0
            else:
                self.alpha = 255

    def draw(self, surf):
        if self.alpha <= 0:
            return
        overlay = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        overlay.fill((*self.color, self.alpha))
        surf.blit(overlay, (0, 0))


# ===========================================================================
# CINEMATIC CAMERA
# ===========================================================================
class CinematicCamera:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.x = 0.0
        self.y = 0.0
        self.zoom = 1.0
        self.target_x = 0.0
        self.target_y = 0.0
        self.target_zoom = 1.0
        self.lerp_speed = 2.2

    def set_target(self, x, y, zoom=None, instant=False):
        self.target_x = x
        self.target_y = y
        if zoom is not None:
            self.target_zoom = zoom
        if instant:
            self.x = x
            self.y = y
            if zoom is not None:
                self.zoom = zoom

    def pan(self, dx, dy):
        self.target_x += dx
        self.target_y += dy

    def update(self, dt):
        self.x += (self.target_x - self.x) * min(1.0, self.lerp_speed * dt)
        self.y += (self.target_y - self.y) * min(1.0, self.lerp_speed * dt)
        self.zoom += (self.target_zoom - self.zoom) * min(1.0, self.lerp_speed * dt)

    def apply(self, world_x, world_y):
        """World → screen coordinates under current camera."""
        sx = (world_x - self.x) * self.zoom + self.w / 2
        sy = (world_y - self.y) * self.zoom + self.h / 2
        return sx, sy


# ===========================================================================
# NARRATOR VOICE – optional Windows text-to-speech
# ===========================================================================
class NarratorVoice:
    def __init__(self):
        self.lock = threading.Lock()
        self.enabled = True

    def speak(self, text):
        if not self.enabled or not text:
            return
        def worker():
            with self.lock:
                try:
                    import pyttsx3
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 155)
                    engine.setProperty("volume", 1.0)
                    try:
                        voices = engine.getProperty("voices") or []
                        for voice in voices:
                            info = (getattr(voice, "name", "") + " " + getattr(voice, "id", "")).lower()
                            if "english" in info or "zira" in info or "david" in info:
                                engine.setProperty("voice", voice.id)
                                break
                    except Exception:
                        pass
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
                except Exception as exc:
                    print("[NARRATOR] Voice unavailable:", exc)
                    print("[NARRATOR] Install with: py -m pip install pyttsx3")
        threading.Thread(target=worker, daemon=True).start()

    def stop(self):
        pass

NARRATOR_VOICE = NarratorVoice()

# ===========================================================================
# DIALOGUE BOX
# ===========================================================================
class DialogueBox:
    def __init__(self, screen_w, screen_h):
        self.sw = screen_w
        self.sh = screen_h
        self.active = False
        self.name = ""
        self.full_text = ""
        self.displayed = ""
        self.char_idx = 0
        self.type_speed = 38.0          # chars per second
        self.type_timer = 0.0
        self.finished_typing = False
        self.portrait = None
        self.box_h = 130
        self.padding = 18
        self.name_color = (255, 220, 120)
        self.text_color = (240, 240, 235)
        self.bg_color = (20, 28, 38, 220)
        self.border_color = (180, 140, 70)

    def show(self, name, text, portrait=None):
        # Prevent the same dialogue from being restarted every frame
        if self.active and self.name == name and self.full_text == text:
            return

        self.active = True
        self.name = name
        self.full_text = text
        self.displayed = ""
        self.char_idx = 0
        self.type_timer = 0.0
        self.finished_typing = False
        self.portrait = portrait

        if name.strip().lower() == "narrator":
            NARRATOR_VOICE.speak(text)
    def skip_or_advance(self):
        """Return True if dialogue is fully finished and can be dismissed."""
        if not self.active:
            return True
        if not self.finished_typing:
            self.displayed = self.full_text
            self.char_idx = len(self.full_text)
            self.finished_typing = True
            return False
        self.active = False
        return True

    def update(self, dt):
        if not self.active or self.finished_typing:
            return
        self.type_timer += dt
        while self.type_timer >= 1.0 / self.type_speed and self.char_idx < len(self.full_text):
            self.type_timer -= 1.0 / self.type_speed
            self.char_idx += 1
            self.displayed = self.full_text[:self.char_idx]
        if self.char_idx >= len(self.full_text):
            self.finished_typing = True

    def draw(self, surf):
        if not self.active:
            return
        box_y = self.sh - self.box_h - 20
        box_rect = pygame.Rect(30, box_y, self.sw - 60, self.box_h)

        # Background
        bg = pygame.Surface((box_rect.w, box_rect.h), pygame.SRCALPHA)
        bg.fill(self.bg_color)
        surf.blit(bg, box_rect.topleft)
        pygame.draw.rect(surf, self.border_color, box_rect, 2, border_radius=8)

        # Portrait
        text_x = box_rect.x + self.padding
        if self.portrait:
            psize = 90
            try:
                p = pygame.transform.smoothscale(self.portrait, (psize, psize))
                surf.blit(p, (box_rect.x + 12, box_rect.y + (self.box_h - psize) // 2))
                text_x = box_rect.x + psize + 28
            except Exception:
                pass

        # Name
        font_name = pygame.font.Font(None, 28)
        name_surf = font_name.render(self.name, True, self.name_color)
        surf.blit(name_surf, (text_x, box_rect.y + 12))

        # Text (word-wrap)
        font = pygame.font.Font(None, 26)
        max_w = box_rect.right - text_x - self.padding
        words = self.displayed.split(" ")
        lines, current = [], ""
        for w in words:
            test = (current + " " + w).strip()
            if font.size(test)[0] <= max_w:
                current = test
            else:
                if current:
                    lines.append(current)
                current = w
        if current:
            lines.append(current)
        for i, line in enumerate(lines[:3]):
            ts = font.render(line, True, self.text_color)
            surf.blit(ts, (text_x, box_rect.y + 42 + i * 26))

        # Continue hint
        if self.finished_typing:
            hint = pygame.font.Font(None, 20).render("[SPACE]", True, (180, 180, 160))
            surf.blit(hint, (box_rect.right - 70, box_rect.bottom - 22))


# ===========================================================================
# SIMPLE ANIMATED PROCEDURAL CHARACTERS (Bhutanese style)
# ===========================================================================
class AnimatedCharacter:
    """Lightweight stick-figure style Bhutanese character for cinematics."""

    def __init__(self, x, y, gender="male", name="Player", scale=1.0):
        self.x = float(x)
        self.y = float(y)
        self.gender = gender
        self.name = name
        self.scale = scale
        self.facing = 1          # 1 right, -1 left
        self.walk_phase = 0.0
        self.action = "idle"     # idle | walk | plant | water | talk | look
        self.action_timer = 0.0
        self.visible = True
        # Colours – gho (male) / kira (female) inspired
        if gender == "male":
            self.body = (55, 90, 140)       # deep blue gho
            self.skirt = (40, 70, 110)
            self.hair  = (30, 25, 20)
        else:
            self.body = (160, 60, 70)       # kira red
            self.skirt = (120, 40, 55)
            self.hair  = (25, 20, 15)
        self.skin = (220, 175, 140)

    def set_action(self, action, duration=2.0):
        self.action = action
        self.action_timer = duration

    def move_toward(self, tx, ty, speed, dt):
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 2:
            self.action = "idle"
            return True
        self.facing = 1 if dx >= 0 else -1
        self.action = "walk"
        self.x += (dx / dist) * speed * dt
        self.y += (dy / dist) * speed * dt
        self.walk_phase += dt * 8
        return False

    def update(self, dt):
        self.action_timer = max(0.0, self.action_timer - dt)
        if self.action == "walk":
            self.walk_phase += dt * 8
        elif self.action_timer <= 0 and self.action not in ("idle", "walk"):
            self.action = "idle"

    def draw(self, surf, cam: CinematicCamera):
        if not self.visible:
            return
        sx, sy = cam.apply(self.x, self.y)
        s = self.scale * cam.zoom
        # Shadow
        pygame.draw.ellipse(surf, (0, 0, 0, 60),
                            (sx - 14 * s, sy + 18 * s, 28 * s, 8 * s))
        # Legs
        leg_off = math.sin(self.walk_phase) * 6 * s if self.action == "walk" else 0
        pygame.draw.line(surf, (40, 35, 30),
                         (sx - 5 * s, sy + 8 * s),
                         (sx - 5 * s + leg_off, sy + 22 * s), max(2, int(3 * s)))
        pygame.draw.line(surf, (40, 35, 30),
                         (sx + 5 * s, sy + 8 * s),
                         (sx + 5 * s - leg_off, sy + 22 * s), max(2, int(3 * s)))
        # Body / gho-kira
        body_rect = pygame.Rect(sx - 12 * s, sy - 18 * s, 24 * s, 28 * s)
        pygame.draw.rect(surf, self.body, body_rect, border_radius=int(4 * s))
        # Skirt / lower gho
        pygame.draw.rect(surf, self.skirt,
                         (sx - 13 * s, sy + 4 * s, 26 * s, 12 * s),
                         border_radius=int(3 * s))
        # Head
        pygame.draw.circle(surf, self.skin, (int(sx), int(sy - 26 * s)), int(10 * s))
        # Hair
        pygame.draw.arc(surf, self.hair,
                        (sx - 11 * s, sy - 36 * s, 22 * s, 16 * s),
                        3.4, 6.0, max(2, int(4 * s)))
        # Arms (simple)
        arm_y = sy - 8 * s
        if self.action == "plant":
            pygame.draw.line(surf, self.skin,
                             (sx + 10 * s * self.facing, arm_y),
                             (sx + 18 * s * self.facing, sy + 6 * s), max(2, int(3 * s)))
        elif self.action == "water":
            pygame.draw.line(surf, self.skin,
                             (sx + 10 * s * self.facing, arm_y),
                             (sx + 20 * s * self.facing, sy - 2 * s), max(2, int(3 * s)))
            # watering can
            pygame.draw.ellipse(surf, (90, 90, 100),
                                (sx + 16 * s * self.facing, sy - 8 * s, 12 * s, 8 * s))
        else:
            pygame.draw.line(surf, self.skin,
                             (sx - 12 * s, arm_y),
                             (sx - 18 * s, sy + 4 * s), max(2, int(3 * s)))
            pygame.draw.line(surf, self.skin,
                             (sx + 12 * s, arm_y),
                             (sx + 18 * s, sy + 4 * s), max(2, int(3 * s)))


# ===========================================================================
# ENVIRONMENT ANIMATION HELPERS
# ===========================================================================
class Cloud:
    def __init__(self, x, y, speed, scale=1.0):
        self.x = x
        self.y = y
        self.speed = speed
        self.scale = scale

    def update(self, dt, screen_w):
        self.x += self.speed * dt
        if self.x > screen_w + 120:
            self.x = -120

    def draw(self, surf):
        s = self.scale
        for ox, oy, r in [(-20, 0, 22), (0, -8, 28), (25, 0, 20), (10, 5, 18)]:
            pygame.draw.circle(surf, (255, 255, 255, 200),
                               (int(self.x + ox * s), int(self.y + oy * s)),
                               int(r * s))


class Bird:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(40, 90)
        self.phase = random.uniform(0, 6.28)

    def update(self, dt, screen_w):
        self.x += self.vx * dt
        self.y += math.sin(self.phase + self.x * 0.02) * 12 * dt
        self.phase += dt * 6
        if self.x > screen_w + 40:
            self.x = -40
            self.y = random.randint(40, 160)

    def draw(self, surf):
        wing = math.sin(self.phase) * 6
        pygame.draw.line(surf, (30, 30, 30),
                         (self.x - 6, self.y + wing),
                         (self.x, self.y), 2)
        pygame.draw.line(surf, (30, 30, 30),
                         (self.x, self.y),
                         (self.x + 6, self.y + wing), 2)


class PrayerFlag:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.phase = random.uniform(0, 6.28)

    def update(self, dt):
        self.phase += dt * 3.5

    def draw(self, surf, cam=None):
        sx, sy = self.x, self.y
        if cam:
            sx, sy = cam.apply(self.x, self.y)
        wave = math.sin(self.phase) * 4
        points = [
            (sx, sy),
            (sx + 18 + wave, sy + 2),
            (sx + 16 + wave, sy + 14),
            (sx, sy + 12),
        ]
        pygame.draw.polygon(surf, self.color, points)
        pygame.draw.line(surf, (60, 40, 20), (sx, sy - 30), (sx, sy + 40), 2)


class TreeSway:
    def __init__(self, x, y, height=60):
        self.x = x
        self.y = y
        self.height = height
        self.phase = random.uniform(0, 6.28)

    def update(self, dt):
        self.phase += dt * 1.8

    def draw(self, surf, cam=None):
        sx, sy = self.x, self.y
        if cam:
            sx, sy = cam.apply(self.x, self.y)
            h = self.height * cam.zoom
        else:
            h = self.height
        sway = math.sin(self.phase) * 3
        # trunk
        pygame.draw.line(surf, (90, 60, 30),
                         (sx, sy), (sx + sway * 0.3, sy - h * 0.55), 5)
        # foliage
        pygame.draw.circle(surf, (50, 110, 45),
                           (int(sx + sway), int(sy - h * 0.7)), int(h * 0.35))
        pygame.draw.circle(surf, (60, 130, 55),
                           (int(sx + sway - 8), int(sy - h * 0.75)), int(h * 0.25))


# ===========================================================================
# SCENE DEFINITIONS
# ===========================================================================
class SceneID(Enum):
    TITLE = auto()
    VILLAGE = auto()
    FAMILY_FARM = auto()
    FAILED_HARVEST = auto()
    FAMILY_DISCUSSION = auto()
    OLD_TRUCK = auto()
    BEGIN_JOURNEY = auto()
    DONE = auto()


# ===========================================================================
# STORY MANAGER – orchestrates the whole cinematic
# ===========================================================================
class StoryManager:
    """
    Runs the 6-scene Bhutanese intro.
    Call:
        story = StoryManager(screen_w, screen_h)
        story.start()
        ...
        status = story.update(dt)   # "running" | "finished"
        story.handle_event(event)
        story.draw(screen)
    When finished, the main game should switch to farm mode.
    """

    def __init__(self, screen_w, screen_h):
        self.sw = screen_w
        self.sh = screen_h
        self.assets = AssetManager()
        self.fade = FadeTransition(1.2)
        self.cam = CinematicCamera(screen_w, screen_h)
        self.dialogue = DialogueBox(screen_w, screen_h)

        self.scene = SceneID.TITLE
        self.scene_timer = 0.0
        self.sub_step = 0          # dialogue / animation step inside a scene
        self.running = False
        self.finished = False
        self.waiting_for_input = False

        # Environment objects
        self.clouds = []
        self.birds = []
        self.flags = []
        self.trees = []
        self.characters = {}

        # Title animation
        self.title_alpha = 0
        self.subtitle_alpha = 0
        self.title_y_off = 30

        # Truck animation
        self.truck_x = 0
        self.truck_visible = False
        self.keys_scale = 0.0

        # Rain particles for failed harvest
        self.rain = []

        self._preload_assets()
        self._build_environment()

    # ------------------------------------------------------------------
    def _preload_assets(self):
        # EXACT filenames from the user's assets folder.
        self.assets.load_image("village", "village_bg.jpg", (self.sw, self.sh), (70, 130, 90))
        self.assets.load_image("farm", "farm_bg.jpg", (self.sw, self.sh), (90, 140, 70))
        self.assets.load_image("house", "house_bg.jpg", (self.sw, self.sh), (60, 50, 40))
        self.assets.load_image("mountain", "mountain_bg.jpg", (self.sw, self.sh), (140, 170, 190))
        self.assets.load_image("truck", "truck.jpg", (210, 105), (120, 80, 40))
        self.assets.load_image("player", "player.jpg", (110, 140), (55, 90, 140))
        self.assets.load_image("grandfather", "grandmother.jpg", (110, 140), (80, 70, 50))
        self.assets.load_image("mother", "mother.jpg", (110, 140), (160, 60, 70))
        self.assets.load_image("father", "father.jpg", (110, 140), (50, 80, 120))

        self.assets.load_sound("wind", "wind.ogg")
        self.assets.load_sound("birds", "birds.ogg")
        self.assets.load_sound("rain", "rain.ogg")
        self.assets.load_sound("click", "click.ogg")

    def _build_environment(self):
        self.clouds = [
            Cloud(random.randint(-50, self.sw), random.randint(30, 120),
                  random.uniform(8, 18), random.uniform(0.7, 1.3))
            for _ in range(6)
        ]
        self.birds = [Bird(random.randint(0, self.sw), random.randint(40, 140))
                      for _ in range(5)]
        flag_colors = [(215, 40, 40), (235, 195, 40), (40, 145, 70),
                       (40, 95, 195), (245, 245, 245)]
        self.flags = [PrayerFlag(80 + i * 55, 180, flag_colors[i % 5])
                      for i in range(8)]
        self.trees = [TreeSway(120 + i * 160, self.sh - 80, random.randint(50, 80))
                      for i in range(6)]

        # Characters
        self.characters = {
            "player": AnimatedCharacter(self.sw * 0.4, self.sh * 0.65,
                                        "male", "You", 1.15),
            "grandfather": AnimatedCharacter(self.sw * 0.55, self.sh * 0.65,
                                             "male", "Grandfather", 1.1),
            "mother": AnimatedCharacter(self.sw * 0.30, self.sh * 0.68,
                                        "female", "Mother", 1.05),
            "father": AnimatedCharacter(self.sw * 0.48, self.sh * 0.68,
                                        "male", "Father", 1.1),
        }
        # Older look for grandfather
        self.characters["grandfather"].hair = (180, 175, 170)
        self.characters["grandfather"].body = (90, 70, 45)

    # ------------------------------------------------------------------
    def start(self):
        self.running = True
        self.finished = False
        self.scene = SceneID.TITLE
        self.scene_timer = 0.0
        self.sub_step = 0
        self.waiting_for_input = False
        self.title_alpha = 0
        self.subtitle_alpha = 0
        self.title_y_off = 40
        self.fade.start_fade_in(1.5)
        self.assets.play_music("village", "village.ogg", 0.3)

    def skip_all(self):
        """Allow impatient players / testing to jump straight to gameplay."""
        self.assets.stop_music()
        self.finished = True
        self.running = False
        self.scene = SceneID.DONE

    # ------------------------------------------------------------------
    def handle_event(self, event):
        if not self.running:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.skip_all()
                return
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self._advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._advance()

    def _advance(self):
        self.assets.play_sound("click", 0.4)
        if self.dialogue.active:
            if self.dialogue.skip_or_advance():
                self.waiting_for_input = False
                self.sub_step += 1
                self._trigger_next_dialogue_or_scene()
        elif self.waiting_for_input:
            self.waiting_for_input = False
            self.sub_step += 1
            self._trigger_next_dialogue_or_scene()

    def _trigger_next_dialogue_or_scene(self):
        """Called after a dialogue finishes or a wait is cleared."""
        # Each scene handles its own sub_step progression inside update()
        pass

    # ------------------------------------------------------------------
    def update(self, dt):
        if not self.running:
            return "finished" if self.finished else "idle"

        self.scene_timer += dt
        self.fade.update(dt)
        self.cam.update(dt)
        self.dialogue.update(dt)

        # Shared ambient
        for c in self.clouds:
            c.update(dt, self.sw)
        for b in self.birds:
            b.update(dt, self.sw)
        for f in self.flags:
            f.update(dt)
        for t in self.trees:
            t.update(dt)
        for ch in self.characters.values():
            ch.update(dt)

        if self.scene == SceneID.TITLE:
            self._update_title(dt)
        elif self.scene == SceneID.VILLAGE:
            self._update_village(dt)
        elif self.scene == SceneID.FAMILY_FARM:
            self._update_family_farm(dt)
        elif self.scene == SceneID.FAILED_HARVEST:
            self._update_failed_harvest(dt)
        elif self.scene == SceneID.FAMILY_DISCUSSION:
            self._update_family_discussion(dt)
        elif self.scene == SceneID.OLD_TRUCK:
            self._update_old_truck(dt)
        elif self.scene == SceneID.BEGIN_JOURNEY:
            self._update_begin_journey(dt)
        elif self.scene == SceneID.DONE:
            self.finished = True
            self.running = False
            return "finished"

        return "running"

    # ----- TITLE -------------------------------------------------------
    def _update_title(self, dt):
        # Fade title in
        self.title_alpha = min(255, self.title_alpha + 120 * dt)
        if self.scene_timer > 1.2:
            self.subtitle_alpha = min(255, self.subtitle_alpha + 100 * dt)
            self.title_y_off = max(0, self.title_y_off - 25 * dt)
        if self.scene_timer > 4.5 and not self.waiting_for_input:
            self.waiting_for_input = True
        if self.scene_timer > 4.5 and self.sub_step >= 1:
            self._goto(SceneID.VILLAGE)

    # ----- SCENE 1: VILLAGE --------------------------------------------
    def _update_village(self, dt):
        # Slow camera pan
        self.cam.set_target(math.sin(self.scene_timer * 0.15) * 40, 0, 1.0)
        if self.sub_step == 0 and self.scene_timer > 1.5 and not self.dialogue.active:
            self.dialogue.show(
                "Narrator",
                "In a quiet village nestled among the Himalayas of Bhutan..."
           )
            self.waiting_for_input = True
        elif self.sub_step == 1 and not self.dialogue.active:
            self.dialogue.show("Narrator",
                               "A young farmer grew up learning the ways of the land from family.")
            self.waiting_for_input = True
        elif self.sub_step == 2 and not self.dialogue.active:
            self.dialogue.show("Narrator",
                               "Their family's farm had been passed down for generations.")
            self.waiting_for_input = True
        elif self.sub_step >= 3 and not self.dialogue.active:
            self._goto(SceneID.FAMILY_FARM)

    # ----- SCENE 2: FAMILY FARM ----------------------------------------
    def _update_family_farm(self, dt):
        self.cam.set_target(0, 20, 1.05)
        # Characters perform farming actions
        p = self.characters["player"]
        m = self.characters["mother"]
        f = self.characters["father"]
        if self.scene_timer < 3:
            p.set_action("plant", 1.0)
            m.set_action("water", 1.0)
            f.set_action("plant", 1.0)
        if self.sub_step == 0 and self.scene_timer > 1.8 and not self.dialogue.active:
            self.dialogue.show("Mother",
                               "The soil is good this season. Work with care, my child.")
            self.waiting_for_input = True
        elif self.sub_step == 1 and not self.dialogue.active:
            self.dialogue.show("You",
                               "I will make our family proud, Ama.")
            self.waiting_for_input = True
        elif self.sub_step == 2 and not self.dialogue.active:
            self.dialogue.show("Father",
                               "Hard work and patience – that is the Bhutanese way.")
            self.waiting_for_input = True
        elif self.sub_step >= 3 and not self.dialogue.active:
            self._goto(SceneID.FAILED_HARVEST)

    # ----- SCENE 3: FAILED HARVEST -------------------------------------
    def _update_failed_harvest(self, dt):
        # Darker, slower
        self.cam.set_target(math.sin(self.scene_timer * 0.1) * 20, 10, 0.95)
        # Spawn rain
        if len(self.rain) < 80:
            self.rain.append([random.randint(0, self.sw),
                              random.randint(-20, self.sh),
                              random.uniform(180, 320)])
        for r in self.rain:
            r[1] += r[2] * dt
            if r[1] > self.sh:
                r[1] = -10
                r[0] = random.randint(0, self.sw)

        if self.sub_step == 0 and self.scene_timer > 1.5 and not self.dialogue.active:
            self.dialogue.show("Narrator",
                               "But one year the rains came too hard... and the crops failed.")
            self.waiting_for_input = True
        elif self.sub_step == 1 and not self.dialogue.active:
            self.dialogue.show("Mother",
                               "Look at the fields... almost nothing left.")
            self.waiting_for_input = True
        elif self.sub_step == 2 and not self.dialogue.active:
            self.dialogue.show("Father",
                               "We may not have enough to get through the winter.")
            self.waiting_for_input = True
        elif self.sub_step == 3 and not self.dialogue.active:
            self.dialogue.show("You",
                               "There must be a way. I will not let our farm be lost.")
            self.waiting_for_input = True
        elif self.sub_step >= 4 and not self.dialogue.active:
            self._goto(SceneID.FAMILY_DISCUSSION)

    # ----- SCENE 4: FAMILY DISCUSSION (inside home) --------------------
    def _update_family_discussion(self, dt):
        self.cam.set_target(0, 0, 1.1)
        g = self.characters["grandfather"]
        p = self.characters["player"]
        g.x, g.y = self.sw * 0.55, self.sh * 0.62
        p.x, p.y = self.sw * 0.38, self.sh * 0.64
        g.set_action("talk", 2.0)

        if self.sub_step == 0 and self.scene_timer > 1.2 and not self.dialogue.active:
            self.dialogue.show("Grandfather",
                               "My child... if we cannot earn enough, we may have to sell the land.")
            self.waiting_for_input = True
        elif self.sub_step == 1 and not self.dialogue.active:
            self.dialogue.show("You",
                               "No, Apa. This land is our family's legacy. I will save it.")
            self.waiting_for_input = True
        elif self.sub_step == 2 and not self.dialogue.active:
            self.dialogue.show("Grandfather",
                               "Then listen carefully. I have something for you.")
            self.waiting_for_input = True
        elif self.sub_step >= 3 and not self.dialogue.active:
            self._goto(SceneID.OLD_TRUCK)

    # ----- SCENE 5: THE OLD TRUCK --------------------------------------
    def _update_old_truck(self, dt):
        self.cam.set_target(30, 15, 1.0)
        g = self.characters["grandfather"]
        p = self.characters["player"]
        # Walk toward truck
        if self.sub_step < 2:
            g.move_toward(self.sw * 0.62, self.sh * 0.68, 55, dt)
            p.move_toward(self.sw * 0.52, self.sh * 0.70, 55, dt)
        self.truck_visible = True
        self.truck_x = self.sw * 0.72

        if self.sub_step == 0 and self.scene_timer > 2.0 and not self.dialogue.active:
            self.dialogue.show("Grandfather",
                               "This old truck carried harvests for our family for many years.")
            self.waiting_for_input = True
        elif self.sub_step == 1 and not self.dialogue.active:
            self.dialogue.show("Grandfather",
                               "Take it. Grow a good harvest. Sell it at the town market.")
            self.waiting_for_input = True
        elif self.sub_step == 2 and not self.dialogue.active:
            self.dialogue.show("Grandfather",
                               "Your family's future is in your hands now.")
            self.keys_scale = min(1.0, self.keys_scale + dt * 1.5)
            self.waiting_for_input = True
        elif self.sub_step == 3 and not self.dialogue.active:
            self.dialogue.show("You",
                               "I won't let our farm disappear. I promise.")
            self.waiting_for_input = True
        elif self.sub_step >= 4 and not self.dialogue.active:
            self._goto(SceneID.BEGIN_JOURNEY)

    # ----- SCENE 6: BEGIN THE JOURNEY ----------------------------------
    def _update_begin_journey(self, dt):
        # Truck drives away
        self.truck_visible = True
        if self.scene_timer > 0.8:
            self.truck_x += 120 * dt
        self.characters["player"].visible = False
        self.characters["grandfather"].visible = self.scene_timer < 1.5

        if self.sub_step == 0 and self.scene_timer > 2.2:
            self.waiting_for_input = True
            # Show mission text via dialogue-like step
            self.sub_step = 1
        if self.sub_step >= 1 and self.scene_timer > 4.5:
            self.fade.start_fade_out(1.4)
            if self.fade.done and self.fade.mode == "out":
                self.assets.stop_music()
                self.scene = SceneID.DONE
                self.finished = True
                self.running = False

    # ------------------------------------------------------------------
    def _goto(self, new_scene):
        self.fade.start_fade_out(0.7)
        # Actual switch happens when fade completes – simple approach:
        # we switch immediately and fade in
        self.scene = new_scene
        self.scene_timer = 0.0
        self.sub_step = 0
        self.waiting_for_input = False
        self.dialogue.active = False
        self.rain.clear()
        self.fade.start_fade_in(0.9)

        # Music changes – match the user's actual .ogg.mp3 filenames.
        if new_scene == SceneID.FAILED_HARVEST or new_scene == SceneID.FAMILY_DISCUSSION or new_scene == SceneID.OLD_TRUCK:
            self.assets.play_music("emotional", "emotional.ogg", 0.28)
        elif new_scene == SceneID.FAMILY_FARM:
            self.assets.play_music("farm", "farm.ogg", 0.30)
        elif new_scene == SceneID.VILLAGE:
            self.assets.play_music("village", "village.ogg", 0.30)
        elif new_scene == SceneID.BEGIN_JOURNEY:
            self.assets.play_music("farm", "farm.ogg", 0.30)

        # Reset character positions roughly for each scene
        if new_scene == SceneID.FAMILY_FARM:
            self.characters["player"].x, self.characters["player"].y = self.sw * 0.42, self.sh * 0.66
            self.characters["mother"].x, self.characters["mother"].y = self.sw * 0.28, self.sh * 0.68
            self.characters["father"].x, self.characters["father"].y = self.sw * 0.55, self.sh * 0.67
            for ch in self.characters.values():
                ch.visible = True
        elif new_scene == SceneID.FAILED_HARVEST:
            for ch in self.characters.values():
                ch.visible = True
                ch.set_action("look", 3.0)
        elif new_scene == SceneID.FAMILY_DISCUSSION:
            for name, ch in self.characters.items():
                ch.visible = name in ("player", "grandfather")
        elif new_scene == SceneID.OLD_TRUCK:
            self.characters["player"].visible = True
            self.characters["grandfather"].visible = True
            self.characters["mother"].visible = False
            self.characters["father"].visible = False
            self.keys_scale = 0.0

    # ==================================================================
    # DRAW
    # ==================================================================
    def draw(self, surf):
        if self.scene == SceneID.TITLE:
            self._draw_title(surf)
        elif self.scene == SceneID.VILLAGE:
            self._draw_village(surf)
        elif self.scene == SceneID.FAMILY_FARM:
            self._draw_family_farm(surf)
        elif self.scene == SceneID.FAILED_HARVEST:
            self._draw_failed_harvest(surf)
        elif self.scene == SceneID.FAMILY_DISCUSSION:
            self._draw_family_discussion(surf)
        elif self.scene == SceneID.OLD_TRUCK:
            self._draw_old_truck(surf)
        elif self.scene == SceneID.BEGIN_JOURNEY:
            self._draw_begin_journey(surf)

        self.dialogue.draw(surf)
        self.fade.draw(surf)

        # Skip hint
        if self.running and self.scene != SceneID.TITLE:
            hint = pygame.font.Font(None, 18).render("ESC to skip intro", True, (160, 160, 150))
            surf.blit(hint, (self.sw - 130, 8))

    # ----- draw helpers ------------------------------------------------
    def _draw_sky(self, surf, dark=False):
        if dark:
            top, bot = (40, 50, 70), (70, 80, 90)
        else:
            top, bot = (90, 150, 210), (200, 220, 235)
        for y in range(self.sh // 2):
            t = y / (self.sh // 2)
            c = (int(top[0] + (bot[0] - top[0]) * t),
                 int(top[1] + (bot[1] - top[1]) * t),
                 int(top[2] + (bot[2] - top[2]) * t))
            pygame.draw.line(surf, c, (0, y), (self.sw, y))
        # Mountains
        pts = [(0, self.sh * 0.45), (self.sw * 0.15, self.sh * 0.28),
               (self.sw * 0.3, self.sh * 0.38), (self.sw * 0.5, self.sh * 0.22),
               (self.sw * 0.7, self.sh * 0.35), (self.sw * 0.85, self.sh * 0.25),
               (self.sw, self.sh * 0.42), (self.sw, self.sh), (0, self.sh)]
        pygame.draw.polygon(surf, (110, 140, 100) if not dark else (60, 75, 70), pts)
        # Snow peaks
        if not dark:
            for peak_x, peak_y in [(self.sw * 0.15, self.sh * 0.28),
                                   (self.sw * 0.5, self.sh * 0.22),
                                   (self.sw * 0.85, self.sh * 0.25)]:
                pygame.draw.polygon(surf, (235, 240, 248),
                                    [(peak_x - 25, peak_y + 30),
                                     (peak_x, peak_y),
                                     (peak_x + 25, peak_y + 30)])

    def _draw_ground(self, surf, color=(80, 140, 60)):
        pygame.draw.rect(surf, color, (0, self.sh * 0.55, self.sw, self.sh * 0.45))
        # Simple field rows
        for i in range(6):
            y = self.sh * 0.58 + i * 28
            pygame.draw.line(surf, (color[0] - 15, color[1] - 10, color[2] - 10),
                             (0, y), (self.sw, y), 2)

    def _draw_houses(self, surf):
        # Simple traditional Bhutanese-style houses
        houses = [(100, self.sh * 0.48, 90, 70),
                  (250, self.sh * 0.50, 100, 65),
                  (480, self.sh * 0.47, 85, 75),
                  (700, self.sh * 0.49, 95, 68)]
        for hx, hy, hw, hh in houses:
            # White walls
            pygame.draw.rect(surf, (240, 235, 220), (hx, hy, hw, hh))
            # Dark wooden frames
            pygame.draw.rect(surf, (80, 55, 30), (hx, hy, hw, hh), 3)
            # Window
            pygame.draw.rect(surf, (60, 90, 120), (hx + hw * 0.3, hy + hh * 0.3, hw * 0.4, hh * 0.35))
            # Sloped roof
            roof = [(hx - 8, hy), (hx + hw // 2, hy - 28), (hx + hw + 8, hy)]
            pygame.draw.polygon(surf, (140, 50, 40), roof)
            pygame.draw.polygon(surf, (100, 35, 30), roof, 2)

    def _draw_title(self, surf):
        self._draw_sky(surf)
        self._draw_ground(surf)
        for c in self.clouds:
            c.draw(surf)
        for f in self.flags:
            f.draw(surf)
        # Title
        font_big = pygame.font.Font(None, 92)
        title = font_big.render("ZHING NOR", True, (255, 230, 140))
        title.set_alpha(int(self.title_alpha))
        tr = title.get_rect(center=(self.sw // 2, self.sh // 2 - 40 + self.title_y_off))
        # Soft shadow
        shadow = font_big.render("ZHING NOR", True, (30, 20, 10))
        shadow.set_alpha(int(self.title_alpha * 0.5))
        surf.blit(shadow, (tr.x + 3, tr.y + 3))
        surf.blit(title, tr)

        font_sub = pygame.font.Font(None, 36)
        sub = font_sub.render("Every harvest has a story.", True, (230, 220, 200))
        sub.set_alpha(int(self.subtitle_alpha))
        sr = sub.get_rect(center=(self.sw // 2, self.sh // 2 + 30))
        surf.blit(sub, sr)

        if self.waiting_for_input:
            hint = pygame.font.Font(None, 26).render("Press SPACE to begin", True, (200, 200, 180))
            hint.set_alpha(int(180 + 75 * math.sin(self.scene_timer * 3)))
            hr = hint.get_rect(center=(self.sw // 2, self.sh - 60))
            surf.blit(hint, hr)

    def _draw_village(self, surf):
        bg = self.assets.get("village")
        if bg:
            surf.blit(bg, (0, 0))
        for c in self.clouds:
            c.draw(surf)
        for f in self.flags:
            f.draw(surf)
        for b in self.birds:
            b.draw(surf)


    def _draw_family_farm(self, surf):
        bg = self.assets.get("farm")
        if bg:
            surf.blit(bg, (0, 0))
        for c in self.clouds:
            c.draw(surf)
        self._draw_image_character(surf, "player", self.characters["player"].x, self.characters["player"].y)
        self._draw_image_character(surf, "mother", self.characters["mother"].x, self.characters["mother"].y)
        self._draw_image_character(surf, "father", self.characters["father"].x, self.characters["father"].y)


    def _draw_failed_harvest(self, surf):
        bg = self.assets.get("farm")
        if bg:
            surf.blit(bg, (0, 0))
        dark = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        dark.fill((30, 35, 55, 105))
        surf.blit(dark, (0, 0))
        for chname in ("player", "mother", "father"):
            ch = self.characters[chname]
            if ch.visible:
                self._draw_image_character(surf, chname, ch.x, ch.y)
        for r in self.rain:
            pygame.draw.line(surf, (160, 180, 210), (r[0], r[1]), (r[0]-2, r[1]+8), 1)


    def _draw_family_discussion(self, surf):
        bg = self.assets.get("house")
        if bg:
            surf.blit(bg, (0, 0))
        else:
            surf.fill((55, 40, 28))
        g = self.characters["grandfather"]
        p = self.characters["player"]
        if g.visible:
            self._draw_image_character(surf, "grandfather", g.x, g.y)
        if p.visible:
            self._draw_image_character(surf, "player", p.x, p.y)


    def _draw_old_truck(self, surf):
        bg = self.assets.get("farm")
        if bg:
            surf.blit(bg, (0, 0))
        for c in self.clouds:
            c.draw(surf)
        if self.truck_visible:
            self._draw_truck(surf, self.truck_x, self.sh * 0.62)
        for name in ("player", "grandfather"):
            ch = self.characters[name]
            if ch.visible:
                self._draw_image_character(surf, name, ch.x, ch.y)
        if self.keys_scale > 0.05:
            kx, ky = self.sw // 2, self.sh // 2 - 20
            s = self.keys_scale
            pygame.draw.circle(surf, (200, 170, 50), (int(kx), int(ky)), int(18*s))
            pygame.draw.circle(surf, (40, 40, 40), (int(kx), int(ky)), int(8*s))
            pygame.draw.rect(surf, (180, 150, 40), (kx-4*s, ky+10*s, 8*s, 22*s))


    def _draw_begin_journey(self, surf):
        bg = self.assets.get("village")
        if bg:
            surf.blit(bg, (0, 0))
        for f in self.flags:
            f.draw(surf)
        for t in self.trees:
            t.draw(surf)
        if self.truck_visible:
            self._draw_truck(surf, self.truck_x, self.sh * 0.62)
        if self.scene_timer > 2.0:
            banner = pygame.Surface((520, 80), pygame.SRCALPHA)
            banner.fill((20,25,35,220))
            surf.blit(banner, (self.sw//2-260, 35))
            pygame.draw.rect(surf, (200,160,60), (self.sw//2-260,35,520,80), 2, border_radius=6)
            font=pygame.font.Font(None,36)
            t1=font.render("MISSION 1: SAVE THE FARM", True, (255,220,100))
            surf.blit(t1,t1.get_rect(center=(self.sw//2,75)))


    def _draw_image_character(self, surf, key, x, y):
        img = self.assets.get(key)
        if not img:
            return
        # Cinematic positions are screen-space, so keep them visible and stable.
        rect = img.get_rect(midbottom=(int(x), int(y + 35)))
        surf.blit(img, rect)

    def _draw_truck(self, surf, x, y):
        img = self.assets.get("truck")
        if img:
            rect = img.get_rect(midbottom=(int(x), int(y + 25)))
            surf.blit(img, rect)
"""
ZHING NOR - THE LAND WE CANNOT LOSE
====================================
A self-contained Pygame opening cinematic for the ZHING NOR farming game.

Expected scene images (JPG/PNG):
    assets/cinematic/title.jpg
    assets/cinematic/village.jpg
    assets/cinematic/family_farm.jpg
    assets/cinematic/failed_harvest.jpg
    assets/cinematic/family_discussion.jpg
    assets/cinematic/memory.jpg
    assets/cinematic/old_truck.jpg
    assets/cinematic/beginning_journey.jpg
    assets/cinematic/journey.jpg
    assets/cinematic/ending.jpg

The loader also searches assets/ and assets/artefacts/ so the game still works
with the older ZHING NOR asset layout. Missing images are replaced with a
cinematic procedural fallback instead of crashing.

Public integration:
    story = StoryManager(width, height)
    story.start()
    status = story.update(dt)
    story.handle_event(event)
    story.draw(screen)

When update() returns "finished", switch to the normal farm game.
"""

import math
import os
import random
import threading
from enum import Enum, auto

import pygame

try:
    import pyttsx3
except Exception:
    pyttsx3 = None


# ============================================================================
# PATHS
# ============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = BASE_DIR
if os.path.isdir(os.path.join(BASE_DIR, "assets")):
    PROJECT_DIR = BASE_DIR
elif os.path.isdir(os.path.join(os.path.dirname(BASE_DIR), "assets")):
    PROJECT_DIR = os.path.dirname(BASE_DIR)

ASSETS_DIR = os.path.join(PROJECT_DIR, "assets")
CINEMATIC_DIR = os.path.join(ASSETS_DIR, "cinematic")
ARTEFACTS_DIR = os.path.join(ASSETS_DIR, "artefacts")
AUDIO_DIR = os.path.join(ASSETS_DIR, "audio")
CHARACTERS_DIR = os.path.join(ASSETS_DIR, "characters")


# ============================================================================
# STORY SCENES
# ============================================================================
class SceneID(Enum):
    TITLE = auto()
    VILLAGE = auto()
    FAMILY_FARM = auto()
    FAILED_HARVEST = auto()
    FAMILY_DISCUSSION = auto()
    MEMORY = auto()
    OLD_TRUCK = auto()
    BEGIN_JOURNEY = auto()
    JOURNEY = auto()
    DONE = auto()


SCENE_IMAGES = {
    SceneID.TITLE: "title.jpg",
    SceneID.VILLAGE: "village.jpg",
    SceneID.FAMILY_FARM: "family_farm.jpg",
    SceneID.FAILED_HARVEST: "failed_harvest.jpg",
    SceneID.FAMILY_DISCUSSION: "family_discussion.jpg",
    SceneID.MEMORY: "memory.jpg",
    SceneID.OLD_TRUCK: "old_truck.jpg",
    SceneID.BEGIN_JOURNEY: "beginning_journey.jpg",
    SceneID.JOURNEY: "journey.jpg",
    SceneID.DONE: "ending.jpg",
}


# ============================================================================
# SAFE IMAGE LOADING
# ============================================================================
class AssetManager:
    def __init__(self, screen_size):
        self.sw, self.sh = screen_size
        self.images = {}
        self.sounds = {}
        self._ensure_dirs()

    def _ensure_dirs(self):
        # Never fail just because the player has not created cinematic yet.
        for directory in (ASSETS_DIR, CINEMATIC_DIR):
            try:
                os.makedirs(directory, exist_ok=True)
            except OSError:
                pass

    def _image_candidates(self, filename):
        stem, ext = os.path.splitext(filename)
        variants = [filename]
        if ext.lower() == ".jpg":
            variants += [stem + ".png", stem + ".jpeg"]
        elif ext.lower() == ".png":
            variants += [stem + ".jpg", stem + ".jpeg"]
        else:
            variants += [stem + ".jpg", stem + ".png"]

        candidates = []
        for name in variants:
            candidates.extend([
                os.path.join(CINEMATIC_DIR, name),
                os.path.join(ASSETS_DIR, name),
                os.path.join(ARTEFACTS_DIR, name),
                os.path.join(CHARACTERS_DIR, name),
            ])
        return candidates

    def load_background(self, key, filename):
        path = next((p for p in self._image_candidates(filename)
                     if os.path.isfile(p)), None)
        if path:
            try:
                image = pygame.image.load(path).convert()
                self.images[key] = self._cover_scale(image)
                print(f"[CINEMATIC IMAGE] {key}: {path}")
                return self.images[key]
            except Exception as exc:
                print(f"[CINEMATIC IMAGE] Could not load {path}: {exc}")

        print(f"[CINEMATIC IMAGE] Missing {filename} - using fallback")
        self.images[key] = None
        return None

    def _cover_scale(self, image):
        """Scale an image to cover the whole screen without distortion."""
        iw, ih = image.get_size()
        if iw <= 0 or ih <= 0:
            return pygame.Surface((self.sw, self.sh))

        scale = max(self.sw / iw, self.sh / ih)
        size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
        scaled = pygame.transform.smoothscale(image, size)
        rect = scaled.get_rect(center=(self.sw // 2, self.sh // 2))
        result = pygame.Surface((self.sw, self.sh)).convert()
        result.blit(scaled, rect)
        return result

    def load_all_scene_images(self):
        for scene, filename in SCENE_IMAGES.items():
            self.load_background(scene.name.lower(), filename)

    def get_scene(self, scene):
        return self.images.get(scene.name.lower())

    def load_sound(self, key, filename):
        candidates = [os.path.join(AUDIO_DIR, filename)]
        if filename.lower().endswith(".ogg"):
            candidates.extend([
                os.path.join(AUDIO_DIR, filename + ".mp3"),
                os.path.join(AUDIO_DIR, filename[:-4] + ".mp3"),
            ])
        path = next((p for p in candidates if os.path.isfile(p)), None)
        if not path:
            self.sounds[key] = None
            return None
        try:
            self.sounds[key] = pygame.mixer.Sound(path)
        except Exception as exc:
            print(f"[AUDIO] Could not load {path}: {exc}")
            self.sounds[key] = None
        return self.sounds[key]

    def play_sound(self, key, volume=0.5):
        sound = self.sounds.get(key)
        if sound:
            try:
                sound.set_volume(volume)
                sound.play()
            except Exception:
                pass

    def play_music(self, filename, volume=0.3):
        candidates = [os.path.join(AUDIO_DIR, filename)]
        if filename.lower().endswith(".ogg"):
            candidates.extend([
                os.path.join(AUDIO_DIR, filename + ".mp3"),
                os.path.join(AUDIO_DIR, filename[:-4] + ".mp3"),
            ])
        path = next((p for p in candidates if os.path.isfile(p)), None)
        if not path:
            return False
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(-1)
            return True
        except Exception as exc:
            print(f"[MUSIC] Could not play {path}: {exc}")
            return False

    def stop_music(self):
        try:
            pygame.mixer.music.fadeout(700)
        except Exception:
            pass


# ============================================================================
# NARRATOR - OPTIONAL TEXT TO SPEECH
# ============================================================================
class NarratorVoice:
    def __init__(self):
        self.enabled = pyttsx3 is not None
        self.lock = threading.Lock()

    def speak(self, text):
        if not self.enabled or not text:
            return

        def worker():
            with self.lock:
                try:
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 155)
                    engine.setProperty("volume", 1.0)
                    voices = engine.getProperty("voices") or []
                    for voice in voices:
                        info = (
                            str(getattr(voice, "name", "")) + " " +
                            str(getattr(voice, "id", ""))
                        ).lower()
                        if "english" in info or "zira" in info or "david" in info:
                            engine.setProperty("voice", voice.id)
                            break
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
                except Exception as exc:
                    print("[NARRATOR] Voice unavailable:", exc)

        threading.Thread(target=worker, daemon=True).start()


NARRATOR_VOICE = NarratorVoice()


# ============================================================================
# DIALOGUE
# ============================================================================
class DialogueBox:
    def __init__(self, sw, sh):
        self.sw = sw
        self.sh = sh
        self.active = False
        self.name = ""
        self.full_text = ""
        self.displayed = ""
        self.char_index = 0
        self.type_timer = 0.0
        self.finished_typing = False
        self.type_speed = 0.028

    def show(self, name, text):
        # Critical guard: never restart the same line every frame.
        if self.active and self.name == name and self.full_text == text:
            return
        self.active = True
        self.name = name
        self.full_text = text
        self.displayed = ""
        self.char_index = 0
        self.type_timer = 0.0
        self.finished_typing = False
        if name.strip().lower() == "narrator":
            NARRATOR_VOICE.speak(text)

    def update(self, dt):
        if not self.active or self.finished_typing:
            return
        self.type_timer += dt
        while self.type_timer >= self.type_speed and not self.finished_typing:
            self.type_timer -= self.type_speed
            self.char_index += 1
            self.displayed = self.full_text[:self.char_index]
            if self.char_index >= len(self.full_text):
                self.displayed = self.full_text
                self.finished_typing = True

    def advance(self):
        if not self.active:
            return False
        if not self.finished_typing:
            self.displayed = self.full_text
            self.char_index = len(self.full_text)
            self.finished_typing = True
            return False
        self.active = False
        return True

    def draw(self, surf):
        if not self.active:
            return

        box_h = 145
        box = pygame.Surface((self.sw - 80, box_h), pygame.SRCALPHA)
        box.fill((10, 14, 20, 225))
        pygame.draw.rect(box, (224, 190, 105), box.get_rect(), 2, border_radius=10)
        surf.blit(box, (40, self.sh - box_h - 28))

        name_font = pygame.font.Font(None, 31)
        text_font = pygame.font.Font(None, 28)
        name_surface = name_font.render(self.name, True, (245, 210, 120))
        surf.blit(name_surface, (62, self.sh - box_h - 10))

        # Word-wrap manually for predictable Pygame behaviour.
        words = self.displayed.split()
        lines = []
        line = ""
        max_width = self.sw - 135
        for word in words:
            test = word if not line else line + " " + word
            if text_font.size(test)[0] <= max_width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)

        y = self.sh - box_h + 35
        for text_line in lines[:3]:
            surf.blit(text_font.render(text_line, True, (240, 240, 235)), (62, y))
            y += 31

        if self.finished_typing:
            prompt = pygame.font.Font(None, 22).render(
                "SPACE / ENTER / CLICK", True, (180, 180, 170)
            )
            surf.blit(prompt, (self.sw - 245, self.sh - 53))


# ============================================================================
# PARTICLES / ENVIRONMENT
# ============================================================================
class Rain:
    def __init__(self, sw, sh, amount=110):
        self.sw, self.sh = sw, sh
        self.items = []
        for _ in range(amount):
            self.items.append(self._new(start=True))

    def _new(self, start=False):
        return [
            random.randint(0, self.sw),
            random.randint(-self.sh, self.sh) if start else random.randint(-50, 0),
            random.uniform(420, 700),
        ]

    def update(self, dt):
        for i, item in enumerate(self.items):
            item[1] += item[2] * dt
            if item[1] > self.sh:
                self.items[i] = self._new(False)

    def draw(self, surf):
        for x, y, _speed in self.items:
            pygame.draw.line(surf, (170, 190, 220),
                             (int(x), int(y)), (int(x - 5), int(y + 18)), 1)


class Mist:
    def __init__(self, sw, sh):
        self.sw, self.sh = sw, sh
        self.blobs = [
            [random.randint(-100, sw), random.randint(80, sh // 2),
             random.randint(80, 220), random.uniform(8, 20)]
            for _ in range(9)
        ]

    def update(self, dt):
        for blob in self.blobs:
            blob[0] += blob[3] * dt
            if blob[0] > self.sw + 220:
                blob[0] = -220

    def draw(self, surf, alpha=30):
        layer = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        for x, y, radius, _speed in self.blobs:
            pygame.draw.ellipse(layer, (235, 240, 245, alpha),
                                 (int(x), int(y), radius * 2, radius // 2 + 20))
        surf.blit(layer, (0, 0))


# ============================================================================
# CINEMATIC MANAGER
# ============================================================================
class StoryManager:
    """Complete ZHING NOR story intro with dedicated background per scene."""

    def __init__(self, screen_w, screen_h):
        self.sw = screen_w
        self.sh = screen_h
        self.assets = AssetManager((screen_w, screen_h))
        self.dialogue = DialogueBox(screen_w, screen_h)

        self.scene = SceneID.TITLE
        self.scene_timer = 0.0
        self.step = 0
        self.running = False
        self.finished = False

        self.fade_alpha = 255
        self.fade_mode = "in"
        self.fade_speed = 320.0

        self.rain = Rain(screen_w, screen_h)
        self.mist = Mist(screen_w, screen_h)
        self.truck_x = -260.0
        self.cloud_offset = 0.0
        self.journey_progress = 0.0

        self._fonts()
        self._load_assets()

    # ---------------------------------------------------------------------
    def _fonts(self):
        self.title_font = pygame.font.Font(None, 94)
        self.subtitle_font = pygame.font.Font(None, 38)
        self.small_font = pygame.font.Font(None, 24)
        self.mission_font = pygame.font.Font(None, 48)

    def _load_assets(self):
        self.assets.load_all_scene_images()
        self.assets.load_sound("click", "click.ogg")

    # ---------------------------------------------------------------------
    def start(self):
        self.running = True
        self.finished = False
        self.scene = SceneID.TITLE
        self.scene_timer = 0.0
        self.step = 0
        self.dialogue.active = False
        self.fade_alpha = 255
        self.fade_mode = "in"
        self.truck_x = -260.0
        self.journey_progress = 0.0
        self.assets.play_music("village.ogg", 0.28)

    def skip_all(self):
        self.assets.stop_music()
        self.running = False
        self.finished = True
        self.scene = SceneID.DONE

    # ---------------------------------------------------------------------
    def handle_event(self, event):
        if not self.running:
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.skip_all()
                return
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self._advance()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._advance()

    def _advance(self):
        self.assets.play_sound("click", 0.35)
        if self.dialogue.active:
            closed = self.dialogue.advance()
            if not closed:
                return
            self.step += 1
            return

        # Title has a deliberate wait before the first click can advance.
        if self.scene == SceneID.TITLE and self.scene_timer < 3.0:
            return
        self.step += 1

    # ---------------------------------------------------------------------
    def update(self, dt):
        if not self.running:
            return "finished" if self.finished else "idle"

        dt = min(max(dt, 0.0), 0.05)
        self.scene_timer += dt
        self.cloud_offset += 10 * dt
        self.mist.update(dt)
        self.dialogue.update(dt)

        if self.fade_mode == "in":
            self.fade_alpha -= self.fade_speed * dt
            if self.fade_alpha <= 0:
                self.fade_alpha = 0
                self.fade_mode = None
        elif self.fade_mode == "out":
            self.fade_alpha += self.fade_speed * dt
            if self.fade_alpha >= 255:
                self.fade_alpha = 255
                self.fade_mode = None
                self._finish_or_switch()

        if self.scene == SceneID.TITLE:
            self._update_title()
        elif self.scene == SceneID.VILLAGE:
            self._update_village()
        elif self.scene == SceneID.FAMILY_FARM:
            self._update_family_farm()
        elif self.scene == SceneID.FAILED_HARVEST:
            self.rain.update(dt)
            self._update_failed_harvest()
        elif self.scene == SceneID.FAMILY_DISCUSSION:
            self._update_family_discussion()
        elif self.scene == SceneID.MEMORY:
            self._update_memory()
        elif self.scene == SceneID.OLD_TRUCK:
            self._update_old_truck(dt)
        elif self.scene == SceneID.BEGIN_JOURNEY:
            self._update_begin_journey(dt)
        elif self.scene == SceneID.JOURNEY:
            self._update_journey(dt)

        return "running"

    # ---------------------------------------------------------------------
    # Scene progression. Dialogue only appears when inactive, so it can
    # never be restarted every frame.
    # ---------------------------------------------------------------------
    def _line(self, speaker, text, delay=0.8):
        if self.step == 0 and self.scene_timer >= delay and not self.dialogue.active:
            self.dialogue.show(speaker, text)

    def _update_title(self):
        if self.step == 0 and self.scene_timer >= 3.0 and not self.dialogue.active:
            self.step = 1
            return
        if self.step >= 1 and self.scene_timer >= 5.0 and not self.dialogue.active:
            self._change_scene(SceneID.VILLAGE)

    def _update_village(self):
        lines = [
            ("Narrator", "In a quiet village nestled among the mountains of Bhutan, a young farmer grew up knowing every path, every field, and every bend in the road."),
            ("Narrator", "This was home. The farm was small, but it had carried the family through generations."),
            ("Narrator", "Long before the player understood what the land meant, someone had already begun teaching them how to care for it."),
        ]
        self._dialogue_sequence(lines, 1.2)
        if self.step >= len(lines) and not self.dialogue.active:
            self._change_scene(SceneID.FAMILY_FARM)

    def _update_family_farm(self):
        lines = [
            ("Mother", "Careful with those seedlings. Give them room to grow."),
            ("You", "Like this?"),
            ("Mother", "Yes. Good. You are learning."),
            ("Father", "Your grandfather used to work these same fields with his parents."),
            ("You", "So this farm has always been ours?"),
            ("Grandfather", "As far back as I remember. We inherited the land, and we cared for it."),
            ("You", "Then I will take care of it too."),
            ("Grandfather", "That is all I ever hoped for."),
        ]
        self._dialogue_sequence(lines, 1.0)
        if self.step >= len(lines) and not self.dialogue.active:
            self._change_scene(SceneID.FAILED_HARVEST)

    def _update_failed_harvest(self):
        lines = [
            ("Narrator", "Then the weather changed."),
            ("Mother", "Bring the tools inside. The rain is getting heavier."),
            ("Father", "I will cover what I can. Hurry."),
            ("Narrator", "The storm passed, but much of the harvest did not survive."),
            ("You", "How much can we save?"),
            ("Father", "Not enough to sell the way we planned."),
        ]
        self._dialogue_sequence(lines, 0.9)
        if self.step >= len(lines) and not self.dialogue.active:
            self._change_scene(SceneID.FAMILY_DISCUSSION)

    def _update_family_discussion(self):
        lines = [
            ("Mother", "We still have the household expenses, and we need seeds and supplies for the next season."),
            ("Father", "The repairs will cost money too."),
            ("Father", "If we cannot earn enough, we may have to sell part of the land."),
            ("You", "Sell the land?"),
            ("Grandfather", "..."),
            ("Narrator", "No one answered for a moment. The silence said enough."),
        ]
        self._dialogue_sequence(lines, 1.0)
        if self.step >= len(lines) and not self.dialogue.active:
            self._change_scene(SceneID.MEMORY)

    def _update_memory(self):
        lines = [
            ("You", "I remember what you told me when I was little."),
            ("Grandfather", "What did I tell you?"),
            ("You", "Land is more than soil. It carries the memories of those who came before us."),
            ("Grandfather", "You remembered."),
            ("You", "I don't want us to lose this place."),
            ("Grandfather", "Then don't wait for someone else to save it."),
            ("Grandfather", "Come. There is something outside I have not shown you in years."),
        ]
        self._dialogue_sequence(lines, 1.0)
        if self.step >= len(lines) and not self.dialogue.active:
            self._change_scene(SceneID.OLD_TRUCK)

    def _update_old_truck(self, dt):
        if self.scene_timer > 1.0:
            self.truck_x = min(self.sw * 0.66, self.truck_x + 35 * dt)
        lines = [
            ("Grandfather", "This old truck carried our harvest to the markets when I was younger."),
            ("You", "Does it still work?"),
            ("Grandfather", "It does. It only needs someone willing to use it."),
            ("Grandfather", "Grow the crops. Care for them. Harvest them. Store them. Load them into the truck."),
            ("Grandfather", "Then take them to the market and sell them."),
            ("Grandfather", "The truck is only a tool. You must do the work."),
            ("Grandfather", "I can give you the road. But you must choose where it leads."),
            ("You", "I will bring our harvest home."),
        ]
        self._dialogue_sequence(lines, 1.1)
        if self.step >= len(lines) and not self.dialogue.active:
            self._change_scene(SceneID.BEGIN_JOURNEY)

    def _update_begin_journey(self, dt):
        if self.scene_timer > 1.0:
            self.truck_x += 90 * dt
        lines = [
            ("Mother", "Take some food for the road."),
            ("Father", "The truck is ready."),
            ("Grandfather", "Go carefully. And remember what this harvest is for."),
            ("You", "I will."),
        ]
        self._dialogue_sequence(lines, 0.8)
        if self.step >= len(lines) and not self.dialogue.active:
            self._change_scene(SceneID.JOURNEY)

    def _update_journey(self, dt):
        self.journey_progress = min(1.0, self.journey_progress + dt / 7.0)
        if self.scene_timer > 1.2 and self.step == 0 and not self.dialogue.active:
            self.dialogue.show("Narrator", "The road carried the young farmer away from home and toward the market. The journey to save the farm had begun.")
        if self.dialogue.active:
            return
        if self.scene_timer > 8.0:
            self._change_scene(SceneID.DONE)

    # ---------------------------------------------------------------------
    def _dialogue_sequence(self, lines, delay):
        if self.step < len(lines) and not self.dialogue.active:
            # Each subsequent line starts only after the player advances.
            if self.step == 0:
                if self.scene_timer >= delay:
                    self.dialogue.show(*lines[self.step])
            else:
                self.dialogue.show(*lines[self.step])

    # ---------------------------------------------------------------------
    def _change_scene(self, new_scene):
        if self.scene == new_scene:
            return
        self.scene = new_scene
        self.scene_timer = 0.0
        self.step = 0
        self.dialogue.active = False
        self.fade_alpha = 255
        self.fade_mode = "in"

        if new_scene == SceneID.FAILED_HARVEST:
            self.assets.play_music("rain.ogg", 0.25)
        elif new_scene in (SceneID.FAMILY_DISCUSSION, SceneID.MEMORY, SceneID.OLD_TRUCK):
            self.assets.play_music("emotional.ogg", 0.28)
        elif new_scene in (SceneID.BEGIN_JOURNEY, SceneID.JOURNEY):
            self.assets.play_music("farm.ogg", 0.30)
        elif new_scene == SceneID.VILLAGE:
            self.assets.play_music("village.ogg", 0.28)

        if new_scene == SceneID.OLD_TRUCK:
            self.truck_x = -260
        elif new_scene == SceneID.BEGIN_JOURNEY:
            self.truck_x = self.sw * 0.15
        elif new_scene == SceneID.JOURNEY:
            self.journey_progress = 0.0

    def _finish_or_switch(self):
        if self.scene == SceneID.DONE:
            self.assets.stop_music()
            self.running = False
            self.finished = True

    # =====================================================================
    # DRAW
    # =====================================================================
    def draw(self, surf):
        if self.scene == SceneID.TITLE:
            self._draw_scene(surf, SceneID.TITLE)
        else:
            self._draw_scene(surf, self.scene)

        self.dialogue.draw(surf)
        self._draw_skip_hint(surf)
        self._draw_fade(surf)

    def _draw_scene(self, surf, scene):
        background = self.assets.get_scene(scene)
        if background:
            # Dedicated image for every scene.
            surf.blit(background, (0, 0))
        else:
            self._draw_fallback(surf, scene)

        # Scene-specific cinematic treatment layered on top of each image.
        if scene == SceneID.TITLE:
            self._title_overlay(surf)
        elif scene == SceneID.VILLAGE:
            self._village_overlay(surf)
        elif scene == SceneID.FAMILY_FARM:
            self._farm_overlay(surf)
        elif scene == SceneID.FAILED_HARVEST:
            self._storm_overlay(surf)
        elif scene == SceneID.FAMILY_DISCUSSION:
            self._discussion_overlay(surf)
        elif scene == SceneID.MEMORY:
            self._memory_overlay(surf)
        elif scene == SceneID.OLD_TRUCK:
            self._truck_overlay(surf)
        elif scene == SceneID.BEGIN_JOURNEY:
            self._departure_overlay(surf)
        elif scene == SceneID.JOURNEY:
            self._journey_overlay(surf)
        elif scene == SceneID.DONE:
            self._ending_overlay(surf)

    # ---------------------------------------------------------------------
    # Image fallback: makes the program usable even before images are added.
    # ---------------------------------------------------------------------
    def _draw_fallback(self, surf, scene):
        if scene == SceneID.FAILED_HARVEST:
            top, bottom = (45, 55, 75), (90, 90, 95)
        elif scene in (SceneID.FAMILY_DISCUSSION, SceneID.MEMORY):
            top, bottom = (48, 38, 30), (105, 75, 48)
        else:
            top, bottom = (90, 145, 195), (195, 210, 190)

        half = max(1, self.sh // 2)
        for y in range(self.sh):
            t = y / max(1, self.sh - 1)
            if y < half:
                q = y / half
                c = tuple(int(top[i] + (bottom[i] - top[i]) * q) for i in range(3))
            else:
                c = bottom
            pygame.draw.line(surf, c, (0, y), (self.sw, y))

        # Simple mountains / fields.
        pygame.draw.polygon(surf, (95, 115, 125), [
            (0, int(self.sh * .55)),
            (self.sw * .20, self.sh * .28),
            (self.sw * .40, self.sh * .52),
            (self.sw * .62, self.sh * .25),
            (self.sw * .85, self.sh * .50),
            (self.sw, self.sh * .35),
            (self.sw, self.sh), (0, self.sh)
        ])
        pygame.draw.rect(surf, (70, 125, 62), (0, int(self.sh * .60), self.sw, int(self.sh * .40)))

    # ---------------------------------------------------------------------
    def _title_overlay(self, surf):
        shade = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        shade.fill((5, 12, 18, 48))
        surf.blit(shade, (0, 0))

        alpha = int(max(0, min(255, self.scene_timer * 100)))
        title = self.title_font.render("ZHING NOR", True, (248, 224, 155))
        title.set_alpha(alpha)
        rect = title.get_rect(center=(self.sw // 2, self.sh // 2 - 45))
        surf.blit(title, rect)

        sub = self.subtitle_font.render("THE LAND WE CANNOT LOSE", True, (245, 240, 225))
        sub.set_alpha(max(0, min(255, int((self.scene_timer - 1.0) * 100))))
        surf.blit(sub, sub.get_rect(center=(self.sw // 2, self.sh // 2 + 28)))

        if self.scene_timer >= 3.0:
            pulse = int(175 + 60 * math.sin(self.scene_timer * 3.2))
            hint = self.small_font.render("Press SPACE to begin", True, (235, 225, 195))
            hint.set_alpha(pulse)
            surf.blit(hint, hint.get_rect(center=(self.sw // 2, self.sh - 55)))

    def _village_overlay(self, surf):
        self.mist.draw(surf, 22)
        self._vignette(surf, 35)

    def _farm_overlay(self, surf):
        # Warm daytime treatment.
        layer = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        layer.fill((255, 220, 150, 18))
        surf.blit(layer, (0, 0))
        self._vignette(surf, 22)

    def _storm_overlay(self, surf):
        dark = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        dark.fill((24, 35, 52, 95))
        surf.blit(dark, (0, 0))
        self.rain.draw(surf)
        self._vignette(surf, 60)

    def _discussion_overlay(self, surf):
        dark = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        dark.fill((20, 15, 12, 65))
        surf.blit(dark, (0, 0))
        self._vignette(surf, 75)

    def _memory_overlay(self, surf):
        warm = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        warm.fill((255, 198, 105, 42))
        surf.blit(warm, (0, 0))
        self._vignette(surf, 35)

        label = self.small_font.render("YEARS EARLIER", True, (255, 236, 190))
        label.set_alpha(190)
        surf.blit(label, (35, 28))

    def _truck_overlay(self, surf):
        # A simple animated key/road accent, while the actual truck remains in
        # the dedicated old_truck.jpg background.
        if self.scene_timer > 3.0:
            glow = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
            cx, cy = int(self.sw * .52), int(self.sh * .54)
            pygame.draw.circle(glow, (255, 220, 105, 35), (cx, cy), 85)
            surf.blit(glow, (0, 0))
        self._vignette(surf, 35)

    def _departure_overlay(self, surf):
        # Keep the supplied beginning_journey image as the main visual.
        self._draw_moving_truck_marker(surf, self.truck_x, self.sh * .76)
        self._vignette(surf, 28)

    def _journey_overlay(self, surf):
        # Subtle road movement without hiding the dedicated journey image.
        self._draw_moving_truck_marker(
            surf,
            -160 + self.journey_progress * (self.sw + 320),
            self.sh * .77,
        )
        self.mist.draw(surf, 12)
        self._vignette(surf, 25)

    def _ending_overlay(self, surf):
        shade = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        shade.fill((10, 25, 18, 45))
        surf.blit(shade, (0, 0))

        mission = self.mission_font.render("MISSION 1", True, (250, 220, 135))
        mission_rect = mission.get_rect(center=(self.sw // 2, self.sh // 2 - 40))
        surf.blit(mission, mission_rect)

        save = self.title_font.render("SAVE THE FARM", True, (250, 245, 225))
        save_rect = save.get_rect(center=(self.sw // 2, self.sh // 2 + 25))
        surf.blit(save, save_rect)

        line = self.subtitle_font.render("Grow  •  Harvest  •  Load  •  Drive  •  Sell", True, (235, 225, 195))
        surf.blit(line, line.get_rect(center=(self.sw // 2, self.sh // 2 + 85)))

    # ---------------------------------------------------------------------
    def _draw_moving_truck_marker(self, surf, x, y):
        """Small fallback truck silhouette; scene images remain the focus."""
        if x < -100 or x > self.sw + 100:
            return
        x, y = int(x), int(y)
        pygame.draw.rect(surf, (54, 57, 59), (x - 58, y - 30, 90, 34), border_radius=5)
        pygame.draw.rect(surf, (65, 70, 75), (x + 25, y - 22, 35, 26), border_radius=4)
        pygame.draw.circle(surf, (24, 24, 25), (x - 32, y + 5), 11)
        pygame.draw.circle(surf, (24, 24, 25), (x + 36, y + 5), 11)
        pygame.draw.circle(surf, (185, 185, 175), (x - 32, y + 5), 5)
        pygame.draw.circle(surf, (185, 185, 175), (x + 36, y + 5), 5)

    def _vignette(self, surf, strength):
        layer = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        # Four broad edge bands instead of expensive per-pixel processing.
        band = max(20, min(130, self.sw // 7))
        pygame.draw.rect(layer, (0, 0, 0, strength), (0, 0, self.sw, band))
        pygame.draw.rect(layer, (0, 0, 0, strength), (0, self.sh - band, self.sw, band))
        pygame.draw.rect(layer, (0, 0, 0, strength), (0, 0, band, self.sh))
        pygame.draw.rect(layer, (0, 0, 0, strength), (self.sw - band, 0, band, self.sh))
        surf.blit(layer, (0, 0))

    def _draw_skip_hint(self, surf):
        if not self.running or self.scene == SceneID.TITLE:
            return
        hint = self.small_font.render("ESC  Skip intro", True, (225, 225, 215))
        hint.set_alpha(170)
        surf.blit(hint, (self.sw - hint.get_width() - 18, 14))

    def _draw_fade(self, surf):
        if self.fade_alpha <= 0:
            return
        layer = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        layer.fill((0, 0, 0, int(self.fade_alpha)))
        surf.blit(layer, (0, 0))


# ============================================================================
# OPTIONAL STANDALONE TEST
# ============================================================================
def run_cinematic_standalone():
    """Run this file directly to test the cinematic without main_game.py."""
    pygame.init()
    try:
        pygame.mixer.init()
    except Exception:
        pass

    screen = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("ZHING NOR - The Land We Cannot Lose")
    clock = pygame.time.Clock()
    story = StoryManager(*screen.get_size())
    story.start()

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            story.handle_event(event)

        status = story.update(dt)
        story.draw(screen)
        pygame.display.flip()

        if status == "finished":
            # Keep the ending visible for a moment when testing standalone.
            pygame.time.wait(1800)
            running = False

    pygame.quit()


if __name__ == "__main__":
    run_cinematic_standalone()
