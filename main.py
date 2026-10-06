import pygame

import sys

import math

import random

import json

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

import io
import base64
import wave
import struct

from enum import Enum

from highway_scene import HighwayScene

from question_system import QuestionManager


from water_tap import WaterTap

from story_cinematic import StoryManager

from marketplace_scene import MarketplaceScene
from main_menu import MainMenu, HowToPlayScreen

os.environ['SDL_VIDEO_CENTERED'] = '1'  # center the window on screen

# Initialize pygame and mixer before generating textures.

# pre_init makes the mixer configuration explicit and more reliable on Windows.

try:

    pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)

except Exception:

    pass

pygame.init()

pygame.font.init()

try:

    if not pygame.mixer.get_init():

        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

    print(f"[AUDIO] Main mixer initialized: {pygame.mixer.get_init()}")

except Exception as exc:

    print(f"[WARNING] Pygame mixer could not initialize: {exc}")

    print("[WARNING] The game will continue without audio.")


# =============================================================================
# PROCEDURAL FARM SOUNDS — GENERATED DIRECTLY IN PYTHON
# =============================================================================
# No external .wav/.mp3/.ogg files are required.
# Pygame's mixer plays the generated PCM/WAV sounds directly.

def _make_generated_sound(kind="step", variant=0, duration=0.2):
    if not pygame.mixer.get_init():
        return None

    sample_rate = 44100
    count = max(1, int(sample_rate * duration))
    rng = random.Random(41000 + variant * 173 + sum(ord(c) for c in kind))
    raw = bytearray()
    phase1 = phase2 = phase3 = 0.0

    for i in range(count):
        t = i / sample_rate
        progress = t / max(duration, 0.001)

        # ---------------------------------------------------------------
        # FOOTSTEP
        # ---------------------------------------------------------------
        if kind == "step":
            env = min(1.0, t / 0.004) * max(0.0, 1.0 - progress) ** 2.8
            phase1 += 2 * math.pi * (78 if variant == 0 else 94) / sample_rate
            thump = math.sin(phase1) * 0.55
            texture = rng.uniform(-1, 1) * 0.25
            sample = (thump + texture) * env * 0.32

        # ---------------------------------------------------------------
        # COW — deeper, layered moo with vibrato/formant-like harmonics
        # ---------------------------------------------------------------
        elif kind == "cow":
            attack = min(1.0, t / 0.055)
            release = max(0.0, 1.0 - progress)
            env = attack * release ** 1.45

            base = [88.0, 101.0, 116.0][variant % 3]
            wobble = 5.5 * math.sin(2 * math.pi * 2.15 * t)
            freq = base + wobble

            phase1 += 2 * math.pi * freq / sample_rate
            phase2 += 2 * math.pi * (freq * 2.02) / sample_rate
            phase3 += 2 * math.pi * (freq * 3.01) / sample_rate

            voice = (
                0.62 * math.sin(phase1) +
                0.25 * math.sin(phase2) +
                0.10 * math.sin(phase3)
            )

            breath = rng.uniform(-1, 1) * 0.045
            sample = (voice + breath) * env * 0.43

        # ---------------------------------------------------------------
        # HEN — short cluck/chirp with several quick resonances
        # ---------------------------------------------------------------
        elif kind == "hen":
            # Make different variants have different pitch and rhythm.
            base = [690.0, 820.0, 960.0][variant % 3]
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * (7.0 + variant) * t)
            attack = min(1.0, t / 0.006)
            release = max(0.0, 1.0 - progress)
            env = attack * release ** 2.0 * (0.70 + 0.30 * pulse)

            freq = base + 260 * math.sin(2 * math.pi * 5.5 * t)
            phase1 += 2 * math.pi * freq / sample_rate
            phase2 += 2 * math.pi * (freq * 1.72) / sample_rate

            chirp = (
                0.58 * math.sin(phase1) +
                0.25 * math.sin(phase2) +
                rng.uniform(-1, 1) * 0.20
            )
            sample = chirp * env * 0.25

        # ---------------------------------------------------------------
        # DUCK — recognizable "quack" made from a nasal pulse + harmonics
        # ---------------------------------------------------------------
        elif kind == "duck":
            base = [235.0, 260.0, 285.0][variant % 3]

            # Two short syllables in some variants, like a duck quacking.
            if variant % 2 == 0:
                syllable = 1.0 if progress < 0.55 else max(
                    0.0, 1.0 - (progress - 0.55) / 0.45
                )
            else:
                syllable = 1.0

            attack = min(1.0, t / 0.012)
            release = max(0.0, 1.0 - progress)
            env = attack * release ** 1.5 * syllable

            freq = base + 18 * math.sin(2 * math.pi * 4.0 * t)
            phase1 += 2 * math.pi * freq / sample_rate
            phase2 += 2 * math.pi * (freq * 2.15) / sample_rate
            phase3 += 2 * math.pi * (freq * 3.25) / sample_rate

            nasal = (
                0.52 * math.sin(phase1) +
                0.30 * math.sin(phase2) +
                0.13 * math.sin(phase3)
            )
            rasp = rng.uniform(-1, 1) * 0.16
            sample = (nasal + rasp) * env * 0.32

        # ---------------------------------------------------------------
        # WATER — soft continuous stream texture
        # ---------------------------------------------------------------
        elif kind == "water":
            phase1 += 2 * math.pi * 145 / sample_rate
            phase2 += 2 * math.pi * 275 / sample_rate
            low = (
                0.13 * math.sin(phase1) +
                0.07 * math.sin(phase2)
            )
            sample = (rng.uniform(-1, 1) * 0.62 + low) * 0.105

        # ---------------------------------------------------------------
        # PLANTING — soft soil scrape + seed drop
        # ---------------------------------------------------------------
        elif kind == "plant":
            env = min(1.0, t / 0.008) * max(0.0, 1.0 - progress) ** 2.2

            # Short earthy scrape.
            phase1 += 2 * math.pi * 125 / sample_rate
            scrape = (
                rng.uniform(-1, 1) * 0.48 +
                math.sin(phase1) * 0.18
            )

            # Small "seed" click near the middle/end.
            seed_click = 0.0
            if 0.38 < progress < 0.52:
                click_env = max(0.0, 1.0 - abs(progress - 0.45) / 0.07)
                phase2 += 2 * math.pi * 1500 / sample_rate
                seed_click = math.sin(phase2) * click_env * 0.30

            sample = (scrape * env * 0.32) + seed_click

        # ---------------------------------------------------------------
        # HARVEST — crisp stem snap + leafy rustle
        # ---------------------------------------------------------------
        elif kind == "harvest":
            attack = min(1.0, t / 0.003)
            release = max(0.0, 1.0 - progress)
            env = attack * release ** 2.4

            phase1 += 2 * math.pi * 190 / sample_rate
            snap = math.sin(phase1) * 0.25
            rustle = rng.uniform(-1, 1) * 0.55
            sample = (snap + rustle) * env * 0.34

            # A second tiny snap gives the harvest a more tactile feel.
            if 0.18 < progress < 0.27:
                click = max(0.0, 1.0 - abs(progress - 0.225) / 0.045)
                phase2 += 2 * math.pi * 900 / sample_rate
                sample += math.sin(phase2) * click * 0.22

        # ---------------------------------------------------------------
        # CORRECT — bright ascending success chime
        # ---------------------------------------------------------------
        elif kind == "correct":
            env = min(1.0, t / 0.012) * max(0.0, 1.0 - progress) ** 1.6

            # Two-note arpeggio.
            if progress < 0.48:
                freq = 523.25 + 90 * progress
            else:
                freq = 659.25 + 70 * (progress - 0.48)

            phase1 += 2 * math.pi * freq / sample_rate
            phase2 += 2 * math.pi * (freq * 2.0) / sample_rate

            sample = (
                0.40 * math.sin(phase1) +
                0.16 * math.sin(phase2)
            ) * env * 0.38

        # ---------------------------------------------------------------
        # WRONG — short descending buzzy error tone
        # ---------------------------------------------------------------
        elif kind == "wrong":
            env = min(1.0, t / 0.008) * max(0.0, 1.0 - progress) ** 1.7
            freq = 330.0 - 85.0 * progress

            phase1 += 2 * math.pi * freq / sample_rate
            phase2 += 2 * math.pi * (freq * 1.48) / sample_rate

            sample = (
                0.48 * math.sin(phase1) +
                0.16 * math.sin(phase2)
            ) * env * 0.34

        else:
            sample = 0.0

        sample = max(-1.0, min(1.0, sample))
        raw.extend(
            struct.pack(
                "<hh",
                int(sample * 32767),
                int(sample * 32767 * 0.97),
            )
        )

    wav = io.BytesIO()
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(raw))

    try:
        wav.seek(0)
        return pygame.mixer.Sound(file=wav)
    except Exception:
        try:
            return pygame.mixer.Sound(buffer=wav.getvalue())
        except Exception:
            return None


FOOTSTEP_SOUNDS = []
COW_SOUNDS = []
HEN_SOUNDS = []
DUCK_SOUNDS = []
WATER_SOUND = None

PLANT_SOUND = None
HARVEST_SOUND = None
CORRECT_SOUND = None
WRONG_SOUND = None

try:
    if pygame.mixer.get_init():
        FOOTSTEP_SOUNDS = [
            _make_generated_sound("step", 0, 0.105),
            _make_generated_sound("step", 1, 0.105),
        ]

        COW_SOUNDS = [
            _make_generated_sound("cow", 0, 1.25),
            _make_generated_sound("cow", 1, 1.45),
            _make_generated_sound("cow", 2, 1.10),
        ]

        HEN_SOUNDS = [
            _make_generated_sound("hen", 0, 0.34),
            _make_generated_sound("hen", 1, 0.42),
            _make_generated_sound("hen", 2, 0.31),
        ]

        DUCK_SOUNDS = [
            _make_generated_sound("duck", 0, 0.58),
            _make_generated_sound("duck", 1, 0.44),
            _make_generated_sound("duck", 2, 0.64),
        ]

        WATER_SOUND = _make_generated_sound("water", 0, 0.65)

        PLANT_SOUND = _make_generated_sound("plant", 0, 0.30)
        HARVEST_SOUND = _make_generated_sound("harvest", 0, 0.34)
        CORRECT_SOUND = _make_generated_sound("correct", 0, 0.52)
        WRONG_SOUND = _make_generated_sound("wrong", 0, 0.42)

        for s in FOOTSTEP_SOUNDS:
            if s:
                s.set_volume(0.28)

        # Animals are deliberately audible, but still background ambience.
        for s in COW_SOUNDS:
            if s:
                s.set_volume(0.24)

        for s in HEN_SOUNDS:
            if s:
                s.set_volume(0.17)

        for s in DUCK_SOUNDS:
            if s:
                s.set_volume(0.18)

        if WATER_SOUND:
            WATER_SOUND.set_volume(0.09)

        if PLANT_SOUND:
            PLANT_SOUND.set_volume(0.32)

        if HARVEST_SOUND:
            HARVEST_SOUND.set_volume(0.34)

        if CORRECT_SOUND:
            CORRECT_SOUND.set_volume(0.40)

        if WRONG_SOUND:
            WRONG_SOUND.set_volume(0.38)

        print("[AUDIO] Procedural farm ambience + action sounds generated.")
except Exception as exc:
    print(f"[WARNING] Procedural farm sounds failed: {exc}")


_footstep_index = 0
_ambient_sound_timer = 0.0
_ambient_next_event = random.uniform(4.0, 8.0)
_water_channel = None
_water_audio_state = False


def _play_generated(sound, volume=None):
    if not sound:
        return
    try:
        if volume is not None:
            sound.set_volume(volume)
        sound.play()
    except Exception:
        pass


def play_procedural_footstep(running=False):
    global _footstep_index

    if not FOOTSTEP_SOUNDS:
        return

    sound = FOOTSTEP_SOUNDS[_footstep_index % len(FOOTSTEP_SOUNDS)]
    _footstep_index += 1
    _play_generated(sound, 0.34 if running else 0.28)


def play_procedural_action(action):
    sounds = {
        "plant": PLANT_SOUND,
        "harvest": HARVEST_SOUND,
        "correct": CORRECT_SOUND,
        "wrong": WRONG_SOUND,
    }

    sound = sounds.get(action)
    if sound:
        _play_generated(sound)


def _play_random_farm_animal():
    choices = []

    if COW_SOUNDS:
        choices.append(("cow", COW_SOUNDS))
    if HEN_SOUNDS:
        choices.append(("hen", HEN_SOUNDS))
    if DUCK_SOUNDS:
        choices.append(("duck", DUCK_SOUNDS))

    if not choices:
        return

    kind, sounds = random.choice(choices)
    available = [s for s in sounds if s]

    if available:
        sound = random.choice(available)

        if kind == "cow":
            volume = 0.24
        elif kind == "hen":
            volume = 0.17
        else:
            volume = 0.18

        _play_generated(sound, volume)


def update_procedural_farm_ambience(dt):
    global _ambient_sound_timer, _ambient_next_event

    _ambient_sound_timer += dt

    if _ambient_sound_timer >= _ambient_next_event:
        _ambient_sound_timer = 0.0
        _ambient_next_event = random.uniform(5.0, 11.0)
        _play_random_farm_animal()


def set_procedural_water_running(is_running):
    global _water_channel, _water_audio_state

    is_running = bool(is_running)

    if not WATER_SOUND:
        return

    if is_running and not _water_audio_state:
        _water_audio_state = True
        try:
            _water_channel = WATER_SOUND.play(loops=-1, fade_ms=180)
            if _water_channel:
                _water_channel.set_volume(0.09)
        except Exception:
            _water_channel = None

    elif not is_running and _water_audio_state:
        _water_audio_state = False
        try:
            if _water_channel:
                _water_channel.fadeout(300)
        except Exception:
            pass
        _water_channel = None

# =============================================================================
# No external audio files are required.

def _make_generated_sound(kind="step", variant=0, duration=0.2):
    if not pygame.mixer.get_init():
        return None

    sample_rate = 44100
    count = max(1, int(sample_rate * duration))
    rng = random.Random(41000 + variant * 101 + sum(ord(c) for c in kind))
    raw = bytearray()
    phase1 = phase2 = 0.0

    for i in range(count):
        t = i / sample_rate

        if kind == "step":
            env = min(1.0, t / 0.004) * max(0.0, 1.0 - t / duration) ** 2.8
            phase1 += 2 * math.pi * (80 if variant == 0 else 94) / sample_rate
            sample = (math.sin(phase1) * 0.52 + rng.uniform(-1, 1) * 0.28) * env * 0.32

        elif kind == "cow":
            env = min(1.0, t / 0.04) * max(0.0, 1.0 - t / duration) ** 1.6
            freq = (105 + variant * 12) + 25 * math.sin(2 * math.pi * 2 * t)
            phase1 += 2 * math.pi * freq / sample_rate
            phase2 += 2 * math.pi * (freq * 1.95) / sample_rate
            voice = 0.62 * math.sin(phase1) + 0.18 * math.sin(phase2)
            sample = (voice + rng.uniform(-1, 1) * 0.08) * env * 0.30

        elif kind == "hen":
            env = min(1.0, t / 0.008) * max(0.0, 1.0 - t / duration) ** 2.1
            freq = (820 + variant * 90) + 230 * math.sin(2 * math.pi * 5 * t)
            phase1 += 2 * math.pi * freq / sample_rate
            chirp = math.sin(phase1) + 0.25 * math.sin(phase1 * 2)
            sample = (chirp * 0.45 + rng.uniform(-1, 1) * 0.18) * env * 0.16

        elif kind == "water":
            phase1 += 2 * math.pi * 145 / sample_rate
            phase2 += 2 * math.pi * 275 / sample_rate
            low = 0.12 * math.sin(phase1) + 0.07 * math.sin(phase2)
            sample = (rng.uniform(-1, 1) * 0.62 + low) * 0.105

        else:
            sample = 0.0

        sample = max(-1.0, min(1.0, sample))
        raw.extend(struct.pack("<hh", int(sample * 32767), int(sample * 32767 * 0.97)))

    wav = io.BytesIO()
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(raw))

    try:
        wav.seek(0)
        return pygame.mixer.Sound(file=wav)
    except Exception:
        try:
            return pygame.mixer.Sound(buffer=wav.getvalue())
        except Exception:
            return None


FOOTSTEP_SOUNDS = []
COW_SOUNDS = []
HEN_SOUNDS = []
WATER_SOUND = None

try:
    if pygame.mixer.get_init():
        FOOTSTEP_SOUNDS = [
            _make_generated_sound("step", 0, 0.105),
            _make_generated_sound("step", 1, 0.105),
        ]
        COW_SOUNDS = [
            _make_generated_sound("cow", 0, 1.10),
            _make_generated_sound("cow", 1, 1.30),
            _make_generated_sound("cow", 2, 0.95),
        ]
        HEN_SOUNDS = [
            _make_generated_sound("hen", 0, 0.28),
            _make_generated_sound("hen", 1, 0.34),
            _make_generated_sound("hen", 2, 0.30),
        ]
        WATER_SOUND = _make_generated_sound("water", 0, 0.65)

        for s in FOOTSTEP_SOUNDS:
            if s:
                s.set_volume(0.28)
        for s in COW_SOUNDS:
            if s:
                s.set_volume(0.15)
        for s in HEN_SOUNDS:
            if s:
                s.set_volume(0.11)
        if WATER_SOUND:
            WATER_SOUND.set_volume(0.09)

        print("[AUDIO] Procedural farm sounds generated.")
except Exception as exc:
    print(f"[WARNING] Procedural farm sounds failed: {exc}")


_footstep_index = 0
_ambient_sound_timer = 0.0
_ambient_next_event = random.uniform(5.0, 10.0)
_water_channel = None
_water_audio_state = False


def play_procedural_footstep(running=False):
    global _footstep_index
    if not FOOTSTEP_SOUNDS:
        return
    sound = FOOTSTEP_SOUNDS[_footstep_index % len(FOOTSTEP_SOUNDS)]
    _footstep_index += 1
    if sound:
        sound.set_volume(0.34 if running else 0.28)
        sound.play()


def _play_random_farm_animal():
    choices = []
    if COW_SOUNDS:
        choices.append(("cow", COW_SOUNDS))
    if HEN_SOUNDS:
        choices.append(("hen", HEN_SOUNDS))
    if not choices:
        return

    kind, sounds = random.choice(choices)
    available = [s for s in sounds if s]
    if available:
        sound = random.choice(available)
        sound.set_volume(0.16 if kind == "cow" else 0.11)
        sound.play()


def update_procedural_farm_ambience(dt):
    global _ambient_sound_timer, _ambient_next_event
    _ambient_sound_timer += dt
    if _ambient_sound_timer >= _ambient_next_event:
        _ambient_sound_timer = 0.0
        _ambient_next_event = random.uniform(6.0, 14.0)
        _play_random_farm_animal()


def set_procedural_water_running(is_running):
    global _water_channel, _water_audio_state
    is_running = bool(is_running)

    if not WATER_SOUND:
        return

    if is_running and not _water_audio_state:
        _water_audio_state = True
        try:
            _water_channel = WATER_SOUND.play(loops=-1, fade_ms=180)
            if _water_channel:
                _water_channel.set_volume(0.09)
        except Exception:
            _water_channel = None

    elif not is_running and _water_audio_state:
        _water_audio_state = False
        try:
            if _water_channel:
                _water_channel.fadeout(300)
        except Exception:
            pass
        _water_channel = None


# ==========================================

# CONFIGURATION

# ==========================================

TILE_SIZE = 48

# Fit the window inside the actual screen (minus room for taskbar/title bar)

_display_info = pygame.display.Info()

SCREEN_WIDTH = min(1280, _display_info.current_w - 60)

SCREEN_HEIGHT = min(800, _display_info.current_h - 100)

FPS = 60

SAVE_FILE = os.path.join(BASE_DIR, "farm_save.json")

DAY_LENGTH = 720

CROP_GROWTH_BASE = 0.15

# Full-row farming configuration. The existing farm occupies x=3..11 and y=10..17.

# One planting action creates one complete 9-crop row across the farm.

FARM_SOIL_X_MIN = 3

FARM_SOIL_X_MAX = 11

FARM_SOIL_Y_MIN = 10

FARM_SOIL_Y_MAX = 17

ROW_CROP_COUNT = FARM_SOIL_X_MAX - FARM_SOIL_X_MIN + 1
# One row action consumes exactly this many real seeds.
ROW_SEED_REQUIREMENT = 6
ROW_PLANT_ENERGY = 8
ROW_HARVEST_ENERGY = 5
WRONG_ANSWER_ENERGY = 3  # Energy lost whenever the player answers incorrectly.

# Crop-specific farming rules.
CROP_FARM_DATA = {
    "wheat": {"seed_key":"wheat_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE, "waterings_required":3, "harvest_per_plant":1},
    "corn": {"seed_key":"corn_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE, "waterings_required":3, "harvest_per_plant":1},
    "carrot": {"seed_key":"carrot_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE*0.95, "waterings_required":3, "harvest_per_plant":2},
    "potato": {"seed_key":"potato_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE*0.90, "waterings_required":3, "harvest_per_plant":2},
    "cabbage": {"seed_key":"cabbage_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE*0.85, "waterings_required":3, "harvest_per_plant":1},
    "tomato": {"seed_key":"tomato_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE*0.90, "waterings_required":3, "harvest_per_plant":2},
    "onion": {"seed_key":"onion_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE*0.95, "waterings_required":3, "harvest_per_plant":2},
    "chilli": {"seed_key":"chilli_seed", "seed_requirement":ROW_SEED_REQUIREMENT, "growth_rate":CROP_GROWTH_BASE*0.88, "waterings_required":3, "harvest_per_plant":2},
}

WEATHER_TYPES = ["sunny", "rainy", "stormy"]

# Zoom settings

MIN_ZOOM = 0.7

MAX_ZOOM = 2.0

ZOOM_SPEED = 0.1

# Colors

COLOR_WHITE = (255,255,255)

COLOR_BLACK = (0,0,0)

COLOR_UI_BG = (30,30,40)  # Removed alpha - will handle separately

COLOR_ENERGY = (52, 152, 219)

COLOR_ENERGY_BG = (44, 62, 80)

COLOR_HEALTH = (46, 204, 113)

COLOR_HEALTH_BG = (30, 40, 35)

COLOR_EXP = (241, 196, 15)

COLOR_GOLD = (241,196,15)

# ==========================================

# ART ENGINE

# ==========================================

class ArtEngine:

    @staticmethod

    def create_grass_seasonal(season):

        size = TILE_SIZE

        surf = pygame.Surface((size, size))

        if season == "spring":

            surf.fill((106, 182, 52))

            blade_color = (122, 202, 65)

        elif season == "summer":

            surf.fill((86, 152, 42))

            blade_color = (100, 180, 55)

        elif season == "autumn":

            surf.fill((160, 130, 50))

            blade_color = (180, 150, 70)

        else:

            surf.fill((210, 220, 230))

            blade_color = (200, 210, 220)

        for _ in range(40):

            gx = random.randint(0, size-2)

            gy = random.randint(0, size-2)

            pygame.draw.line(surf, blade_color, (gx, gy), (gx+1, gy-random.randint(1,4)))

        return surf

    @staticmethod

    def create_golden_wheat(size):

        surf = pygame.Surface((size, size))

        surf.fill((101, 67, 33))

        for _ in range(200):

            x = random.randint(0, size-1)

            y = random.randint(0, size-1)

            color_var = random.randint(-15, 15)

            pygame.draw.circle(surf, (101+color_var, 67+color_var, 33+color_var), (x, y), random.randint(1, 2))

        for _ in range(30):

            x = random.randint(0, size-1)

            y = random.randint(0, size-1)

            pygame.draw.circle(surf, (70, 50, 30), (x, y), 1)

        for _ in range(50):

            x = random.randint(0, size-1)

            y = random.randint(0, size-1)

            pygame.draw.line(surf, (180, 150, 60), (x, y), (x+2, y-2), 1)

        return surf

    @staticmethod

    def create_soil_texture(size):

        surf = pygame.Surface((size, size))

        base_color = (101, 67, 33)

        surf.fill(base_color)

        for _ in range(200):

            x = random.randint(0, size-1)

            y = random.randint(0, size-1)

            color_var = random.randint(-15, 15)

            pygame.draw.circle(surf, (base_color[0]+color_var, base_color[1]+color_var, base_color[2]+color_var), (x, y), random.randint(1, 2))

        for _ in range(30):

            x = random.randint(0, size-1)

            y = random.randint(0, size-1)

            pygame.draw.circle(surf, (70, 50, 30), (x, y), 1)

        return surf

    @staticmethod
    def draw_tall_vending_machine():
        # Detailed, recognizable refrigerated vending machine.
        w, h = TILE_SIZE, TILE_SIZE * 2
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (35, 30, 25, 90), (3, h-10, w-6, 10))
        pygame.draw.rect(surf, (35, 38, 42), (5, h-9, 8, 8), border_radius=2)
        pygame.draw.rect(surf, (35, 38, 42), (w-13, h-9, 8, 8), border_radius=2)
        pygame.draw.rect(surf, (47, 52, 58), (3, 3, w-6, h-13), border_radius=5)
        pygame.draw.rect(surf, (105, 110, 116), (3, 3, w-6, h-13), 2, border_radius=5)
        pygame.draw.line(surf, (135, 140, 145), (6, 7), (6, h-16), 1)
        pygame.draw.line(surf, (25, 28, 32), (w-7, 8), (w-7, h-17), 2)
        pygame.draw.rect(surf, (185, 42, 48), (6, 7, w-12, 13), border_radius=3)
        pygame.draw.rect(surf, (235, 75, 68), (8, 9, w-16, 3), border_radius=2)
        font = pygame.font.Font(None, 11)
        label = font.render("FARM FRESH", True, (255, 238, 195))
        surf.blit(label, (w//2-label.get_width()//2, 11))
        pygame.draw.rect(surf, (22, 27, 30), (7, 23, w-14, 7), border_radius=2)
        pygame.draw.circle(surf, (75, 225, 105), (11, 26), 2)
        status = pygame.font.Font(None, 8).render("READY", True, (145, 245, 160))
        surf.blit(status, (15, 23))
        glass = pygame.Rect(7, 33, w-14, 35)
        pygame.draw.rect(surf, (105, 165, 188), glass, border_radius=3)
        pygame.draw.rect(surf, (195, 235, 242), glass.inflate(-3, -3), 1, border_radius=2)
        pygame.draw.line(surf, (230, 250, 255), (9, 35), (w-10, 35), 2)
        for sy in (48, 60):
            pygame.draw.line(surf, (70, 98, 108), (9, sy), (w-10, sy), 2)
        cans = [(11,39,(58,180,91)), (21,39,(225,166,48)), (31,39,(70,150,205)),
                (11,51,(225,70,64)), (21,51,(65,175,100)), (31,51,(235,180,55)),
                (11,63,(70,150,205)), (21,63,(225,70,64)), (31,63,(65,175,100))]
        for cx, cy, body in cans:
            pygame.draw.rect(surf, body, (cx, cy, 7, 9), border_radius=2)
            pygame.draw.rect(surf, (245,245,235), (cx+1, cy+2, 5, 2), border_radius=1)
            pygame.draw.rect(surf, tuple(max(0,c-25) for c in body), (cx+1, cy+7, 5, 1))
        pygame.draw.rect(surf, (34, 37, 41), (7, 72, 24, 14), border_radius=2)
        for i, bx in enumerate((10, 18, 26)):
            pygame.draw.circle(surf, (210, 214, 218), (bx, 78), 3)
            pygame.draw.circle(surf, ((65,210,95) if i == 0 else (205,75,70)), (bx, 78), 1)
        pygame.draw.rect(surf, (24, 27, 30), (7, 89, 24, 9), border_radius=2)
        pygame.draw.rect(surf, (100, 106, 112), (9, 91, 20, 4), border_radius=1)
        pygame.draw.rect(surf, (235, 195, 75), (10, 92, 18, 1))
        pygame.draw.rect(surf, (24, 27, 30), (34, 73, 8, 25), border_radius=2)
        pygame.draw.circle(surf, (215, 185, 70), (38, 79), 2)
        pygame.draw.rect(surf, (75, 160, 205), (36, 84, 5, 7), border_radius=1)
        pygame.draw.circle(surf, (80, 220, 105), (38, 95), 1)
        return surf
    @staticmethod

    def draw_new_premium_truck():
        """Detailed farm pickup truck with realistic cab, bed, wheels and cargo."""
        w,h=320,180; surf=pygame.Surface((w,h),pygame.SRCALPHA)
        outline=(28,32,29); body=(54,92,58); body2=(43,73,47); hi=(102,139,91)
        chrome=(190,195,190); tire=(27,27,26); glass=(82,128,145); glass_hi=(170,210,220)
        wood=(126,84,45); wood2=(177,124,68)
        pygame.draw.ellipse(surf,(15,20,14,105),(20,145,280,21))
        # bed
        pygame.draw.polygon(surf,body2,[(132,72),(287,72),(305,112),(286,137),(128,137)])
        pygame.draw.polygon(surf,body,[(140,79),(280,79),(292,109),(280,126),(137,126)])
        pygame.draw.rect(surf,outline,(132,117,159,21),border_radius=4)
        pygame.draw.line(surf,hi,(143,120),(285,120),2)
        # cargo crate
        crate=pygame.Rect(153,48,118,69);pygame.draw.rect(surf,(91,60,34),crate,border_radius=4);pygame.draw.rect(surf,wood2,(crate.x+5,crate.y+5,crate.w-10,crate.h-10),border_radius=3)
        for yy in range(61,109,13): pygame.draw.line(surf,wood,(crate.x+8,yy),(crate.right-8,yy),3)
        for xx in (crate.x+5,crate.right-10): pygame.draw.rect(surf,(72,47,28),(xx,crate.y+2,5,crate.h-4))
        pygame.draw.rect(surf,outline,crate,3,border_radius=4)
        # cargo produce
        for x,y,r,c in [(163,46,11,(225,65,45)),(183,39,12,(238,151,42)),(203,45,11,(72,145,68)),(222,38,12,(215,60,47)),(243,44,11,(82,155,70)),(259,39,10,(238,150,45))]:
            dark=tuple(max(0,v-40) for v in c); light=tuple(min(255,v+35) for v in c);pygame.draw.circle(surf,dark,(x,y),r);pygame.draw.circle(surf,c,(x-2,y-2),max(2,r-3));pygame.draw.circle(surf,light,(x-r//3,y-r//3),max(2,r//3))
        # cab
        pygame.draw.polygon(surf,body,[(32,77),(49,55),(82,45),(132,45),(151,76),(151,129),(29,129)])
        pygame.draw.polygon(surf,outline,[(32,77),(49,55),(82,45),(132,45),(151,76),(151,129),(29,129)],3)
        pygame.draw.line(surf,hi,(54,57),(127,51),4)
        # glass
        pygame.draw.polygon(surf,glass,[(83,51),(111,51),(124,73),(82,73)]);pygame.draw.polygon(surf,glass_hi,[(87,53),(108,53),(115,61),(92,61)])
        pygame.draw.polygon(surf,(66,105,119),[(116,52),(130,54),(143,74),(126,73)]);pygame.draw.line(surf,outline,(113,49),(113,76),3);pygame.draw.line(surf,outline,(80,75),(146,75),3)
        # hood/nose
        pygame.draw.polygon(surf,body,[(31,78),(76,78),(76,104),(28,104),(18,94)]);pygame.draw.polygon(surf,outline,[(31,78),(76,78),(76,104),(28,104),(18,94)],3);pygame.draw.line(surf,hi,(31,82),(69,82),3)
        pygame.draw.rect(surf,(55,60,58),(16,88,24,22),border_radius=5);pygame.draw.rect(surf,chrome,(19,91,18,15),2,border_radius=3)
        for gx in range(22,37,4): pygame.draw.line(surf,(125,130,127),(gx,93),(gx,104),1)
        pygame.draw.rect(surf,chrome,(9,108,50,7),border_radius=3)
        for hx in (23,53): pygame.draw.circle(surf,(245,225,150),(hx,84),5);pygame.draw.circle(surf,(255,250,210),(hx-1,83),2)
        # wheels + arches
        for wx in (72,253):
            pygame.draw.circle(surf,tire,(wx,129),25);pygame.draw.circle(surf,(57,59,57),(wx,129),18);pygame.draw.circle(surf,chrome,(wx,129),10);pygame.draw.circle(surf,(100,105,103),(wx,129),5)
            for ang in range(0,360,60):
                rad=math.radians(ang);pygame.draw.line(surf,(95,100,98),(wx+int(math.cos(rad)*4),129+int(math.sin(rad)*4)),(wx+int(math.cos(rad)*9),129+int(math.sin(rad)*9)),2)
            pygame.draw.arc(surf,outline,(wx-29,100,58,58),math.pi,2*math.pi,5)
        # mirrors, door and details
        pygame.draw.line(surf,outline,(78,57),(66,48),3);pygame.draw.rect(surf,chrome,(59,43,10,7),border_radius=2)
        pygame.draw.line(surf,outline,(137,58),(151,50),3);pygame.draw.rect(surf,chrome,(149,46,10,7),border_radius=2)
        pygame.draw.line(surf,(38,63,41),(78,78),(78,121),2);pygame.draw.rect(surf,chrome,(90,86,12,4),border_radius=2);pygame.draw.rect(surf,(38,45,39),(74,122,42,7),border_radius=2)
        pygame.draw.rect(surf,(190,40,34),(286,91,7,13),border_radius=2);pygame.draw.rect(surf,outline,(286,91,7,13),1,border_radius=2)
        pygame.draw.rect(surf,(30,32,29),(52,145,18,9),border_radius=2);pygame.draw.rect(surf,(30,32,29),(243,145,18,9),border_radius=2);pygame.draw.rect(surf,(105,108,105),(293,113,7,23),border_radius=2)
        plate=pygame.Rect(16,116,39,10);pygame.draw.rect(surf,(232,229,210),plate,border_radius=2);pygame.draw.rect(surf,outline,plate,1,border_radius=2)
        try:
            f=pygame.font.Font(None,12);surf.blit(f.render("ZHING NOR",True,(48,70,48)),(19,118))
        except Exception: pass
        return surf

    def draw_beautiful_fence():

        surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)

        # Ground shadow at the base

        pygame.draw.ellipse(surf, (20, 35, 15, 90), (2, TILE_SIZE-8, TILE_SIZE-4, 8))

        c_main = (150, 100, 55)

        c_light = (185, 140, 90)

        c_dark = (105, 68, 35)

        c_highlight = (210, 165, 110)

        post_w = 8

        post_positions = [4, TILE_SIZE - post_w - 4]

        # Vertical posts with rounded caps and wood-grain shading

        for px in post_positions:

            pygame.draw.rect(surf, c_dark, (px-1, 2, post_w+2, TILE_SIZE-2), border_radius=3)

            pygame.draw.rect(surf, c_main, (px, 3, post_w, TILE_SIZE-5), border_radius=3)

            pygame.draw.rect(surf, c_light, (px, 3, post_w-3, TILE_SIZE-5), border_radius=3)

            for gy in range(6, TILE_SIZE-4, 7):

                pygame.draw.line(surf, c_dark, (px+2, gy), (px+post_w-2, gy+2), 1)

            # Post cap

            cap_pts = [(px-2, 3), (px+post_w//2, -4), (px+post_w+2, 3)]

            pygame.draw.polygon(surf, c_highlight, cap_pts)

            pygame.draw.polygon(surf, c_dark, cap_pts, 1)

        # Two horizontal rails, cleanly drawn with a bevel

        rail_h = 7

        for ry in [12, 30]:

            pygame.draw.rect(surf, c_dark, (0, ry, TILE_SIZE, rail_h+2), border_radius=2)

            pygame.draw.rect(surf, c_main, (0, ry+1, TILE_SIZE, rail_h), border_radius=2)

            pygame.draw.line(surf, c_highlight, (2, ry+1), (TILE_SIZE-2, ry+1), 1)

            pygame.draw.line(surf, c_dark, (2, ry+rail_h), (TILE_SIZE-2, ry+rail_h), 1)

            # subtle wood grain streaks

            for gx in range(4, TILE_SIZE-4, 10):

                pygame.draw.line(surf, c_dark, (gx, ry+2), (gx+5, ry+rail_h-1), 1)

        # Bolts where rails meet posts

        for px in post_positions:

            for ry in [12, 30]:

                bx, by = px + post_w//2, ry + rail_h//2

                pygame.draw.circle(surf, (70, 70, 75), (bx, by), 2)

                pygame.draw.circle(surf, (110, 110, 115), (bx, by), 1)

        return surf

    @staticmethod

    def draw_fence_post_texture():

        """A single vertical post, centered in the tile — no rails."""

        surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (20, 35, 15, 90), (TILE_SIZE//2-10, TILE_SIZE-8, 20, 8))

        c_main = (150, 100, 55)

        c_light = (185, 140, 90)

        c_dark = (105, 68, 35)

        c_highlight = (210, 165, 110)

        post_w = 10

        px = TILE_SIZE//2 - post_w//2

        pygame.draw.rect(surf, c_dark, (px-1, 2, post_w+2, TILE_SIZE-2), border_radius=3)

        pygame.draw.rect(surf, c_main, (px, 3, post_w, TILE_SIZE-5), border_radius=3)

        pygame.draw.rect(surf, c_light, (px, 3, post_w-4, TILE_SIZE-5), border_radius=3)

        for gy in range(6, TILE_SIZE-4, 7):

            pygame.draw.line(surf, c_dark, (px+2, gy), (px+post_w-2, gy+2), 1)

        cap_pts = [(px-2, 3), (px+post_w//2, -4), (px+post_w+2, 3)]

        pygame.draw.polygon(surf, c_highlight, cap_pts)

        pygame.draw.polygon(surf, c_dark, cap_pts, 1)

        return surf

    @staticmethod

    def draw_gate_closed_tile():

        """A single fence-tile-sized gate, closed — matches TEX_FENCE_POST_ONLY sizing exactly."""

        surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (20, 35, 15, 90), (4, TILE_SIZE-8, TILE_SIZE-8, 8))

        c_main = (150, 100, 55)

        c_dark = (105, 68, 35)

        c_highlight = (210, 165, 110)

        post_w = 6

        left_px, right_px = 2, TILE_SIZE - post_w - 2

        for px in [left_px, right_px]:

            pygame.draw.rect(surf, c_dark, (px-1, 4, post_w+2, TILE_SIZE-6), border_radius=2)

            pygame.draw.rect(surf, c_main, (px, 5, post_w, TILE_SIZE-8), border_radius=2)

        gx1, gx2 = left_px+post_w, right_px

        top_y, bot_y = 10, TILE_SIZE-12

        pygame.draw.line(surf, c_dark, (gx1, top_y), (gx2, bot_y), 5)

        pygame.draw.line(surf, c_main, (gx1, top_y), (gx2, bot_y), 3)

        pygame.draw.line(surf, c_dark, (gx1, bot_y), (gx2, top_y), 5)

        pygame.draw.line(surf, c_main, (gx1, bot_y), (gx2, top_y), 3)

        pygame.draw.rect(surf, c_dark, (gx1, 16, gx2-gx1, 5), border_radius=2)

        pygame.draw.rect(surf, c_main, (gx1, 17, gx2-gx1, 3), border_radius=2)

        return surf

    @staticmethod

    def draw_gate_open_tile():

        """Same tile size, showing just the two hinge posts and an open path between."""

        surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (20, 35, 15, 90), (4, TILE_SIZE-8, TILE_SIZE-8, 8))

        c_main = (150, 100, 55)

        c_dark = (105, 68, 35)

        post_w = 6

        left_px, right_px = 2, TILE_SIZE - post_w - 2

        for px in [left_px, right_px]:

            pygame.draw.rect(surf, c_dark, (px-1, 4, post_w+2, TILE_SIZE-6), border_radius=2)

            pygame.draw.rect(surf, c_main, (px, 5, post_w, TILE_SIZE-8), border_radius=2)

        # A thin folded panel resting against the left post, showing it's swung open

        pygame.draw.rect(surf, c_dark, (left_px+post_w, 10, 4, TILE_SIZE-18))

        return surf



    @staticmethod

    def draw_fence_rail_segment(horizontal=True):

        """A rail segment connecting two posts — drawn separately so it can be

        rotated/oriented per-direction and only shown where a neighbor exists."""

        surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)

        c_main = (150, 100, 55)

        c_dark = (105, 68, 35)

        c_highlight = (210, 165, 110)

        rail_h = 7

        for ry in [12, 30]:

            pygame.draw.rect(surf, c_dark, (0, ry, TILE_SIZE, rail_h+2), border_radius=2)

            pygame.draw.rect(surf, c_main, (0, ry+1, TILE_SIZE, rail_h), border_radius=2)

            pygame.draw.line(surf, c_highlight, (2, ry+1), (TILE_SIZE-2, ry+1), 1)

            pygame.draw.line(surf, c_dark, (2, ry+rail_h), (TILE_SIZE-2, ry+rail_h), 1)

        if not horizontal:

            surf = pygame.transform.rotate(surf, 90)

        return surf

    @staticmethod

    def draw_gate_texture(open=False):

        """A single-tile wooden farm gate with a diagonal cross-brace.

        Posts sit flush at the tile edges to match neighboring fence tiles."""

        w, h = TILE_SIZE, TILE_SIZE

        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (20, 35, 15, 90), (2, h-8, w-4, 8))

        c_main = (150, 100, 55)

        c_dark = (105, 68, 35)

        c_highlight = (210, 165, 110)

        post_w = 8

        left_px = 0

        right_px = w - post_w

        for px in [left_px, right_px]:

            pygame.draw.rect(surf, c_dark, (px-1, 2, post_w+2, h-2), border_radius=3)

            pygame.draw.rect(surf, c_main, (px, 3, post_w, h-5), border_radius=3)

            pygame.draw.rect(surf, c_highlight, (px, 3, post_w-3, h-5), border_radius=3)

        gx1, gx2 = left_px + post_w, right_px

        top_y, bot_y = 10, h-14

        bar_h = 6

        if not open:

            for ry in [top_y, bot_y]:

                pygame.draw.rect(surf, c_dark, (gx1, ry, gx2-gx1, bar_h+2), border_radius=2)

                pygame.draw.rect(surf, c_main, (gx1, ry+1, gx2-gx1, bar_h), border_radius=2)

                pygame.draw.line(surf, c_highlight, (gx1+1, ry+1), (gx2-1, ry+1), 1)

            pygame.draw.line(surf, c_dark, (gx1, top_y+bar_h), (gx2, bot_y), 5)

            pygame.draw.line(surf, c_main, (gx1, top_y+bar_h), (gx2, bot_y), 3)

            pygame.draw.line(surf, c_dark, (gx1, bot_y), (gx2, top_y+bar_h), 5)

            pygame.draw.line(surf, c_main, (gx1, bot_y), (gx2, top_y+bar_h), 3)

            pygame.draw.rect(surf, (90, 90, 95), (gx2-7, h//2-3, 5, 6), border_radius=1)

        else:

            fold_x = left_px + post_w

            panel_w = 10

            for ry in [top_y, bot_y]:

                pygame.draw.rect(surf, c_dark, (fold_x, ry, panel_w, bar_h+2), border_radius=2)

                pygame.draw.rect(surf, c_main, (fold_x, ry+1, panel_w-2, bar_h), border_radius=2)

            pygame.draw.line(surf, c_dark, (fold_x, top_y+bar_h), (fold_x+panel_w, bot_y), 3)

            pygame.draw.line(surf, c_dark, (fold_x, bot_y), (fold_x+panel_w, top_y+bar_h), 3)

        return surf



    @staticmethod

    @staticmethod
    def draw_locked_animal_fence():
        w=h=TILE_SIZE; surf=pygame.Surface((w,h),pygame.SRCALPHA)
        wood_dark=(58,38,24); wood=(122,79,42); wood_hi=(191,137,76); metal=(45,48,47); metal_hi=(132,136,128); red=(205,42,36); red_hi=(246,88,67)
        pygame.draw.ellipse(surf,(10,18,10,105),(1,h-9,w-2,10))
        for px in (2,w-12):
            pygame.draw.rect(surf,wood_dark,(px-2,2,12,h-3),border_radius=3); pygame.draw.rect(surf,wood,(px,3,8,h-6),border_radius=2); pygame.draw.line(surf,wood_hi,(px+2,5),(px+2,h-7),2); pygame.draw.polygon(surf,wood_hi,[(px-2,4),(px+4,-3),(px+10,4)])
        for ry in (8,21,34):
            pygame.draw.rect(surf,wood_dark,(8,ry,w-16,8),border_radius=2); pygame.draw.rect(surf,wood,(9,ry+1,w-18,5),border_radius=1); pygame.draw.line(surf,wood_hi,(10,ry+1),(w-10,ry+1),1)
        pygame.draw.line(surf,metal,(10,10),(w-10,42),3); pygame.draw.line(surf,metal_hi,(10,10),(w-10,42),1); pygame.draw.line(surf,metal,(w-10,10),(10,42),3); pygame.draw.line(surf,metal_hi,(w-10,10),(10,42),1)
        for yy in (16,30): pygame.draw.line(surf,red,(7,yy),(w-7,yy+5),3); pygame.draw.line(surf,red_hi,(7,yy-1),(w-7,yy+4),1)
        for x in (9,w-9):
            for y in (11,25,39): pygame.draw.circle(surf,(35,37,35),(x,y),2); pygame.draw.circle(surf,(175,178,169),(x-1,y-1),1)
        return surf

    @staticmethod
    def draw_locked_animal_gate():
        w=h=TILE_SIZE; surf=pygame.Surface((w,h),pygame.SRCALPHA); dark=(54,36,24); wood=(130,83,43); hi=(194,139,75); metal=(50,53,51); mhi=(138,141,132)
        pygame.draw.ellipse(surf,(8,14,8,110),(1,h-9,w-2,10)); pygame.draw.rect(surf,dark,(2,2,w-4,h-4),border_radius=3)
        for x in range(6,w-5,8): pygame.draw.rect(surf,wood,(x,5,6,h-10),border_radius=1); pygame.draw.line(surf,hi,(x+1,7),(x+1,h-7),1)
        pygame.draw.rect(surf,hi,(5,7,w-10,4),border_radius=1); pygame.draw.rect(surf,dark,(5,h-13,w-10,5),border_radius=1)
        pygame.draw.line(surf,metal,(7,9),(w-7,h-13),4); pygame.draw.line(surf,metal,(w-7,9),(7,h-13),4); pygame.draw.line(surf,mhi,(7,9),(w-7,h-13),1); pygame.draw.line(surf,mhi,(w-7,9),(7,h-13),1)
        cx,cy=w//2,h//2+2; pygame.draw.arc(surf,mhi,(cx-8,cy-11,cx+8,cy+5),math.pi,2*math.pi,3); pygame.draw.rect(surf,(207,171,54),(cx-8,cy-1,16,13),border_radius=2); pygame.draw.rect(surf,(104,76,26),(cx-2,cy+2,4,8),border_radius=1); pygame.draw.circle(surf,(244,216,96),(cx,cy+5),2)
        pygame.draw.line(surf,(211,45,38),(5,18),(w-5,27),3)
        return surf

    def draw_cattle_fence_post():

        surf = pygame.Surface((16, 48), pygame.SRCALPHA)

        for i in range(48):

            color = (139 - i//4, 90 - i//5, 43 - i//5)

            pygame.draw.line(surf, color, (2, i), (13, i))

        pygame.draw.rect(surf, (100, 65, 30), (2, 0, 12, 48), 1)

        for i in range(4):

            gy = 6 + i * 12

            pygame.draw.line(surf, (120, 80, 40), (4, gy), (14, gy+4), 1)

        cap_pts = [(0, 0), (8, -6), (16, 0)]

        pygame.draw.polygon(surf, (160, 110, 60), cap_pts)

        pygame.draw.polygon(surf, (100, 65, 30), [(8, -6), (16, 0), (8, 1)])

        pygame.draw.ellipse(surf, (180, 140, 80), (4, -4, 8, 3))

        for by in [4, 42]:

            pygame.draw.rect(surf, (80, 80, 85), (2, by, 12, 3), border_radius=1)

        for ny in [12, 24, 36]:

            pygame.draw.circle(surf, (60, 60, 65), (8, ny), 2)

            pygame.draw.circle(surf, (80, 80, 85), (8, ny), 1)

        return surf

    @staticmethod
    def draw_improved_scarecrow():
        """Detailed upright field scarecrow; deliberately human-like, not teddy-bear shaped."""
        w, h = 128, 170
        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        wood_dark=(55,38,24); wood=(105,66,34); wood_hi=(176,119,58)
        straw=(198,155,67); straw_hi=(244,210,119); straw_dark=(132,88,38)
        shirt=(57,82,91); shirt_hi=(91,121,126); shirt_dark=(34,53,61)
        denim=(58,77,88); denim_hi=(105,126,131)
        red=(151,42,38); red_hi=(210,70,55)
        leather=(92,57,30); metal=(211,176,73); black=(30,27,22)

        # Ground shadow
        pygame.draw.ellipse(surf,(15,20,12,105),(14,151,101,14))
        pygame.draw.ellipse(surf,(15,20,12,55),(31,148,67,10))

        # One unmistakable wooden spine, visible below the clothing
        pygame.draw.rect(surf, wood_dark, (59,43,10,105), border_radius=2)
        pygame.draw.rect(surf, wood, (62,45,5,99))
        pygame.draw.line(surf, wood_hi, (63,48), (63,140), 2)

        # Crossbar and rope bindings -- makes it read as a scarecrow immediately
        pygame.draw.rect(surf, wood_dark, (17,58,94,10), border_radius=2)
        pygame.draw.rect(surf, wood, (20,60,88,5), border_radius=2)
        pygame.draw.line(surf, wood_hi, (23,61), (105,61), 2)
        pygame.draw.line(surf, leather, (57,57), (72,70), 3)
        pygame.draw.line(surf, leather, (72,57), (57,70), 3)

        # Straight, angular stuffed torso -- no big rounded teddy belly
        pygame.draw.polygon(surf, straw_dark, [(45,77),(83,77),(88,91),(84,123),(76,137),(52,137),(44,123),(40,91)])
        pygame.draw.polygon(surf, shirt_dark, [(46,78),(82,78),(86,92),(81,121),(75,130),(53,130),(47,121),(42,92)])
        pygame.draw.polygon(surf, shirt, [(49,80),(79,80),(83,94),(78,119),(73,126),(55,126),(50,119),(46,94)])
        # Shirt seams and patches
        pygame.draw.line(surf, shirt_hi, (64,81), (64,126), 2)
        pygame.draw.line(surf, shirt_hi, (48,98), (80,98), 2)
        pygame.draw.rect(surf, red, (47,83,12,10), border_radius=1)
        pygame.draw.rect(surf, (196,164,72), (69,105,11,10), border_radius=1)
        pygame.draw.rect(surf, denim, (52,111,11,10), border_radius=1)

        # Belt gives a clear torso/leg separation
        pygame.draw.rect(surf, leather, (47,118,35,7), border_radius=1)
        pygame.draw.rect(surf, metal, (61,117,8,9), border_radius=1)
        pygame.draw.rect(surf, leather, (64,119,3,5))

        # Long straw arms following the crossbar, with joint-like hands
        for side in (-1,1):
            if side < 0:
                shoulder=(47,84); elbow=(30,69); hand=(21,62)
                sleeve=[(47,81),(39,78),(29,68),(34,62),(47,73)]
            else:
                shoulder=(81,84); elbow=(98,69); hand=(107,62)
                sleeve=[(81,81),(89,78),(99,68),(94,62),(81,73)]
            pygame.draw.polygon(surf, shirt_dark, sleeve)
            pygame.draw.line(surf, wood, shoulder, elbow, 7)
            pygame.draw.line(surf, wood_hi, (shoulder[0],shoulder[1]-1), (elbow[0],elbow[1]-1), 2)
            # small tied straw hand, fingers point outward
            pygame.draw.ellipse(surf, straw_dark, (hand[0]-5,hand[1]-5,10,10))
            for k in range(4):
                y=hand[1]-3+k*2
                pygame.draw.line(surf, straw_hi, hand, (hand[0]+side*(10+k%2*3),y-4), 1)
            pygame.draw.line(surf, red, (hand[0]-5,hand[1]-4), (hand[0]+5,hand[1]+4), 2)

        # Narrow neck
        pygame.draw.rect(surf, straw_dark, (58,45,13,15), border_radius=2)
        for yy in (48,52,56):
            pygame.draw.line(surf, straw_hi, (60,yy), (69,yy+1), 1)

        # Head: slightly rectangular stuffed sack, not a round bear head
        head_rect=(38,18,52,40)
        pygame.draw.rect(surf, straw_dark, head_rect, border_radius=8)
        pygame.draw.rect(surf, straw, (41,20,46,36), border_radius=6)
        # stitched seams
        pygame.draw.line(surf, straw_hi, (45,22), (44,52), 2)
        pygame.draw.line(surf, straw_dark, (79,22), (82,50), 1)
        for yy in (24,51):
            for xx in range(47,80,7):
                pygame.draw.line(surf, straw_hi, (xx,yy), (xx+3,yy+2), 1)

        # Simple painted face -- flat and expressive, no plush/toy features
        pygame.draw.line(surf, straw_dark, (48,32), (57,30), 2)
        pygame.draw.line(surf, straw_dark, (70,30), (78,32), 2)
        pygame.draw.rect(surf, black, (50,34,6,5), border_radius=1)
        pygame.draw.rect(surf, black, (71,34,6,5), border_radius=1)
        pygame.draw.circle(surf, straw_hi, (53,36), 1)
        pygame.draw.circle(surf, straw_hi, (74,36), 1)
        pygame.draw.polygon(surf, straw_dark, [(64,37),(59,44),(65,44),(68,40)])
        pygame.draw.line(surf, wood_dark, (55,48), (73,48), 2)
        for xx in (58,64,70):
            pygame.draw.line(surf, straw_hi, (xx,48), (xx+2,50), 1)

        # Red neckerchief, tied to the post/neck
        pygame.draw.polygon(surf, red, [(51,52),(77,52),(72,64),(57,64)])
        pygame.draw.polygon(surf, red_hi, [(68,59),(82,63),(74,74),(65,62)])
        pygame.draw.line(surf, (244,118,82), (54,54), (75,54), 2)

        # Large flat-brim farmer hat; strong silhouette rather than plush ears
        pygame.draw.ellipse(surf, (60,40,24), (23,9,82,19))
        pygame.draw.polygon(surf, leather, [(38,16),(43,2),(85,2),(92,17)])
        pygame.draw.polygon(surf, (78,48,25), [(45,5),(82,5),(89,16),(41,16)])
        pygame.draw.line(surf, metal, (34,15),(94,15),5)
        pygame.draw.line(surf, (248,219,125), (38,14),(91,14),2)
        pygame.draw.rect(surf, red, (53,7,25,6), border_radius=1)

        # Separate straw legs hanging below the shirt
        for cx in (53,75):
            pygame.draw.rect(surf, straw_dark, (cx-6,126,12,22), border_radius=2)
            pygame.draw.rect(surf, straw, (cx-4,128,8,18), border_radius=1)
            for k in range(4):
                pygame.draw.line(surf, straw_hi, (cx-3,132+k*3), (cx-11,134+k*3), 1)
                pygame.draw.line(surf, straw_hi, (cx+3,132+k*3), (cx+11,134+k*3), 1)
        # Little straw shoes/boots
        pygame.draw.ellipse(surf, leather, (43,143,20,7))
        pygame.draw.ellipse(surf, leather, (67,143,20,7))

        return surf

    def draw_realistic_barn():

        w, h = TILE_SIZE*5, TILE_SIZE*4

        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        c_red = (185, 30, 35)

        c_dark_red = (130, 20, 25)

        c_roof = (70, 65, 75)

        c_white = (245, 245, 245)

        c_shadow = (25, 48, 15, 100)

        pygame.draw.ellipse(surf, c_shadow, (15, h-15, w-30, 15))

        body_w = w - 30

        body_h = h - 60

        body_x = 15

        body_y = h - body_h - 8

        pygame.draw.rect(surf, c_red, (body_x, body_y, body_w, body_h), border_radius=5)

        pygame.draw.rect(surf, c_dark_red, (body_x, body_y, body_w, body_h), 2, border_radius=5)

        for x in range(body_x + 20, body_x + body_w - 20, 20):

            pygame.draw.line(surf, c_dark_red, (x, body_y), (x, body_y + body_h), 3)

            pygame.draw.circle(surf, (80, 70, 60), (x, body_y + 25), 2)

            pygame.draw.circle(surf, (80, 70, 60), (x, body_y + body_h - 25), 2)

        door_w, door_h = 52, 58

        door_x = w//2 - door_w//2

        door_y = h - door_h - 8

        pygame.draw.rect(surf, c_white, (door_x, door_y, door_w, door_h), border_radius=4)

        pygame.draw.rect(surf, c_dark_red, (door_x+3, door_y+3, door_w-6, door_h-6))

        pygame.draw.line(surf, c_white, (door_x+6, door_y+6), (door_x+door_w-7, door_y+door_h-7), 4)

        pygame.draw.line(surf, c_white, (door_x+door_w-7, door_y+6), (door_x+6, door_y+door_h-7), 4)

        pygame.draw.circle(surf, (200, 180, 100), (door_x+door_w//4, door_y+door_h//2), 5)

        pygame.draw.circle(surf, (200, 180, 100), (door_x+door_w*3//4, door_y+door_h//2), 5)

        window_positions = [(body_x + 25, body_y + 30), (body_x + body_w - 55, body_y + 30),

                           (body_x + 25, body_y + 80), (body_x + body_w - 55, body_y + 80)]

        for wx, wy in window_positions:

            pygame.draw.rect(surf, c_white, (wx-2, wy-2, 26, 26), border_radius=4)

            pygame.draw.rect(surf, (135, 206, 235), (wx, wy, 22, 22), border_radius=3)

            pygame.draw.line(surf, c_white, (wx+11, wy), (wx+11, wy+22), 3)

            pygame.draw.line(surf, c_white, (wx, wy+11), (wx+22, wy+11), 3)

        roof_h = 55

        roof_y = body_y - roof_h + 10

        roof_center_x = w//2

        roof_radius = body_w // 2 + 10

        points = []

        for angle in range(180, 360, 5):

            rad = math.radians(angle)

            x = roof_center_x + math.cos(rad) * roof_radius

            y = roof_y + roof_h + math.sin(rad) * roof_h

            points.append((x, y))

        points.append((body_x + body_w, roof_y + roof_h))

        points.append((body_x, roof_y + roof_h))

        pygame.draw.polygon(surf, c_roof, points)

        pygame.draw.polygon(surf, (90, 85, 95), points, 3)

        for i in range(1, 4):

            y_offset = i * 12

            points_curve = []

            for angle in range(180, 360, 5):

                rad = math.radians(angle)

                x = roof_center_x + math.cos(rad) * (roof_radius - i*8)

                y = roof_y + roof_h + math.sin(rad) * (roof_h - i*8)

                points_curve.append((x, y))

            if points_curve:

                pygame.draw.lines(surf, (90, 85, 95), False, points_curve, 2)

        vane_x = w//2

        vane_y = roof_y - 8

        pygame.draw.line(surf, (80, 80, 85), (vane_x, vane_y), (vane_x, vane_y-18), 3)

        pygame.draw.line(surf, (80, 80, 85), (vane_x-12, vane_y-10), (vane_x+12, vane_y-10), 2)

        pygame.draw.polygon(surf, (200, 180, 50), [(vane_x, vane_y-22), (vane_x-4, vane_y-14), (vane_x+4, vane_y-14)])

        pygame.draw.circle(surf, (150, 150, 155), (vane_x, vane_y-18), 3)

        return surf

    @staticmethod

    def draw_cozy_house():

        w, h = TILE_SIZE*4, TILE_SIZE*3

        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        pygame.draw.rect(surf, (230,215,190), (20,40,w-40,h-45), border_radius=4)

        pygame.draw.polygon(surf, (50,55,65), [(w//2,5),(10,42),(w-10,42)])

        pygame.draw.rect(surf, (110,75,45), (w//4-12,60,24,24), border_radius=2)

        pygame.draw.rect(surf, (135,210,240), (w//4-10,62,20,20))

        pygame.draw.rect(surf, (110,75,45), (3*w//4-12,60,24,24), border_radius=2)

        pygame.draw.rect(surf, (135,210,240), (3*w//4-10,62,20,20))

        pygame.draw.rect(surf, (135,85,50), (w//2-15,h-45,30,40), border_radius=2)

        pygame.draw.circle(surf, (235,185,40), (w//2+8, h-25),2)

        return surf

    @staticmethod

    def draw_realistic_wheat_seed():

        surf = pygame.Surface((28, 28), pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (210, 185, 120), (6, 10, 16, 12))

        pygame.draw.ellipse(surf, (190, 160, 95), (6, 10, 16, 12), 2)

        pygame.draw.line(surf, (170, 140, 75), (10, 13), (18, 19), 2)

        pygame.draw.line(surf, (170, 140, 75), (10, 19), (18, 13), 1)

        pygame.draw.ellipse(surf, (235, 215, 170), (8, 11, 5, 4))

        pygame.draw.circle(surf, (200, 175, 105), (7, 14), 2)

        pygame.draw.circle(surf, (200, 175, 105), (21, 18), 2)

        for _ in range(8):

            x = random.randint(9, 19)

            y = random.randint(12, 20)

            pygame.draw.circle(surf, (180, 155, 85), (x, y), 1)

        return surf

    @staticmethod

    def draw_realistic_corn_seed():

        surf = pygame.Surface((28, 28), pygame.SRCALPHA)

        points = [(14, 8), (22, 14), (20, 22), (8, 22), (6, 14)]

        pygame.draw.polygon(surf, (255, 210, 100), points)

        pygame.draw.polygon(surf, (230, 180, 70), points, 2)

        pygame.draw.line(surf, (220, 170, 60), (10, 14), (18, 20), 2)

        pygame.draw.line(surf, (220, 170, 60), (18, 14), (10, 20), 1)

        pygame.draw.ellipse(surf, (255, 235, 160), (10, 11, 6, 5))

        pygame.draw.circle(surf, (200, 160, 55), (8, 16), 2)

        for i in range(3):

            pygame.draw.line(surf, (210, 170, 65), (12 + i*3, 12), (12 + i*3, 22), 1)

        return surf

    @staticmethod

    def draw_realistic_harvested_wheat():

        surf = pygame.Surface((36, 36), pygame.SRCALPHA)

        for i in range(6):

            x = 10 + i * 4

            pygame.draw.line(surf, (180, 160, 100), (x, 28), (x, 10), 2)

            for j in range(3):

                pygame.draw.ellipse(surf, (220, 185, 70), (x-3, 6 + j*3, 6, 5))

            pygame.draw.line(surf, (200, 170, 80), (x, 6), (x-4, 2), 1)

            pygame.draw.line(surf, (200, 170, 80), (x, 6), (x+4, 2), 1)

        pygame.draw.ellipse(surf, (150, 100, 60), (8, 24, 20, 6))

        pygame.draw.line(surf, (180, 130, 80), (10, 27), (26, 27), 2)

        pygame.draw.ellipse(surf, (40, 30, 20, 80), (8, 30, 20, 5))

        return surf

    @staticmethod

    def draw_realistic_harvested_corn():

        surf = pygame.Surface((36, 36), pygame.SRCALPHA)

        pygame.draw.rect(surf, (255, 220, 110), (12, 8, 12, 22), border_radius=4)

        pygame.draw.rect(surf, (230, 190, 80), (12, 8, 12, 22), 2, border_radius=4)

        for i in range(4):

            for j in range(5):

                if i % 2 == 0:

                    kx = 14 + i * 2

                    ky = 10 + j * 4

                else:

                    kx = 13 + i * 2

                    ky = 12 + j * 4

                pygame.draw.rect(surf, (255, 200, 80), (kx, ky, 3, 3), border_radius=1)

        for i in range(3):

            pygame.draw.ellipse(surf, (100, 160, 70), (10 + i*3, 4, 6, 10))

        for i in range(5):

            pygame.draw.line(surf, (180, 150, 80), (14 + i*2, 8), (14 + i*2, 2), 1)

            pygame.draw.line(surf, (180, 150, 80), (14 + i*2, 8), (14 + i*2, 2), 1)

        pygame.draw.ellipse(surf, (200, 180, 90), (13, 28, 10, 4))

        return surf

    @staticmethod

    def draw_wheat_plant(growth):

        surf = pygame.Surface((48, 48), pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (20, 40, 15, 70), (14, 39, 20, 6))

        if growth < 0.3:

            pygame.draw.line(surf, (55, 115, 42), (24, 40), (24, 30), 3)

            pygame.draw.polygon(surf, (70, 150, 55), [(24, 32), (18, 24), (22, 26), (24, 30)])

            pygame.draw.polygon(surf, (90, 175, 68), [(24, 32), (30, 25), (25, 27), (24, 30)])

        elif growth < 0.7:

            pygame.draw.line(surf, (48, 105, 38), (24, 40), (24, 20), 4)

            pygame.draw.polygon(surf, (62, 130, 48), [(24, 30), (13, 20), (18, 22), (24, 26)])

            pygame.draw.polygon(surf, (78, 155, 60), [(24, 30), (14, 21), (19, 23), (24, 27)])

            pygame.draw.polygon(surf, (62, 130, 48), [(24, 26), (35, 17), (30, 19), (24, 22)])

            pygame.draw.polygon(surf, (78, 155, 60), [(24, 26), (34, 18), (29, 20), (24, 23)])

        else:

            cx = 24

            # Central stem

            pygame.draw.rect(surf, (210, 160, 65), (cx-1, 6, 2, 36))

            # Scattered small kernel blocks jutting out at varying heights,

            # sides, and angles — sparse and irregular, not neat symmetric rows.

            blocks = [

                (10, -1, 3), (9, 1, 4),

                (14, -2, 4), (13, 2, 3),

                (18, -3, 5), (17, 1, 4),

                (22, -2, 3), (23, 3, 5),

                (26, -4, 4), (25, 2, 3),

                (30, -3, 5), (31, 3, 4),

                (34, -2, 3), (33, 2, 4),

            ]

            colors = [(238, 160, 60), (228, 138, 45), (218, 118, 35)]

            for i, (y, side, length) in enumerate(blocks):

                color = colors[i % len(colors)]

                dark = tuple(max(0, c - 30) for c in color)

                x_dir = 1 if side > 0 else -1

                bx = cx + (2 * x_dir)

                for j in range(length):

                    bw = 3

                    bh = 3

                    px = bx + j * x_dir * bw - (bw if x_dir < 0 else 0)

                    py = y - j  # angles slightly upward as it extends outward

                    c = color if j < length - 1 else dark

                    pygame.draw.rect(surf, c, (px, py, bw, bh))

            # Small tip at the very top

            pygame.draw.rect(surf, (240, 170, 70), (cx-2, 4, 4, 4))

            pygame.draw.rect(surf, (230, 150, 55), (cx-1, 2, 2, 3))

        return surf

    @staticmethod

    def draw_corn_plant(growth):

        surf = pygame.Surface((48, 48), pygame.SRCALPHA)

        pygame.draw.ellipse(surf, (20, 40, 15, 70), (13, 39, 22, 6))

        if growth < 0.3:

            pygame.draw.line(surf, (48, 105, 38), (24, 40), (24, 28), 3)

            pygame.draw.polygon(surf, (62, 130, 48), [(24, 32), (16, 26), (21, 27), (24, 30)])

            pygame.draw.polygon(surf, (80, 155, 62), [(24, 32), (32, 27), (27, 28), (24, 30)])

        elif growth < 0.7:

            pygame.draw.line(surf, (42, 95, 35), (24, 40), (24, 14), 5)

            pygame.draw.polygon(surf, (54, 120, 42), [(24, 30), (9, 24), (16, 26), (24, 27)])

            pygame.draw.polygon(surf, (70, 145, 55), [(24, 30), (10, 25), (17, 27), (24, 28)])

            pygame.draw.polygon(surf, (54, 120, 42), [(24, 24), (39, 18), (32, 20), (24, 21)])

            pygame.draw.polygon(surf, (70, 145, 55), [(24, 24), (38, 19), (31, 21), (24, 22)])

            pygame.draw.polygon(surf, (62, 132, 48), [(24, 18), (18, 10), (22, 13), (24, 16)])

        else:

            pygame.draw.line(surf, (48, 105, 38), (24, 40), (24, 8), 6)

            pygame.draw.polygon(surf, (48, 110, 38), [(24, 30), (7, 24), (15, 26), (24, 27)])

            pygame.draw.polygon(surf, (65, 138, 52), [(24, 30), (8, 25), (16, 27), (24, 28)])

            pygame.draw.polygon(surf, (48, 110, 38), [(24, 22), (42, 15), (34, 18), (24, 19)])

            pygame.draw.polygon(surf, (65, 138, 52), [(24, 22), (41, 16), (33, 19), (24, 20)])

            # Ear of corn with shaded husk and kernel texture

            ear_x, ear_y, ear_w, ear_h = 17, 22, 14, 16

            pygame.draw.rect(surf, (215, 175, 70), (ear_x, ear_y, ear_w, ear_h), border_radius=5)

            pygame.draw.rect(surf, (250, 225, 115), (ear_x+2, ear_y+1, ear_w-5, ear_h-3), border_radius=4)

            for row in range(4):

                for col in range(3):

                    kx = ear_x + 3 + col*3

                    ky = ear_y + 3 + row*3

                    pygame.draw.rect(surf, (255, 205, 85), (kx, ky, 2, 2), border_radius=1)

            # Husk leaves wrapping the ear base

            pygame.draw.polygon(surf, (75, 145, 58), [(ear_x, ear_y+ear_h-2), (ear_x-4, ear_y+ear_h+6), (ear_x+3, ear_y+ear_h-2)])

            pygame.draw.polygon(surf, (60, 128, 48), [(ear_x+ear_w, ear_y+ear_h-2), (ear_x+ear_w+4, ear_y+ear_h+6), (ear_x+ear_w-3, ear_y+ear_h-2)])

            # Tassel at the very top

            tassel_x, tassel_y = 24, 8

            for i in range(5):

                ang = -20 + i*10

                dx = math.sin(math.radians(ang)) * 8

                pygame.draw.line(surf, (200, 175, 90), (tassel_x, tassel_y+6), (tassel_x+dx, tassel_y-4), 1)

            pygame.draw.ellipse(surf, (210, 185, 100), (tassel_x-3, tassel_y+3, 6, 5))

        return surf



    @staticmethod

    def draw_orange_tree(with_fruits=True):

        w, h = 96, 130

        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        # Ground shadow

        pygame.draw.ellipse(surf, (20, 60, 15, 90), (w//2-30, h-14, 60, 16))

        # Trunk with grain

        pygame.draw.rect(surf, (95, 62, 38), (w//2-11, h-62, 22, 62), border_radius=6)

        pygame.draw.rect(surf, (120, 80, 48), (w//2-9, h-60, 12, 58), border_radius=5)

        for gy in range(h-56, h-6, 9):

            pygame.draw.line(surf, (75, 48, 28), (w//2-6, gy), (w//2-6, gy+5), 1)

            pygame.draw.line(surf, (75, 48, 28), (w//2+4, gy+3), (w//2+4, gy+8), 1)

        # Branches tucked under canopy

        branches = [

            (w//2, h-56, w//2-16, h-72),

            (w//2, h-52, w//2+14, h-74),

            (w//2-3, h-58, w//2-20, h-78),

        ]

        for x1, y1, x2, y2 in branches:

            pygame.draw.line(surf, (85, 55, 32), (x1, y1), (x2, y2), 4)

        # Irregular, lumpy canopy silhouette

        cx, cy = w//2, h-94

        lobes = [

            (cx-2, cy+4, 78, 62),

            (cx-24, cy-6, 46, 42),

            (cx+22, cy-2, 44, 40),

            (cx-6, cy-24, 50, 44),

            (cx+14, cy+16, 40, 32),

        ]

        for lx, ly, lw, lh in lobes:

            pygame.draw.ellipse(surf, (14, 78, 18), (lx-lw//2, ly-lh//2+5, lw, lh))

        for lx, ly, lw, lh in lobes:

            pygame.draw.ellipse(surf, (26, 120, 30), (lx-lw//2, ly-lh//2, lw, lh))

        pygame.draw.ellipse(surf, (58, 160, 58), (cx-40, cy-38, 46, 38))

        pygame.draw.ellipse(surf, (100, 200, 92), (cx-32, cy-32, 26, 22))

        # Fruits nestled within the canopy silhouette

        if with_fruits:

            fruit_positions = [

                (-24, -2), (14, -14), (-6, 8),

                (18, 12), (-28, 18), (6, 24),

                (-4, 30), (-16, -18), (14, -28),

                (26, -4)

            ]

            for fx, fy in fruit_positions:

                size = random.randint(8, 11)

                px = cx + fx

                py = cy + fy

                pygame.draw.circle(surf, (235, 125, 30), (px, py), size)

                pygame.draw.circle(surf, (200, 88, 12), (px, py), size-2)

                pygame.draw.circle(surf, (255, 215, 135), (px - size//3, py - size//3), max(2, size//3))

                pygame.draw.line(surf, (60, 95, 35), (px, py - size), (px, py - size + 3), 1)

        return surf

    @staticmethod

    def draw_apple_tree(with_fruits=True):

        w, h = 96, 130

        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        # Ground shadow

        pygame.draw.ellipse(surf, (20, 60, 15, 90), (w//2-30, h-14, 60, 16))

        # Trunk with grain

        pygame.draw.rect(surf, (95, 62, 38), (w//2-11, h-62, 22, 62), border_radius=6)

        pygame.draw.rect(surf, (120, 80, 48), (w//2-9, h-60, 12, 58), border_radius=5)

        for gy in range(h-56, h-6, 9):

            pygame.draw.line(surf, (75, 48, 28), (w//2-6, gy), (w//2-6, gy+5), 1)

            pygame.draw.line(surf, (75, 48, 28), (w//2+4, gy+3), (w//2+4, gy+8), 1)

        # Branches tucked under canopy

        branches = [

            (w//2, h-56, w//2-16, h-72),

            (w//2, h-52, w//2+14, h-74),

            (w//2-3, h-58, w//2-20, h-78),

        ]

        for x1, y1, x2, y2 in branches:

            pygame.draw.line(surf, (85, 55, 32), (x1, y1), (x2, y2), 4)

        # Irregular, lumpy canopy silhouette (several overlapping ellipses,

        # varied sizes/offsets, so it doesn't read as one perfect circle)

        cx, cy = w//2, h-94

        lobes = [

            (cx-2, cy+4, 78, 62),      # main mass

            (cx-24, cy-6, 46, 42),     # left lobe

            (cx+22, cy-2, 44, 40),     # right lobe

            (cx-6, cy-24, 50, 44),     # top lobe

            (cx+14, cy+16, 40, 32),    # bottom-right lobe

        ]

        # Dark shadow base

        for lx, ly, lw, lh in lobes:

            pygame.draw.ellipse(surf, (16, 82, 20), (lx-lw//2, ly-lh//2+5, lw, lh))

        # Mid-tone

        for lx, ly, lw, lh in lobes:

            pygame.draw.ellipse(surf, (28, 122, 32), (lx-lw//2, ly-lh//2, lw, lh))

        # Highlight patch, upper-left, noticeably brighter and larger

        pygame.draw.ellipse(surf, (60, 165, 60), (cx-40, cy-38, 46, 38))

        pygame.draw.ellipse(surf, (105, 205, 95), (cx-32, cy-32, 26, 22))

        # Fruits nestled within the canopy silhouette

        if with_fruits:

            fruit_positions = [

                (-24, -2), (14, -14), (-6, 8),

                (18, 12), (-28, 18), (6, 24),

                (-4, 30), (-16, -18), (14, -28),

                (26, -4)

            ]

            for fx, fy in fruit_positions:

                size = random.randint(8, 10)

                px = cx + fx

                py = cy + fy

                pygame.draw.circle(surf, (200, 30, 30), (px, py), size)

                pygame.draw.circle(surf, (220, 45, 40), (px, py), size-2)

                pygame.draw.circle(surf, (255, 190, 185), (px - size//3, py - size//3), max(2, size//3))

                pygame.draw.line(surf, (60, 95, 35), (px, py - size), (px, py - size + 3), 1)

        return surf



    @staticmethod

    def draw_chicken_coop():

        w, h = TILE_SIZE*3, TILE_SIZE*2

        surf = pygame.Surface((w,h), pygame.SRCALPHA)

        pygame.draw.rect(surf, (160,110,70), (8,20,w-16,h-25), border_radius=3)

        pygame.draw.rect(surf, (120,80,50), (8,20,w-16,h-25),2)

        roof_pts = [(w//2,2),(0,22),(w,22)]

        pygame.draw.polygon(surf, (90,90,100), roof_pts)

        pygame.draw.polygon(surf, (130,130,140), roof_pts,2)

        for i in range(3):

            bx = 12+i*28

            pygame.draw.rect(surf, (180,130,90), (bx, h-28,24,20), border_radius=2)

            pygame.draw.rect(surf, (100,70,40), (bx+2, h-26,20,16))

            for s in range(4):

                pygame.draw.line(surf, (220,190,120), (bx+4+s*4, h-20), (bx+8+s*2, h-12),1)

        ramp_pts = [(w-20, h-15), (w-5, h-5), (w-20, h-5)]

        pygame.draw.polygon(surf, (140,100,60), ramp_pts)

        for rung in range(3):

            pygame.draw.line(surf, (90,60,30), (w-18, h-12-rung*3), (w-8, h-5-rung*3),1)

        pygame.draw.rect(surf, (80,55,35), (w//2-8, h-22,16,14), border_radius=1)

        pygame.draw.circle(surf, (255,200,100), (w//2, h-16),2)

        run_w, run_h = 48,32

        run_x, run_y = w-10, h-run_h-5

        pygame.draw.rect(surf, (200,200,210,100), (run_x, run_y, run_w, run_h),1)

        for i in range(0, run_w, 6):

            pygame.draw.line(surf, (180,180,190,80), (run_x+i, run_y), (run_x+i, run_y+run_h),1)

        for i in range(0, run_h, 6):

            pygame.draw.line(surf, (180,180,190,80), (run_x, run_y+i), (run_x+run_w, run_y+i),1)

        return surf

    @staticmethod

    def create_road_texture():

        surf = pygame.Surface((TILE_SIZE, TILE_SIZE))

        surf.fill((60, 60, 65))

        for _ in range(30):

            x = random.randint(0, TILE_SIZE-1)

            y = random.randint(0, TILE_SIZE-1)

            shade = random.randint(-8, 8)

            pygame.draw.circle(surf, (60+shade, 60+shade, 65+shade), (x, y), 1)

        pygame.draw.rect(surf, (230, 200, 60), (TILE_SIZE//2-3, 6, 6, TILE_SIZE-12), border_radius=2)

        return surf

    @staticmethod

    def draw_traffic_light(state="red"):

        surf = pygame.Surface((TILE_SIZE, TILE_SIZE*2), pygame.SRCALPHA)

        pole_x = TILE_SIZE//2 - 3

        pygame.draw.rect(surf, (50, 50, 55), (pole_x, 30, 6, TILE_SIZE*2-35), border_radius=2)

        pygame.draw.ellipse(surf, (20,20,20,90), (pole_x-8, TILE_SIZE*2-10, 22, 8))

        box = pygame.Rect(TILE_SIZE//2-14, 4, 28, 44)

        pygame.draw.rect(surf, (30, 30, 35), box, border_radius=6)

        pygame.draw.rect(surf, (10, 10, 15), box, 2, border_radius=6)

        red_on = state == "red"

        green_on = state == "green"

        pygame.draw.circle(surf, (255,60,50) if red_on else (80,20,20), (TILE_SIZE//2, 16), 8)

        pygame.draw.circle(surf, (60,220,80) if green_on else (20,70,30), (TILE_SIZE//2, 36), 8)

        if red_on:

            pygame.draw.circle(surf, (255,150,140), (TILE_SIZE//2-3, 13), 3)

        if green_on:

            pygame.draw.circle(surf, (170,255,180), (TILE_SIZE//2-3, 33), 3)

        return surf



# ==========================================
# ENHANCED FARM ART HELPERS
# ==========================================
def _enhanced_crop_stage(kind, stage):
    surf=pygame.Surface((48,48),pygame.SRCALPHA)
    pygame.draw.ellipse(surf,(35,25,15,70),(8,39,32,7))
    if stage==0:
        pygame.draw.line(surf,(55,115,42),(24,38),(24,30),2); pygame.draw.ellipse(surf,(90,145,55),(18,29,12,9))
        pygame.draw.polygon(surf,(100,180,70),[(24,32),(16,28),(22,29)]); pygame.draw.polygon(surf,(110,190,80),[(24,32),(32,28),(26,29)])
    elif stage==1:
        pygame.draw.line(surf,(48,108,38),(24,40),(24,23),4)
        for pts in [((24,32),(11,25),(18,28)),((24,29),(37,22),(31,25)),((24,25),(16,18),(21,21))]: pygame.draw.polygon(surf,(65,145,52),pts)
    elif stage==2:
        pygame.draw.line(surf,(45,105,38),(24,41),(24,12),5)
        for pts in [((24,32),(7,24),(16,27)),((24,28),(42,20),(33,23)),((24,22),(10,14),(18,18)),((24,18),(40,11),(31,15))]: pygame.draw.polygon(surf,(58,135,48),pts)
        if kind=='corn': pygame.draw.ellipse(surf,(230,190,75),(18,23,12,15))
    else:
        pygame.draw.line(surf,(55,112,40),(24,41),(24,7),6)
        for pts in [((24,31),(5,23),(15,27)),((24,27),(43,19),(33,22)),((24,22),(8,14),(17,18)),((24,18),(41,10),(31,14))]: pygame.draw.polygon(surf,(60,140,50),pts)
        if kind=='corn':
            pygame.draw.ellipse(surf,(205,160,55),(17,20,14,18)); pygame.draw.ellipse(surf,(250,215,95),(19,22,10,14))
            for yy in range(24,35,3):
                for xx in range(21,29,3): pygame.draw.circle(surf,(255,205,75),(xx,yy),1)
            pygame.draw.polygon(surf,(72,142,52),[(18,33),(12,40),(22,35)]); pygame.draw.polygon(surf,(58,126,45),[(30,33),(36,40),(26,35)])
        else:
            for yy,xx in [(7,18),(12,25),(17,16),(22,28),(27,20)]: pygame.draw.ellipse(surf,(225,182,72),(xx,yy,7,11)); pygame.draw.ellipse(surf,(244,203,92),(xx+1,yy+1,4,7))
    return surf

def make_crop_icon(kind, size=64):
    surf=pygame.Surface((size,size),pygame.SRCALPHA);cx=size//2;cy=size//2
    palettes={"carrot":((245,123,35),(75,145,60)),"potato":((176,130,72),(72,135,62)),"cabbage":((75,155,75),(42,112,58)),"tomato":((215,55,45),(55,135,55)),"onion":((205,170,105),(55,130,55)),"chilli":((220,55,38),(50,125,55))}
    main,leaf=palettes[kind];pygame.draw.ellipse(surf,(30,35,25,70),(8,size-15,size-16,9))
    if kind=="carrot":
        for ox,oy in [(-13,-18),(0,-21),(11,-17)]: pygame.draw.ellipse(surf,leaf,(cx+ox-3,cy+oy,7,18))
        pygame.draw.polygon(surf,main,[(cx-11,cy-5),(cx+11,cy-5),(cx+2,cy+23),(cx-5,cy+23)])
    elif kind=="potato":
        pygame.draw.ellipse(surf,main,(cx-18,cy-10,36,27))
        for px,py in ((cx+8,cy),(cx-7,cy+7),(cx+3,cy+10)): pygame.draw.circle(surf,(125,91,52),(px,py),2)
        pygame.draw.ellipse(surf,leaf,(cx-8,cy-20,7,14))
    elif kind=="cabbage":
        for ox,oy,r in ((-10,0,15),(8,0,16),(0,-8,15),(0,8,14)): pygame.draw.circle(surf,main,(cx+ox,cy+oy),r)
        pygame.draw.arc(surf,(145,205,125),(cx-14,cy-12,28,25),0,math.pi,2)
    elif kind=="tomato":
        pygame.draw.circle(surf,main,(cx,cy+3),17);pygame.draw.circle(surf,(245,100,80),(cx-5,cy-2),6);pygame.draw.polygon(surf,leaf,[(cx,cy-11),(cx-11,cy-17),(cx-4,cy-6),(cx+8,cy-17),(cx+5,cy-5)])
    elif kind=="onion":
        pygame.draw.ellipse(surf,main,(cx-15,cy-5,30,25));pygame.draw.line(surf,(125,95,55),(cx,cy-3),(cx,cy+17),2);pygame.draw.ellipse(surf,leaf,(cx-10,cy-20,8,18));pygame.draw.ellipse(surf,leaf,(cx+2,cy-21,8,19))
    else:
        pygame.draw.ellipse(surf,main,(cx-8,cy-5,17,31));pygame.draw.polygon(surf,leaf,[(cx,cy-8),(cx-9,cy-18),(cx-3,cy-7),(cx+9,cy-17),(cx+5,cy-5)])
    return surf

def make_crop_stage(kind, stage, size=64):
    surf=pygame.Surface((size,size),pygame.SRCALPHA);cx=size//2;ground=size-8;colors={"carrot":(235,110,28),"potato":(169,123,67),"cabbage":(65,145,67),"tomato":(205,48,40),"onion":(193,157,94),"chilli":(214,48,35)};c=colors[kind];leaf=(55,135,55)
    pygame.draw.ellipse(surf,(25,50,20,80),(7,ground-4,size-14,8))
    if stage==0:
        pygame.draw.ellipse(surf,leaf,(cx-5,ground-16,5,13));pygame.draw.ellipse(surf,leaf,(cx,ground-18,5,15))
    elif stage==1:
        for ox in (-7,5): pygame.draw.ellipse(surf,leaf,(cx+ox,ground-27,9,22))
    elif stage==2:
        for ox in (-13,0,12): pygame.draw.ellipse(surf,leaf,(cx+ox,ground-38,12,31))
        pygame.draw.ellipse(surf,c,(cx-8,ground-10,16,10))
    else:
        for ox,oy in ((-13,0),(0,-8),(12,0)): pygame.draw.ellipse(surf,leaf,(cx+ox-8,ground-47+oy,16,38))
        pygame.draw.ellipse(surf,c,(cx-13,ground-19,26,18))
        if kind=="tomato":
            for ox in (-9,7): pygame.draw.circle(surf,c,(cx+ox,ground-29),7)
        elif kind=="chilli":
            for ox in (-8,6): pygame.draw.ellipse(surf,c,(cx+ox,ground-30,8,22))
    return surf

def make_enhanced_seed(kind):
    """Draw a distinct, non-emoji seed packet/seed pile icon for every crop."""
    surf=pygame.Surface((32,32),pygame.SRCALPHA);pygame.draw.ellipse(surf,(35,25,15,55),(5,22,22,6))
    palettes={"wheat":((218,190,120),(174,140,72)),"corn":((250,205,90),(205,155,50)),"carrot":((242,125,35),(176,82,22)),"potato":((178,132,73),(126,90,48)),"cabbage":((76,155,78),(45,105,48)),"tomato":((215,58,45),(145,38,31)),"onion":((208,174,108),(145,110,63)),"chilli":((222,58,38),(150,35,29))}
    main,dark=palettes.get(kind,palettes["wheat"])
    if kind=="wheat":
        pygame.draw.ellipse(surf,main,(7,9,18,14))
        for i in range(4): pygame.draw.line(surf,dark,(10+i*3,12),(20,20-i),1)
        pygame.draw.ellipse(surf,(245,225,165),(9,10,6,4))
    elif kind=="corn":
        pts=[(16,6),(25,12),(24,23),(8,24),(6,13)];pygame.draw.polygon(surf,main,pts);pygame.draw.polygon(surf,dark,pts,2)
        for x in range(11,23,4): pygame.draw.line(surf,dark,(x,11),(x,21),1)
    elif kind in ("carrot","chilli"):
        pygame.draw.ellipse(surf,main,(7,10,18,14));pygame.draw.polygon(surf,dark,[(11,11),(21,11),(16,23)])
    elif kind=="potato":
        pygame.draw.ellipse(surf,main,(6,9,20,16));
        for x,y in ((11,14),(19,12),(16,20)): pygame.draw.circle(surf,dark,(x,y),2)
    elif kind=="cabbage":
        for ox,oy,r in ((-6,0,8),(6,0,8),(0,-5,8),(0,5,7)): pygame.draw.circle(surf,main,(16+ox,17+oy),r)
    elif kind=="tomato":
        pygame.draw.circle(surf,main,(16,17),10);pygame.draw.circle(surf,(245,105,80),(13,14),3);pygame.draw.polygon(surf,dark,[(16,9),(11,6),(14,12),(21,7),(19,13)])
    else:
        pygame.draw.ellipse(surf,main,(7,10,18,16));pygame.draw.line(surf,dark,(16,11),(16,23),2)
    return surf

def make_bhutanese_house():
    """Detailed Bhutanese farmhouse facade inspired by the user's reference image.
    Two storeys, broad layered roof, timber frame, carved upper balcony/windows,
    white/earth plaster, wooden shutters, central door, raised side porch and stairs.
    Kept at the existing 4x3 tile footprint so world placement/collision is unchanged.
    """
    w, h = TILE_SIZE * 4, TILE_SIZE * 3
    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    # ------------------------------------------------------------------
    # Palette: warm earth, aged timber and traditional painted details.
    # ------------------------------------------------------------------
    shadow = (20, 24, 19, 105)
    earth = (183, 148, 104)
    earth_dark = (143, 109, 76)
    plaster = (231, 224, 201)
    plaster_warm = (218, 205, 174)
    timber_dark = (55, 39, 30)
    timber = (91, 58, 39)
    timber_mid = (123, 76, 47)
    timber_light = (160, 103, 59)
    red = (126, 43, 38)
    red2 = (158, 56, 43)
    gold = (205, 160, 65)
    green = (49, 82, 62)
    blue = (54, 71, 70)
    roof_dark = (38, 34, 32)
    roof_mid = (66, 47, 42)
    roof_edge = (103, 69, 53)

    # Ground contact shadow.
    pygame.draw.ellipse(surf, shadow, (3, h - 16, w - 6, 13))

    # ------------------------------------------------------------------
    # Main building: slightly irregular traditional plaster/earth body.
    # ------------------------------------------------------------------
    body = [(31, 42), (w - 20, 42), (w - 20, 132), (31, 132)]
    pygame.draw.polygon(surf, earth_dark, body)
    pygame.draw.polygon(surf, earth, [(35, 45), (w - 24, 45), (w - 24, 128), (35, 128)])

    # Stone/plaster foundation strip.
    pygame.draw.rect(surf, (119, 94, 70), (31, 124, w - 51, 9))
    for x in range(35, w - 22, 14):
        pygame.draw.line(surf, (155, 126, 91), (x, 125), (x + 8, 131), 2)

    # Upper-storey plaster panels.
    upper = pygame.Rect(36, 47, w - 56, 42)
    pygame.draw.rect(surf, plaster, upper)
    pygame.draw.rect(surf, plaster_warm, (upper.x, upper.bottom - 4, upper.w, 4))

    # Lower storey warm earth plaster.
    lower = pygame.Rect(36, 90, w - 56, 34)
    pygame.draw.rect(surf, (205, 180, 137), lower)
    pygame.draw.rect(surf, (224, 211, 184), (lower.x, lower.y, lower.w, 17))

    # Hand-plastered irregular patches around the facade.
    patches = [
        (39, 48, 11, 9), (76, 49, 8, 6), (124, 48, 13, 8),
        (164, 49, 9, 11), (40, 91, 13, 8), (77, 92, 9, 5),
        (132, 92, 11, 7), (169, 91, 8, 9)
    ]
    for x, y, ww, hh in patches:
        pygame.draw.rect(surf, (238, 231, 209), (x, y, ww, hh))

    # ------------------------------------------------------------------
    # Heavy timber frame.
    # ------------------------------------------------------------------
    pygame.draw.rect(surf, timber_dark, (31, 84, w - 51, 7))
    pygame.draw.rect(surf, timber_dark, (31, 125, w - 51, 7))
    for x in (35, 83, 130, 176):
        pygame.draw.rect(surf, timber_dark, (x, 43, 7, 89))
        pygame.draw.rect(surf, timber_mid, (x + 2, 46, 2, 83))

    # Decorative diagonal braces at upper corners.
    pygame.draw.polygon(surf, timber, [(37, 46), (44, 46), (78, 82), (70, 82)])
    pygame.draw.polygon(surf, timber, [(w - 29, 46), (w - 22, 46), (w - 58, 82), (w - 66, 82)])

    # ------------------------------------------------------------------
    # Upper traditional windows / carved panels.
    # ------------------------------------------------------------------
    def carved_window(x, y, ww, hh, style=0):
        pygame.draw.rect(surf, timber_dark, (x - 3, y - 3, ww + 6, hh + 6))
        pygame.draw.rect(surf, timber_mid, (x, y, ww, hh))
        if style == 0:
            pygame.draw.rect(surf, (218, 211, 188), (x + 5, y + 4, ww - 10, hh - 8))
            pygame.draw.rect(surf, blue, (x + 8, y + 7, ww - 16, hh - 14))
            pygame.draw.line(surf, (164, 174, 153), (x + 10, y + 9), (x + ww - 10, y + hh - 9), 2)
            pygame.draw.line(surf, (110, 129, 118), (x + ww - 11, y + 9), (x + 10, y + hh - 9), 1)
        else:
            pygame.draw.rect(surf, red, (x + 5, y + 4, ww - 10, hh - 8))
            # Repeated arched carved motifs.
            step = max(9, ww // 3)
            for cx in range(x + 9, x + ww - 5, step):
                pygame.draw.arc(surf, gold, (cx - 4, y + 7, 9, 15), 0, 3.14159, 1)
                pygame.draw.line(surf, gold, (cx, y + 7), (cx, y + hh - 6), 1)
            pygame.draw.line(surf, timber_dark, (x + 5, y + hh - 6), (x + ww - 5, y + hh - 6), 2)
        # Thick upper/lower lintels.
        pygame.draw.rect(surf, timber_dark, (x - 3, y - 3, ww + 6, 4))
        pygame.draw.rect(surf, timber_dark, (x - 3, y + hh - 1, ww + 6, 4))

    carved_window(43, 51, 35, 29, 0)
    carved_window(88, 51, 35, 29, 1)
    carved_window(133, 51, 38, 29, 0)

    # Upper balcony railing, with carved posts.
    pygame.draw.rect(surf, timber_dark, (30, 38, w - 49, 7))
    for x in range(36, w - 20, 9):
        pygame.draw.rect(surf, timber_mid, (x, 31, 5, 12))
        pygame.draw.polygon(surf, timber_light, [(x + 2, 31), (x - 1, 36), (x + 5, 36)])
        pygame.draw.rect(surf, timber_dark, (x + 1, 40, 3, 4))
    pygame.draw.rect(surf, timber_dark, (29, 43, w - 47, 4))

    # Traditional painted frieze under the roof.
    pygame.draw.rect(surf, timber_dark, (24, 24, w - 34, 15))
    for x in range(31, w - 15, 13):
        pygame.draw.polygon(surf, red, [(x, 36), (x + 6, 26), (x + 12, 36)])
        pygame.draw.polygon(surf, gold, [(x + 3, 34), (x + 6, 28), (x + 9, 34)])
        pygame.draw.rect(surf, green, (x + 4, 26, 4, 3))

    # ------------------------------------------------------------------
    # Lower wooden door and shutters.
    # ------------------------------------------------------------------
    def wooden_shutter(x, y, ww, hh):
        pygame.draw.rect(surf, timber_dark, (x - 3, y - 3, ww + 6, hh + 6))
        pygame.draw.rect(surf, (151, 95, 55), (x, y, ww, hh))
        pygame.draw.rect(surf, (112, 68, 46), (x + 3, y + 3, ww - 6, hh - 6), 1)
        for yy in range(y + 5, y + hh - 2, 6):
            pygame.draw.line(surf, timber_dark, (x + 3, yy), (x + ww - 3, yy), 2)
        pygame.draw.line(surf, timber_light, (x + 4, y + 2), (x + ww - 4, y + 2), 1)

    wooden_shutter(43, 97, 39, 25)
    wooden_shutter(138, 97, 35, 25)

    door = pygame.Rect(96, 94, 29, 35)
    pygame.draw.rect(surf, timber_dark, (door.x - 4, door.y - 4, door.w + 8, door.h + 7))
    pygame.draw.rect(surf, (106, 65, 43), door)
    pygame.draw.rect(surf, (73, 48, 35), door, 2)
    for yy in (100, 109, 118):
        pygame.draw.line(surf, timber_light, (door.x + 4, yy), (door.right - 4, yy), 2)
    pygame.draw.line(surf, gold, (door.x + 6, door.y + 4), (door.x + 6, door.bottom - 4), 1)
    pygame.draw.circle(surf, gold, (door.right - 6, door.y + 18), 2)

    # Door lintel and tiny carved motif.
    pygame.draw.rect(surf, timber_dark, (door.x - 6, door.y - 7, door.w + 12, 5))
    pygame.draw.polygon(surf, red, [(door.centerx, door.y - 6), (door.centerx - 6, door.y - 2), (door.centerx + 6, door.y - 2)])

    # ------------------------------------------------------------------
    # Raised side porch and stair, matching the reference.
    # ------------------------------------------------------------------
    pygame.draw.polygon(surf, timber_dark, [(7, 58), (43, 47), (43, 106), (7, 106)])
    pygame.draw.polygon(surf, (111, 72, 48), [(11, 61), (39, 53), (39, 102), (11, 102)])
    # Vertical porch slats.
    for x in range(14, 40, 7):
        pygame.draw.line(surf, timber_dark, (x, 61), (x, 100), 2)
    pygame.draw.rect(surf, timber_dark, (8, 56, 35, 5))
    pygame.draw.line(surf, timber_light, (11, 62), (39, 54), 2)
    # Small porch roof.
    pygame.draw.polygon(surf, roof_dark, [(3, 57), (34, 42), (49, 50), (42, 59)])
    pygame.draw.line(surf, roof_edge, (5, 56), (43, 52), 3)

    # Staircase with individual treads.
    pygame.draw.polygon(surf, (91, 61, 43), [(18, 103), (35, 103), (27, 133), (8, 133)])
    for i in range(6):
        t = i / 6.0
        yy = int(106 + i * 4.5)
        lx = int(17 - t * 8)
        rx = int(34 - t * 7)
        pygame.draw.line(surf, timber_dark, (lx, yy), (rx, yy), 3)
    pygame.draw.line(surf, timber_dark, (18, 103), (8, 133), 3)
    pygame.draw.line(surf, timber_dark, (35, 103), (27, 133), 3)

    # ------------------------------------------------------------------
    # Main roof: large, layered and strongly overhanging like the reference.
    # ------------------------------------------------------------------
    # Deep dark underside.
    roof_under = [(w // 2, 1), (12, 22), (5, 31), (5, 36), (w - 6, 36), (w - 13, 29)]
    pygame.draw.polygon(surf, roof_dark, roof_under)
    # Main roof plane.
    roof_main = [(w // 2, 3), (17, 23), (w - 17, 23)]
    pygame.draw.polygon(surf, roof_mid, roof_main)
    # Multiple horizontal roof edges.
    pygame.draw.line(surf, (129, 88, 65), (15, 24), (w - 15, 24), 3)
    pygame.draw.line(surf, (44, 38, 35), (8, 30), (w - 8, 30), 4)
    pygame.draw.line(surf, roof_edge, (7, 34), (w - 7, 34), 3)
    pygame.draw.line(surf, (30, 29, 27), (9, 38), (w - 9, 38), 2)
    # Roof board/shingle rays.
    for x in range(18, w - 17, 9):
        pygame.draw.line(surf, (48, 40, 37), (w // 2, 7), (x, 28), 1)
    # Eave teeth / fascia detail.
    for x in range(9, w - 8, 8):
        pygame.draw.line(surf, (29, 28, 26), (x, 31), (x + 4, 38), 2)
    # Golden edge accents.
    pygame.draw.line(surf, gold, (18, 26), (w - 18, 26), 1)

    # Heavy corner posts sit in front of facade/roof edge.
    for x in (31, w - 20):
        pygame.draw.rect(surf, timber_dark, (x, 39, 8, 94))
        pygame.draw.rect(surf, timber_mid, (x + 2, 42, 2, 87))
        pygame.draw.rect(surf, timber_dark, (x - 4, 37, 16, 5))

    # Small prayer/pennant detail.
    pygame.draw.line(surf, timber_dark, (w - 18, 5), (w - 18, 19), 1)
    pygame.draw.polygon(surf, red, [(w - 18, 6), (w - 5, 9), (w - 18, 13)])

    # A few subtle wall highlights make the facade read better in-game.
    pygame.draw.line(surf, (250, 244, 224), (40, 48), (78, 48), 1)
    pygame.draw.line(surf, (246, 238, 214), (137, 48), (170, 48), 1)

    return surf

def make_seed_shop_texture():
    w,h=110,105; surf=pygame.Surface((w,h),pygame.SRCALPHA); pygame.draw.ellipse(surf,(20,35,15,80),(8,h-13,w-16,11)); pygame.draw.rect(surf,(205,173,120),(10,30,w-20,h-40),border_radius=4); pygame.draw.rect(surf,(90,60,40),(10,30,w-20,h-40),3,border_radius=4); pygame.draw.polygon(surf,(135,46,40),[(5,32),(w//2,5),(w-5,32)]); pygame.draw.polygon(surf,(225,180,70),[(10,29),(w//2,9),(w-10,29)],2); pygame.draw.rect(surf,(90,60,40),(40,57,30,33),border_radius=2)
    for x,col in [(18,(220,190,110)),(42,(220,190,110)),(66,(240,205,100))]: pygame.draw.rect(surf,col,(x,39,18,12),border_radius=2)
    f=pygame.font.Font(None,18); label=f.render('SEEDS',True,(255,245,220)); surf.blit(label,(w//2-label.get_width()//2,18)); return surf

def make_egg_texture():
    surf=pygame.Surface((24,24),pygame.SRCALPHA); pygame.draw.ellipse(surf,(30,30,25,55),(3,16,18,5)); pygame.draw.ellipse(surf,(248,246,235),(5,4,14,17)); pygame.draw.ellipse(surf,(255,255,250),(7,5,7,8)); pygame.draw.ellipse(surf,(205,205,195),(5,4,14,17),1); return surf

def make_item_icon(item):
    """Clean high-contrast 40x40 barn/inventory icons.
    These are vector-drawn so they never depend on emoji fonts or external assets.
    """
    s = pygame.Surface((40, 40), pygame.SRCALPHA)
    # soft ground/shadow
    pygame.draw.ellipse(s, (0, 0, 0, 55), (5, 31, 30, 7))
    if item == "wheat":
        # wheat bundle
        stem = (80, 125, 48); grain = (224, 181, 63); dark = (145, 103, 34)
        for x in (15, 20, 25):
            pygame.draw.line(s, stem, (20, 32), (x, 10), 2)
        for x, y in ((13,12),(17,9),(21,7),(24,10),(27,13),(15,17),(20,14),(25,17)):
            pygame.draw.ellipse(s, grain, (x-2, y-2, 5, 7))
        pygame.draw.line(s, dark, (11, 31), (29, 31), 3)
    elif item == "corn":
        # golden corn cob with husk
        pygame.draw.polygon(s, (69, 139, 61), [(9,31),(14,12),(20,7),(27,12),(30,31)])
        pygame.draw.ellipse(s, (246, 194, 52), (13, 8, 15, 25))
        for yy in range(12, 30, 5):
            for xx in (16,21,25):
                pygame.draw.ellipse(s, (255, 222, 91), (xx, yy, 4, 4))
        pygame.draw.line(s, (49, 111, 48), (12, 31), (9, 24), 3)
        pygame.draw.line(s, (49, 111, 48), (28, 31), (33, 23), 3)
    elif item == "orange":
        # orange fruit with leaf
        pygame.draw.ellipse(s, (225, 119, 30), (8, 9, 25, 25))
        pygame.draw.ellipse(s, (250, 151, 43), (11, 11, 19, 19))
        pygame.draw.ellipse(s, (255, 181, 73), (13, 12, 7, 7))
        pygame.draw.polygon(s, (54, 137, 60), [(23,10),(30,5),(32,10),(26,13)])
        pygame.draw.line(s, (92, 61, 34), (22, 8), (22, 5), 2)
    elif item == "apple":
        # apple with leaf and stem
        pygame.draw.ellipse(s, (196, 48, 42), (7, 10, 15, 22))
        pygame.draw.ellipse(s, (218, 57, 48), (18, 10, 15, 22))
        pygame.draw.ellipse(s, (245, 104, 85), (11, 12, 7, 7))
        pygame.draw.line(s, (83, 54, 31), (20, 11), (22, 5), 2)
        pygame.draw.polygon(s, (55, 137, 62), [(22,8),(31,5),(28,11),(23,12)])
    elif item == "milk":
        # milk bottle/carton
        pygame.draw.polygon(s, (235, 240, 235), [(12,10),(28,10),(30,32),(10,32)])
        pygame.draw.rect(s, (220, 226, 222), (14, 7, 12, 5), border_radius=2)
        pygame.draw.rect(s, (88, 154, 197), (11, 18, 19, 7), border_radius=2)
        pygame.draw.line(s, (255,255,255), (15,20), (27,20), 2)
        pygame.draw.rect(s, (171, 204, 218), (13, 27, 17, 3), border_radius=1)
    elif item == "egg":
        # warm white egg with highlight
        pygame.draw.ellipse(s, (205, 193, 166), (8, 30, 25, 6))
        pygame.draw.ellipse(s, (241, 238, 224), (10, 7, 20, 25))
        pygame.draw.ellipse(s, (255, 253, 244), (13, 9, 10, 11))
        pygame.draw.ellipse(s, (190, 181, 161), (10, 7, 20, 25), 1)
    elif item in ("carrot","potato","cabbage","tomato","onion","chilli"):
        icon=pygame.transform.smoothscale(make_crop_icon(item), (34,34))
        s.blit(icon,(3,3))
    else:
        pygame.draw.circle(s, (170,170,170), (20,20), 14)
    return s

BARN_ITEM_ICONS = {
    "wheat": make_item_icon("wheat"), "corn": make_item_icon("corn"),
    "orange": make_item_icon("orange"), "apple": make_item_icon("apple"),
    "milk": make_item_icon("milk"), "egg": make_item_icon("egg"),
}
for _new_crop in ("carrot","potato","cabbage","tomato","onion","chilli"):
    BARN_ITEM_ICONS[_new_crop]=make_item_icon(_new_crop)


# Pre‑generate fixed textures

TEX_WHEAT_FIELD = ArtEngine.create_golden_wheat(TILE_SIZE)

TEX_SOIL = ArtEngine.create_soil_texture(TILE_SIZE)

TEX_BARN = ArtEngine.draw_realistic_barn()

# ============================================================
# CUSTOM BHUTANESE FARMHOUSE
# ============================================================
# Loads your own house image from disk. Place bhutanese_house.png
# in the same folder as this script (or in an assets/ subfolder).
# Falls back to the procedural drawing if the file is missing.

def load_custom_bhutanese_house():
    candidates = [
        "bhutanese_house.png",
        os.path.join("assets", "bhutanese_house.png"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "bhutanese_house.png"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "bhutanese_house.png"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                image = pygame.image.load(path).convert_alpha()
                print(f"[HOUSE] Loaded custom house from: {path}")
                return image
            except Exception as exc:
                print(f"[HOUSE] Failed to load {path}: {exc}")
    print("[HOUSE] bhutanese_house.png not found — using procedural house")
    return make_bhutanese_house()

TEX_HOUSE = load_custom_bhutanese_house()

TEX_VENDING_MACHINE = ArtEngine.draw_tall_vending_machine()

TEX_TRUCK = pygame.transform.flip(ArtEngine.draw_new_premium_truck(), True, False)

TEX_ORANGE_TREE = ArtEngine.draw_orange_tree(True)

TEX_APPLE_TREE = ArtEngine.draw_apple_tree(True)

TEX_ORANGE_TREE_NO_FRUITS = ArtEngine.draw_orange_tree(False)

TEX_APPLE_TREE_NO_FRUITS = ArtEngine.draw_apple_tree(False)

TEX_FENCE = ArtEngine.draw_beautiful_fence()

TEX_FENCE_POST_ONLY = ArtEngine.draw_fence_post_texture()

TEX_FENCE_RAIL_H = ArtEngine.draw_fence_rail_segment(horizontal=True)

TEX_FENCE_RAIL_V = ArtEngine.draw_fence_rail_segment(horizontal=False)

TEX_GATE_CLOSED = ArtEngine.draw_gate_texture(open=False)

TEX_GATE_OPEN = ArtEngine.draw_gate_texture(open=True)

TEX_GATE_CLOSED_TILE = ArtEngine.draw_gate_closed_tile()

TEX_GATE_OPEN_TILE = ArtEngine.draw_gate_open_tile()

TEX_FENCE_POST = ArtEngine.draw_cattle_fence_post()
TEX_LOCKED_ANIMAL_FENCE = ArtEngine.draw_locked_animal_fence()
TEX_LOCKED_ANIMAL_GATE = ArtEngine.draw_locked_animal_gate()

TEX_CHICKEN_COOP = ArtEngine.draw_chicken_coop()

TEX_ROAD = ArtEngine.create_road_texture()

TEX_LIGHT_RED = ArtEngine.draw_traffic_light("red")

TEX_LIGHT_GREEN = ArtEngine.draw_traffic_light("green")

TEX_GRASS = ArtEngine.create_grass_seasonal("spring")


# Seed textures for toolbar

TEX_WHEAT_SEED=make_enhanced_seed("wheat")
TEX_CORN_SEED=make_enhanced_seed("corn")
NEW_SEED_KINDS=("carrot","potato","cabbage","tomato","onion","chilli")
TEX_NEW_SEEDS={k:make_enhanced_seed(k) for k in NEW_SEED_KINDS}
TEX_CROP_ICONS={k:make_crop_icon(k) for k in NEW_SEED_KINDS}
TEX_HARVESTED_WHEAT=ArtEngine.draw_realistic_harvested_wheat()
TEX_HARVESTED_CORN=ArtEngine.draw_realistic_harvested_corn()
TEX_SEED_SHOP=make_seed_shop_texture();TEX_EGG=make_egg_texture()
CROP_PLANT_TEXTURES={"wheat":{"seedling":_enhanced_crop_stage("wheat",0),"small":_enhanced_crop_stage("wheat",1),"growing":_enhanced_crop_stage("wheat",2),"mature":_enhanced_crop_stage("wheat",3)},"corn":{"seedling":_enhanced_crop_stage("corn",0),"small":_enhanced_crop_stage("corn",1),"growing":_enhanced_crop_stage("corn",2),"mature":_enhanced_crop_stage("corn",3)}}
for _k in NEW_SEED_KINDS:CROP_PLANT_TEXTURES[_k]={"seedling":make_crop_stage(_k,0),"small":make_crop_stage(_k,1),"growing":make_crop_stage(_k,2),"mature":make_crop_stage(_k,3)}

# ==========================================

# INVENTORY SYSTEM

# ==========================================

class Inventory:

    def __init__(self):

        self.items = {"wheat_seed":20,"corn_seed":10,"carrot_seed":0,"potato_seed":0,"cabbage_seed":0,"tomato_seed":0,"onion_seed":0,"chilli_seed":0,"wheat":0,"corn":0,"carrot":0,"potato":0,"cabbage":0,"tomato":0,"onion":0,"chilli":0,"orange":0,"apple":0,"milk":0,"egg":0}

        self.selected_slot = 0

        self.toolbar = ["wheat_seed", "corn_seed", None, None, None, None, None, None]

    def add(self,item,amt=1):

        if item not in self.items:self.items[item]=0
        self.items[item]+=max(0,int(amt)); return True

    def remove(self,item,amt=1):

        if self.items.get(item, 0) >= amt:

            self.items[item] -= amt

            return True

        return False

    def get_selected_item(self):

        if self.selected_slot < len(self.toolbar):

            return self.toolbar[self.selected_slot]

        return None

# ==========================================


# =============================================================================
# VISIBLE HOSE SYSTEM
# =============================================================================
class HoseSystem:
    """Carryable hose used with the farm water tap.

    States:
        stored    -> hanging beside the barn
        carried   -> held by the player
        connected -> attached to the water tap

    The hose is primarily a visual/interaction system. The existing farm
    watering logic still uses World.water_row(), so this class does not
    duplicate crop-growth logic.
    """

    def __init__(self, tile_size):
        self.ts = tile_size
        self.state = "stored"

        # Hose is mounted directly on the lower-left barn window,
        # beside the barn door. It is NOT spraying when the game starts.
        self.holder_px = (15 * tile_size + 35, 5 * tile_size + 11)
        self.tap_tile = (14, 5)
        self.wall_mounted = True

        self.moisture = {}
        self.spray = []
        self.spraying = False
        self._spray_timer = 0.0

    def near_storage(self, tx, ty):
        hx, hy = self.holder_px
        return (
            abs(tx - int(hx // self.ts)) <= 1
            and abs(ty - int(hy // self.ts)) <= 1
        )

    def near_tap(self, tx, ty):
        return (
            abs(tx - self.tap_tile[0]) <= 1
            and abs(ty - self.tap_tile[1]) <= 1
        )

    def toggle_take_hang(self):
        """Take the hose from its holder or hang it back up."""
        if self.state == "stored":
            self.state = "carried"
            self.spraying = False
            return "Hose picked up! Take it to the water tap."

        if self.state == "carried":
            self.state = "stored"
            self.spraying = False
            self.spray.clear()
            return "Hose hung back up."

        return "Disconnect the hose from the tap first."

    def toggle_connect(self):
        """Connect a carried hose to the tap, or disconnect it."""
        if self.state == "carried":
            self.state = "connected"
            self.spraying = False
            self.spray.clear()
            return "Hose connected! Open the tap and the hose will spray."

        if self.state == "connected":
            self.state = "carried"
            self.spraying = False
            self.spray.clear()
            return "Hose disconnected."

        return "Take the hose first."

    def _tap_spout_screen_position(self, tap, cam_x, cam_y, zoom):
        """Return the EXACT visible tip of the tap's left-facing outlet.

        The tap sprite is positioned on tile (14, 5).  The visible black
        outlet is above the old hose anchor, so the hose must attach at this
        point rather than to the lower part of the tap body.
        """
        z = max(float(zoom), 0.01)

        tx = getattr(tap, "tx", self.tap_tile[0])
        ty = getattr(tap, "ty", self.tap_tile[1])

        # Visual anchor measured from the existing tap artwork:
        #   +4 px horizontally from the tap tile origin
        #   -8 px vertically from the tile origin
        # This puts the hose directly on the black outlet shown in-game.
        spout_world_x = tx * self.ts + 4
        spout_world_y = ty * self.ts - 8

        return (
            (spout_world_x - cam_x) * z,
            (spout_world_y - cam_y) * z,
        )

    def _player_hand_screen_position(self, player, cam_x, cam_y, zoom):
        z = max(float(zoom), 0.01)
        return (
            (player.x + 20 - cam_x) * z,
            (player.y + 6 - cam_y) * z,
        )

    def _draw_stored(self, surf, cam_x, cam_y, zoom):
        z = max(float(zoom), 0.01)
        hx = (self.holder_px[0] - cam_x) * z
        hy = (self.holder_px[1] - cam_y) * z

        green = (35, 110, 55)
        green_light = (60, 145, 72)
        green_dark = (25, 80, 40)

        # Wall-mounted hose bracket: the hose sits directly over the
        # lower-left barn window beside the door.
        pygame.draw.rect(
            surf,
            (70, 50, 34),
            (
                int(hx - 4 * z),
                int(hy - 22 * z),
                max(3, int(8 * z)),
                max(3, int(12 * z)),
            ),
            border_radius=max(1, int(2 * z)),
        )
        pygame.draw.rect(
            surf,
            (120, 82, 48),
            (
                int(hx - 2 * z),
                int(hy - 20 * z),
                max(2, int(4 * z)),
                max(2, int(8 * z)),
            ),
            border_radius=max(1, int(1 * z)),
        )
        pygame.draw.circle(
            surf,
            (205, 170, 105),
            (int(hx), int(hy - 15 * z)),
            max(2, int(3 * z)),
        )

        # Hose coil.
        for r in (12, 9, 6):
            pygame.draw.circle(
                surf,
                green,
                (int(hx), int(hy)),
                max(2, int(r * z)),
                max(2, int(2.5 * z)),
            )

        pygame.draw.circle(
            surf,
            green_dark,
            (int(hx), int(hy)),
            max(2, int(12 * z)),
            max(1, int(1.5 * z)),
        )
        pygame.draw.circle(
            surf,
            green_light,
            (int(hx - 3 * z), int(hy - 3 * z)),
            max(1, int(2 * z)),
        )

        # Hanging tail.
        pygame.draw.line(
            surf,
            green_dark,
            (int(hx + 10 * z), int(hy + 2 * z)),
            (int(hx + 14 * z), int(hy + 13 * z)),
            max(2, int(3 * z)),
        )
        pygame.draw.line(
            surf,
            green,
            (int(hx + 10 * z), int(hy + 2 * z)),
            (int(hx + 14 * z), int(hy + 13 * z)),
            max(1, int(2 * z)),
        )

        try:
            font = pygame.font.Font(None, max(12, int(16 * z)))
            label = font.render("HOSE", True, (240, 245, 220))
            surf.blit(
                label,
                label.get_rect(center=(int(hx), int(hy - 28 * z))),
            )
        except Exception:
            pass

    def _draw_carried_or_connected(
        self, surf, cam_x, cam_y, zoom, player, tap
    ):
        z = max(float(zoom), 0.01)

        green = (35, 110, 55)
        green_dark = (25, 80, 40)

        hand_x, hand_y = self._player_hand_screen_position(
            player, cam_x, cam_y, z
        )

        if self.state == "connected":
            # ===============================================================
            # HARD-CONNECT THE HOSE TO THE VISIBLE TAP OUTLET
            # ===============================================================
            # The hose must begin on the small black outlet on the LEFT side
            # of the tap.  Do not use the tap body/base or its old lower
            # anchor.  The helper above gives the exact visual attachment.
            p0 = self._tap_spout_screen_position(tap, cam_x, cam_y, z)
        else:
            p0 = (hand_x - 6 * z, hand_y + 16 * z)

        p2 = (hand_x, hand_y)

        # A real hose should sag and sweep naturally from the tap instead of
        # forming a straight vertical line through the player.  Use a cubic
        # Bezier curve with two control points: one just below/left of the
        # tap outlet and one slightly above/left of the player's hand.
        dx = p2[0] - p0[0]
        dy = p2[1] - p0[1]
        bend = max(28.0 * z, min(90.0 * z, abs(dx) * 0.35 + 18.0 * z))
        c1 = (p0[0] - 12 * z - bend * 0.35, p0[1] + 34 * z)
        c2 = (p2[0] - bend * 0.45, p2[1] - max(8 * z, abs(dy) * 0.12))

        points = []
        for i in range(25):
            q = i / 24.0
            iq = 1.0 - q
            x = (iq ** 3 * p0[0] +
                 3 * iq * iq * q * c1[0] +
                 3 * iq * q * q * c2[0] +
                 q ** 3 * p2[0])
            y = (iq ** 3 * p0[1] +
                 3 * iq * iq * q * c1[1] +
                 3 * iq * q * q * c2[1] +
                 q ** 3 * p2[1])
            points.append((x, y))

        # Small coupling collar at the exact end of the tap spout so the
        # connection reads as physically attached rather than floating.
        # Small connector collar exactly at the tap outlet.
        pygame.draw.circle(
            surf,
            (28, 65, 38),
            (int(p0[0]), int(p0[1])),
            max(2, int(3.5 * z)),
        )
        pygame.draw.circle(
            surf,
            (65, 130, 70),
            (int(p0[0] + 1.5 * z), int(p0[1])),
            max(1, int(2 * z)),
        )

        # Dark outline + green inner hose.
        pygame.draw.lines(
            surf,
            green_dark,
            False,
            points,
            max(3, int(5 * z)),
        )
        pygame.draw.lines(
            surf,
            green,
            False,
            points,
            max(2, int(3 * z)),
        )

        # Spray nozzle follows the mouse while the hose is connected.
        mx, my = pygame.mouse.get_pos()
        dx = mx - hand_x
        dy = my - hand_y
        distance = math.hypot(dx, dy) or 1.0
        ax = dx / distance
        ay = dy / distance

        pygame.draw.line(
            surf,
            (70, 75, 80),
            (int(hand_x), int(hand_y)),
            (
                int(hand_x + ax * 12 * z),
                int(hand_y + ay * 12 * z),
            ),
            max(2, int(3 * z)),
        )

        if self.spraying:
            for fan in (-0.15, 0.0, 0.15):
                angle = math.atan2(ay, ax) + fan
                ex = hand_x + math.cos(angle) * 3.2 * self.ts * z
                ey = hand_y + math.sin(angle) * 3.2 * self.ts * z

                pygame.draw.line(
                    surf,
                    (170, 215, 250),
                    (
                        int(hand_x + ax * 10 * z),
                        int(hand_y + ay * 10 * z),
                    ),
                    (int(ex), int(ey)),
                    max(1, int(2 * z)),
                )

        for particle in self.spray:
            pygame.draw.circle(
                surf,
                (140, 190, 235),
                (
                    int((particle["x"] - cam_x) * z),
                    int((particle["y"] - cam_y) * z),
                ),
                max(1, int(1.5 * z)),
            )

    def _draw_wall_mounted_water(self, surf, cam_x, cam_y, zoom):
        """Draw water only while the wall-mounted hose is switched on."""
        z = max(float(zoom), 0.01)
        hx = (self.holder_px[0] - cam_x) * z
        hy = (self.holder_px[1] - cam_y) * z

        # The nozzle hangs below the reel, so water falls naturally downward.
        nozzle_x = hx + 2 * z
        nozzle_y = hy + 15 * z
        stream_bottom = nozzle_y + 48 * z

        pygame.draw.line(
            surf, (135, 205, 245),
            (int(nozzle_x), int(nozzle_y)),
            (int(nozzle_x + 2 * z), int(stream_bottom)),
            max(2, int(3 * z)),
        )
        pygame.draw.line(
            surf, (220, 245, 255),
            (int(nozzle_x - 1 * z), int(nozzle_y + 4 * z)),
            (int(nozzle_x + 1 * z), int(stream_bottom - 4 * z)),
            max(1, int(1 * z)),
        )

        # Small animated-looking droplets and splash at the ground.
        for dx, dy, r in [(-8, 35, 2), (8, 41, 2), (-5, 48, 2), (6, 50, 2), (0, 53, 3)]:
            pygame.draw.circle(
                surf, (150, 215, 250),
                (int(nozzle_x + dx * z), int(nozzle_y + dy * z)),
                max(1, int(r * z)),
            )
        pygame.draw.ellipse(
            surf, (105, 185, 235),
            (int(nozzle_x - 15 * z), int(stream_bottom - 2 * z),
             max(4, int(30 * z)), max(2, int(7 * z))),
        )

    def update(
        self,
        dt,
        world,
        tap,
        player,
        mouse_down=False,
        cam_x=0,
        cam_y=0,
        zoom=1.0,
    ):
        """Update a connected hose carried from the tap to the farm.

        The hose remains physically connected to the tap, while the player
        carries the free nozzle.  Once the tap is open, the nozzle sprays
        automatically and crops underneath/near the player are watered.
        """
        try:
            dt = max(0.0, float(dt))
        except (TypeError, ValueError):
            dt = 0.0

        self.spraying = False

        # Keep both objects synchronized.
        try:
            tap.hose_connected = (self.state == "connected")
        except Exception:
            pass

        tap_open = bool(
            getattr(tap, "is_open", False) or
            getattr(tap, "open", False)
        )
        tap_connected = bool(getattr(tap, "hose_connected", False))

        # The free end can be used anywhere in the farm after connection.
        # Once the hose is connected and the tap is opened, water flows
        # automatically from the free nozzle. No mouse button is required.
        self.spraying = (
            self.state == "connected"
            and tap_connected
            and tap_open
        )

        if self.spraying:
            # Nozzle position is the player's hand. Spray toward the cursor.
            px = player.x + 20
            py = player.y + 6
            mx, my = pygame.mouse.get_pos()
            wx = cam_x + mx / max(float(zoom), 0.01)
            wy = cam_y + my / max(float(zoom), 0.01)
            dx, dy = wx - px, wy - py
            distance = math.hypot(dx, dy) or 1.0
            ax, ay = dx / distance, dy / distance

            # Add water particles at the player's nozzle.
            if len(self.spray) < 120:
                for _ in range(4):
                    angle = math.atan2(ay, ax) + random.uniform(-0.25, 0.25)
                    speed = random.uniform(120, 240)
                    self.spray.append({
                        "x": px + ax * 10,
                        "y": py + ay * 10,
                        "vx": math.cos(angle) * speed,
                        "vy": math.sin(angle) * speed,
                        "life": random.uniform(0.25, 0.5),
                    })

        # Animate existing water particles.
        alive = []
        for particle in self.spray:
            particle["x"] += particle.get("vx", 0.0) * dt
            particle["y"] += particle.get("vy", 0.0) * dt
            particle["vy"] += 160 * dt
            particle["life"] = particle.get("life", 0.0) - dt
            if particle["life"] > 0:
                alive.append(particle)
        self.spray = alive[-120:]

    def sync_crop_watering(self, world, player=None):
        """Automatically water the farm while the connected hose is spraying.

        There is deliberately no separate manual watering button anymore.  The
        player simply aims the free nozzle at the crop area and the row is
        watered automatically.  The soil is marked wet at the same time.
        """
        if not self.spraying or player is None:
            return False

        px, py = int(player.tx), int(player.ty)
        watered_any = False

        # The nozzle can reach the tile under the player and the four adjacent
        # tiles, making watering feel natural without requiring exact overlap.
        targets = ((px, py), (px - 1, py), (px + 1, py),
                   (px, py - 1), (px, py + 1))
        for tx, ty in targets:
            if not (0 <= tx < world.width and 0 <= ty < world.height):
                continue

            crop = world.crops.get((tx, ty))
            if crop:
                row_id = crop.get("row_id")
                if row_id is not None:
                    success, _ = world.water_row(row_id)
                    watered_any = watered_any or success
            elif world.tiles[ty][tx] == TileType.SOIL:
                # Bare soil also becomes visibly damp, even before planting.
                world.wet_soil.add((tx, ty))
                watered_any = True

        return watered_any

    def draw(self, surf, cam_x, cam_y, zoom, player, tap):
        """Draw the hose in any of its three states."""
        if surf is None or player is None:
            return

        if self.state == "stored":
            self._draw_stored(surf, cam_x, cam_y, zoom)
            if self.spraying:
                self._draw_wall_mounted_water(surf, cam_x, cam_y, zoom)
            return

        # Once connected, the hose stays attached to the water tap while the
        # player carries the free nozzle out to the farm.  Do NOT draw it as a
        # wall-mounted hose here; the full hose should stretch from the tap to
        # the player's hand.
        self._draw_carried_or_connected(
            surf,
            cam_x,
            cam_y,
            zoom,
            player,
            tap,
        )


# VENDING MACHINE SYSTEM

# ==========================================

class VendingMachine:

    def __init__(self, x, y):

        self.x = x

        self.y = y

        self.active = False

        self.energy_drink_price = 10

        self.energy_restore_amount = 50



    def open_menu(self):

        self.active = True



    def close_menu(self):

        self.active = False



    def buy_energy_drink(self, game_state):

        if game_state.money >= self.energy_drink_price:

            game_state.money -= self.energy_drink_price

            game_state.energy = min(game_state.max_energy, game_state.energy + self.energy_restore_amount)

            return True, f"✓ Bought Energy Drink! Restored {self.energy_restore_amount} energy! -${self.energy_drink_price}"

        else:

            return False, f"✗ Not enough money! Need ${self.energy_drink_price}"



    def draw_menu(self, surf, game_state):

        if not self.active:

            return None

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        overlay.fill((0,0,0))

        overlay.set_alpha(200)

        surf.blit(overlay, (0,0))

        panel_w, panel_h = 450, 400

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        pygame.draw.rect(surf, (50,50,70), (panel_x, panel_y, panel_w, panel_h), border_radius=15)

        pygame.draw.rect(surf, COLOR_GOLD, (panel_x, panel_y, panel_w, panel_h), 3, border_radius=15)

        font_big = pygame.font.Font(None, 36)
        font_small = pygame.font.Font(None, 16)

        title = font_big.render("VENDING MACHINE", True, COLOR_GOLD)

        surf.blit(title, (panel_x + panel_w//2 - title.get_width()//2, panel_y + 15))

        mini_vending = pygame.Surface((100, 120), pygame.SRCALPHA)

        mini_vending.fill((70, 75, 80))

        pygame.draw.rect(mini_vending, (200, 60, 50), (5, 5, 90, 15), border_radius=2)

        pygame.draw.rect(mini_vending, (180, 220, 240, 200), (5, 25, 90, 50), border_radius=2)

        for i in range(3):

            pygame.draw.rect(mini_vending, (50, 180, 90), (10 + i*30, 30, 15, 15), border_radius=2)

            pygame.draw.polygon(mini_vending, (255, 255, 100), [(13 + i*30, 33), (17 + i*30, 35), (13 + i*30, 38), (20 + i*30, 35), (15 + i*30, 33)])

        pygame.draw.rect(mini_vending, (40, 40, 45), (25, 80, 30, 5), border_radius=1)

        pygame.draw.rect(mini_vending, (255, 200, 50), (28, 79, 24, 3))

        surf.blit(mini_vending, (panel_x + 50, panel_y + 60))

        font_med = pygame.font.Font(None, 24)

        name_text = font_med.render("Energy Drink", True, COLOR_WHITE)

        surf.blit(name_text, (panel_x + 170, panel_y + 80))

        price_text = font_med.render(f"Price: ${self.energy_drink_price}", True, COLOR_GOLD)

        surf.blit(price_text, (panel_x + 170, panel_y + 110))

        restore_text = font_med.render(f"Restores: {self.energy_restore_amount} Energy", True, COLOR_ENERGY)

        surf.blit(restore_text, (panel_x + 170, panel_y + 140))

        buy_rect = pygame.Rect(panel_x + 170, panel_y + 180, 120, 45)

        pygame.draw.rect(surf, (60, 140, 60), buy_rect, border_radius=8)

        pygame.draw.rect(surf, COLOR_GOLD, buy_rect, 2, border_radius=8)

        buy_text = font_med.render("BUY NOW", True, COLOR_WHITE)

        surf.blit(buy_text, (buy_rect.x + 15, buy_rect.y + 12))
        close_rect = pygame.Rect(panel_x + panel_w - 80, panel_y + 15, 60, 30)

        pygame.draw.rect(surf, (100, 60, 60), close_rect, border_radius=5)

        close_text = font_med.render("Close", True, COLOR_WHITE)

        surf.blit(close_text, (close_rect.x + 12, close_rect.y + 7))

        money_text = font_med.render(f"Your Money: ${game_state.money}", True, COLOR_GOLD)

        surf.blit(money_text, (panel_x + 30, panel_y + panel_h - 50))

        energy_text = font_med.render(f"Your Energy: {int(game_state.energy)}/{game_state.max_energy}", True, COLOR_ENERGY)

        surf.blit(energy_text, (panel_x + 30, panel_y + panel_h - 25))

        info_text = font_small.render("Press the button to buy!", True, (200, 200, 200))

        surf.blit(info_text, (panel_x + 30, panel_y + 250))

        return buy_rect, close_rect



    def handle_click(self, pos, game_state):

        if not self.active:

            return False

        panel_w, panel_h = 450, 400

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        buy_rect = pygame.Rect(panel_x + 170, panel_y + 180, 120, 45)

        close_rect = pygame.Rect(panel_x + panel_w - 80, panel_y + 15, 60, 30)

        if buy_rect.collidepoint(pos):

            success, message = self.buy_energy_drink(game_state)

            return success, message

        elif close_rect.collidepoint(pos):

            self.active = False

            return True, None

        return False, None

# ==========================================

# ==========================================
# OPTIONAL AUDIO + SEED SHOP
# ==========================================
class AudioManager:
    def __init__(self,root="assets/audio"):
        self.root=root; self.enabled=pygame.mixer.get_init() is not None; self.sfx_volume=.55; self.music_volume=.35; self.sounds={}; self.last_play={}; self.cooldowns={"click":.05,"pickup":.08}
        self._load_defaults()
    def _load_defaults(self):
        for name in ("plant","water","harvest","pickup","milk","egg","buy","unlock","gate","click","truck","market","cow","chicken"): self._load(name,name+".wav")
    def _load(self,name,file):
        if not self.enabled:return
        path=os.path.join(self.root,file)
        if not os.path.exists(path):return
        try:
            snd=pygame.mixer.Sound(path); snd.set_volume(self.sfx_volume); self.sounds[name]=snd
        except Exception as exc:print(f"[AUDIO] Skipping {path}: {exc}")
    def play(self,name,cooldown=None):
        if not self.enabled or name not in self.sounds:return
        now=pygame.time.get_ticks()/1000.0; limit=self.cooldowns.get(name,0.0) if cooldown is None else cooldown
        if now-self.last_play.get(name,-999)<limit:return
        try:self.sounds[name].play(); self.last_play[name]=now
        except Exception:pass
    def start_music(self):
        if not self.enabled:return
        path=os.path.join(self.root,"farm_theme.ogg")
        if not os.path.exists(path):return
        try:
            if not pygame.mixer.music.get_busy(): pygame.mixer.music.load(path); pygame.mixer.music.set_volume(self.music_volume); pygame.mixer.music.play(-1,fade_ms=1200)
        except Exception:pass
    def set_music_volume(self,v):
        self.music_volume=max(0,min(1,float(v)));
        if self.enabled:
            try:pygame.mixer.music.set_volume(self.music_volume)
            except Exception:pass
    def set_sfx_volume(self,v):
        self.sfx_volume=max(0,min(1,float(v)));
        for snd in self.sounds.values():
            try:snd.set_volume(self.sfx_volume)
            except Exception:pass

class SeedShop:
    """Expanded farm shop with real drawn icons, eight crops and finite seed stock."""
    def __init__(self,x,y):
        self.x=x;self.y=y;self.active=False;self.message="";self.message_timer=0
        self.seed_prices={"wheat_seed":25,"corn_seed":35,"carrot_seed":30,"potato_seed":32,"cabbage_seed":38,"tomato_seed":45,"onion_seed":34,"chilli_seed":42}
        self.seed_names={k:k.replace("_seed","").capitalize()+" seeds" for k in self.seed_prices}
        self.seed_icons={"wheat_seed":TEX_WHEAT_SEED,"corn_seed":TEX_CORN_SEED,**{k+"_seed":TEX_NEW_SEEDS[k] for k in NEW_SEED_KINDS}}
    def open(self):self.active=True;self.message=""
    def close(self):self.active=False
    def _equip(self,key,inv):
        if key not in inv.toolbar:
            for i,item in enumerate(inv.toolbar):
                if item is None:inv.toolbar[i]=key;return i+1
        return None
    def buy(self,key,gs,inv):
        price=self.seed_prices[key]
        if gs.money<price:return False,f"Not enough money! Need ${price}."
        gs.money-=price;inv.add(key,1);slot=self._equip(key,inv);suffix=f" Equipped to slot {slot}." if slot else ""
        return True,f"Bought 1 {key.replace('_seed','').capitalize()} seed for ${price}.{suffix}"
    def draw(self,surf,gs,inv):
        if not self.active:return
        ov=pygame.Surface((SCREEN_WIDTH,SCREEN_HEIGHT),pygame.SRCALPHA);ov.fill((0,0,0,175));surf.blit(ov,(0,0));pw=min(900,SCREEN_WIDTH-50);ph=min(650,SCREEN_HEIGHT-40);px,py=(SCREEN_WIDTH-pw)//2,(SCREEN_HEIGHT-ph)//2
        pygame.draw.rect(surf,(55,43,35),(px,py,pw,ph),border_radius=20);pygame.draw.rect(surf,(214,174,83),(px,py,pw,ph),4,border_radius=20)
        pygame.draw.rect(surf,(76,54,39),(px+12,py+12,pw-24,58),border_radius=12);pygame.draw.rect(surf,(151,112,62),(px+12,py+12,pw-24,58),2,border_radius=12)
        big=pygame.font.Font(None,38);med=pygame.font.Font(None,25);small=pygame.font.Font(None,19);title=big.render("FARM SEED SHOP",True,(250,224,151));surf.blit(title,(px+pw//2-title.get_width()//2,py+22))
        surf.blit(med.render(f"Money: ${gs.money}",True,COLOR_GOLD),(px+30,py+86));surf.blit(small.render("Buy seeds • new crops start with 0 • purchased seeds are added to your toolbar",True,(220,205,180)),(px+30,py+112))
        close=pygame.Rect(px+pw-88,py+23,64,32);pygame.draw.rect(surf,(142,66,61),close,border_radius=7);surf.blit(small.render("Close",True,COLOR_WHITE),(close.x+12,close.y+8))
        keys=list(self.seed_prices);card_w=(pw-70)//2;card_h=105
        for i,key in enumerate(keys):
            col=i%2;row=i//2;rr=pygame.Rect(px+25+col*(card_w+20),py+145+row*112,card_w,card_h);owned=inv.items.get(key,0);pygame.draw.rect(surf,(86,68,52) if owned else (73,59,48),rr,border_radius=12);pygame.draw.rect(surf,(142,116,78),rr,2,border_radius=12)
            surf.blit(pygame.transform.smoothscale(self.seed_icons[key],(55,55)),(rr.x+10,rr.y+24));surf.blit(med.render(self.seed_names[key],True,COLOR_WHITE),(rr.x+76,rr.y+14));surf.blit(small.render(f"${self.seed_prices[key]} each",True,(235,215,185)),(rr.x+76,rr.y+43));surf.blit(small.render(f"Owned: {owned}",True,(195,225,180)),(rr.x+76,rr.y+67));br=pygame.Rect(rr.right-78,rr.y+60,62,32);pygame.draw.rect(surf,(55,145,72),br,border_radius=7);surf.blit(small.render("BUY",True,COLOR_WHITE),(br.x+15,br.y+8))
        if self.message and self.message_timer>0:
            self.message_timer-=1;good="Bought" in self.message;msg=small.render(self.message,True,(145,240,165) if good else (255,150,130));surf.blit(msg,(px+pw//2-msg.get_width()//2,py+ph-28))
    def handle_click(self,pos,gs,inv):
        if not self.active:return False,None
        pw=min(900,SCREEN_WIDTH-50);ph=min(650,SCREEN_HEIGHT-40);px,py=(SCREEN_WIDTH-pw)//2,(SCREEN_HEIGHT-ph)//2;close=pygame.Rect(px+pw-88,py+23,64,32)
        if close.collidepoint(pos):self.close();return True,None
        keys=list(self.seed_prices);card_w=(pw-70)//2;card_h=105
        for i,key in enumerate(keys):
            col=i%2;row=i//2;rr=pygame.Rect(px+25+col*(card_w+20),py+145+row*112,card_w,card_h);br=pygame.Rect(rr.right-78,rr.y+60,62,32)
            if br.collidepoint(pos):ok,msg=self.buy(key,gs,inv);self.message=msg;self.message_timer=150;return True,(ok,msg)
        return False,None

# TRUCK SYSTEM - City Market

# ==========================================

class CityMarket:

    def __init__(self):

        self.active = False

        self.prices = {

            "wheat": 15,
            "corn": 20,
            "carrot": 22,
            "potato": 24,
            "cabbage": 30,
            "tomato": 34,
            "onion": 26,
            "chilli": 38,
            "orange": 25,

            "apple": 30,

            "milk": 40,

            "egg": 15

        }

        self.selected_item = None

        self.sell_amount = 1

        self.total_sale = 0

        self.message = ""

        self.message_timer = 0



    def open_market(self):

        self.active = True

        self.selected_item = None

        self.sell_amount = 1

        self.total_sale = 0

        self.message = ""



    def close_market(self):

        self.active = False



    def sell_item(self, item, amount, inventory, game_state):

        if item in inventory.items and inventory.items[item] >= amount:

            price_per = self.prices.get(item, 10)

            total = price_per * amount

            inventory.remove(item, amount)

            game_state.money += total

            game_state.add_exp(amount * 2)

            game_state.energy = max(0, game_state.energy - amount * 0.5)

            self.message = f"✓ Sold {amount} {item}(s) for ${total}! +{amount*2} XP, -{int(amount*0.5)} energy"

            self.message_timer = 120

            return True

        else:

            self.message = f"✗ Not enough {item} in inventory!"

            self.message_timer = 120

            return False



    def draw_market_ui(self, surf, game_state, inventory):

        if not self.active:

            return None

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        overlay.fill((0,0,0))

        overlay.set_alpha(200)

        surf.blit(overlay, (0,0))

        panel_w, panel_h = 700, 500

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        pygame.draw.rect(surf, (50,50,70), (panel_x, panel_y, panel_w, panel_h), border_radius=15)

        pygame.draw.rect(surf, COLOR_GOLD, (panel_x, panel_y, panel_w, panel_h), 3, border_radius=15)

        font_big = pygame.font.Font(None, 36)

        title = font_big.render("🏙️ CITY MARKET - SELL YOUR GOODS! 🏙️", True, COLOR_GOLD)

        surf.blit(title, (panel_x + panel_w//2 - title.get_width()//2, panel_y + 15))

        font_med = pygame.font.Font(None, 24)

        font_small = pygame.font.Font(None, 18)

        items = [

            ("wheat", BARN_ITEM_ICONS["wheat"], "Wheat"),

            ("corn", BARN_ITEM_ICONS["corn"], "Corn"),

            ("orange", BARN_ITEM_ICONS["orange"], "Orange"),

            ("apple", BARN_ITEM_ICONS["apple"], "Apple"),

            ("milk", BARN_ITEM_ICONS["milk"], "Milk"),

            ("egg", BARN_ITEM_ICONS["egg"], "Egg")

        ]

        y_offset = panel_y + 70

        for i, (item_key, icon, display_name) in enumerate(items):

            item_rect = pygame.Rect(panel_x + 20, y_offset + i * 55, panel_w - 40, 48)

            color = (80,80,110) if self.selected_item != item_key else (100,180,100)

            pygame.draw.rect(surf, color, item_rect, border_radius=8)

            pygame.draw.rect(surf, COLOR_GOLD if self.selected_item == item_key else (100,100,120), item_rect, 2, border_radius=8)

            if icon:

                scaled_icon = pygame.transform.smoothscale(icon, (34, 34))

                surf.blit(scaled_icon, (item_rect.x + 10, item_rect.y + 10))

            name_text = font_med.render(display_name, True, COLOR_WHITE)

            surf.blit(name_text, (item_rect.x + 50, item_rect.y + 14))

            count = inventory.items.get(item_key, 0)

            count_text = font_med.render(f"x {count}", True, COLOR_WHITE)

            surf.blit(count_text, (item_rect.x + 180, item_rect.y + 14))

            price = self.prices.get(item_key, 10)

            price_text = font_med.render(f"${price}/ea", True, COLOR_GOLD)

            surf.blit(price_text, (item_rect.x + 280, item_rect.y + 14))

            if count > 0:

                sell_rect = pygame.Rect(item_rect.x + 400, item_rect.y + 8, 70, 32)

                pygame.draw.rect(surf, (60, 140, 60), sell_rect, border_radius=5)

                sell_text = font_small.render("SELL", True, COLOR_WHITE)

                surf.blit(sell_text, (sell_rect.x + 20, sell_rect.y + 8))

        if self.selected_item:

            amt_y = panel_y + panel_h - 80

            pygame.draw.rect(surf, (60,60,80), (panel_x + 20, amt_y, panel_w - 40, 50), border_radius=8)

            amt_text = font_med.render(f"Amount to sell: {self.sell_amount}", True, COLOR_WHITE)

            surf.blit(amt_text, (panel_x + 40, amt_y + 15))

            for i, amt in enumerate([1, 5, 10, 25, 50]):

                btn_x = panel_x + 250 + i * 70

                btn_rect = pygame.Rect(btn_x, amt_y + 8, 60, 34)

                color = (100,100,140) if self.sell_amount != amt else (60,180,60)

                pygame.draw.rect(surf, color, btn_rect, border_radius=5)

                amt_btn_text = font_small.render(str(amt), True, COLOR_WHITE)

                surf.blit(amt_btn_text, (btn_x + 22, amt_y + 15))

        if self.selected_item:

            price = self.prices.get(self.selected_item, 10)

            total = price * self.sell_amount

            total_text = font_med.render(f"Total: ${total}", True, COLOR_GOLD)

            surf.blit(total_text, (panel_x + panel_w - 200, panel_y + panel_h - 75))

        close_rect = pygame.Rect(panel_x + panel_w - 80, panel_y + 15, 60, 30)

        pygame.draw.rect(surf, (100, 60, 60), close_rect, border_radius=5)

        close_text = font_small.render("Close", True, COLOR_WHITE)

        surf.blit(close_text, (close_rect.x + 15, close_rect.y + 7))

        money_text = font_med.render(f"💰 Money: ${game_state.money}", True, COLOR_GOLD)

        surf.blit(money_text, (panel_x + 20, panel_y + panel_h - 30))

        if self.message and self.message_timer > 0:

            self.message_timer -= 1

            color = (100,200,100) if "✓" in self.message else (200,100,100)

            msg_surf = font_med.render(self.message, True, color)

            surf.blit(msg_surf, (panel_x + panel_w//2 - msg_surf.get_width()//2, panel_y + panel_h - 55))

        return close_rect



    def handle_click(self, pos, game_state, inventory):

        if not self.active:

            return False

        panel_w, panel_h = 700, 500

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        close_rect = pygame.Rect(panel_x + panel_w - 80, panel_y + 15, 60, 30)

        if close_rect.collidepoint(pos):

            self.active = False

            return True

        items = ["wheat", "corn", "orange", "apple", "milk", "egg"]

        y_offset = panel_y + 70

        for i, item_key in enumerate(items):

            item_rect = pygame.Rect(panel_x + 20, y_offset + i * 55, panel_w - 40, 48)

            if item_rect.collidepoint(pos):

                self.selected_item = item_key

                self.sell_amount = 1

                return True

            sell_rect = pygame.Rect(item_rect.x + 400, item_rect.y + 8, 70, 32)

            if sell_rect.collidepoint(pos) and inventory.items.get(item_key, 0) > 0:

                self.sell_item(item_key, self.sell_amount, inventory, game_state)

                return True

        if self.selected_item:

            amt_y = panel_y + panel_h - 80

            amounts = [1, 5, 10, 25, 50]

            for i, amt in enumerate(amounts):

                btn_x = panel_x + 250 + i * 70

                btn_rect = pygame.Rect(btn_x, amt_y + 8, 60, 34)

                if btn_rect.collidepoint(pos):

                    max_amt = inventory.items.get(self.selected_item, 0)

                    self.sell_amount = min(amt, max_amt)

                    if self.sell_amount == 0:

                        self.sell_amount = 1

                    return True

        return False

# ==========================================

# BARN STORAGE SYSTEM

# ==========================================

class BarnStorage:

    def __init__(self):

        self.stored_items = {k:0 for k in ("wheat","corn","carrot","potato","cabbage","tomato","onion","chilli","orange","apple","milk","egg")}

        self.active = False



    def add_item(self, item, amount=1):

        if item in self.stored_items:

            self.stored_items[item] += amount

            return True

        return False



    def remove_item(self, item, amount=1):

        if item in self.stored_items and self.stored_items[item] >= amount:

            self.stored_items[item] -= amount

            return True

        return False



    def draw_storage_ui(self, surf, game_state, inventory):

        if not self.active:

            return None

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        overlay.fill((0,0,0))

        overlay.set_alpha(200)

        surf.blit(overlay, (0,0))

        panel_w, panel_h = 900, 500

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        pygame.draw.rect(surf, (50,50,70), (panel_x, panel_y, panel_w, panel_h), border_radius=15)

        pygame.draw.rect(surf, COLOR_GOLD, (panel_x, panel_y, panel_w, panel_h), 3, border_radius=15)

        font_big = pygame.font.Font(None, 36)

        title = font_big.render("BARN STORAGE", True, COLOR_GOLD)

        surf.blit(title, (panel_x + panel_w//2 - title.get_width()//2, panel_y + 15))

        font_med = pygame.font.Font(None, 24)

        font_small = pygame.font.Font(None, 18)

        inv_text = font_med.render("INVENTORY", True, (220, 220, 220))

        surf.blit(inv_text, (panel_x + 30, panel_y + 60))
        pygame.draw.line(surf, (105, 105, 135), (panel_x + 30, panel_y + 84), (panel_x + 280, panel_y + 84), 1)

        items = [(k, BARN_ITEM_ICONS[k], k.capitalize()) for k in ("wheat","corn","carrot","potato","cabbage","tomato","onion","chilli","orange","apple","milk","egg")]
        y_offset = panel_y + 90
        col_w=215; row_h=48
        for i, (item_key, icon, display_name) in enumerate(items):
            col=i//6; row=i%6
            inv_item_rect = pygame.Rect(panel_x + 20 + col*215, y_offset + row*row_h, 205, 42)

            pygame.draw.rect(surf, (60, 60, 80), inv_item_rect, border_radius=6)

            pygame.draw.rect(surf, (100, 100, 120), inv_item_rect, 1, border_radius=6)

            if icon:

                scaled_icon = pygame.transform.smoothscale(icon, (34, 34))

                surf.blit(scaled_icon, (inv_item_rect.x + 5, inv_item_rect.y + 4))

            name_text = font_small.render(display_name, True, COLOR_WHITE)

            surf.blit(name_text, (inv_item_rect.x + 43, inv_item_rect.y + 13))

            count = inventory.items.get(item_key, 0)

            count_text = font_small.render(f"x {count}", True, COLOR_GOLD)

            surf.blit(count_text, (inv_item_rect.x + 148, inv_item_rect.y + 14))

            if count > 0:

                store_rect = pygame.Rect(inv_item_rect.x + 173, inv_item_rect.y + 6, 26, 30)

                pygame.draw.rect(surf, (60, 140, 60), store_rect, border_radius=5)

                store_text = font_small.render("→", True, COLOR_WHITE)

                surf.blit(store_text, (store_rect.x + 8, store_rect.y + 8))

        barn_text = font_med.render("BARN STORAGE", True, (220, 235, 220))

        surf.blit(barn_text, (panel_x + 470, panel_y + 60))
        pygame.draw.line(surf, (95, 135, 95), (panel_x + 470, panel_y + 84), (panel_x + 870, panel_y + 84), 1)

        y_offset = panel_y + 90
        for i, (item_key, icon, display_name) in enumerate(items):
            col=i//6; row=i%6
            barn_item_rect = pygame.Rect(panel_x + 450 + col*215, y_offset + row*row_h, 205, 42)

            pygame.draw.rect(surf, (40, 60, 40), barn_item_rect, border_radius=6)

            pygame.draw.rect(surf, (80, 120, 80), barn_item_rect, 1, border_radius=6)

            if icon:

                scaled_icon = pygame.transform.smoothscale(icon, (34, 34))

                surf.blit(scaled_icon, (barn_item_rect.x + 5, barn_item_rect.y + 4))

            name_text = font_small.render(display_name, True, COLOR_WHITE)

            surf.blit(name_text, (barn_item_rect.x + 43, barn_item_rect.y + 13))

            count = self.stored_items.get(item_key, 0)

            count_text = font_small.render(f"x {count}", True, COLOR_GOLD)

            surf.blit(count_text, (barn_item_rect.x + 148, barn_item_rect.y + 14))

        close_rect = pygame.Rect(panel_x + panel_w - 80, panel_y + 15, 60, 30)

        pygame.draw.rect(surf, (100, 60, 60), close_rect, border_radius=5)

        close_text = font_small.render("Close", True, COLOR_WHITE)

        surf.blit(close_text, (close_rect.x + 15, close_rect.y + 7))

        return close_rect



    def handle_click(self, pos, inventory, truck_cargo=None):

        panel_w, panel_h = 900, 500

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        close_rect = pygame.Rect(panel_x + panel_w - 80, panel_y + 15, 60, 30)

        if close_rect.collidepoint(pos):

            self.active = False

            return True

        items = ["wheat","corn","carrot","potato","cabbage","tomato","onion","chilli","orange","apple","milk","egg"]
        y_offset = panel_y + 90
        for i, item_key in enumerate(items):
            col=i//6; row=i%6
            inv_item_rect = pygame.Rect(panel_x + 20 + col*215, y_offset + row*48, 205, 42)
            store_rect = pygame.Rect(inv_item_rect.x + 173, inv_item_rect.y + 6, 26, 30)

            if store_rect.collidepoint(pos):

                if inventory.items.get(item_key, 0) > 0:

                    inventory.remove(item_key, 1)

                    self.add_item(item_key, 1)

                    return True

                return False
    def load_all_to_truck(self, truck_cargo):
        loaded = {}

        for item, amount in self.stored_items.items():
            if amount > 0:
                truck_cargo[item] = truck_cargo.get(item, 0) + amount
                loaded[item] = amount
                self.stored_items[item] = 0

        return loaded
# ==========================================

# GAME SYSTEMS

# ==========================================

class TileType(Enum):

    GRASS=0; SOIL=1; CROP=2; WATER=3; PATH=4; ROAD=5

class Season(Enum):

    SPRING=0; SUMMER=1; AUTUMN=2; WINTER=3


class NaturalStoneWalkway:
    """Hand-authored stepping-stone paths for the Zhing Nor farm.

    This is a visual ground-decoration system only.  It deliberately does not
    alter World.tiles or World.collision, so all existing farming and movement
    rules remain authoritative.
    """

    # Normalised silhouettes.  They are intentionally asymmetrical and are
    # rotated/scaled per stone so the path never becomes a repeated tile grid.
    SHAPES = (
        ((0.03,0.47),(0.14,0.18),(0.39,0.05),(0.73,0.09),(0.96,0.32),
         (0.90,0.68),(0.64,0.93),(0.27,0.87),(0.07,0.69)),
        ((0.08,0.34),(0.25,0.10),(0.64,0.04),(0.91,0.23),(0.87,0.67),
         (0.60,0.91),(0.23,0.84),(0.04,0.61)),
        ((0.17,0.08),(0.64,0.03),(0.91,0.22),(0.97,0.57),(0.72,0.91),
         (0.31,0.96),(0.07,0.68),(0.03,0.31)),
        ((0.11,0.25),(0.36,0.05),(0.75,0.11),(0.95,0.40),(0.73,0.82),
         (0.30,0.93),(0.06,0.66)),
        ((0.04,0.37),(0.22,0.13),(0.57,0.06),(0.93,0.22),(0.98,0.55),
         (0.77,0.80),(0.42,0.92),(0.10,0.76)),
        ((0.18,0.10),(0.62,0.03),(0.90,0.29),(0.82,0.72),(0.48,0.95),
         (0.12,0.74),(0.04,0.40)),
        ((0.05,0.28),(0.25,0.06),(0.70,0.04),(0.95,0.30),(0.88,0.75),
         (0.58,0.96),(0.17,0.87),(0.02,0.57)),
        ((0.20,0.05),(0.70,0.10),(0.94,0.36),(0.79,0.82),(0.42,0.94),
         (0.08,0.70),(0.04,0.32)),
    )

    STONE_PALETTE = (
        ((126,123,111),(82,79,70),(167,163,148)),
        ((137,133,120),(89,85,75),(179,174,157)),
        ((116,116,108),(76,76,69),(155,154,140)),
        ((145,141,126),(96,91,79),(188,182,161)),
        ((126,128,121),(83,84,77),(169,171,158)),
        ((118,113,102),(79,75,66),(159,153,137)),
    )

    # Each route is short and purposeful. Coordinates are tile-space and are
    # deliberately fractional so stones do not march along the visible grid.
    ROUTES = (
        # 1. Farmhouse entrance -> main farm area.  Approaches the top-right
        # edge of the farm, never entering the crop/soil rectangle.
        ("house_to_farm", [
            (31.4, 4.25), (29.8, 5.05), (27.8, 5.85), (25.6, 6.45),
            (23.2, 7.05), (20.6, 7.55), (17.8, 7.95), (14.8, 8.35),
            (12.2, 9.05), (11.65, 9.45)
        ]),

        # 2. Farmhouse -> barn.  A separate upper-field route; it does not
        # merge into a huge perimeter loop.
        ("house_to_barn", [
            (31.2, 4.35), (29.0, 5.15), (26.6, 5.70), (23.9, 6.10),
            (21.7, 6.20), (19.8, 6.20)
        ]),

        # 3. Barn -> animal enclosure approach. Stops just outside the fence
        # so the gate/fence system stays completely unchanged.
        ("barn_to_animals", [
            (20.0, 6.35), (20.5, 8.5), (20.7, 11.0), (20.8, 13.5),
            (20.9, 16.0), (22.0, 18.0), (24.8, 18.65), (28.0, 19.05),
            (31.0, 19.25), (33.0, 19.30)
        ]),

        # 4. Main farm -> pond.  The route approaches the western shoreline
        # and deliberately ends before the water begins.
        ("farm_to_pond", [
            (11.55, 9.45), (13.4, 9.15), (15.7, 9.05), (18.1, 9.25),
            (20.5, 9.75), (22.1, 10.55), (23.0, 11.15)
        ]),

        # 5. Barn/storage -> truck/loading area.  Ends beside the truck rather
        # than under it, preserving its collision-free interaction space.
        ("barn_to_truck", [
            (20.0, 6.45), (22.5, 5.85), (25.0, 5.25), (27.5, 4.65),
            (30.0, 4.15), (32.6, 4.55), (34.0, 5.15)
        ]),

        # 6. Seed shop -> main farm.  It approaches the farm edge without
        # covering the first soil tile.
        ("seed_shop_to_farm", [
            (11.4, 5.15), (11.9, 6.35), (12.0, 7.45), (11.75, 8.45),
            (11.55, 9.55)
        ]),
    )

    def __init__(self, world):
        self.world = world
        self.stones = []
        self._rng = random.Random(20260912)
        self._reserved_object_tiles = {
            (14, 5),                  # water tap
            (35, 3), (34, 3), (36, 3) # parked truck breathing room
        }
        self._generate()

    @staticmethod
    def _rotate_point(px, py, angle):
        ca = math.cos(angle)
        sa = math.sin(angle)
        return px * ca - py * sa, px * sa + py * ca

    def _screen_points(self, stone, cam_x, cam_y, zoom,
                       offset_x=0.0, offset_y=0.0, inset=0.0):
        cx, cy = stone["x"], stone["y"]
        w = max(2.0, stone["width"] - inset * 2.0)
        h = max(2.0, stone["height"] - inset * 2.0)
        points = []
        for nx, ny in stone["shape"]:
            lx = (nx - 0.5) * w
            ly = (ny - 0.5) * h
            rx, ry = self._rotate_point(lx, ly, stone["rotation"])
            sx = (cx + rx + offset_x - cam_x) * zoom
            sy = (cy + ry + offset_y - cam_y) * zoom
            points.append((int(round(sx)), int(round(sy))))
        return points

    def draw_stone(self, surf, stone, cam_x, cam_y, zoom):
        """Draw one low-profile stepping stone sitting on the ground."""
        margin = max(stone["width"], stone["height"]) * 0.75
        view_w = SCREEN_WIDTH / max(zoom, 0.01)
        view_h = SCREEN_HEIGHT / max(zoom, 0.01)
        if (stone["x"] + margin < cam_x or
                stone["x"] - margin > cam_x + view_w or
                stone["y"] + margin < cam_y or
                stone["y"] - margin > cam_y + view_h):
            return

        # Short, offset shadow = stone embedded in the ground rather than floating.
        shadow = self._screen_points(
            stone, cam_x, cam_y, zoom, offset_x=2.0, offset_y=3.0, inset=0.5
        )
        pygame.draw.polygon(surf, (34, 39, 28, 78), shadow)

        edge = self._screen_points(stone, cam_x, cam_y, zoom)
        pygame.draw.polygon(surf, stone["edge"], edge)

        # Low bevel: the top face is only slightly inset so it remains natural.
        face = self._screen_points(
            stone, cam_x, cam_y, zoom, offset_x=-0.5, offset_y=-0.7, inset=1.7
        )
        pygame.draw.polygon(surf, stone["main"], face)

        # Broken highlight, not a full outline.
        hi = self._screen_points(
            stone, cam_x, cam_y, zoom, offset_x=-1.0, offset_y=-1.1, inset=4.0
        )
        if len(hi) >= 4:
            pygame.draw.lines(
                surf, stone["highlight"], False,
                hi[:max(3, len(hi)//2 + 1)],
                max(1, int(round(1.0 * zoom)))
            )

        if zoom >= 0.75:
            for mx, my, mr in stone["marks"]:
                px = (stone["x"] + mx * stone["width"] - cam_x) * zoom
                py = (stone["y"] + my * stone["height"] - cam_y) * zoom
                pygame.draw.ellipse(
                    surf, stone["mark_color"],
                    (int(px - mr * zoom), int(py - max(1, mr * 0.5 * zoom)),
                     max(1, int(2.0 * mr * zoom)), max(1, int(1.0 * mr * zoom)))
                )

    def _tile_blocked(self, tx, ty):
        if tx < 0 or ty < 0 or tx >= self.world.width or ty >= self.world.height:
            return True
        if self.world.tiles[ty][tx] in (TileType.SOIL, TileType.CROP, TileType.WATER):
            return True
        if self.world.collision[ty][tx]:
            return True
        if (tx, ty) in self._reserved_object_tiles:
            return True
        return False

    def _spot_is_safe(self, world_x, world_y, stone_w, stone_h):
        """Check the stone footprint without turning the walkway into walls."""
        # Sample the footprint corners and centre. This is much less destructive
        # than rejecting an entire neighbouring tile, so paths stay continuous.
        samples = (
            (world_x, world_y),
            (world_x - stone_w * 0.38, world_y),
            (world_x + stone_w * 0.38, world_y),
            (world_x, world_y - stone_h * 0.38),
            (world_x, world_y + stone_h * 0.38),
        )
        for sx, sy in samples:
            tx = int(sx // TILE_SIZE)
            ty = int(sy // TILE_SIZE)
            if self._tile_blocked(tx, ty):
                return False

        # Extra protection around the truck body.
        truck_cx = (35.0 + 0.5) * TILE_SIZE
        truck_cy = (3.0 + 0.5) * TILE_SIZE
        if abs(world_x - truck_cx) < TILE_SIZE * 1.05 and abs(world_y - truck_cy) < TILE_SIZE * 0.90:
            return False
        return True

    def _overlaps_existing(self, x, y, w, h, min_gap=7.0):
        """Keep stones separate enough to read as stepping stones, not walls."""
        for stone in self.stones:
            dx = abs(x - stone["x"])
            dy = abs(y - stone["y"])
            limit_x = (w + stone["width"]) * 0.40 + min_gap
            limit_y = (h + stone["height"]) * 0.40 + min_gap
            if dx < limit_x and dy < limit_y:
                return True
        return False

    @staticmethod
    def _catmull_rom(p0, p1, p2, p3, t):
        """Smooth a hand-authored route while keeping every endpoint fixed."""
        t2 = t * t
        t3 = t2 * t
        return (
            0.5 * ((2*p1[0]) + (-p0[0]+p2[0])*t +
                    (2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t2 +
                    (-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t3),
            0.5 * ((2*p1[1]) + (-p0[1]+p2[1])*t +
                    (2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t2 +
                    (-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t3)
        )

    def _smooth_route(self, waypoints):
        if len(waypoints) < 2:
            return list(waypoints)
        padded = [waypoints[0]] + list(waypoints) + [waypoints[-1]]
        out = []
        for i in range(1, len(padded)-2):
            p0, p1, p2, p3 = padded[i-1], padded[i], padded[i+1], padded[i+2]
            for j in range(10):
                out.append(self._catmull_rom(p0, p1, p2, p3, j/10.0))
        out.append(waypoints[-1])
        return out

    def generate_stone_path(self, waypoints, route_name):
        """Place one stone after another along one purposeful walking route."""
        smooth = self._smooth_route(waypoints)
        if len(smooth) < 2:
            return

        # Convert the smooth curve into approximately 38-54 px stepping intervals.
        # That keeps small natural gaps without producing disconnected rock fields.
        cumulative = [0.0]
        for i in range(1, len(smooth)):
            a, b = smooth[i-1], smooth[i]
            cumulative.append(cumulative[-1] + math.hypot(
                (b[0]-a[0]) * TILE_SIZE, (b[1]-a[1]) * TILE_SIZE
            ))
        total = cumulative[-1]
        spacing = self._rng.uniform(43.0, 50.0)
        distance = 0.0
        stone_index = 0

        while distance <= total + 0.1:
            # Locate the curve point at this distance.
            seg = 1
            while seg < len(cumulative) and cumulative[seg] < distance:
                seg += 1
            if seg >= len(cumulative):
                seg = len(cumulative) - 1
            prev_d = cumulative[seg-1]
            span = max(0.001, cumulative[seg] - prev_d)
            t = (distance - prev_d) / span
            ax, ay = smooth[seg-1]
            bx, by = smooth[seg]
            tx = ax + (bx-ax) * t
            ty = ay + (by-ay) * t

            # Controlled sideways variation, never enough to leave the route.
            if seg < len(smooth)-1:
                nx = -(smooth[seg+1][1] - smooth[seg-1][1])
                ny =  (smooth[seg+1][0] - smooth[seg-1][0])
            else:
                nx = -(smooth[seg][1] - smooth[seg-1][1])
                ny =  (smooth[seg][0] - smooth[seg-1][0])
            nlen = math.hypot(nx, ny) or 1.0
            nx /= nlen
            ny /= nlen
            lateral = self._rng.uniform(-5.0, 5.0)
            tx += (nx * lateral) / TILE_SIZE
            ty += (ny * lateral) / TILE_SIZE

            wx = tx * TILE_SIZE
            wy = ty * TILE_SIZE

            # Endpoints are retained when safe; interior stones have subtle size variation.
            width = self._rng.uniform(34.0, 47.0)
            height = self._rng.uniform(25.0, 35.0)
            if stone_index % 7 == 3:
                width *= 1.10
                height *= 1.05
            elif stone_index % 9 == 5:
                width *= 0.86
                height *= 0.90

            if self._spot_is_safe(wx, wy, width, height) and not self._overlaps_existing(wx, wy, width, height):
                palette = self._rng.choice(self.STONE_PALETTE)
                marks = []
                for _ in range(self._rng.randint(1, 2)):
                    marks.append((
                        self._rng.uniform(-0.20, 0.18),
                        self._rng.uniform(-0.18, 0.16),
                        self._rng.uniform(1.0, 2.0)
                    ))
                self.stones.append({
                    "x": wx,
                    "y": wy,
                    "width": width,
                    "height": height,
                    "rotation": math.radians(self._rng.uniform(-11.0, 11.0)),
                    "shape": self._rng.choice(self.SHAPES),
                    "main": palette[0],
                    "edge": palette[1],
                    "highlight": palette[2],
                    "mark_color": tuple(max(0, c - 17) for c in palette[0]),
                    "marks": marks,
                    "route": route_name,
                })

            # A tiny spacing variation prevents a ruler-straight rhythm.
            distance += spacing * self._rng.uniform(0.93, 1.08)
            stone_index += 1

    def _generate(self):
        # Important: these are the ONLY walkway routes. There is intentionally
        # no perimeter path, no random field of stones, and no border generator.
        for route_name, waypoints in self.ROUTES:
            self.generate_stone_path(waypoints, route_name)

    def draw_walkway(self, surf, cam_x, cam_y, zoom):
        """Draw the fixed stepping-stone collection in one ground pass."""
        for stone in self.stones:
            self.draw_stone(surf, stone, cam_x, cam_y, zoom)


class FruitTree:

    def __init__(self, tree_type, x, y):

        self.tree_type = tree_type

        self.x = x

        self.y = y

        self.has_fruits = True

        self.fruit_regrow_timer = 0

        self.fruit_regrow_time = 60

    def update(self, dt):

        if not self.has_fruits:

            self.fruit_regrow_timer += dt

            if self.fruit_regrow_timer >= self.fruit_regrow_time:

                self.has_fruits = True

                self.fruit_regrow_timer = 0

    def harvest(self, game_state, inventory):

        if self.has_fruits:

            self.has_fruits = False

            game_state.energy = max(0, game_state.energy - 10)

            if self.tree_type == "orange":

                inventory.add("orange", 1)

                game_state.add_exp(8)

                return "🍊 Harvested orange! Added to inventory! +8 XP, -10 energy"

            else:

                inventory.add("apple", 1)

                game_state.add_exp(6)

                return "🍎 Harvested apple! Added to inventory! +6 XP, -10 energy"

        return None

    def get_texture(self):

        if self.has_fruits:

            return TEX_ORANGE_TREE if self.tree_type == "orange" else TEX_APPLE_TREE

        else:

            return TEX_ORANGE_TREE_NO_FRUITS if self.tree_type == "orange" else TEX_APPLE_TREE_NO_FRUITS

class TrafficLight:

    def __init__(self, x, y):

        self.x = x

        self.y = y

        self.solved = False

    def get_texture(self):

        return TEX_LIGHT_GREEN if self.solved else TEX_LIGHT_RED

def generate_math_question():

    a = random.randint(2, 12)

    b = random.randint(2, 12)

    op = random.choice(["+", "-", "×"])

    if op == "+":

        answer = a + b

    elif op == "-":

        a, b = max(a, b), min(a, b)

        answer = a - b

    else:

        answer = a * b

    wrong_answers = set()

    while len(wrong_answers) < 3:

        delta = random.choice([-3, -2, -1, 1, 2, 3, 4, 5])

        w = answer + delta

        if w != answer and w >= 0:

            wrong_answers.add(w)

    options = list(wrong_answers) + [answer]

    random.shuffle(options)

    correct_idx = options.index(answer)

    return {

        "title": "🚦 Traffic Light Checkpoint! 🚦",

        "question": f"Solve to cross: {a} {op} {b} = ?",

        "options": [str(o) for o in options],

        "correct": correct_idx,

        "reward_money": 5,

        "reward_exp": 3

    }

class Gate:

    def __init__(self, x, y, width=2):

        self.x = x          # leftmost tile

        self.y = y

        self.width = width

        self.is_open = False

    def toggle(self):

        self.is_open = not self.is_open

    def get_texture(self):

        return TEX_GATE_OPEN if self.is_open else TEX_GATE_CLOSED

    def occupies(self, x, y):

        return y == self.y and self.x <= x < self.x + self.width

    def get_tile_texture(self):

        return TEX_GATE_OPEN_TILE if self.is_open else TEX_GATE_CLOSED_TILE

class QuestionPopup:

    def __init__(self, question_data, on_complete):

        self.active = True

        self.question_data = question_data

        self.on_complete = on_complete

        self.selected_option = -1

        self.show_result = False

        self.result_text = ""

        self.result_success = False

    def draw(self, surf):

        if not self.active:

            return None

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        overlay.fill((0,0,0))

        overlay.set_alpha(200)

        surf.blit(overlay, (0,0))

        panel_w, panel_h = 650, 450

        panel_x = (SCREEN_WIDTH - panel_w)//2

        panel_y = (SCREEN_HEIGHT - panel_h)//2

        pygame.draw.rect(surf, (50,50,70), (panel_x, panel_y, panel_w, panel_h), border_radius=15)

        pygame.draw.rect(surf, COLOR_GOLD, (panel_x, panel_y, panel_w, panel_h), 3, border_radius=15)

        font_big = pygame.font.Font(None, 32)

        title = font_big.render(self.question_data["title"], True, COLOR_GOLD)

        surf.blit(title, (panel_x+panel_w//2-title.get_width()//2, panel_y+20))

        font_quest = pygame.font.Font(None, 24)

        wrapped_question = self.wrap_text(self.question_data["question"], font_quest, panel_w-60)

        for i, line in enumerate(wrapped_question):

            qs = font_quest.render(line, True, COLOR_WHITE)

            surf.blit(qs, (panel_x+30, panel_y+80+i*30))

        option_y = panel_y + 150

        font_option = pygame.font.Font(None, 22)

        for i, opt in enumerate(self.question_data["options"]):

            rect = pygame.Rect(panel_x+30, option_y+i*50, panel_w-60, 42)

            if self.show_result:

                if i == self.question_data["correct"]:

                    color = (60,120,60)

                elif i == self.selected_option and not self.result_success:

                    color = (120,60,60)

                else:

                    color = (70,70,90)

            else:

                color = (80,80,110) if self.selected_option != i else (100,150,100)

            pygame.draw.rect(surf, color, rect, border_radius=8)

            pygame.draw.rect(surf, COLOR_GOLD, rect, 2, border_radius=8)

            prefix = ""

            if self.show_result:

                if i == self.question_data["correct"]:

                    prefix = "✓ "

                elif i == self.selected_option and not self.result_success:

                    prefix = "✗ "

            opt_text = f"{prefix}{chr(65+i)}. {opt}"

            txt = font_option.render(opt_text, True, COLOR_WHITE)

            surf.blit(txt, (rect.x+15, rect.y+12))

        if self.show_result:

            font_result = pygame.font.Font(None, 20)

            lines = self.result_text.split('\n')

            for i, line in enumerate(lines):

                res_surf = font_result.render(line, True, COLOR_WHITE if "CORRECT" in line else (255,200,100))

                surf.blit(res_surf, (panel_x+30, panel_y+panel_h-100+i*25))

            cont_rect = pygame.Rect(panel_x+panel_w//2-70, panel_y+panel_h-60, 140,40)

            pygame.draw.rect(surf, (60,140,60), cont_rect, border_radius=8)

            pygame.draw.rect(surf, COLOR_GOLD, cont_rect, 2, border_radius=8)

            cont_text = font_option.render("Continue →", True, COLOR_WHITE)

            surf.blit(cont_text, (cont_rect.x+15, cont_rect.y+10))

            return cont_rect

        return None

    def wrap_text(self, text, font, max_width):

        words = text.split()

        lines = []

        cur = []

        for w in words:

            cur.append(w)

            if font.size(' '.join(cur))[0] > max_width:

                cur.pop()

                lines.append(' '.join(cur))

                cur = [w]

        if cur:

            lines.append(' '.join(cur))

        return lines or [text]

    def handle_click(self, pos, game_state, inventory):

        if not self.active:

            return False

        panel_w, panel_h = 650, 450

        panel_x = (SCREEN_WIDTH - panel_w)//2

        panel_y = (SCREEN_HEIGHT - panel_h)//2

        if not self.show_result:

            option_y = panel_y + 150

            for i in range(len(self.question_data["options"])):

                rect = pygame.Rect(panel_x+30, option_y+i*50, panel_w-60, 42)

                if rect.collidepoint(pos):

                    self.selected_option = i

                    if i == self.question_data["correct"]:

                        self.result_success = True
                        play_procedural_action("correct")

                        game_state.add_exp(self.question_data["reward_exp"])

                        self.result_text = (
                            f"✓ CORRECT! You earned {self.question_data['reward_exp']} XP. "
                            f"No money reward for farming actions."
                        )

                    else:

                        self.result_success = False
                        play_procedural_action("wrong")

                        game_state.energy = max(0, game_state.energy - WRONG_ANSWER_ENERGY)
                        game_state.energy_used_today += WRONG_ANSWER_ENERGY

                        correct = self.question_data["options"][self.question_data["correct"]]

                        self.result_text = (
                            f"✗ WRONG! The correct answer is: {correct}\n"
                            f"-{WRONG_ANSWER_ENERGY} energy for the mistake."
                        )

                    self.show_result = True

                    return True

        elif self.show_result:

            cont_rect = pygame.Rect(panel_x+panel_w//2-70, panel_y+panel_h-60, 140,40)

            if cont_rect.collidepoint(pos):

                if self.on_complete:

                    self.on_complete(self.result_success)

                self.active = False

                return True

        return False

class DailyQuiz:

    def __init__(self, question_manager, questions_per_day=5):

        self.active = False

        self.quiz_taken_today = False

        self.question_manager = question_manager

        self.questions_per_day = questions_per_day

        self.question_queue = []

        self.question_index = 0

        self.current_question = None

        self.selected_option = -1

        self.show_result = False

        self.result_text = ""

        self.result_success = False

        self.last_day = -1

    def reset_new_day(self):

        self.active = False

        self.quiz_taken_today = False

        self.selected_option = -1

        self.show_result = False

        self.result_text = ""

        self.result_success = False

    def try_start_quiz(self, current_day):

        if self.active:

            return False

        if current_day != self.last_day:

            self.quiz_taken_today = False

        if self.quiz_taken_today and current_day == self.last_day:

            return False

        self.question_manager.set_phase("farm")
        questions = self.question_manager.get_daily_set(

            day=current_day,

            set_size=self.questions_per_day,

            title="Daily Farmer Quiz!",

            fallback_categories=("general",),

        )

        if not questions:
            self.last_day = current_day
            self.quiz_taken_today = True
            return False

        # Special Daily Quiz reward: every correct question pays exactly Nu. 20.
        for daily_question in questions:
            daily_question["reward_money"] = 20

        self.last_day = current_day

        self.active = True

        self.question_queue = questions

        self.question_index = 0

        self._load_current_question()

        return True

    def _load_current_question(self):

        self.current_question = self.question_queue[self.question_index]

        self.selected_option = -1

        self.show_result = False

        self.result_text = ""

        self.result_success = False

    def check_answer(self, option_index, game_state):

        if not self.current_question:

            return False

        if option_index == self.current_question["correct"]:

            self.result_success = True
            play_procedural_action("correct")

            game_state.money += self.current_question["reward_money"]

            game_state.add_exp(self.current_question["reward_exp"])

            self.result_text = (

                f"CORRECT! You earned "

                f"${self.current_question['reward_money']} and "

                f"{self.current_question['reward_exp']} XP!"

            )

        else:

            self.result_success = False
            play_procedural_action("wrong")

            game_state.energy = max(0, game_state.energy - WRONG_ANSWER_ENERGY)
            game_state.energy_used_today += WRONG_ANSWER_ENERGY

            correct = self.current_question["options"][

                self.current_question["correct"]

            ]

            self.result_text = (

                f"WRONG! The correct answer is: {correct}\n"

                f"-{WRONG_ANSWER_ENERGY} energy for the mistake.\n"

                f"Better luck tomorrow, farmer!"

            )

        # Mark this question as asked so it does not repeat until reset.

        self.question_manager.mark_asked(

            self.current_question.get("category", "daily"),

            self.current_question.get("id"),

        )

        return self.result_success

    def draw(self, surf):

        if not self.active or not self.current_question:

            return None

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        overlay.fill((0, 0, 0))

        overlay.set_alpha(200)

        surf.blit(overlay, (0, 0))

        panel_w, panel_h = 650, 450

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        pygame.draw.rect(

            surf,

            (50, 50, 70),

            (panel_x, panel_y, panel_w, panel_h),

            border_radius=15,

        )

        pygame.draw.rect(

            surf,

            COLOR_GOLD,

            (panel_x, panel_y, panel_w, panel_h),

            3,

            border_radius=15,

        )

        font_big = pygame.font.Font(None, 36)

        font_quest = pygame.font.Font(None, 24)

        font_opt = pygame.font.Font(None, 22)

        font_res = pygame.font.Font(None, 20)

        font_small = pygame.font.Font(None, 20)

        title = font_big.render("Daily Farmer Quiz!", True, COLOR_GOLD)

        surf.blit(

            title,

            (

                panel_x + panel_w // 2 - title.get_width() // 2,

                panel_y + 20,

            ),

        )

        if len(self.question_queue) > 1:

            progress_text = font_small.render(

                f"Question {self.question_index + 1}/{len(self.question_queue)}",

                True,

                (200, 200, 200),

            )

            surf.blit(

                progress_text,

                (

                    panel_x + panel_w - progress_text.get_width() - 25,

                    panel_y + 25,

                ),

            )

        wrapped = self.wrap_text(

            self.current_question["question"],

            font_quest,

            panel_w - 60,

        )

        for i, line in enumerate(wrapped):

            qs = font_quest.render(line, True, COLOR_WHITE)

            surf.blit(qs, (panel_x + 30, panel_y + 80 + i * 30))

        option_y = panel_y + 150

        for i, opt in enumerate(self.current_question["options"]):

            rect = pygame.Rect(

                panel_x + 30,

                option_y + i * 50,

                panel_w - 60,

                42,

            )

            if self.show_result:

                if i == self.current_question["correct"]:

                    color = (60, 120, 60)

                elif i == self.selected_option and not self.result_success:

                    color = (120, 60, 60)

                else:

                    color = (70, 70, 90)

            else:

                color = (

                    (80, 80, 110)

                    if self.selected_option != i

                    else (100, 150, 100)

                )

            pygame.draw.rect(surf, color, rect, border_radius=8)

            pygame.draw.rect(surf, COLOR_GOLD, rect, 2, border_radius=8)

            prefix = ""

            if self.show_result:

                if i == self.current_question["correct"]:

                    prefix = "V "

                elif i == self.selected_option and not self.result_success:

                    prefix = "X "

            txt = font_opt.render(

                f"{prefix}{chr(65 + i)}. {opt}",

                True,

                COLOR_WHITE,

            )

            surf.blit(txt, (rect.x + 15, rect.y + 12))

        if self.show_result:

            lines = self.result_text.split("\n")

            for i, line in enumerate(lines):

                res_surf = font_res.render(

                    line,

                    True,

                    COLOR_WHITE if "CORRECT" in line else (255, 200, 100),

                )

                surf.blit(

                    res_surf,

                    (

                        panel_x + 30,

                        panel_y + panel_h - 100 + i * 25,

                    ),

                )

        cont_rect = pygame.Rect(

            panel_x + panel_w // 2 - 90,

            panel_y + panel_h - 60,

            180,

            40,

        )

        pygame.draw.rect(surf, (60, 140, 60), cont_rect, border_radius=8)

        pygame.draw.rect(surf, COLOR_GOLD, cont_rect, 2, border_radius=8)

        if self.question_index + 1 < len(self.question_queue):

            cont_label = "Next Question ->"

        else:

            cont_label = "Continue Farming ->"

        cont_text = font_opt.render(cont_label, True, COLOR_WHITE)

        surf.blit(

            cont_text,

            (

                cont_rect.x + cont_rect.w // 2 - cont_text.get_width() // 2,

                cont_rect.y + cont_rect.h // 2 - cont_text.get_height() // 2,

            ),

        )

        return cont_rect

    def handle_click(self, pos, game_state):

        if not self.active:

            return False

        panel_w, panel_h = 650, 450

        panel_x = (SCREEN_WIDTH - panel_w) // 2

        panel_y = (SCREEN_HEIGHT - panel_h) // 2

        if not self.show_result:

            option_y = panel_y + 150

            for i in range(len(self.current_question["options"])):

                rect = pygame.Rect(

                    panel_x + 30,

                    option_y + i * 50,

                    panel_w - 60,

                    42,

                )

                if rect.collidepoint(pos):

                    self.selected_option = i

                    self.check_answer(i, game_state)

                    self.show_result = True

                    return True

        else:

            cont_rect = pygame.Rect(

                panel_x + panel_w // 2 - 90,

                panel_y + panel_h - 60,

                180,

                40,

            )

            if cont_rect.collidepoint(pos):

                if self.question_index + 1 < len(self.question_queue):

                    self.question_index += 1

                    self._load_current_question()

                else:

                    self.active = False

                    self.quiz_taken_today = True

                    self.current_question = None

                return True

        return False

    def wrap_text(self, text, font, max_width):

        words = text.split()

        lines = []

        cur = []

        for w in words:

            cur.append(w)

            if font.size(" ".join(cur))[0] > max_width:

                cur.pop()

                lines.append(" ".join(cur))

                cur = [w]

        if cur:

            lines.append(" ".join(cur))

        return lines or [text]

class GameState:

    def __init__(self):

        self.day_time = 8.0

        self.day = 1

        self.weather = "sunny"

        self.weather_timer = random.randint(30,90)

        self.money = 500

        self.exp = 0

        self.level = 1

        self.exp_needed = 100

        self.energy = 100

        self.max_energy = 100

        self.health = 100

        self.max_health = 100

        self.season = Season.SPRING

        self.season_timer = 0

        self.achievements = []

        self.tutorial_shown = False

        self.inventory = None

        self.zoom = 1.0

        self.day_changed = False

        self.last_day = 1

        self.energy_used_today = 0

        self.quiz_reminder_shown = False  # Fixed: Initialize here
        self.player_name = ""
        self.player_grade = "Medium"
        self.player_character = "boy"
        self.certificate_ready = False
        self.certificate_awarded = False

    def update(self, dt):

        old_day = int(self.day_time)

        self.day_time += dt/DAY_LENGTH*24

        new_day = int(self.day_time)

        if new_day > old_day and new_day <= 24:

            self.day_changed = True

            self.last_day = self.day

        else:

            self.day_changed = False

        if self.day_time >= 24:

            self.day_time -= 24

            self.day += 1

            self.energy_used_today = 0

            self.season_timer += 1

            if self.season_timer >= 28:

                self.season_timer = 0

                seasons = list(Season)

                self.season = seasons[(self.season.value+1)%len(seasons)]

                self.update_grass_texture()

            self.weather = random.choice(WEATHER_TYPES)

        self.weather_timer -= dt

        if self.weather_timer <= 0:

            self.weather = random.choice(WEATHER_TYPES)

            self.weather_timer = random.randint(30,90)

        if self.health < self.max_health:

            self.health = min(self.max_health, self.health + dt*2)

    def update_grass_texture(self):

        global TEX_GRASS

        TEX_GRASS = ArtEngine.create_grass_seasonal(self.season.name.lower())

    def get_time_str(self):

        h = int(self.day_time)

        m = int((self.day_time%1)*60)

        return f"{h:02d}:{m:02d}"

    def get_light_factor(self):

        if 6 <= self.day_time < 18:

            return 1.0 - abs(self.day_time-12)/12*0.4

        return 0.2

    def add_exp(self, amt):

        # Level 10 is the final level of the game.
        if self.level >= MAX_GAME_LEVEL:
            self.level = MAX_GAME_LEVEL
            self.exp = 0
            return

        self.exp += amt

        while self.exp >= self.exp_needed and self.level < MAX_GAME_LEVEL:

            self.level += 1

            self.exp -= self.exp_needed

            if self.level >= MAX_GAME_LEVEL:
                self.level = MAX_GAME_LEVEL
                self.exp = 0
                self.certificate_ready = True
                self.achievements.append("🏆 Completed all 10 levels!")
                break

            self.exp_needed = int(self.exp_needed * 1.2)

            # Keep the original 100/100 energy and health.
            # Leveling up changes progression only; it does not change the HUD stats.
            self.max_energy = 100
            self.max_health = 100
            self.energy = min(self.energy, self.max_energy)
            self.health = min(self.health, self.max_health)

            self.achievements.append(f"🎉 Reached level {self.level}!")

    def zoom_in(self):

        self.zoom = min(MAX_ZOOM, self.zoom + ZOOM_SPEED)

    def zoom_out(self):

        self.zoom = max(MIN_ZOOM, self.zoom - ZOOM_SPEED)

class ParticleSystem:

    def __init__(self):

        self.particles = []

    def emit(self, x, y, color, count=5, lifetime=0.5):

        for _ in range(count):

            self.particles.append({

                'x': x, 'y': y,

                'vx': random.uniform(-30,30), 'vy': random.uniform(-30,0),

                'life': lifetime, 'color': color, 'size': random.randint(2,4)

            })

    def update(self, dt):

        for p in self.particles[:]:

            p['x'] += p['vx']*dt

            p['y'] += p['vy']*dt

            p['life'] -= dt

            if p['life'] <= 0:

                self.particles.remove(p)

    def draw(self, surf, cam_x, cam_y, zoom):

        for p in self.particles:

            alpha = int(255 * p['life'] / 0.5)

            try:

                col = (*p['color'], alpha)

                x = (p['x'] - cam_x) * zoom

                y = (p['y'] - cam_y) * zoom

                sz = max(1, int(p['size'] * zoom))

                pygame.draw.circle(surf, col[:3], (int(x), int(y)), sz)

            except:

                pass

class PondSystem:
    """Procedural, self-contained natural pond for the ZHING NOR farm.

    The pond uses only Pygame primitives, so it has no external asset paths.
    Water is non-walkable, while the irregular shoreline remains walkable.
    """

    def __init__(self, world_width, world_height, tile_size, tiles, collision,
                 seed=7319, center_x=None, center_y=None, radius_x=None, radius_y=None):
        self.world_width = world_width
        self.world_height = world_height
        self.tile_size = tile_size
        self.rng = random.Random(seed)
        self.time = 0.0

        # Main-farm placement: directly above the Cow Farm (x=28..38, y=20..28)
        # and Hen Farm (x=20..26, y=23..28). These values leave the animal
        # enclosures and the crop field untouched.
        self.center_x = (28.0 if center_x is None else center_x) * tile_size
        self.center_y = (15.8 if center_y is None else center_y) * tile_size
        self.radius_x = (8.0 if radius_x is None else radius_x) * tile_size
        self.radius_y = (3.75 if radius_y is None else radius_y) * tile_size
        self.render_scale = 4  # supersampled 4x artwork for crisp downscaling

        self.outer_points = self._make_shape(32, 1.0)
        self.water_points = self._make_shape(32, 0.82)
        self.deep_points = self._make_shape(32, 0.56)

        self.bounds = self._polygon_bounds(self.outer_points)
        self.water_bounds = self._polygon_bounds(self.water_points)

        self.ripples = []
        self.lily_pads = []
        self.frogs = []
        self.ducks = []
        self.butterflies = []
        self.dragonflies = []
        self.fish = []
        self.reeds = []
        self.cattails = []
        self.flowers = []
        self.rocks = []
        self.grass_clumps = []

        self._populate_details()
        self._water_collision_cells = self._build_collision_cells(tiles, collision)
        self.apply_collision(collision, tiles)
        self._static_surface, self._static_origin = self._build_4k_static_surface()

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------
    def _make_shape(self, count, scale):
        pts = []
        for i in range(count):
            angle = (math.tau * i / count) - math.pi / 2
            # Several low-frequency variations make the shoreline organic,
            # asymmetric and gently irregular rather than circular.
            wave = (
                1.0
                + 0.075 * math.sin(angle * 3.0 + 0.7)
                + 0.055 * math.sin(angle * 5.0 - 1.2)
                + 0.035 * math.cos(angle * 7.0 + 0.4)
            )
            x = self.center_x + math.cos(angle) * self.radius_x * scale * wave
            y = self.center_y + math.sin(angle) * self.radius_y * scale * (1.0 + 0.045 * math.sin(angle * 4.0))
            pts.append((int(x), int(y)))
        return pts

    @staticmethod
    def _polygon_bounds(points):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        return min(xs), min(ys), max(xs), max(ys)

    @staticmethod
    def _point_in_polygon(point, polygon):
        x, y = point
        inside = False
        j = len(polygon) - 1
        for i in range(len(polygon)):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            crosses = ((yi > y) != (yj > y))
            if crosses:
                denom = (yj - yi) or 1
                x_intersection = (xj - xi) * (y - yi) / denom + xi
                if x < x_intersection:
                    inside = not inside
            j = i
        return inside

    def _inside_water_world(self, x, y):
        return self._point_in_polygon((x, y), self.water_points)

    def _inside_deep_world(self, x, y):
        return self._point_in_polygon((x, y), self.deep_points)

    def _build_collision_cells(self, tiles, collision):
        cells = set()
        min_x, min_y, max_x, max_y = self.water_bounds
        x1 = max(0, int(min_x // self.tile_size) - 1)
        x2 = min(self.world_width - 1, int(max_x // self.tile_size) + 1)
        y1 = max(0, int(min_y // self.tile_size) - 1)
        y2 = min(self.world_height - 1, int(max_y // self.tile_size) + 1)

        for ty in range(y1, y2 + 1):
            for tx in range(x1, x2 + 1):
                # Four samples stop the player from slipping through a corner
                # of the irregular shoreline while leaving the shallow shore open.
                samples = [
                    ((tx + 0.50) * self.tile_size, (ty + 0.50) * self.tile_size),
                    ((tx + 0.32) * self.tile_size, (ty + 0.50) * self.tile_size),
                    ((tx + 0.68) * self.tile_size, (ty + 0.50) * self.tile_size),
                    ((tx + 0.50) * self.tile_size, (ty + 0.68) * self.tile_size),
                ]
                water_hits = sum(self._inside_water_world(px, py) for px, py in samples)
                if water_hits >= 2:
                    # Never overwrite existing soil/structure collision.
                    if tiles[ty][tx] != "SOIL" and not collision[ty][tx]:
                        cells.add((tx, ty))
        return cells

    def apply_collision(self, collision, tiles):
        for tx, ty in self._water_collision_cells:
            if 0 <= tx < self.world_width and 0 <= ty < self.world_height:
                # TileType.SOIL is an Enum in main.py; comparing its name keeps
                # this module independent from main.py and avoids circular imports.
                if getattr(tiles[ty][tx], "name", str(tiles[ty][tx])) == "SOIL":
                    continue
                collision[ty][tx] = True

    # ------------------------------------------------------------------
    # Natural detail placement
    # ------------------------------------------------------------------
    def _random_point_in_ring(self, inner=0.0, outer=1.0):
        for _ in range(200):
            angle = self.rng.random() * math.tau
            r = math.sqrt(self.rng.uniform(inner * inner, outer * outer))
            x = self.center_x + math.cos(angle) * self.radius_x * r
            y = self.center_y + math.sin(angle) * self.radius_y * r
            if self._inside_water_world(x, y):
                return x, y
        return self.center_x, self.center_y

    def _random_shore_point(self):
        for _ in range(100):
            angle = self.rng.random() * math.tau
            r = self.rng.uniform(0.90, 1.08)
            x = self.center_x + math.cos(angle) * self.radius_x * r
            y = self.center_y + math.sin(angle) * self.radius_y * r
            if not self._inside_water_world(x, y) and self._point_in_polygon((x, y), self._expanded_water(34)):
                return x, y, angle
        return self.center_x, self.center_y, 0.0

    def _expanded_water(self, padding):
        # Approximate outer shoreline region using an ellipse; this is only for
        # detail placement and never participates in player collision.
        pts = []
        for i in range(32):
            a = math.tau * i / 32
            pts.append((
                self.center_x + math.cos(a) * (self.radius_x * 0.84 + padding),
                self.center_y + math.sin(a) * (self.radius_y * 0.84 + padding),
            ))
        return pts

    def _populate_details(self):
        # Lily pads: sparse, varied and clustered.
        for _ in range(24):
            x, y = self._random_point_in_ring(0.18, 0.82)
            self.lily_pads.append({
                "x": x,
                "y": y,
                "r": self.rng.randint(9, 18),
                "angle": self.rng.uniform(0, math.tau),
                "flower": False,
            })

        # Peaceful wildlife, deliberately small in number.
        for _ in range(4):
            x, y = self._random_point_in_ring(0.25, 0.72)
            self.ducks.append({"x": x, "y": y, "phase": self.rng.uniform(0, math.tau), "speed": self.rng.uniform(7, 13)})
        for _ in range(5):
            x, y = self._random_point_in_ring(0.30, 0.78)
            self.frogs.append({"x": x, "y": y, "phase": self.rng.uniform(0, math.tau), "pad": self.rng.random() < 0.7})
        for _ in range(5):
            x, y = self._random_point_in_ring(0.35, 0.90)
            self.butterflies.append({"x": x, "y": y, "phase": self.rng.uniform(0, math.tau), "speed": self.rng.uniform(7, 12)})
        for _ in range(6):
            x, y = self._random_point_in_ring(0.45, 0.90)
            self.dragonflies.append({"x": x, "y": y, "phase": self.rng.uniform(0, math.tau), "speed": self.rng.uniform(8, 15)})
        for _ in range(7):
            x, y = self._random_point_in_ring(0.25, 0.75)
            self.fish.append({"x": x, "y": y, "phase": self.rng.uniform(0, math.tau), "speed": self.rng.uniform(9, 16)})

        # Shoreline vegetation is intentionally clumped instead of evenly spaced.
        for _ in range(30):
            x, y, angle = self._random_shore_point()
            self.reeds.append({"x": x, "y": y, "angle": angle, "phase": self.rng.uniform(0, math.tau)})
        for _ in range(18):
            x, y, angle = self._random_shore_point()
            self.cattails.append({"x": x, "y": y, "angle": angle, "phase": self.rng.uniform(0, math.tau)})
        for _ in range(18):
            x, y, _ = self._random_shore_point()
            self.rocks.append({"x": x, "y": y, "r": self.rng.randint(4, 9)})
        for _ in range(36):
            x, y, _ = self._random_shore_point()
            self.grass_clumps.append({"x": x, "y": y, "phase": self.rng.uniform(0, math.tau)})

        for _ in range(12):
            x, y = self._random_point_in_ring(0.25, 0.78)
            self.ripples.append({"x": x, "y": y, "phase": self.rng.uniform(0, math.tau), "size": self.rng.randint(8, 18)})

    def _build_4k_static_surface(self):
        """Build the pond's non-animated art at 4x resolution once.

        The game still displays it at the current camera/zoom, but the pond
        itself is authored at supersampled resolution so curved edges, rings
        and shoreline layers stay crisp when scaled down.
        """
        margin = 14
        min_x, min_y, max_x, max_y = self.bounds
        ox = min_x - margin
        oy = min_y - margin
        w = max(1, max_x - min_x + margin * 2)
        h = max(1, max_y - min_y + margin * 2)
        rs = self.render_scale
        surf = pygame.Surface((w * rs, h * rs), pygame.SRCALPHA)

        def local(points):
            return [((x - ox) * rs, (y - oy) * rs) for x, y in points]

        outer = local(self.outer_points)
        water = local(self.water_points)
        deep = local(self.deep_points)
        inner_shore = local(self._make_shape(32, 0.91))
        shallow = local(self._make_shape(32, 0.87))

        # Soft ground shadow / depth.
        shadow = [(x + 8 * rs, y + 10 * rs) for x, y in outer]
        pygame.draw.polygon(surf, (31, 48, 27, 135), shadow)

        # Multi-layer natural shoreline.
        pygame.draw.polygon(surf, (104, 73, 43), outer)
        pygame.draw.polygon(surf, (171, 132, 76), outer)
        pygame.draw.polygon(surf, (101, 154, 92), inner_shore)

        # Rich blue-green water with a deeper center.
        pygame.draw.polygon(surf, (70, 151, 151), water)
        pygame.draw.polygon(surf, (49, 113, 119), deep)

        # Subtle concentric depth bands.
        pygame.draw.lines(surf, (101, 182, 173, 190), True, shallow, 2 * rs)
        pygame.draw.lines(surf, (74, 143, 145, 150), True, deep, 1 * rs)

        # Tiny high-resolution water glints for a polished finish.
        glint_rng = random.Random(9137)
        for _ in range(75):
            for _attempt in range(20):
                gx = self.center_x + glint_rng.uniform(-self.radius_x * 0.72, self.radius_x * 0.72)
                gy = self.center_y + glint_rng.uniform(-self.radius_y * 0.72, self.radius_y * 0.72)
                if self._inside_water_world(gx, gy):
                    lx, ly = int((gx - ox) * rs), int((gy - oy) * rs)
                    length = glint_rng.randint(5, 18) * rs
                    pygame.draw.line(surf, (175, 220, 211, glint_rng.randint(45, 95)),
                                     (lx, ly), (lx + length, ly), max(1, rs))
                    break

        return surf, (ox, oy)

    # ------------------------------------------------------------------
    # Animation
    # ------------------------------------------------------------------
    def update(self, dt):
        self.time += dt

        # Slow duck swimming inside the pond.
        for duck in self.ducks:
            duck["phase"] += dt * 0.45
            duck["x"] += math.cos(duck["phase"]) * duck["speed"] * dt
            duck["y"] += math.sin(duck["phase"] * 0.71) * duck["speed"] * 0.55 * dt
            # Keep ducks inside the water shape.
            if not self._inside_water_world(duck["x"], duck["y"]):
                duck["phase"] += math.pi * 0.75
                duck["x"] -= math.cos(duck["phase"]) * duck["speed"] * dt * 2
                duck["y"] -= math.sin(duck["phase"] * 0.71) * duck["speed"] * 0.55 * dt * 2

        # Gentle insect motion.
        for insect in self.butterflies:
            insect["phase"] += dt * 1.5
        for insect in self.dragonflies:
            insect["phase"] += dt * 1.8
        for frog in self.frogs:
            frog["phase"] += dt * 1.2
        for fish in self.fish:
            fish["phase"] += dt * 1.4

        # Reeds/grass sway phase is time-based, so no per-frame object mutation is needed.

    # ------------------------------------------------------------------
    # Rendering helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _screen_point(p, cam_x, cam_y, zoom):
        return int((p[0] - cam_x) * zoom), int((p[1] - cam_y) * zoom)

    def _visible(self, cam_x, cam_y, zoom):
        min_x, min_y, max_x, max_y = self.bounds
        sw = pygame.display.get_surface().get_width()
        sh = pygame.display.get_surface().get_height()
        return not (
            (max_x - cam_x) * zoom < -80
            or (min_x - cam_x) * zoom > sw + 80
            or (max_y - cam_y) * zoom < -80
            or (min_y - cam_y) * zoom > sh + 80
        )

    def draw(self, surf, cam_x, cam_y, zoom):
        if not self._visible(cam_x, cam_y, zoom):
            return

        outer = [self._screen_point(p, cam_x, cam_y, zoom) for p in self.outer_points]
        water = [self._screen_point(p, cam_x, cam_y, zoom) for p in self.water_points]
        deep = [self._screen_point(p, cam_x, cam_y, zoom) for p in self.deep_points]

        # Blit the supersampled 4K-quality static pond artwork.
        ox, oy = self._static_origin
        static_w = max(1, int(self._static_surface.get_width() / self.render_scale * zoom))
        static_h = max(1, int(self._static_surface.get_height() / self.render_scale * zoom))
        static_img = pygame.transform.smoothscale(self._static_surface, (static_w, static_h))
        static_x = int((ox - cam_x) * zoom)
        static_y = int((oy - cam_y) * zoom)
        surf.blit(static_img, (static_x, static_y))

        self._draw_fish(surf, cam_x, cam_y, zoom)
        self._draw_water_ripples(surf, cam_x, cam_y, zoom)
        self._draw_lily_pads(surf, cam_x, cam_y, zoom)
        self._draw_ducks(surf, cam_x, cam_y, zoom)
        self._draw_frogs(surf, cam_x, cam_y, zoom)
        self._draw_shore_details(surf, cam_x, cam_y, zoom)
        self._draw_insects(surf, cam_x, cam_y, zoom)

    def _draw_water_ripples(self, surf, cam_x, cam_y, zoom):
        for r in self.ripples:
            pulse = 0.72 + 0.28 * math.sin(self.time * 1.5 + r["phase"])
            rr = max(3, int(r["size"] * zoom * pulse))
            sx, sy = self._screen_point((r["x"], r["y"]), cam_x, cam_y, zoom)
            pygame.draw.ellipse(surf, (143, 201, 190), (sx - rr, sy - rr // 3, rr * 2, max(2, rr // 2)), 1)

    def _draw_fish(self, surf, cam_x, cam_y, zoom):
        for f in self.fish:
            if not self._inside_water_world(f["x"], f["y"]):
                continue
            sx, sy = self._screen_point((f["x"], f["y"]), cam_x, cam_y, zoom)
            direction = 1 if math.sin(f["phase"]) >= 0 else -1
            w = max(3, int(10 * zoom))
            h = max(2, int(5 * zoom))
            pygame.draw.ellipse(surf, (71, 101, 94), (sx - w // 2, sy - h // 2, w, h))
            pygame.draw.polygon(surf, (71, 101, 94), [
                (sx - direction * w // 2, sy),
                (sx - direction * w, sy - h),
                (sx - direction * w, sy + h),
            ])

    def _draw_lily_pads(self, surf, cam_x, cam_y, zoom):
        for pad in self.lily_pads:
            sx, sy = self._screen_point((pad["x"], pad["y"]), cam_x, cam_y, zoom)
            r = max(4, int(pad["r"] * zoom))
            pygame.draw.ellipse(surf, (55, 126, 70), (sx - r, sy - r // 2, r * 2, r))
            pygame.draw.arc(surf, (35, 92, 53), (sx - r, sy - r // 2, r * 2, r), 0.2, 1.0, max(1, int(zoom)))

    def _draw_ducks(self, surf, cam_x, cam_y, zoom):
        for duck in self.ducks:
            sx, sy = self._screen_point((duck["x"], duck["y"]), cam_x, cam_y, zoom)
            bob = int(math.sin(self.time * 2.0 + duck["phase"]) * 1.2 * zoom)
            z = max(0.6, zoom)
            pygame.draw.ellipse(surf, (231, 229, 197), (sx - int(12 * z), sy - int(5 * z) + bob, int(24 * z), int(10 * z)))
            pygame.draw.circle(surf, (242, 240, 208), (sx + int(8 * z), sy - int(5 * z) + bob), max(2, int(5 * z)))
            pygame.draw.polygon(surf, (226, 145, 50), [
                (sx + int(12 * z), sy - int(5 * z) + bob),
                (sx + int(18 * z), sy - int(3 * z) + bob),
                (sx + int(12 * z), sy - int(1 * z) + bob),
            ])
            # Duck wake.
            pygame.draw.arc(surf, (156, 202, 195), (sx - int(17 * z), sy + int(4 * z), int(30 * z), int(7 * z)), math.pi, math.tau, 1)

    def _draw_frogs(self, surf, cam_x, cam_y, zoom):
        for frog in self.frogs:
            sx, sy = self._screen_point((frog["x"], frog["y"]), cam_x, cam_y, zoom)
            bob = int(abs(math.sin(self.time * 1.4 + frog["phase"])) * 1.5 * zoom)
            r = max(2, int(5 * zoom))
            pygame.draw.ellipse(surf, (65, 125, 63), (sx - r, sy - r + bob, r * 2, r * 2))
            pygame.draw.circle(surf, (83, 143, 73), (sx - r // 2, sy - r + bob), max(1, r // 2))
            pygame.draw.circle(surf, (83, 143, 73), (sx + r // 2, sy - r + bob), max(1, r // 2))
            pygame.draw.circle(surf, (25, 35, 25), (sx - r // 2, sy - r + bob), 1)
            pygame.draw.circle(surf, (25, 35, 25), (sx + r // 2, sy - r + bob), 1)

    def _draw_shore_details(self, surf, cam_x, cam_y, zoom):
        for rock in self.rocks:
            sx, sy = self._screen_point((rock["x"], rock["y"]), cam_x, cam_y, zoom)
            r = max(2, int(rock["r"] * zoom))
            pygame.draw.ellipse(surf, (102, 103, 86), (sx - r, sy - r // 2, r * 2, r))
            pygame.draw.ellipse(surf, (143, 142, 119), (sx - r // 2, sy - r // 2, r, max(2, r // 2)), 1)

        for grass in self.grass_clumps:
            sx, sy = self._screen_point((grass["x"], grass["y"]), cam_x, cam_y, zoom)
            sway = math.sin(self.time * 1.5 + grass["phase"]) * 2.0 * zoom
            for i in range(3):
                x = sx + int((i - 1) * 3 * zoom)
                pygame.draw.line(surf, (58, 118, 57), (x, sy), (x + int(sway), sy - int((7 + i * 2) * zoom)), max(1, int(zoom)))

        for reed in self.reeds:
            sx, sy = self._screen_point((reed["x"], reed["y"]), cam_x, cam_y, zoom)
            sway = math.sin(self.time * 1.4 + reed["phase"]) * 3.5 * zoom
            for i in range(3):
                dx = int((i - 1) * 4 * zoom)
                pygame.draw.line(surf, (67, 112, 58), (sx + dx, sy), (sx + dx + int(sway), sy - int((22 + i * 4) * zoom)), max(1, int(2 * zoom)))

        for cattail in self.cattails:
            sx, sy = self._screen_point((cattail["x"], cattail["y"]), cam_x, cam_y, zoom)
            sway = math.sin(self.time * 1.2 + cattail["phase"]) * 3.0 * zoom
            pygame.draw.line(surf, (65, 105, 52), (sx, sy), (sx + int(sway), sy - int(30 * zoom)), max(1, int(2 * zoom)))
            pygame.draw.ellipse(surf, (119, 75, 45), (sx + int(sway) - max(2, int(3 * zoom)), sy - int(34 * zoom), max(5, int(6 * zoom)), max(10, int(13 * zoom))))


    def _draw_insects(self, surf, cam_x, cam_y, zoom):
        for insect in self.butterflies:
            x = insect["x"] + math.sin(self.time * 1.2 + insect["phase"]) * 10
            y = insect["y"] + math.cos(self.time * 1.7 + insect["phase"]) * 7
            sx, sy = self._screen_point((x, y), cam_x, cam_y, zoom)
            r = max(1, int(2.5 * zoom))
            pygame.draw.ellipse(surf, (225, 182, 90), (sx - r * 2, sy - r, r * 2, r * 2))
            pygame.draw.ellipse(surf, (242, 214, 155), (sx, sy - r, r * 2, r * 2))

        for insect in self.dragonflies:
            x = insect["x"] + math.sin(self.time * 1.1 + insect["phase"]) * 12
            y = insect["y"] + math.cos(self.time * 1.5 + insect["phase"]) * 9
            sx, sy = self._screen_point((x, y), cam_x, cam_y, zoom)
            ln = max(3, int(7 * zoom))
            pygame.draw.line(surf, (111, 165, 177), (sx - ln, sy - 2), (sx + ln, sy + 2), max(1, int(zoom)))
            pygame.draw.line(surf, (142, 190, 196), (sx - ln // 2, sy), (sx + ln // 2, sy), max(1, int(zoom)))



class CherryTreeSwing:
    """Mature cherry blossom tree with a compact, hand-shaped silhouette and swing.

    The pond and the rest of the game are intentionally untouched.  The tree uses
    the pond's existing world bounds only to keep its placement beside the pond.
    """

    def __init__(self, tile_size, x=None, y=None, pond=None):
        self.tile_size = tile_size
        self.scale = 4
        self.time = 0.0
        self.swing_angle = 0.0
        self.swing_speed = 0.78
        self.swing_amplitude = 0.045

        # Preserve the current pond-relative placement used by the user's game.
        if pond is not None:
            pond_right = max(p[0] for p in pond.outer_points)
            self.x = pond_right + 50.0
            self.y = pond.center_y + 12.0
        else:
            self.x = (35.7 if x is None else x) * tile_size
            self.y = (14.0 if y is None else y) * tile_size

        self.base_tile = (int(self.x / self.tile_size), int(self.y / self.tile_size))
        self._build_static_art()

    @staticmethod
    def _quad(a, b, c, steps=12):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1.0 - t
            pts.append((u*u*a[0] + 2*u*t*b[0] + t*t*c[0],
                        u*u*a[1] + 2*u*t*b[1] + t*t*c[1]))
        return pts

    def _filled_limb(self, surf, points, widths, color, S):
        """One continuous filled wood ribbon; avoids stick-like branch construction."""
        left, right = [], []
        for i, (x, y) in enumerate(points):
            if i == 0:
                dx, dy = points[1][0]-x, points[1][1]-y
            elif i == len(points)-1:
                dx, dy = x-points[i-1][0], y-points[i-1][1]
            else:
                dx = points[i+1][0]-points[i-1][0]
                dy = points[i+1][1]-points[i-1][1]
            ln = max(0.001, math.hypot(dx, dy))
            nx, ny = -dy/ln, dx/ln
            hw = widths[i] * 0.5
            left.append((int((x+nx*hw)*S), int((y+ny*hw)*S)))
            right.append((int((x-nx*hw)*S), int((y-ny*hw)*S)))
        pygame.draw.polygon(surf, color, left + list(reversed(right)))
        pygame.draw.circle(surf, color, (int(points[0][0]*S), int(points[0][1]*S)), max(1,int(widths[0]*S/2)))
        pygame.draw.circle(surf, color, (int(points[-1][0]*S), int(points[-1][1]*S)), max(1,int(widths[-1]*S/2)))

    def _root_mass(self, surf, upper, lower, color, S):
        """Broad low root silhouette from two curved boundaries."""
        top, bottom = [], []
        for i in range(len(upper)-1):
            a, b = upper[i], upper[i+1]
            ctrl = ((a[0]+b[0])*0.5, (a[1]+b[1])*0.5 - 2.5)
            top.extend(self._quad(a, ctrl, b, 8)[:-1])
        top.append(upper[-1])
        for i in range(len(lower)-1):
            a, b = lower[i], lower[i+1]
            ctrl = ((a[0]+b[0])*0.5, (a[1]+b[1])*0.5 + 2.5)
            bottom.extend(self._quad(a, ctrl, b, 8)[:-1])
        bottom.append(lower[-1])
        pygame.draw.polygon(surf, color, [(int(x*S), int(y*S)) for x,y in top + list(reversed(bottom))])

    def _flower(self, surf, x, y, r, col, S, rng):
        for k in range(5):
            a = math.tau*k/5.0 + rng.uniform(-0.10,0.10)
            pygame.draw.circle(surf, col,
                (int((x+math.cos(a)*r*0.95)*S), int((y+math.sin(a)*r*0.95)*S)),
                max(1,int(r*0.58*S)))
        pygame.draw.circle(surf, (248,202,112,240), (int(x*S),int(y*S)), max(1,int(r*.72*S)))

    def _build_static_art(self):
        S = self.scale
        # SAME compact footprint as the earlier, better-looking tree.
        self.w, self.h = int(250*S), int(285*S)
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        sc = lambda v: max(1, int(round(v*S)))
        pt = lambda x,y: (int(round(x*S)), int(round(y*S)))

        # Ground contact only.
        pygame.draw.ellipse(surf, (39,48,31,70), (sc(38),sc(248),sc(174),sc(20)))

        bark_dark = (53,34,31,255)
        bark_mid = (88,53,39,255)
        bark_warm = (126,72,42,255)
        bark_light = (171,101,55,190)
        bark_shadow = (48,30,29,205)

        # --------------------------------------------------------------
        # ROOT FLARES FIRST: six broad masses that disappear underneath
        # the swollen trunk.  They are short, low, and rounded at the tips.
        # --------------------------------------------------------------
        roots = [
            ([(111,238),(99,246),(87,252),(75,255)], [(75,263),(66,263),(59,260)]),
            ([(116,244),(106,252),(97,259),(89,263)], [(89,271),(80,272),(73,269)]),
            ([(124,247),(119,258),(113,265)], [(113,274),(104,276),(97,273)]),
            ([(145,247),(151,257),(158,265)], [(158,275),(168,276),(177,272)]),
            ([(154,243),(166,250),(178,255)], [(179,266),(188,267),(198,263)]),
            ([(160,238),(174,245),(187,249)], [(188,259),(198,260),(207,256)]),
        ]
        for upper, lower in roots:
            self._root_mass(surf, upper, lower, bark_dark, S)
            inner_upper=[(x, y-1.2) for x,y in upper]
            inner_lower=[(x, y-1.0) for x,y in lower]
            self._root_mass(surf, inner_upper, inner_lower, bark_mid, S)

        # A swollen continuous buttress base. This is intentionally wide and
        # sits over the root inner ends so trunk -> flare -> root reads as one tree.
        pygame.draw.polygon(surf, bark_dark, [pt(91,246),pt(99,228),pt(110,216),pt(121,213),
                                                pt(137,214),pt(151,220),pt(164,236),pt(168,249),
                                                pt(157,258),pt(139,261),pt(116,259),pt(98,256)])
        pygame.draw.polygon(surf, bark_mid, [pt(101,247),pt(108,231),pt(118,220),pt(130,218),
                                              pt(143,221),pt(154,234),pt(158,247),pt(151,254),
                                              pt(135,257),pt(116,254)])
        pygame.draw.polygon(surf, bark_warm, [pt(111,248),pt(116,233),pt(124,222),pt(133,220),
                                                pt(141,225),pt(147,238),pt(145,251),pt(134,254),pt(120,252)])

        # --------------------------------------------------------------
        # ONE LARGE OLD TRUNK.  Wide base -> controlled taper -> crown.
        # --------------------------------------------------------------
        trunk = [pt(101,249),pt(98,238),pt(103,225),pt(109,211),pt(111,195),
                 pt(109,181),pt(112,166),pt(118,151),pt(124,138),pt(132,126),
                 pt(141,118),pt(151,119),pt(157,128),pt(157,141),pt(153,155),
                 pt(151,171),pt(154,187),pt(160,202),pt(166,217),pt(168,231),
                 pt(166,243),pt(160,252),pt(146,258),pt(127,260),pt(111,256)]
        pygame.draw.polygon(surf, bark_dark, trunk)

        # Large warm inner wood plane, not stripes.
        inner = [pt(113,248),pt(110,235),pt(115,218),pt(119,201),pt(117,185),
                 pt(121,168),pt(127,151),pt(133,137),pt(141,126),pt(149,123),
                 pt(151,137),pt(147,153),pt(146,171),pt(149,189),pt(155,207),
                 pt(159,224),pt(158,242),pt(151,250),pt(136,255),pt(122,253)]
        pygame.draw.polygon(surf, bark_mid, inner)
        pygame.draw.polygon(surf, bark_warm, [pt(121,245),pt(120,229),pt(124,210),pt(123,193),
                                                pt(128,174),pt(132,154),pt(139,137),pt(145,129),
                                                pt(145,147),pt(141,164),pt(140,184),pt(144,202),
                                                pt(149,221),pt(146,241),pt(137,250),pt(128,250)])

        # --------------------------------------------------------------
        # 5 strong primary limbs. Filled ribbons, not line webs.
        # --------------------------------------------------------------
        major = [
            ([(128,159),(117,150),(103,141),(88,133),(70,126),(51,123)], [25,23,19,15,11,6]),
            ([(126,151),(120,138),(111,123),(100,109),(89,97),(79,88)], [23,21,17,13,9,5]),
            ([(139,140),(141,126),(143,111),(146,96),(150,82),(154,70)], [25,22,18,14,9,5]),
            ([(149,153),(160,141),(174,130),(188,120),(202,112),(215,106)], [24,22,18,14,10,5]),
            # sturdy horizontal swing limb
            ([(151,164),(164,158),(179,153),(194,150),(208,149),(221,151)], [27,24,21,18,14,8]),
        ]
        for points,widths in major:
            self._filled_limb(surf, points, widths, bark_dark, S)
            warm_widths=[max(2.0,w*0.38) for w in widths]
            warm_points=[(x,y-1.0) for x,y in points]
            self._filled_limb(surf, warm_points, warm_widths, bark_mid, S)

        # A few secondary limbs only where they help the canopy structure.
        secondary = [
            ([(103,141),(91,129),(79,119),(68,111)],[9,7,5,2.5]),
            ([(111,123),(105,108),(99,96)],[8,6,3,]),
            ([(146,111),(137,99),(130,87)],[8,6,3]),
            ([(174,130),(184,116),(194,105)],[8,6,3]),
            ([(188,120),(199,108),(210,99)],[7,5,2.5]),
            ([(194,150),(207,140),(219,133)],[9,6,3]),
        ]
        for points,widths in secondary:
            self._filled_limb(surf, points, widths, bark_dark, S)

        # Limited bark detail: four grooves and three highlights.
        grooves=[[(108,244),(113,222),(116,201),(115,181)],
                 [(127,250),(131,228),(130,206),(134,183)],
                 [(148,248),(151,225),(146,204),(147,183)],
                 [(160,239),(158,218),(153,199)]]
        for chain in grooves:
            pygame.draw.lines(surf,bark_shadow,False,[pt(*p) for p in chain],sc(2.5))
        highlights=[[(119,245),(123,222),(122,199),(127,177)],
                    [(137,247),(140,224),(138,204),(141,183)],
                    [(149,144),(153,132),(153,122)]]
        for chain in highlights:
            pygame.draw.lines(surf,bark_light,False,[pt(*p) for p in chain],sc(2.2))

        # --------------------------------------------------------------
        # RESTORED EARLIER CANOPY STRUCTURE — irregular compact clusters.
        # --------------------------------------------------------------
        clusters = [
            (43,112,23),(54,91,25),(67,72,25),(84,57,28),(104,47,29),(126,43,31),
            (149,47,31),(173,57,28),(194,73,25),(207,94,24),(211,116,22),(196,130,25),
            (176,129,27),(153,124,29),(130,127,29),(107,126,28),(84,124,26),(64,119,24),
            (73,99,28),(98,88,31),(123,82,32),(151,83,31),(176,94,28),(151,105,32),(121,105,31),(94,105,29)
        ]
        for cx,cy,r in clusters:
            pygame.draw.circle(surf,(106,50,75,235),pt(cx,cy),sc(r+2))
        for cx,cy,r in clusters:
            pygame.draw.circle(surf,(207,91,143,238),pt(cx,cy),sc(r))

        light_clusters=[
            (54,88,15),(70,70,16),(91,58,18),(113,53,18),(137,55,19),(159,61,18),
            (180,73,16),(195,93,15),(188,111,16),(166,116,18),(143,108,19),(119,115,19),
            (94,113,18),(72,108,16),(91,87,18),(116,80,20),(143,82,19),(166,91,18)
        ]
        for cx,cy,r in light_clusters:
            pygame.draw.ellipse(surf,(239,146,181,205),(sc(cx-r*1.05),sc(cy-r*.78),sc(r*2.1),sc(r*1.56)))

        flower_rng=random.Random(48127)
        for _ in range(230):
            bx=flower_rng.uniform(31,214); by=flower_rng.uniform(37,136)
            nx=(bx-122)/92; ny=(by-91)/53
            if nx*nx+ny*ny>1.0: continue
            r=flower_rng.uniform(1.7,3.0)
            col=flower_rng.choice([(255,221,230,235),(255,201,218,238),(247,175,201,230),(255,231,235,225)])
            self._flower(surf,bx,by,r,col,S,flower_rng)

        # Exposed branch windows over the lower canopy, kept sparse.
        visible=[[(69,108),(60,96),(55,84)],[(101,91),(100,76),(94,65)],
                 [(133,90),(140,72),(149,60)],[(160,111),(174,101),(186,89)],
                 [(115,119),(111,105),(112,91)]]
        for chain in visible:
            pygame.draw.lines(surf,(72,39,46,170),False,[pt(*p) for p in chain],sc(1.8))

        # A few loose petals, same restrained treatment as the earlier canopy.
        for px,py,rw,rh in [(20,82,7,4),(26,151,6,3),(55,28,7,4),(218,28,6,3),(285,65,7,4),(310,126,6,3),(35,190,7,4),(274,190,6,3)]:
            pygame.draw.ellipse(surf,(249,170,197,180),(sc(px),sc(py),sc(rw),sc(rh)))

        self._static=surf
        self._origin_x=int(self.x-125)
        self._origin_y=int(self.y-255)

    def update(self, dt):
        self.time += dt
        self.swing_angle = math.sin(self.time*self.swing_speed)*self.swing_amplitude

    def draw(self, surf, cam_x, cam_y, zoom):
        w=max(1,int(self._static.get_width()/self.scale*zoom))
        h=max(1,int(self._static.get_height()/self.scale*zoom))
        img=pygame.transform.smoothscale(self._static,(w,h))
        surf.blit(img,(int((self._origin_x-cam_x)*zoom),int((self._origin_y-cam_y)*zoom)))

        # Empty wind-swaying swing, attached to the strong right-hand limb.
        ax=(self.x+188-cam_x)*zoom
        ay=(self.y-122-cam_y)*zoom
        rope_len=57*zoom
        rope_gap=18*zoom
        ang=self.swing_angle
        dx=math.sin(ang)*rope_len
        dy=math.cos(ang)*rope_len
        left_anchor=(ax-rope_gap*.5,ay)
        right_anchor=(ax+rope_gap*.5,ay)
        left_bottom=(left_anchor[0]+dx,left_anchor[1]+dy)
        right_bottom=(right_anchor[0]+dx,right_anchor[1]+dy)

        rope_w=max(1,int(2.0*zoom))
        rope_hi=max(1,int(.7*zoom))
        for top,bottom in ((left_anchor,left_bottom),(right_anchor,right_bottom)):
            pygame.draw.line(surf,(52,40,34),(int(top[0]),int(top[1])),(int(bottom[0]),int(bottom[1])),rope_w)
            pygame.draw.line(surf,(117,89,65),(int(top[0]-.5*zoom),int(top[1])),(int(bottom[0]-.5*zoom),int(bottom[1])),rope_hi)
            pygame.draw.circle(surf,(63,43,34),(int(top[0]),int(top[1])),max(1,int(2.0*zoom)))

        seat_cx=(left_bottom[0]+right_bottom[0])*.5
        seat_cy=(left_bottom[1]+right_bottom[1])*.5
        seat_w=29*zoom; seat_h=7*zoom
        seat=pygame.Rect(int(seat_cx-seat_w*.5),int(seat_cy-seat_h*.5),max(8,int(seat_w)),max(4,int(seat_h)))
        pygame.draw.rect(surf,(77,47,35),seat,border_radius=max(1,int(2*zoom)))
        inner=seat.inflate(-max(2,int(2*zoom)),-max(1,int(1*zoom)))
        pygame.draw.rect(surf,(143,81,45),inner,border_radius=max(1,int(1.5*zoom)))
        pygame.draw.line(surf,(193,118,68),(seat.left+max(1,int(3*zoom)),seat.top+max(1,int(1.5*zoom))),
                         (seat.right-max(1,int(3*zoom)),seat.top+max(1,int(1.5*zoom))),max(1,int(.8*zoom)))

class PondTulips:
    """Small clusters of colorful tulips around the pond shoreline."""
    def __init__(self, tile_size):
        self.tile_size = tile_size
        self.time = 0.0
        rng = random.Random(7742)
        # World-tile positions kept outside the water, mostly along the pond edge.
        self.flowers = []
        groups = [
            (22.6,12.0,7),(25.0,10.9,6),(32.8,10.8,7),(36.1,12.0,6),
            (23.0,16.8,7),(27.0,18.0,6),(32.0,18.1,7),(36.0,16.9,7)
        ]
        colors=[(225,70,105),(246,150,58),(238,190,52),(202,80,155)]
        for gx,gy,n in groups:
            for _ in range(n):
                x=gx+rng.uniform(-0.7,0.7); y=gy+rng.uniform(-0.45,0.45)
                self.flowers.append((x,y,rng.choice(colors),rng.uniform(0.8,1.15),rng.uniform(0,math.tau)))

    def update(self, dt):
        self.time += dt

    def draw(self, surf, cam_x, cam_y, zoom):
        for x,y,col,size,phase in self.flowers:
            sway=math.sin(self.time*1.5+phase)*1.2*zoom
            sx=(x*self.tile_size-cam_x)*zoom
            sy=(y*self.tile_size-cam_y)*zoom
            stem=max(1,int(1.4*zoom*size))
            h=10*zoom*size
            pygame.draw.line(surf,(63,128,65),(int(sx),int(sy)),(int(sx+sway),int(sy-h)),stem)
            top=(int(sx+sway),int(sy-h))
            r=max(2,int(4*zoom*size))
            # Tulip cup with a tiny dark outline and three petal lobes.
            pygame.draw.ellipse(surf,(66,55,47), (top[0]-r-1,top[1]-r//2-1,2*r+2,r+3))
            pygame.draw.ellipse(surf,col,(top[0]-r,top[1]-r//2,2*r,r+2))
            pygame.draw.circle(surf,col,(top[0]-r//3,top[1]-r//3),max(1,r//2))
            pygame.draw.circle(surf,col,(top[0]+r//3,top[1]-r//3),max(1,r//2))
            pygame.draw.line(surf,(52,115,59),(int(sx),int(sy-h*0.45)),(int(sx-3*zoom),int(sy-h*0.2)),max(1,int(1*zoom)))


class MeadowDecor:
    """Calm, hand-painted-looking meadow decoration inspired by the supplied reference.
    Uses layered grass clumps, leafy groundcover, a few tiny flowers, and irregular rocks.
    Decorative only: no tile/collision/gameplay changes and no animated flower sway.
    """
    def __init__(self, tile_size, width, height):
        self.tile_size = tile_size
        self.width = width
        self.height = height
        rng = random.Random(48152)
        self.grass_patches = []
        self.grass_tufts = []
        self.flower_sprigs = []
        self.bushes = []
        self.rocks = []

        def valid(x, y, padding=0.0):
            # Never decorate the actual crop rectangle.
            if (2.0-padding) <= x <= (12.5+padding) and (9.0-padding) <= y <= (18.5+padding):
                return False
            # Keep the pond water and a little breathing room around its edge clean.
            if ((x-29.6)/8.8)**2 + ((y-14.6)/4.9)**2 < 1.0:
                return False
            # Keep buildings / entrances readable.
            if 9.0-padding <= x <= 22.5+padding and 0.5-padding <= y <= 6.5+padding:
                return False
            if 28.0-padding <= x <= 39.0+padding and 0.0-padding <= y <= 5.8+padding:
                return False

            # Keep the common player corridors open.
            common_walk_lanes = [
                (11.5-padding, 27.5+padding, 5.8-padding, 9.2+padding),
                (12.0-padding, 25.0+padding, 7.0-padding, 9.8+padding),
                (20.0-padding, 30.0+padding, 10.0-padding, 19.5+padding),
                (3.0-padding, 46.0+padding, 17.8-padding, 20.0+padding),
            ]
            for x1, x2, y1, y2 in common_walk_lanes:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    return False
            return 1.4 <= x < width-1.4 and 1.4 <= y < height-1.4

        # Low, natural grass/groundcover patches. These are intentionally irregular,
        # like the supplied reference, rather than neat circles of flowers.
        patch_spots = [
            # quiet pockets beside the barn and seed shop
            (7.3, 7.5, 1.15), (23.1, 7.4, 1.35), (25.0, 6.9, 1.00),
            # pond-side pockets
            (21.8, 10.0, 1.20), (25.0, 9.4, 1.05), (35.1, 10.0, 1.20),
            (39.0, 18.3, 1.28), (34.7, 20.0, 1.10), (25.0, 19.5, 1.10),
            # edge / quieter meadow pockets
            (3.8, 7.0, 1.05), (46.0, 8.2, 1.05), (44.5, 12.0, 1.15),
            (5.2, 24.0, 1.10), (10.0, 28.0, 1.18), (19.2, 29.0, 1.15),
            (29.4, 30.0, 1.20), (39.0, 28.2, 1.12), (46.0, 25.8, 1.00)
        ]
        for x, y, size in patch_spots:
            if valid(x, y, 0.45):
                self.grass_patches.append((x, y, size, rng.randint(0, 999999)))

        # Smaller free-standing grass tufts to break up large empty areas naturally.
        tuft_spots = [
            (2.8, 6.4), (5.8, 7.9), (14.2, 7.5), (18.4, 6.8), (26.5, 7.9),
            (31.8, 7.0), (39.8, 7.0), (43.0, 8.9), (47.0, 10.8), (18.2, 11.1),
            (20.4, 14.0), (24.0, 15.8), (31.0, 18.4), (37.8, 19.1), (43.5, 18.5),
            (4.2, 21.3), (9.2, 23.8), (15.8, 25.2), (21.0, 26.8), (27.5, 24.8),
            (32.0, 28.0), (38.2, 25.6), (46.3, 23.5), (6.0, 30.0), (17.0, 31.2),
            (25.5, 31.0), (34.5, 30.5), (44.0, 30.0)
        ]
        for x, y in tuft_spots:
            if valid(x, y, 0.14):
                self.grass_tufts.append((x+rng.uniform(-0.15,0.15), y+rng.uniform(-0.15,0.15),
                                         rng.uniform(0.70,1.15), rng.randint(0, 999999)))

        # EXTRA NATURAL MEADOW COVER:
        # Add many low-density grass tufts and a handful of larger irregular mats
        # only in the quiet/open parts of the map. This fills the empty green space
        # without placing decoration on the farm, pond, buildings, or common walking lanes.
        extra_rng = random.Random(91731)
        extra_added = 0
        target_extra_tufts = 58
        attempts = 0
        while extra_added < target_extra_tufts and attempts < 700:
            attempts += 1
            # Favor open meadow and edge zones, but keep a healthy amount of variation.
            x = extra_rng.uniform(2.0, self.width - 2.0)
            y = extra_rng.uniform(6.2, self.height - 2.0)
            if not valid(x, y, 0.26):
                continue
            # Keep clear spacing so the tufts merge naturally rather than forming a grid.
            if any((x-gx) ** 2 + (y-gy) ** 2 < 0.55 ** 2 for gx, gy, *_ in self.grass_tufts[-12:]):
                continue
            self.grass_tufts.append((
                x, y, extra_rng.uniform(0.62, 1.15), extra_rng.randint(0, 999999)
            ))
            extra_added += 1

        # A few larger, flatter grass mats give the ground the same layered silhouette
        # as the reference image. They are intentionally separated from main paths.
        extra_mat_spots = [
            (4.6, 9.4, 1.10), (15.5, 7.6, 1.00), (26.8, 8.8, 1.15),
            (42.6, 10.4, 1.05), (45.0, 17.2, 1.00), (17.4, 22.0, 1.05),
            (24.8, 24.0, 1.15), (33.2, 24.6, 1.00), (41.4, 23.8, 1.10),
            (8.8, 29.0, 1.05), (18.8, 31.0, 1.00), (30.8, 30.6, 1.10),
            (43.2, 29.2, 1.05)
        ]
        for x, y, size in extra_mat_spots:
            if valid(x, y, 0.42):
                self.grass_patches.append((x, y, size, extra_rng.randint(0, 999999)))

        # Tiny flowering stems, used sparingly so the flowers feel embedded in the grass.
        sprig_spots = [
            (23.0, 7.7, 'yellow'), (25.5, 7.0, 'white'),
            (22.5, 10.2, 'white'), (24.6, 9.4, 'yellow'),
            (35.2, 10.1, 'yellow'), (38.8, 18.0, 'white'),
            (34.8, 20.0, 'yellow'), (5.0, 7.1, 'yellow'),
            (45.5, 8.0, 'white'), (44.3, 12.1, 'yellow'),
            (10.1, 27.9, 'white'), (29.0, 30.0, 'yellow'),
            (39.0, 28.2, 'white')
        ]
        for x, y, kind in sprig_spots:
            if valid(x, y, 0.20):
                self.flower_sprigs.append((x, y, kind, rng.randint(0, 999999)))

        # Rounded leafy bushes: fewer and lower, matching the reference's groundcover feel.
        bush_spots = [
            (4.0, 6.8), (8.0, 8.2), (24.1, 8.0), (39.6, 8.0),
            (44.8, 11.4), (20.0, 21.2), (29.0, 21.2), (42.0, 21.7),
            (7.2, 23.4), (13.0, 26.2), (23.5, 27.3), (35.5, 27.4),
            (44.6, 28.0)
        ]
        for bx, by in bush_spots:
            x = bx + rng.uniform(-0.20, 0.20)
            y = by + rng.uniform(-0.18, 0.18)
            if valid(x, y, 0.32):
                self.bushes.append((x, y, rng.uniform(0.90, 1.10), rng.randint(0, 999999)))

        # Natural rocks placed mostly at patch edges and by the pond.
        rock_spots = [
            (21.8, 10.2, 0.85), (26.0, 9.1, 0.62), (39.2, 10.0, 0.78),
            (41.7, 16.9, 0.92), (27.0, 20.1, 0.75), (15.0, 22.7, 0.95),
            (24.2, 25.8, 0.70), (36.3, 24.8, 0.86), (8.4, 27.0, 0.78),
            (18.2, 29.0, 0.70), (42.3, 27.1, 0.88), (4.6, 8.0, 0.58)
        ]
        for x, y, size in rock_spots:
            if valid(x, y, 0.18):
                self.rocks.append((x, y, size, rng.randint(0, 999999)))

    @staticmethod
    def _flower_color(kind):
        return {
            'yellow': (242, 198, 70),
            'white': (245, 244, 224),
            'pink': (232, 156, 179),
        }.get(kind, (245, 244, 224))

    def update(self, dt):
        # Decorative layer is deliberately static.
        return None

    def _draw_grass_tuft(self, surf, sx, sy, S, size, seed):
        rng = random.Random(seed)
        w = 30 * S * size
        # Soft base so each tuft feels rooted into the ground.
        pygame.draw.ellipse(surf, (45, 79, 41, 115),
                             (int(sx-w*0.55), int(sy-2*S), int(w*1.1), max(3, int(7*S*size))))
        cols = [(47, 103, 44), (58, 119, 48), (72, 132, 53), (88, 145, 58), (66, 123, 49)]
        count = max(10, int(16*size))
        for i in range(count):
            bx = sx + rng.uniform(-0.50, 0.50) * w
            by = sy + rng.uniform(-0.05, 0.16) * w
            h = rng.uniform(12, 25) * S * size
            lean = rng.uniform(-7, 7) * S * size
            pygame.draw.line(surf, cols[i % len(cols)],
                             (int(bx), int(by)),
                             (int(bx+lean), int(by-h)),
                             max(1, int(1.2*S)))
        # A few broad leaves give the tuft the leafy look from the reference.
        for _ in range(5):
            bx = sx + rng.uniform(-0.35, 0.35)*w
            by = sy + rng.uniform(0.02, 0.18)*w
            side = rng.choice((-1, 1))
            pygame.draw.ellipse(
                surf, (69, 128, 51),
                (int(bx + side*2*S), int(by - 2*S), max(3,int(10*S*size)), max(2,int(4*S*size)))
            )

    def _draw_grass_patch(self, surf, sx, sy, S, size, seed):
        rng = random.Random(seed)
        w = 52 * S * size
        # Soft ground shadow / dark root mass.
        pygame.draw.ellipse(
            surf, (43, 77, 42, 175),
            (int(sx-w*0.52), int(sy-2*S), int(w*1.04), max(4, int(12*S*size)))
        )

        # Irregular low leaves and broad groundcover.
        leaf_cols = [(47, 99, 45), (58, 116, 50), (74, 132, 55), (88, 143, 60)]
        for _ in range(13):
            ox = rng.uniform(-0.47, 0.47) * w
            oy = rng.uniform(-0.05, 0.25) * w
            lw = rng.uniform(0.16, 0.30) * w
            lh = rng.uniform(0.06, 0.14) * w
            pygame.draw.ellipse(
                surf, rng.choice(leaf_cols),
                (int(sx+ox-lw*0.5), int(sy+oy-lh*0.5), max(3,int(lw)), max(2,int(lh)))
            )

        # Uneven long grass blades, with varied lean just like the reference.
        grass_cols = [(43, 93, 42), (54, 112, 46), (68, 128, 51), (82, 142, 58)]
        blade_count = max(22, int(32 * size))
        for i in range(blade_count):
            bx = sx + rng.uniform(-0.50, 0.50) * w
            by = sy + rng.uniform(-0.02, 0.22) * w
            h = rng.uniform(12, 31) * S * size
            lean = rng.uniform(-8, 8) * S * size
            pygame.draw.line(
                surf, grass_cols[i % len(grass_cols)],
                (int(bx), int(by)),
                (int(bx+lean), int(by-h)),
                max(1, int(1.5*S))
            )

        # A few taller leafy stems.
        for _ in range(max(2, int(4*size))):
            bx = sx + rng.uniform(-0.36, 0.36) * w
            by = sy + rng.uniform(0.02, 0.20) * w
            topy = by - rng.uniform(17, 30) * S * size
            pygame.draw.line(surf, (48, 105, 44), (int(bx), int(by)), (int(bx+rng.uniform(-4,4)*S), int(topy)), max(1,int(1.2*S)))
            for side in (-1, 1):
                ly = by - rng.uniform(0.30, 0.70) * (by-topy)
                lx = bx + side*rng.uniform(4, 9)*S
                pygame.draw.ellipse(surf, (76, 132, 54), (int(lx-4*S), int(ly-2*S), max(3,int(8*S)), max(2,int(4*S))))

        # Sparse tiny blossoms embedded into the greenery (not a flower dome).
        palette = [(245,244,224), (242,198,70), (232,156,179)]
        for _ in range(max(2, int(4*size))):
            fx = sx + rng.uniform(-0.38, 0.38) * w
            fy = sy - rng.uniform(5, 20) * S * size
            col = rng.choice(palette)
            rr = max(1.5, 2.0 * S * size)
            pygame.draw.circle(surf, tuple(max(0,c-42) for c in col), (int(fx), int(fy)), int(rr+1))
            for a in range(5):
                ang = math.tau*a/5.0
                px = fx + math.cos(ang)*rr*0.75
                py = fy + math.sin(ang)*rr*0.75
                pygame.draw.circle(surf, col, (int(px), int(py)), max(1,int(rr*0.55)))
            pygame.draw.circle(surf, (205,170,65), (int(fx), int(fy)), max(1,int(rr*0.42)))

    def _draw_sprig(self, surf, sx, sy, S, kind, seed):
        rng = random.Random(seed)
        stem = (52, 106, 47)
        pygame.draw.line(surf, stem, (int(sx), int(sy)), (int(sx+rng.uniform(-2,2)*S), int(sy-31*S)), max(1,int(1.2*S)))
        for lx, ly in [(-6,-20),(6,-15),(-5,-9),(6,-5)]:
            pygame.draw.ellipse(surf, (73, 127, 53), (int(sx+(lx-4)*S), int(sy+(ly-2)*S), max(3,int(8*S)), max(2,int(4*S))))
        col = self._flower_color(kind)
        for fx, fy in [(-1,-25),(4,-18),(-4,-13),(5,-8)]:
            cx, cy = sx+fx*S, sy+fy*S
            r = max(1.4, 2.0*S)
            pygame.draw.circle(surf, tuple(max(0,c-42) for c in col), (int(cx), int(cy)), int(r+1))
            for a in range(5):
                ang = math.tau*a/5.0
                pygame.draw.circle(surf, col, (int(cx+math.cos(ang)*r*0.70), int(cy+math.sin(ang)*r*0.70)), max(1,int(r*0.5)))
            pygame.draw.circle(surf, (205,170,65), (int(cx),int(cy)), max(1,int(r*0.4)))

    def _draw_bush(self, surf, sx, sy, S, size, seed):
        rng = random.Random(seed)
        r = 11*S*size
        pygame.draw.ellipse(surf, (39, 72, 39, 185), (int(sx-r*1.5), int(sy+r*0.28), int(r*3.0), int(r*0.65)))
        lobes = [(-0.80,0.05,0.80),(-0.38,-0.28,0.95),(0.0,-0.40,1.06),(0.42,-0.24,0.92),(0.78,0.02,0.76)]
        cols = [(54, 103, 45), (67, 121, 51), (80, 135, 57), (73, 127, 53)]
        for i,(ox,oy,rr) in enumerate(lobes):
            pygame.draw.circle(surf, cols[i%len(cols)], (int(sx+ox*r), int(sy+oy*r)), max(4,int(rr*r)))
        for _ in range(5):
            lx = sx + rng.uniform(-0.65,0.65)*r
            ly = sy + rng.uniform(-0.45,0.10)*r
            pygame.draw.ellipse(surf, (101, 151, 68), (int(lx-2*S), int(ly-1.5*S), max(3,int(6*S)), max(2,int(3*S))))

    def _draw_rock(self, surf, sx, sy, S, size, seed):
        rng = random.Random(seed)
        w = max(6, int(16*S*size))
        h = max(4, int(9*S*size))
        # dark base and an irregular warm-grey top.
        pygame.draw.ellipse(surf, (46, 54, 47, 140), (int(sx-w*0.75), int(sy+h*0.18), int(w*1.5), max(3,int(h*0.55))))
        pts = [
            (int(sx-w*0.55), int(sy+h*0.28)),
            (int(sx-w*0.36), int(sy-h*0.22)),
            (int(sx-rng.uniform(0.05,0.18)*w), int(sy-h*0.55)),
            (int(sx+w*0.38), int(sy-h*0.32)),
            (int(sx+w*0.56), int(sy+h*0.18)),
            (int(sx), int(sy+h*0.52)),
        ]
        pygame.draw.polygon(surf, (94, 94, 86), pts)
        hi = [pts[1], pts[2], pts[3], (int(sx+w*0.08), int(sy-h*0.02))]
        pygame.draw.polygon(surf, (155, 149, 126), hi)
        # tiny moss patch to integrate the rock into the grass.
        pygame.draw.line(surf, (74, 116, 52), (int(sx-w*0.45), int(sy+h*0.10)), (int(sx-w*0.20), int(sy-h*0.08)), max(1,int(1.1*S)))

    def update(self, dt):
        """Static decoration; retained for the main-loop compatibility hook."""
        return

    def draw(self, surf, cam_x, cam_y, zoom):
        S = zoom

        for x, y, size, seed in self.grass_tufts:
            sx = (x*self.tile_size-cam_x)*zoom
            sy = (y*self.tile_size-cam_y)*zoom
            self._draw_grass_tuft(surf, sx, sy, S, size, seed)

        for x, y, size, seed in self.grass_patches:
            sx = (x*self.tile_size-cam_x)*zoom
            sy = (y*self.tile_size-cam_y)*zoom
            self._draw_grass_patch(surf, sx, sy, S, size, seed)

        for x, y, kind, seed in self.flower_sprigs:
            sx = (x*self.tile_size-cam_x)*zoom
            sy = (y*self.tile_size-cam_y)*zoom
            self._draw_sprig(surf, sx, sy, S, kind, seed)

        for x, y, size, seed in self.bushes:
            sx = (x*self.tile_size-cam_x)*zoom
            sy = (y*self.tile_size-cam_y)*zoom
            self._draw_bush(surf, sx, sy, S, size, seed)

        for x, y, size, seed in self.rocks:
            sx = (x*self.tile_size-cam_x)*zoom
            sy = (y*self.tile_size-cam_y)*zoom
            self._draw_rock(surf, sx, sy, S, size, seed)


class World:

    def __init__(self, w, h):

        self.width = w

        self.height = h

        self.tiles = [[TileType.GRASS]*w for _ in range(h)]

        self.crops = {}

        # Tiles that have been visibly soaked by the hose.  The set is kept
        # separate from crop data so bare farm soil can also show a wet state.
        self.wet_soil = set()

        self.collision = [[False]*w for _ in range(h)]

        self.decor = []

        self.fence_tiles = set()

        self.gates = []

        self.pasture_rect = None

        self.coop_rect = None

        self.fruit_trees = []

        self.vending_machines = []

        self.animal_products = {"cow_milk_timer":0, "chicken_egg_timer":0}
        self.egg_spots={(23,23):{"ready":True,"timer":0.0},(25,23):{"ready":True,"timer":0.0},(24,26):{"ready":True,"timer":0.0}}
        self.cow_farm_unlocked=False
        self.hen_farm_unlocked=False
        self.cow_farm_cost=750
        self.hen_farm_cost=1000

        self.particle_system = ParticleSystem()

        self.game_state = None

        self._generate_terrain()

        self._place_structures()

        self._setup_fenced_pasture()

        self._setup_chicken_area()

        self._add_fruit_trees()

        self._add_vending_machine()

        self._add_truck()
        self._setup_progression_areas()

        # NEW: large 4K-quality procedural pond.
        # It sits directly above the Cow Farm and Hen Farm, inside the main
        # farming world only. It does not create a separate scene.
        self.pond = PondSystem(
            self.width, self.height, TILE_SIZE, self.tiles, self.collision,
            center_x=29.6, center_y=14.6, radius_x=7.2, radius_y=3.3
        )

        # Original cherry blossom tree with swing, placed in the open grass
        # to the left of the pond. It is decorative and blocks only its base.
        self.cherry_tree = CherryTreeSwing(TILE_SIZE, pond=self.pond)
        self.meadow_decor = MeadowDecor(TILE_SIZE, self.width, self.height)
        tree_tx, tree_ty = self.cherry_tree.base_tile
        if 0 <= tree_tx < self.width and 0 <= tree_ty < self.height:
            if self.tiles[tree_ty][tree_tx] != TileType.SOIL:
                self.collision[tree_ty][tree_tx] = True

        # Footpaths/walkways are intentionally disabled in the farming area.
        # The farm remains open grass/soil; movement and collision are unchanged.
        self.stone_walkway = None

    def _generate_terrain(self):

        for y in range(10, 18):

            for x in range(3, 12):

                self.tiles[y][x] = TileType.SOIL

    def _place_structures(self):

        for y in range(2, 6):

            for x in range(15, 20):

                self.collision[y][x] = True

        for y in range(1, 4):

            for x in range(30, 34):

                self.collision[y][x] = True

    def _setup_fenced_pasture(self):

        px1, py1, px2, py2 = 28, 20, 38, 28

        self.pasture_rect = (px1, py1, px2, py2)

        for x in range(px1, px2+1):

            for y in range(py1, py2+1):

                if x == px1 or x == px2 or y == py1 or y == py2:

                    self.fence_tiles.add((x, y))

                    self.collision[y][x] = True

                else:

                    self.collision[y][x] = False

        # Single-tile toggleable gate at the bottom-middle

        gate_x = (px1 + px2) // 2

        self.fence_tiles.discard((gate_x, py2))

        self.gates.append(Gate(gate_x, py2, width=1))

        self.collision[py2][gate_x] = True

    def _setup_chicken_area(self):

        coop_x, coop_y = 22, 22

        run_x1, run_y1 = coop_x - 2, coop_y + 1

        run_x2, run_y2 = coop_x + 4, coop_y + 5

        self.coop_rect = (run_x1, run_y1, run_x2, run_y2)

        for x in range(run_x1, run_x2+1):

            for y in range(run_y1, run_y2+1):

                if x == run_x1 or x == run_x2 or y == run_y1 or y == run_y2:

                    self.fence_tiles.add((x, y))

                    self.collision[y][x] = True

        # Single-tile toggleable gate at the bottom-middle

        gate_x = (run_x1 + run_x2) // 2

        self.fence_tiles.discard((gate_x, run_y2))

        self.gates.append(Gate(gate_x, run_y2, width=1))

        self.collision[run_y2][gate_x] = True

    def _add_fruit_trees(self):

        tree_positions = [

            (5,3,"orange"), (32,5,"apple"), (3,30,"apple"),

            (36,28,"orange"), (12,34,"orange"), (25,2,"apple")

        ]

        for x, y, t in tree_positions:

            if 0 <= x < self.width and 0 <= y < self.height and self.tiles[y][x] == TileType.GRASS:

                tree = FruitTree(t, x, y)

                self.fruit_trees.append(tree)

                # Only block the tree's own tile, so the player can stand adjacent to harvest

                self.collision[y][x] = True

    def _add_scarecrow(self):

        scarecrow_x = 7

        scarecrow_y = 13

        self.decor.append(("scarecrow", scarecrow_x, scarecrow_y))

    def _add_vending_machine(self):

        vending_x, vending_y = 21, 4

        vending = VendingMachine(vending_x, vending_y)

        self.vending_machines.append(vending)

        # Only block the machine's own tile so the player can stand next to it

        if 0 <= vending_x < self.width and 0 <= vending_y < self.height:

            self.collision[vending_y][vending_x] = True

    def _add_truck(self):

        """Add the vegetable truck to the map, parked beside the house."""

        self.decor.append(("truck", 35, 3))

    def _setup_progression_areas(self):
        # Animal farms are progression rewards. The player must earn money
        # from crops/market sales before gaining access to cows and hens.
        self.seed_shop=SeedShop(11,4)
        self.decor.append(("seed_shop",11,4))
        self.collision[4][11]=True
        self._apply_animal_farm_lock_collision()

    def _apply_animal_farm_lock_collision(self):
        for rect,unlocked in ((self.pasture_rect,self.cow_farm_unlocked),(self.coop_rect,self.hen_farm_unlocked)):
            if not rect: continue
            x1,y1,x2,y2=rect
            for x in range(x1,x2+1):
                for y in range(y1,y2+1):
                    if x in (x1,x2) or y in (y1,y2):
                        self.collision[y][x]=not unlocked
        for idx,gate in enumerate(self.gates[:2]):
            unlocked=self.cow_farm_unlocked if idx==0 else self.hen_farm_unlocked
            self.collision[gate.y][gate.x]=False if unlocked and gate.is_open else True

    def _animal_farm_for_gate(self,gate):
        if len(self.gates)>0 and gate is self.gates[0]: return "cow"
        if len(self.gates)>1 and gate is self.gates[1]: return "hen"
        return None

    def unlock_nearby_area(self,px,py,gs):
        options=(("cow",self.pasture_rect,self.cow_farm_cost,self.cow_farm_unlocked,"Cow Farm"),("hen",self.coop_rect,self.hen_farm_cost,self.hen_farm_unlocked,"Hen Farm"))
        for key,rect,cost,unlocked,label in options:
            if unlocked or not rect: continue
            x1,y1,x2,y2=rect;gx=(x1+x2)//2
            if abs(px-gx)<=1 and (abs(py-y1)<=2 or abs(py-y2)<=2):
                if gs.money<cost: return False,f"{label} is locked. You need ${cost}."
                gs.money-=cost
                if key=="cow": self.cow_farm_unlocked=True
                else: self.hen_farm_unlocked=True
                self._apply_animal_farm_lock_collision()
                return True,f"{label} unlocked! -${cost}"
        return False,None

    def is_near_locked_animal_gate(self,px,py):
        options=((self.pasture_rect,self.cow_farm_cost,self.cow_farm_unlocked,"Cow Farm"),(self.coop_rect,self.hen_farm_cost,self.hen_farm_unlocked,"Hen Farm"))
        for rect,cost,unlocked,label in options:
            if unlocked or not rect: continue
            x1,y1,x2,y2=rect;gx=(x1+x2)//2
            if abs(px-gx)<=1 and (abs(py-y1)<=2 or abs(py-y2)<=2): return label,cost
        return None

    def is_collision(self, x, y):

        if x<0 or y<0 or x>=self.width or y>=self.height:

            return True

        return self.collision[y][x]

    def is_inside_pasture(self, x, y):

        if not self.pasture_rect:

            return False

        px1, py1, px2, py2 = self.pasture_rect

        return px1 <= x <= px2 and py1 <= y <= py2

    def is_inside_chicken_area(self, x, y):

        if not self.coop_rect:

            return False

        cx1, cy1, cx2, cy2 = self.coop_rect

        return cx1 <= x <= cx2 and cy1 <= y <= cy2



    def toggle_nearby_gate(self, px, py):

        for gate in self.gates:

            near = any(abs((gate.x+i) - px) <= 1 and abs(gate.y - py) <= 1 for i in range(gate.width))

            if near:
                farm=self._animal_farm_for_gate(gate)
                if farm=="cow" and not self.cow_farm_unlocked: return None
                if farm=="hen" and not self.hen_farm_unlocked: return None
                gate.toggle()

                for i in range(gate.width):

                    self.collision[gate.y][gate.x + i] = not gate.is_open

                return gate

        return None

    def _next_row_id(self):

        """Return a unique row id, including rows loaded from older saves."""

        row_ids = []

        for crop in self.crops.values():

            try:

                row_ids.append(int(crop.get("row_id", 0)))

            except (TypeError, ValueError):

                pass

        return max(row_ids, default=0) + 1

    def get_row_positions(self, y):

        """Return the fixed, contiguous positions that make up a farm row."""

        if not (FARM_SOIL_Y_MIN <= y <= FARM_SOIL_Y_MAX):

            return []

        return [(x, y) for x in range(FARM_SOIL_X_MIN, FARM_SOIL_X_MAX + 1)]

    def get_row_crops(self, row_id):

        """Return all crop positions/data belonging to one row."""

        return [

            (pos, crop)

            for pos, crop in self.crops.items()

            if crop.get("row_id") == row_id

        ]

    def plant_row(self, y, seed_type, game_state, inventory):
        """Plant as many seeds as possible without ever exceeding the row capacity."""
        positions = self.get_row_positions(y)
        crop_type = seed_type.replace("_seed", "")

        if not positions:
            return False, "There is no farm row here."

        available_seeds = inventory.items.get(seed_type, 0)
        if available_seeds <= 0:
            return False, f"You have no {crop_type} seeds."

        # IMPORTANT:
        # A row has a fixed number of planting spaces (for example, 10).
        # Only EMPTY spaces count toward the available capacity.
        # So:
        #   10 empty spaces + 9 seeds  -> plant 9
        #   10 empty spaces + 15 seeds -> plant 10
        #   3 empty spaces + 9 seeds  -> plant 3
        empty_positions = [
            (px, py)
            for px, py in positions
            if self.tiles[py][px] == TileType.SOIL and (px, py) not in self.crops
        ]

        if not empty_positions:
            return False, "This farm row is full."

        plant_count = min(available_seeds, len(empty_positions))
        plant_positions = empty_positions[:plant_count]

        if game_state.energy < ROW_PLANT_ENERGY:
            return False, f"Not enough energy! Need {ROW_PLANT_ENERGY} energy."

        # Consume exactly the number of seeds that will actually be planted.
        if not inventory.remove(seed_type, plant_count):
            return False, f"Not enough {crop_type} seeds!"

        row_id = self._next_row_id()

        for plant_index, (px, py) in enumerate(plant_positions):
            self.crops[(px, py)] = {
                "type": crop_type,
                "growth": 0.0,
                "growth_stage": 0,
                "row_id": row_id,
                "seed_index": plant_index,
                "watered": False,
                "waterings": 0,
                "growth_timer": 0.0,
                "needs_water": True,
                "seed_consumed": True,
            }
            self.tiles[py][px] = TileType.CROP

        game_state.energy = max(0, game_state.energy - ROW_PLANT_ENERGY)
        game_state.energy_used_today += ROW_PLANT_ENERGY

        return True, row_id

    def plant_crop(self, x, y, seed_type, game_state, inventory=None):
        """Compatibility wrapper: planting remains a row action."""
        if inventory is None:
            return False
        success, _ = self.plant_row(y, seed_type, game_state, inventory)
        return success

    def water_row(self, row_id):
        """Water every living plant in a row as one farming interaction."""
        row_crops = self.get_row_crops(row_id)
        if not row_crops:
            return False, "No crop row found."

        if all(crop.get("growth", 0.0) >= 1.0 for _, crop in row_crops):
            return False, "This row is already mature."

        for pos, crop in row_crops:
            crop["watered"] = True
            crop["wet"] = True
            crop["needs_water"] = False
            crop.setdefault("waterings", 0)
            crop.setdefault("growth_timer", 0.0)
            self.wet_soil.add(pos)

        return True, f"Water reached {len(row_crops)} plants."

    def harvest_row(self, row_id, inventory, game_state):
        """Harvest every mature plant belonging to one row exactly once."""
        row_crops = self.get_row_crops(row_id)

        if not row_crops:
            return None, 0

        legacy_single = (
            len(row_crops) == 1
            and row_crops[0][1].get("legacy_single", False)
        )

        # A planted row may contain any number of crops because planting
        # uses however many seeds the player actually has. Do NOT require
        # exactly ROW_SEED_REQUIREMENT crops here.
        # This fixes the "Harvest failed" message after a correct quiz answer
        # when a row contains 7, 8, 9, etc. mature crops.
        if not row_crops:
            return None, 0

        # Every crop in the row must be mature before harvesting.
        if any(crop.get("growth", 0.0) < 1.0 for _, crop in row_crops):
            return None, 0

        if game_state.energy < ROW_HARVEST_ENERGY:
            return None, 0

        crop_types = {crop.get("type") for _, crop in row_crops}
        if len(crop_types) != 1:
            return None, 0

        crop_type = next(iter(crop_types))
        rules = CROP_FARM_DATA.get(crop_type, {})
        harvest_per_plant = int(rules.get("harvest_per_plant", 1))
        count = len(row_crops) * harvest_per_plant

        # Delete the whole group before rewarding the player, preventing
        # duplicate harvests from repeated input.
        for (px, py), _ in row_crops:
            self.tiles[py][px] = TileType.SOIL
            self.wet_soil.discard((px, py))
            del self.crops[(px, py)]

        inventory.add(crop_type, count)

        game_state.energy = max(0, game_state.energy - ROW_HARVEST_ENERGY)
        game_state.energy_used_today += ROW_HARVEST_ENERGY

        return crop_type, count

    def update_crops(self, dt, weather_factor, season_factor):
        """Advance crops only after watering, one growth stage at a time."""
        rows = {}

        for pos, data in self.crops.items():
            row_id = data.get("row_id")
            if row_id is None:
                row_id = f"legacy_{pos[0]}_{pos[1]}"
                data["row_id"] = row_id
                data["legacy_single"] = True

            data.setdefault("growth_stage", 0)
            data.setdefault("watered", False)
            data.setdefault("waterings", 0)
            data.setdefault("growth_timer", 0.0)
            data.setdefault("needs_water", data.get("growth", 0.0) < 1.0)
            rows.setdefault(row_id, []).append(data)

        for crops_in_row in rows.values():
            if not crops_in_row:
                continue

            # CRITICAL: no watering = no growth.
            if not all(crop.get("watered", False) for crop in crops_in_row):
                continue

            current_growth = min(crop.get("growth", 0.0) for crop in crops_in_row)
            previous_stage = min(int(c.get("growth_stage", 0)) for c in crops_in_row)
            crop_type = crops_in_row[0].get("type", "wheat")
            rules = CROP_FARM_DATA.get(crop_type, {})
            base_rate = float(rules.get("growth_rate", CROP_GROWTH_BASE))
            growth = base_rate * dt * weather_factor * season_factor

            if self.game_state and not (6 <= self.game_state.day_time < 20):
                growth *= 0.3

            new_growth = min(1.0, current_growth + growth)

            # Four recognizable stages.
            new_stage = (
                0 if new_growth < 0.25 else
                1 if new_growth < 0.50 else
                2 if new_growth < 1.0 else
                3
            )

            for crop in crops_in_row:
                crop["growth"] = new_growth
                crop["growth_stage"] = new_stage
                crop["growth_timer"] = crop.get("growth_timer", 0.0) + dt

            # Requiring a fresh watering at each stage prevents a single
            # watering from carrying the crop all the way to maturity.
            if new_growth < 1.0:
                if new_stage > previous_stage:
                    for crop in crops_in_row:
                        crop["watered"] = False
                        crop["wet"] = False
                        crop["needs_water"] = True
                        crop["waterings"] = crop.get("waterings", 0) + 1
                    # The previous moisture has been consumed by the crop.
                    for pos, _crop in self.get_row_crops(crops_in_row[0].get("row_id")):
                        self.wet_soil.discard(pos)
            else:
                for crop in crops_in_row:
                    crop["watered"] = False
                    crop["needs_water"] = False

    def harvest_crop(self, x, y, inventory, game_state):

        """Compatibility wrapper: harvesting now removes the complete row."""

        crop = self.crops.get((x, y))

        if not crop:

            return None

        row_id = crop.get("row_id")

        if row_id is None:

            return None

        crop_type, _ = self.harvest_row(row_id, inventory, game_state)

        return crop_type

    def harvest_fruit_tree(self, x, y, game_state, inventory):

        for tree in self.fruit_trees:

            if tree.x == x and tree.y == y:

                return tree.harvest(game_state, inventory)

        return None

    def update_fruit_trees(self, dt):

        for tree in self.fruit_trees:

            tree.update(dt)

    def update_animal_products(self,dt,inventory=None):
        self.animal_products["chicken_egg_timer"]=self.animal_products.get("chicken_egg_timer",0.0)+dt
        if self.animal_products["chicken_egg_timer"]>=20:
            self.animal_products["chicken_egg_timer"]=0.0
            for spot in self.egg_spots.values():
                if not spot.get("ready",False):spot["ready"]=True;spot["timer"]=0.0;break
        for spot in self.egg_spots.values():
            if not spot.get("ready",False):
                spot["timer"]=spot.get("timer",0.0)+dt
                if spot["timer"]>=45:spot["ready"]=True;spot["timer"]=0.0
    def collect_egg(self,px,py,inv,gs):
        candidates=[(abs(ex-px)+abs(ey-py),(ex,ey),v) for (ex,ey),v in self.egg_spots.items() if v.get("ready",False) and abs(ex-px)+abs(ey-py)<=2]
        if not candidates:return False,"No egg is ready nearby."
        if gs.energy<2:return False,"Not enough energy! Need 2 energy."
        _,_,spot=min(candidates,key=lambda q:q[0]);spot["ready"]=False;spot["timer"]=0.0;inv.add("egg",1);gs.energy=max(0,gs.energy-2);gs.energy_used_today+=2;gs.add_exp(3);return True,"Egg collected! +1 Egg, -2 energy"

    def _locked_animal_boundary(self, x, y):
        for rect, unlocked in ((self.pasture_rect, self.cow_farm_unlocked),(self.coop_rect, self.hen_farm_unlocked)):
            if not rect or unlocked: continue
            x1,y1,x2,y2=rect
            if x1 <= x <= x2 and y1 <= y <= y2 and (x in (x1,x2) or y in (y1,y2)): return True
        return False

    def _closed_gate_occupies(self, x, y):

        return any(g.occupies(x, y) and not g.is_open for g in self.gates)



    def draw(self, surf, cam_x, cam_y, game_state, zoom):

        scaled_tile_size = int(TILE_SIZE * zoom)

        bg_color = (70,130,70)

        surf.fill(bg_color)

        for y in range(self.height):

            for x in range(self.width):

                sx = (x*TILE_SIZE - cam_x) * zoom

                sy = (y*TILE_SIZE - cam_y) * zoom

                if -scaled_tile_size <= sx < SCREEN_WIDTH+scaled_tile_size and -scaled_tile_size <= sy < SCREEN_HEIGHT+scaled_tile_size:

                    tile = self.tiles[y][x]

                    if tile == TileType.GRASS:

                        scaled = pygame.transform.scale(TEX_GRASS, (scaled_tile_size, scaled_tile_size))

                        surf.blit(scaled, (sx,sy))

                    elif tile == TileType.SOIL:

                        scaled = pygame.transform.scale(TEX_SOIL, (scaled_tile_size, scaled_tile_size))

                        surf.blit(scaled, (sx,sy))
                        if (x, y) in getattr(self, "wet_soil", set()):
                            wet = pygame.Surface((scaled_tile_size, scaled_tile_size), pygame.SRCALPHA)
                            wet.fill((45, 30, 18, 78))
                            surf.blit(wet, (sx, sy))

                    elif tile == TileType.CROP:

                        scaled = pygame.transform.scale(TEX_SOIL, (scaled_tile_size, scaled_tile_size))

                        surf.blit(scaled, (sx,sy))

                        crop_for_wet = self.crops.get((x, y))
                        if ((x, y) in getattr(self, "wet_soil", set()) or
                                (crop_for_wet and (crop_for_wet.get("wet", False) or crop_for_wet.get("watered", False)))):
                            wet = pygame.Surface((scaled_tile_size, scaled_tile_size), pygame.SRCALPHA)
                            wet.fill((35, 25, 15, 88))
                            # Subtle wet sheen so the soil reads as damp rather than black.
                            pygame.draw.line(
                                wet, (125, 105, 82, 70),
                                (int(scaled_tile_size * 0.15), int(scaled_tile_size * 0.72)),
                                (int(scaled_tile_size * 0.85), int(scaled_tile_size * 0.72)),
                                max(1, int(scaled_tile_size * 0.035)),
                            )
                            surf.blit(wet, (sx, sy))

                        if (x,y) in self.crops:

                            crop = self.crops[(x,y)]

                            g = crop.get("growth", 0.0)
                            stage = crop.get("growth_stage", 0)
                            if g >= 1.0:
                                stage = 3
                            elif g >= 0.75:
                                stage = 2
                            elif g >= 0.25:
                                stage = 1
                            else:
                                stage = 0

                            crop_type = crop.get("type", "wheat")
                            plant_sets = CROP_PLANT_TEXTURES.get(crop_type, CROP_PLANT_TEXTURES["wheat"])
                            stage_key = ("seedling", "small", "growing", "mature")[stage]
                            plant_tex = plant_sets[stage_key]

                            scaled_plant = pygame.transform.scale(
                                plant_tex, (scaled_tile_size, scaled_tile_size)
                            )
                            surf.blit(scaled_plant, (sx, sy))

        # No footpaths, stepping stones, sidewalks, or decorative walkways
        # are rendered in the farming area.

        # Meadow decoration: bushes + natural grass/rocks only for now.
        # Flowers are intentionally disabled until the user chooses placement.
        if hasattr(self, "meadow_decor"):
            self.meadow_decor.draw(surf, cam_x, cam_y, zoom)

        # NEW POND: draw after the base terrain but before fences/structures so
        # the pond becomes part of the world layer without covering gameplay UI.
        if hasattr(self, "pond"):
            self.pond.draw(surf, cam_x, cam_y, zoom)
        if hasattr(self, "cherry_tree"):
            self.cherry_tree.draw(surf, cam_x, cam_y, zoom)

        for rect,unlocked,label,cost in ((self.pasture_rect,self.cow_farm_unlocked,"COW FARM",self.cow_farm_cost),(self.coop_rect,self.hen_farm_unlocked,"HEN FARM",self.hen_farm_cost)):
            if rect and not unlocked:
                x1,y1,x2,y2=rect
                rr=pygame.Rect(int((x1*TILE_SIZE-cam_x)*zoom),int((y1*TILE_SIZE-cam_y)*zoom),int((x2-x1+1)*TILE_SIZE*zoom),int((y2-y1+1)*TILE_SIZE*zoom))
                sh=pygame.Surface((max(1,rr.w),max(1,rr.h)),pygame.SRCALPHA);sh.fill((18,22,18,120));surf.blit(sh,rr.topleft)
                pygame.draw.rect(surf,(125,34,28),rr,max(2,int(3*zoom)))
                gx=(x1+x2)//2;sy=(y2*TILE_SIZE-cam_y)*zoom;sx=(gx*TILE_SIZE-cam_x)*zoom
                gt=pygame.transform.scale(TEX_LOCKED_ANIMAL_GATE,(scaled_tile_size,scaled_tile_size));surf.blit(gt,(sx,sy))
                f=pygame.font.Font(None,max(16,int(22*zoom))); tx=f.render("LOCKED",True,(255,235,120)); surf.blit(tx,(rr.centerx-tx.get_width()//2,max(3,rr.top+7)))
                f2=pygame.font.Font(None,max(13,int(17*zoom))); sub=f2.render(f"{label}  •  UNLOCK: ${cost}",True,(255,220,180)); surf.blit(sub,(rr.centerx-sub.get_width()//2,max(3,rr.top+30)))
        for (ex,ey),spot in self.egg_spots.items():
            if spot.get("ready",False):
                sx=(ex*TILE_SIZE-cam_x)*zoom;sy=(ey*TILE_SIZE-cam_y)*zoom;egg=pygame.transform.scale(TEX_EGG,(max(8,int(24*zoom)),max(8,int(24*zoom))));surf.blit(egg,(sx+scaled_tile_size//3,sy+scaled_tile_size//3))

        for fx,fy in self.fence_tiles:

            sx = (fx*TILE_SIZE - cam_x)*zoom

            sy = (fy*TILE_SIZE - cam_y)*zoom

            has_left = (fx-1, fy) in self.fence_tiles or self._closed_gate_occupies(fx-1, fy)

            has_right = (fx+1, fy) in self.fence_tiles or self._closed_gate_occupies(fx+1, fy)

            has_up = (fx, fy-1) in self.fence_tiles

            has_down = (fx, fy+1) in self.fence_tiles or self._closed_gate_occupies(fx, fy+1)

            # Rail toward the left neighbor

            if has_left:

                scaled_rail = pygame.transform.scale(TEX_FENCE_RAIL_H, (scaled_tile_size, scaled_tile_size))

                surf.blit(scaled_rail, (sx - scaled_tile_size//2, sy))

            # Rail toward the right neighbor

            if has_right:

                scaled_rail = pygame.transform.scale(TEX_FENCE_RAIL_H, (scaled_tile_size, scaled_tile_size))

                surf.blit(scaled_rail, (sx + scaled_tile_size//2, sy))

            # Rail toward the down neighbor

            if has_down:

                scaled_rail = pygame.transform.scale(TEX_FENCE_RAIL_V, (scaled_tile_size, scaled_tile_size))

                surf.blit(scaled_rail, (sx, sy + scaled_tile_size//2))

            if self._locked_animal_boundary(fx, fy):
                surf.blit(pygame.transform.scale(TEX_LOCKED_ANIMAL_FENCE,(scaled_tile_size,scaled_tile_size)),(sx,sy))
            else:
                scaled_post = pygame.transform.scale(TEX_FENCE_POST_ONLY, (scaled_tile_size, scaled_tile_size))
                surf.blit(scaled_post, (sx, sy))

        for gate in self.gates:

            sx = (gate.x*TILE_SIZE - cam_x)*zoom

            sy = (gate.y*TILE_SIZE - cam_y)*zoom

            farm=self._animal_farm_for_gate(gate)
            locked=(farm=="cow" and not self.cow_farm_unlocked) or (farm=="hen" and not self.hen_farm_unlocked)
            gate_tex=TEX_LOCKED_ANIMAL_GATE if locked else gate.get_tile_texture()
            surf.blit(pygame.transform.scale(gate_tex,(scaled_tile_size,scaled_tile_size)),(sx,sy))

        for tree in self.fruit_trees:

            sx = (tree.x * TILE_SIZE - cam_x)*zoom

            sy = (tree.y * TILE_SIZE - cam_y)*zoom

            scaled = pygame.transform.scale(tree.get_texture(), (int(96*zoom), int(130*zoom)))

            surf.blit(scaled, (sx-24*zoom, sy-45*zoom))



        for typ, x, y in self.decor:

            sx = (x*TILE_SIZE - cam_x)*zoom

            sy = (y*TILE_SIZE - cam_y)*zoom

            if typ == "coop":

                scaled = pygame.transform.scale(TEX_CHICKEN_COOP, (int(TILE_SIZE*3*zoom), int(TILE_SIZE*2*zoom)))

                surf.blit(scaled, (sx,sy))

            elif typ == "scarecrow":
                # Keep the portrait proportions; square scaling made the scarecrow look squashed.
                sc_w=int(TILE_SIZE*1.45*zoom)
                sc_h=int(TILE_SIZE*1.78*zoom)
                scaled=pygame.transform.smoothscale(TEX_SCARECROW,(sc_w,sc_h))
                surf.blit(scaled,(sx-int(sc_w*0.50),sy-int(sc_h*0.82)))

            elif typ == "truck":

                scaled = pygame.transform.scale(TEX_TRUCK, (int(TILE_SIZE*4*zoom), int(TILE_SIZE*2.2*zoom)))

                surf.blit(scaled, (sx-18*zoom, sy-20*zoom))

            elif typ == "seed_shop":
                scaled=pygame.transform.scale(TEX_SEED_SHOP,(int(110*zoom),int(105*zoom)))
                surf.blit(scaled,(sx-int(15*zoom),sy-int(45*zoom)))

        for vending in self.vending_machines:

            sx = (vending.x * TILE_SIZE - cam_x) * zoom

            sy = (vending.y * TILE_SIZE - cam_y) * zoom

            scaled = pygame.transform.scale(TEX_VENDING_MACHINE, (scaled_tile_size, scaled_tile_size * 2))

            surf.blit(scaled, (sx, sy - scaled_tile_size))

        scaled_barn = pygame.transform.scale(TEX_BARN, (int(TILE_SIZE*5*zoom), int(TILE_SIZE*4*zoom)))

        # Draw the supplied Bhutanese farmhouse, preserving its photo aspect ratio.
        house_h = int(TILE_SIZE * 4.0 * zoom)
        house_w = int(house_h * (TEX_HOUSE.get_width() / max(1, TEX_HOUSE.get_height())))
        scaled_house = pygame.transform.smoothscale(TEX_HOUSE, (house_w, house_h))

        surf.blit(scaled_barn, ((15*TILE_SIZE - cam_x)*zoom, (2*TILE_SIZE - cam_y)*zoom))

        # Keep the original farmhouse location while centering the larger image.
        house_x = (30*TILE_SIZE - cam_x)*zoom - house_w // 2 + int(TILE_SIZE*2*zoom)
        house_y = (1*TILE_SIZE - cam_y)*zoom - int(TILE_SIZE*0.7*zoom)
        surf.blit(scaled_house, (house_x, house_y))

class Player:

    def __init__(self, x, y):

        self.x = x * TILE_SIZE

        self.y = y * TILE_SIZE

        self.tx = x

        self.ty = y

        self.base_speed = 300

        self.run_speed = 500

        self.moving = False

        self.running = False

        self.move_start_x = 0

        self.move_start_y = 0

        self.move_target_x = 0

        self.move_target_y = 0

        self.move_progress = 0

        self.move_duration = 0.16

        self.run_duration = 0.10

        self.current_duration = 0.16

        self.move_timer = 0

        self.anim_frame = 0

        self.dust_timer = 0
        self.character = "boy"
        self.player_name = ""
        self.player_grade = "Medium"

    def set_profile(self, name, difficulty, character):
        self.player_name = str(name).strip()
        self.player_grade = str(difficulty).strip() if str(difficulty).strip() in ("Easy", "Medium", "Hard") else "Medium"
        self.character = character if character in ("boy", "girl") else "boy"

    def start_move(self, dx, dy, world, is_running=False):

        if not self.moving:

            nx = self.tx + dx

            ny = self.ty + dy

            if 0 <= nx < world.width and 0 <= ny < world.height and not world.is_collision(nx, ny):

                self.move_start_x = self.x

                self.move_start_y = self.y

                self.move_target_x = nx * TILE_SIZE

                self.move_target_y = ny * TILE_SIZE

                self.tx = nx

                self.ty = ny

                self.moving = True

                self.move_progress = 0

                self.move_timer = 0

                self.running = is_running

                self.current_duration = self.run_duration if is_running else self.move_duration
                play_procedural_footstep(self.running)

                return True

        return False

    def update(self, dt, world):

        if self.moving:

            self.move_timer += dt

            self.move_progress = min(1.0, self.move_timer / self.current_duration)

            t = self.move_progress

            t = t*t*(3-2*t)

            self.x = self.move_start_x + (self.move_target_x - self.move_start_x)*t

            self.y = self.move_start_y + (self.move_target_y - self.move_start_y)*t

            self.anim_frame += dt * (16 if self.running else 12)

            self.dust_timer += dt

            if self.dust_timer > (0.08 if self.running else 0.1):

                self.dust_timer = 0

                cnt = 4 if self.running else 2

                world.particle_system.emit(self.x+12, self.y+24, (180,180,160), cnt, 0.2)

            if self.move_progress >= 1.0:

                self.x = self.move_target_x

                self.y = self.move_target_y

                self.moving = False

                self.running = False

        else:

            self.anim_frame = 0

    def _gate_occupies(self, x, y):

        return any(g.occupies(x, y) for g in self.gates)



    def draw(self, surf, cam_x, cam_y, zoom):
        sx = (self.x - cam_x) * zoom
        sy = (self.y - cam_y) * zoom
        Z = lambda v: int(round(v * zoom))
        walk = math.sin(self.anim_frame * 0.35) * 2.5 if self.moving else 0
        leg = math.cos(self.anim_frame * 0.35) * 2.5 if self.moving else 0
        arm = math.sin(self.anim_frame * 0.35) * 3.0 if self.moving else 0

        # Ground shadow shared by both farmer characters.
        pygame.draw.ellipse(
            surf, (30, 60, 15, 140),
            (int(sx + Z(7)), int(sy + Z(17)), max(1, Z(28)), max(1, Z(7)))
        )

        if self.character == "girl":
            # Bhutanese-inspired kira farmer: blouse, wrapped kira, belt and shawl.
            skin = (245, 205, 170)
            hair = (48, 30, 25)
            kira_dark = (43, 91, 86)
            kira = (62, 126, 116)
            kira_light = (101, 160, 142)
            blouse = (194, 52, 67)
            sash = (222, 184, 83)
            shoe = (60, 45, 35)

            # Legs/shoes beneath the kira.
            pygame.draw.rect(surf, shoe, (int(sx + Z(8)), int(sy + Z(14 + leg)), max(1, Z(5)), max(1, Z(4))))
            pygame.draw.rect(surf, shoe, (int(sx + Z(15)), int(sy + Z(14 - leg)), max(1, Z(5)), max(1, Z(4))))

            # Long wrapped kira silhouette.
            body = [
                (int(sx + Z(7)), int(sy + Z(0 + walk))),
                (int(sx + Z(18)), int(sy + Z(0 + walk))),
                (int(sx + Z(21)), int(sy + Z(14 + walk))),
                (int(sx + Z(5)), int(sy + Z(14 + walk))),
            ]
            pygame.draw.polygon(surf, kira_dark, body)
            pygame.draw.polygon(surf, kira, [
                (int(sx + Z(9)), int(sy + Z(1 + walk))),
                (int(sx + Z(16)), int(sy + Z(1 + walk))),
                (int(sx + Z(18)), int(sy + Z(13 + walk))),
                (int(sx + Z(8)), int(sy + Z(13 + walk))),
            ])
            pygame.draw.line(surf, kira_light, (int(sx + Z(9)), int(sy + Z(4 + walk))),
                             (int(sx + Z(8)), int(sy + Z(12 + walk))), max(1, Z(1)))

            # Blouse and golden belt.
            pygame.draw.rect(surf, blouse, (int(sx + Z(8)), int(sy + Z(-4 + walk)), max(1, Z(10)), max(1, Z(6))), border_radius=max(1, Z(2)))
            pygame.draw.rect(surf, sash, (int(sx + Z(7)), int(sy + Z(1 + walk)), max(1, Z(12)), max(1, Z(2))))

            # Arms with small walking movement.
            pygame.draw.line(surf, blouse, (int(sx + Z(8)), int(sy + Z(0 + walk))),
                             (int(sx + Z(4)), int(sy + Z(6 + walk + arm))), max(1, Z(2)))
            pygame.draw.line(surf, blouse, (int(sx + Z(18)), int(sy + Z(0 + walk))),
                             (int(sx + Z(22)), int(sy + Z(6 + walk - arm))), max(1, Z(2)))
            pygame.draw.circle(surf, skin, (int(sx + Z(4)), int(sy + Z(6 + walk + arm))), max(1, Z(2)))
            pygame.draw.circle(surf, skin, (int(sx + Z(22)), int(sy + Z(6 + walk - arm))), max(1, Z(2)))

            # Head and long dark hair.
            pygame.draw.circle(surf, skin, (int(sx + Z(13)), int(sy + Z(-10 + walk))), max(1, Z(5)))
            pygame.draw.ellipse(surf, hair, (int(sx + Z(8)), int(sy + Z(-16 + walk)), max(1, Z(11)), max(1, Z(8))))
            pygame.draw.rect(surf, hair, (int(sx + Z(7)), int(sy + Z(-13 + walk)), max(1, Z(3)), max(1, Z(9))))
            pygame.draw.rect(surf, hair, (int(sx + Z(17)), int(sy + Z(-13 + walk)), max(1, Z(3)), max(1, Z(9))))

            # Small farmer hat.
            pygame.draw.ellipse(surf, (211, 176, 96), (int(sx + Z(3)), int(sy + Z(-19 + walk)), max(1, Z(21)), max(1, Z(4))))
            pygame.draw.rect(surf, (226, 194, 112), (int(sx + Z(7)), int(sy + Z(-23 + walk)), max(1, Z(13)), max(1, Z(5))))
            pygame.draw.rect(surf, (160, 115, 63), (int(sx + Z(7)), int(sy + Z(-19 + walk)), max(1, Z(13)), max(1, Z(2))))

        else:
            # Bhutanese-inspired gho farmer: wrapped dark-blue gho with waist sash.
            skin = (245, 205, 170)
            hair = (48, 30, 25)
            gho_dark = (34, 62, 92)
            gho = (45, 91, 130)
            gho_light = (78, 126, 157)
            sash = (188, 48, 52)
            shoe = (60, 45, 35)

            # Legs/shoes.
            pygame.draw.rect(surf, shoe, (int(sx + Z(7)), int(sy + Z(13 + leg)), max(1, Z(5)), max(1, Z(4))))
            pygame.draw.rect(surf, shoe, (int(sx + Z(14)), int(sy + Z(13 - leg)), max(1, Z(5)), max(1, Z(4))))

            # Wide gho body with overlapping wrap.
            body = [
                (int(sx + Z(6)), int(sy + Z(-4 + walk))),
                (int(sx + Z(19)), int(sy + Z(-4 + walk))),
                (int(sx + Z(20)), int(sy + Z(14 + walk))),
                (int(sx + Z(5)), int(sy + Z(14 + walk))),
            ]
            pygame.draw.polygon(surf, gho_dark, body)
            pygame.draw.polygon(surf, gho, [
                (int(sx + Z(8)), int(sy + Z(-3 + walk))),
                (int(sx + Z(17)), int(sy + Z(-3 + walk))),
                (int(sx + Z(18)), int(sy + Z(13 + walk))),
                (int(sx + Z(7)), int(sy + Z(13 + walk))),
            ])
            pygame.draw.polygon(surf, gho_light, [
                (int(sx + Z(8)), int(sy + Z(-2 + walk))),
                (int(sx + Z(13)), int(sy + Z(-1 + walk))),
                (int(sx + Z(12)), int(sy + Z(12 + walk))),
                (int(sx + Z(8)), int(sy + Z(12 + walk))),
            ])
            pygame.draw.rect(surf, sash, (int(sx + Z(6)), int(sy + Z(2 + walk)), max(1, Z(14)), max(1, Z(3))))

            # Broad gho sleeves and hands.
            pygame.draw.line(surf, gho, (int(sx + Z(7)), int(sy + Z(-1 + walk))),
                             (int(sx + Z(3)), int(sy + Z(6 + walk + arm))), max(1, Z(3)))
            pygame.draw.line(surf, gho, (int(sx + Z(18)), int(sy + Z(-1 + walk))),
                             (int(sx + Z(22)), int(sy + Z(6 + walk - arm))), max(1, Z(3)))
            pygame.draw.circle(surf, skin, (int(sx + Z(3)), int(sy + Z(6 + walk + arm))), max(1, Z(2)))
            pygame.draw.circle(surf, skin, (int(sx + Z(22)), int(sy + Z(6 + walk - arm))), max(1, Z(2)))

            # Head, hair and farmer hat.
            pygame.draw.circle(surf, skin, (int(sx + Z(13)), int(sy + Z(-10 + walk))), max(1, Z(5)))
            pygame.draw.ellipse(surf, hair, (int(sx + Z(9)), int(sy + Z(-15 + walk)), max(1, Z(9)), max(1, Z(5))))
            pygame.draw.ellipse(surf, (211, 176, 96), (int(sx + Z(3)), int(sy + Z(-19 + walk)), max(1, Z(21)), max(1, Z(4))))
            pygame.draw.rect(surf, (226, 194, 112), (int(sx + Z(7)), int(sy + Z(-23 + walk)), max(1, Z(13)), max(1, Z(5))))
            pygame.draw.rect(surf, (160, 115, 63), (int(sx + Z(7)), int(sy + Z(-19 + walk)), max(1, Z(13)), max(1, Z(2))))

class Animal:

    def __init__(self, species, x, y, world):

        self.species = species

        self.x = x

        self.y = y

        self.vx = random.uniform(-5,5)

        self.vy = random.uniform(-5,5)

        self.world = world

        self.anim_frame = random.uniform(0,10)
        self.product_ready=True if species=="cow" else False; self.product_cooldown=0.0; self.fed_recently=False

        # keeps the animal's sprite from overlapping the fence visually

        inset = 30 if species == "cow" else 15  # keeps the animal's sprite from overlapping the fence visually

        if species == "cow" and world.pasture_rect:

            px1, py1, px2, py2 = world.pasture_rect

            self.boundary_min_x = (px1 + 1) * TILE_SIZE + inset

            self.boundary_max_x = px2 * TILE_SIZE - inset

            self.boundary_min_y = (py1 + 1) * TILE_SIZE + inset

            self.boundary_max_y = py2 * TILE_SIZE - inset

        elif species == "chicken" and world.coop_rect:

            cx1, cy1, cx2, cy2 = world.coop_rect

            self.boundary_min_x = (cx1 + 1) * TILE_SIZE + inset

            self.boundary_max_x = cx2 * TILE_SIZE - inset

            self.boundary_min_y = (cy1 + 1) * TILE_SIZE + inset

            self.boundary_max_y = cy2 * TILE_SIZE - inset

        else:

            # Fallback in case a rect isn't set up yet

            self.boundary_min_x = x - 50

            self.boundary_max_x = x + 50

            self.boundary_min_y = y - 50

            self.boundary_max_y = y + 50

    def feed(self):
        if self.species=="cow":self.product_ready=True;self.product_cooldown=0.0;self.fed_recently=True;return True
        return False
    def collect_milk(self,gs,inv):
        if self.species!="cow":return False,"This animal cannot be milked."
        if not self.product_ready:return False,f"This cow needs {int(self.product_cooldown)}s before it can be milked again."
        if gs.energy<5:return False,"Not enough energy! Need 5 energy."
        self.product_ready=False;self.product_cooldown=30.0;self.fed_recently=False;inv.add("milk",1);gs.energy=max(0,gs.energy-5);gs.energy_used_today+=5;gs.add_exp(4);return True,"Cow milked! +1 Milk, -5 energy"
    def update_product(self,dt):
        if self.species=="cow" and not self.product_ready:
            self.product_cooldown=max(0.0,self.product_cooldown-dt)
            if self.product_cooldown<=0:self.product_ready=True
    def update(self, dt):

        if random.random() < 0.01:

            self.vx += random.uniform(-8, 8)

            self.vy += random.uniform(-8, 8)

            speed = math.sqrt(self.vx**2 + self.vy**2)

            if speed > 25:

                self.vx = (self.vx / speed) * 25

                self.vy = (self.vy / speed) * 25

        new_x = self.x + self.vx * dt

        new_y = self.y + self.vy * dt

        if new_x < self.boundary_min_x:

            new_x = self.boundary_min_x

            self.vx = abs(self.vx) * 0.5

        elif new_x > self.boundary_max_x:

            new_x = self.boundary_max_x

            self.vx = -abs(self.vx) * 0.5

        if new_y < self.boundary_min_y:

            new_y = self.boundary_min_y

            self.vy = abs(self.vy) * 0.5

        elif new_y > self.boundary_max_y:

            new_y = self.boundary_max_y

            self.vy = -abs(self.vy) * 0.5

        self.x = new_x

        self.y = new_y

        self.anim_frame += dt * 5

    def draw(self, surf, cam_x, cam_y, zoom):

        sx = (self.x - cam_x)*zoom

        sy = (self.y - cam_y)*zoom

        if self.species == "cow":

            bob = abs(math.sin(self.anim_frame*0.12))*3*zoom

            leg = math.sin(self.anim_frame*0.22)*5*zoom

            pygame.draw.ellipse(surf, (30,55,20,100), (sx-24*zoom, sy+14*zoom, 48*zoom, 10*zoom))

            pygame.draw.rect(surf, (45,40,40), (sx-15*zoom, sy+6*zoom+int(leg), max(1,int(6*zoom)), max(1,int(12*zoom))), border_radius=1)

            pygame.draw.rect(surf, (45,40,40), (sx+8*zoom, sy+6*zoom-int(leg), max(1,int(6*zoom)), max(1,int(12*zoom))), border_radius=1)

            pygame.draw.rect(surf, (235,230,225), (sx-9*zoom, sy+8*zoom-int(leg), max(1,int(6*zoom)), max(1,int(12*zoom))), border_radius=1)

            pygame.draw.rect(surf, (235,230,225), (sx+2*zoom, sy+8*zoom+int(leg), max(1,int(6*zoom)), max(1,int(12*zoom))), border_radius=1)

            pygame.draw.ellipse(surf, (245,242,238), (sx-22*zoom, sy-14*zoom-int(bob), 44*zoom, 26*zoom))

            pygame.draw.ellipse(surf, (242,180,192), (sx-4*zoom, sy+7*zoom-int(bob), 12*zoom, 6*zoom))

            pygame.draw.circle(surf, (35,32,33), (sx-12*zoom, sy-4*zoom-int(bob)), max(1,int(9*zoom)))

            pygame.draw.circle(surf, (35,32,33), (sx+6*zoom, sy-6*zoom-int(bob)), max(1,int(8*zoom)))

            pygame.draw.ellipse(surf, (35,32,33), (sx-3*zoom, sy-12*zoom-int(bob), 14*zoom, 8*zoom))

            pygame.draw.circle(surf, (35,32,33), (sx+14*zoom, sy+2*zoom-int(bob)), max(1,int(6*zoom)))

            hx = sx+16*zoom

            pygame.draw.rect(surf, (245,242,238), (hx, sy-22*zoom-int(bob), 16*zoom, 18*zoom), border_radius=max(1,int(4*zoom)))

            pygame.draw.circle(surf, (35,32,33), (hx+4*zoom, sy-18*zoom-int(bob)), max(1,int(5*zoom)))

            pygame.draw.circle(surf, (10,10,15), (hx+11*zoom, sy-15*zoom-int(bob)), max(1,int(2*zoom)))

            pygame.draw.ellipse(surf, (242,175,188), (hx+10*zoom, sy-11*zoom-int(bob), 12*zoom, 8*zoom))

            pygame.draw.circle(surf, (235,230,225), (hx+2*zoom, sy-24*zoom-int(bob)), max(1,int(3*zoom)))

        else:

            pygame.draw.ellipse(surf, (30,55,20,90), (sx-8*zoom, sy+10*zoom, 16*zoom, 5*zoom))

            pygame.draw.line(surf, (245,170,15), (sx-3*zoom, sy+4*zoom), (sx-4*zoom, sy+11*zoom), max(1,int(2*zoom)))

            pygame.draw.line(surf, (245,170,15), (sx+3*zoom, sy+4*zoom), (sx+4*zoom, sy+11*zoom), max(1,int(2*zoom)))

            pygame.draw.circle(surf, (245,245,245), (sx, sy), max(1,int(11*zoom)))

            pygame.draw.ellipse(surf, (225,225,225), (sx-7*zoom, sy-3*zoom, 8*zoom, 7*zoom))

            pygame.draw.circle(surf, (250,250,250), (sx+8*zoom, sy-9*zoom), max(1,int(6.5*zoom)))

            pygame.draw.circle(surf, (225,30,30), (sx+8*zoom, sy-16*zoom), max(1,int(3*zoom)))

            pygame.draw.circle(surf, (225,30,30), (sx+9*zoom, sy-4*zoom), max(1,int(2.5*zoom)))

            pygame.draw.circle(surf, (15,15,15), (sx+10*zoom, sy-10*zoom), max(1,int(1.5*zoom)))

            pygame.draw.polygon(surf, (250,160,10), [(sx+12*zoom, sy-9*zoom), (sx+18*zoom, sy-7*zoom), (sx+12*zoom, sy-5*zoom)])

# ==========================================

# TUTORIAL CLASS

# ==========================================

class Tutorial:

    def __init__(self):

        self.steps = [

            {"title":"Welcome to AgriQuest!","text":"This tutorial will teach you the basics of farming.\nPress SPACE to continue.","controls":[]},

            {"title":"Movement","text":"Use WASD or Arrow Keys to move your farmer.\nHold SHIFT to run!","controls":["WASD / Arrows","Hold SHIFT: Run"]},

            {"title":"Energy System","text":"Every action costs energy!\n- Planting: 8 energy\n- Harvesting: 5 energy\n- Fruit trees: 10 energy\n- Selling: 1 energy per item\nUse the Vending Machine (V) to restore energy!","controls":["Buy energy drinks from vending machine"]},

            {"title":"Zoom Controls","text":"Press Q to zoom in, E to zoom out.","controls":["Q: Zoom In","E: Zoom Out"]},

            {"title":"Inventory & Barn Storage","text":"Harvested crops go to your INVENTORY.\nPress B near the barn to open storage!\nClick the → button to move items from inventory to barn.","controls":["B: Open Barn Storage","→: Transfer to barn"]},

            {"title":"Truck & City Market","text":"Stand near the truck (near the house area) and press M to travel to the city market!\nSell your goods from inventory for high prices!","controls":["M: Open City Market"]},

            {"title":"Vending Machine","text":"There's a tall vending machine beside the barn! Press V to buy energy drinks!\nStand next to it and press V to open the menu.","controls":["V: Open Vending Machine"]},

            {"title":"Harvest Fruit Trees","text":"Stand next to orange or apple trees and press F to harvest fruits!\nFruits go to your inventory. Costs 10 energy.","controls":["F: Harvest fruits from trees"]},

            {"title":"Educational Questions","text":"You'll get plant biology questions when planting and harvesting crops!\nAnswer correctly for bonus rewards.","controls":["Learn while you farm!"]},

            {"title":"Daily Quiz","text":"Click the Daily Quiz button once each in-game day!\nAnswer 5 questions. Each correct answer earns Nu. 20.","controls":["Click Daily Quiz","Answer 5 questions"]},

            {"title":"Planting Crops","text":"Stand on an empty farm row. Press 1-8 to select seeds,\nthen press P to plant a full row. Costs 8 energy + 6 real seeds. Answer the question, then water the row!","controls":["1-8: Select seed","P: Plant with quiz","W: Water planted row"]},

            {"title":"Harvesting Crops","text":"When a full row is fully grown, stand on it and press H.\nAnswer the question to harvest the whole planted row at once. Costs 5 energy.","controls":["H: Harvest crops with quiz"]},

            {"title":"Animals","text":"Cows and chickens live in fenced areas. They produce\nmilk and eggs automatically, stored in your inventory.","controls":[]},

            {"title":"Save & Load","text":"Press F5 to save your game. Press F9 to load.","controls":["F5: Save","F9: Load"]},

            {"title":"Tutorial End","text":"You're ready to farm! Press T anytime to replay this tutorial.\nGood luck!","controls":["T: Replay Tutorial"]}

        ]

        self.active = False

        self.current_step = 0

        self.font_large = pygame.font.Font(None,36)

        self.font_medium = pygame.font.Font(None,28)

        self.font_small = pygame.font.Font(None,20)

    def start(self):

        self.active = True

        self.current_step = 0

    def next_step(self):

        if self.current_step < len(self.steps)-1:

            self.current_step += 1

        else:

            self.active = False

    def draw(self, surf):

        if not self.active:

            return

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        overlay.fill((0,0,0))

        overlay.set_alpha(200)

        surf.blit(overlay, (0,0))

        panel_w, panel_h = 700, 520

        panel_x = (SCREEN_WIDTH - panel_w)//2

        panel_y = (SCREEN_HEIGHT - panel_h)//2

        pygame.draw.rect(surf, (50,50,70), (panel_x, panel_y, panel_w, panel_h), border_radius=15)

        pygame.draw.rect(surf, COLOR_GOLD, (panel_x, panel_y, panel_w, panel_h), 3, border_radius=15)

        step = self.steps[self.current_step]

        title = self.font_large.render(step["title"], True, COLOR_WHITE)

        surf.blit(title, (panel_x+panel_w//2-title.get_width()//2, panel_y+30))

        lines = step["text"].split("\n")

        y_offset = panel_y + 90

        for line in lines:

            txt = self.font_medium.render(line, True, (220,220,220))

            surf.blit(txt, (panel_x+50, y_offset))

            y_offset += 35

        if step["controls"]:

            ctrl_title = self.font_small.render("Controls:", True, COLOR_GOLD)

            surf.blit(ctrl_title, (panel_x+50, y_offset+10))

            y_offset += 40

            for ctrl in step["controls"]:

                ctrl_txt = self.font_small.render(f"• {ctrl}", True, (200,200,200))

                surf.blit(ctrl_txt, (panel_x+70, y_offset))

                y_offset += 28

        prog = self.font_small.render(f"Step {self.current_step+1}/{len(self.steps)}", True, (180,180,180))

        surf.blit(prog, (panel_x+20, panel_y+panel_h-40))

        button_w, button_h = 120, 40

        button_x = panel_x+panel_w-button_w-20

        button_y = panel_y+panel_h-button_h-20

        pygame.draw.rect(surf, (60,100,60), (button_x, button_y, button_w, button_h), border_radius=5)

        btn_txt = "Next →" if self.current_step < len(self.steps)-1 else "Finish"

        btn_surf = self.font_medium.render(btn_txt, True, COLOR_WHITE)

        surf.blit(btn_surf, (button_x+button_w//2-btn_surf.get_width()//2, button_y+button_h//2-btn_surf.get_height()//2))

    def handle_event(self, event):

        if not self.active: return

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_SPACE:

                self.next_step()

            elif event.key == pygame.K_ESCAPE:

                self.active = False

        elif event.type == pygame.MOUSEBUTTONDOWN:

            mx, my = event.pos

            panel_w, panel_h = 700, 520

            panel_x = (SCREEN_WIDTH - panel_w)//2

            panel_y = (SCREEN_HEIGHT - panel_h)//2

            button_w, button_h = 120, 40

            button_x = panel_x+panel_w-button_w-20

            button_y = panel_y+panel_h-button_h-20

            if button_x <= mx <= button_x+button_w and button_y <= my <= button_y+button_h:

                self.next_step()

# ==========================================

# UI

# ==========================================

class UI:

    def __init__(self):

        self.font = pygame.font.Font(None, 24)

        self.small_font = pygame.font.Font(None, 18)
        self.collapsed = False
        self.minimize_rect = pygame.Rect(0, 0, 1, 1)
        self.daily_quiz_rect = pygame.Rect(0, 0, 1, 1)

        # Define exit button rect for click handling

        self.exit_rect = pygame.Rect(SCREEN_WIDTH - 70, 5, 60, 30)

    def handle_click(self, pos):
        if self.minimize_rect.collidepoint(pos):
            self.collapsed = not self.collapsed
            return True

        if self.daily_quiz_rect.collidepoint(pos):
            return "daily_quiz"

        return False

    def draw(self, surf, game_state, inventory, player, world, quiz_active, question_active, barn_storage_active, vending_machine_active, city_market_active):

        global SCREEN_WIDTH, SCREEN_HEIGHT
        SCREEN_WIDTH, SCREEN_HEIGHT = surf.get_size()

        # Collapsed HUD: ONLY the top information panel collapses. Inventory stays visible.
        if self.collapsed:
            top_bar = pygame.Surface((SCREEN_WIDTH, 38), pygame.SRCALPHA)
            top_bar.fill((55, 55, 60, 170))
            surf.blit(top_bar, (0, 0))
            self.minimize_rect = pygame.Rect(SCREEN_WIDTH - 105, 5, 36, 28)
            pygame.draw.rect(surf, (75, 82, 78), self.minimize_rect, border_radius=7)
            pygame.draw.rect(surf, COLOR_GOLD, self.minimize_rect, 2, border_radius=7)
            txt = self.small_font.render("+", True, COLOR_WHITE)
            surf.blit(txt, txt.get_rect(center=self.minimize_rect.center))
            exit_rect = pygame.Rect(SCREEN_WIDTH - 65, 5, 55, 30)
            pygame.draw.rect(surf, (150, 60, 60), exit_rect, border_radius=5)
            pygame.draw.rect(surf, (200, 100, 100), exit_rect, 2, border_radius=5)
            exit_text = self.small_font.render("✕ Exit", True, COLOR_WHITE)
            surf.blit(exit_text, (exit_rect.x + 10, exit_rect.y + 8))
            self.exit_rect = exit_rect
            self.daily_quiz_rect = pygame.Rect(0, 0, 1, 1)

        if not self.collapsed:
            # Draw top bar background (taller, to fit everything cleanly)

            TOP_BAR_HEIGHT = 110

            top_bar = pygame.Surface((SCREEN_WIDTH, TOP_BAR_HEIGHT))

            top_bar.fill(COLOR_UI_BG)

            top_bar.set_alpha(230)

            surf.blit(top_bar, (0,0))

            # Minimize HUD button (−) immediately left of Exit.
            self.minimize_rect = pygame.Rect(SCREEN_WIDTH - 107, 5, 36, 30)
            pygame.draw.rect(surf, (75, 82, 78), self.minimize_rect, border_radius=6)
            pygame.draw.rect(surf, COLOR_GOLD, self.minimize_rect, 2, border_radius=6)
            minus = self.small_font.render("−", True, COLOR_WHITE)
            surf.blit(minus, minus.get_rect(center=self.minimize_rect.center))

            # Exit button (top-right corner, fixed spot)

            exit_rect = pygame.Rect(SCREEN_WIDTH - 65, 5, 55, 30)

            pygame.draw.rect(surf, (150, 60, 60), exit_rect, border_radius=5)

            pygame.draw.rect(surf, (200, 100, 100), exit_rect, 2, border_radius=5)

            exit_text = self.small_font.render("✕ Exit", True, COLOR_WHITE)

            surf.blit(exit_text, (exit_rect.x + 10, exit_rect.y + 8))

            # Time and weather (top-left)

            time_text = self.font.render(f"Day {game_state.day}  {game_state.get_time_str()}  {game_state.weather.upper()}  {game_state.season.name}", True, COLOR_WHITE)

            surf.blit(time_text, (10, 8))

            # Energy bar (left column, row 2)

            energy_width = 200

            energy_x = 10

            energy_y = 35

            pygame.draw.rect(surf, COLOR_ENERGY_BG, (energy_x, energy_y, energy_width, 20), border_radius=10)

            energy_percent = game_state.energy / game_state.max_energy

            energy_color = COLOR_ENERGY if energy_percent > 0.3 else (255,50,50)

            pygame.draw.rect(surf, energy_color, (energy_x, energy_y, int(energy_width*energy_percent), 20), border_radius=10)

            energy_text = self.small_font.render(f"⚡ ENERGY: {int(game_state.energy)}/{game_state.max_energy}", True, COLOR_WHITE)

            surf.blit(energy_text, (energy_x+5, energy_y+4))

            # Health bar (left column, row 3)

            health_width = 200

            health_x = 10

            health_y = 60

            pygame.draw.rect(surf, COLOR_HEALTH_BG, (health_x, health_y, health_width, 20), border_radius=10)

            hp_percent = game_state.health / game_state.max_health

            hp_color = (46,204,113) if hp_percent>0.5 else (241,196,15) if hp_percent>0.2 else (231,76,60)

            pygame.draw.rect(surf, hp_color, (health_x, health_y, int(health_width*hp_percent), 20), border_radius=10)

            health_text = self.small_font.render(f"❤️ HEALTH: {int(game_state.health)}/{game_state.max_health}", True, COLOR_WHITE)

            surf.blit(health_text, (health_x+5, health_y+4))

            # --- Responsive right-side status panel ---
            # Keep money separate from the minimize/Exit buttons.
            # Put the remaining status information into a dedicated box below them
            # so labels never spill outside the panel or fight for the same space.
            controls_left = SCREEN_WIDTH - 107

            # Money gets its own compact box on the top row, immediately left of the HUD buttons.
            money_box = pygame.Rect(max(210, controls_left - 86), 4, 76, 30)
            pygame.draw.rect(surf, (35, 38, 45, 235), money_box, border_radius=7)
            pygame.draw.rect(surf, COLOR_GOLD, money_box, 2, border_radius=7)
            money_text = self.font.render(f"${game_state.money}", True, COLOR_GOLD)
            money_text = pygame.transform.smoothscale(
                money_text,
                (min(money_text.get_width(), money_box.width - 10), money_text.get_height())
            ) if money_text.get_width() > money_box.width - 10 else money_text
            surf.blit(money_text, money_text.get_rect(center=money_box.center))

            # Status panel sits underneath the controls, never underneath the buttons.
            status_width = min(265, max(210, SCREEN_WIDTH - 250))
            status_x = max(215, SCREEN_WIDTH - status_width - 10)
            status_y = 42
            status_h = 64
            status_rect = pygame.Rect(status_x, status_y, status_width, status_h)

            pygame.draw.rect(surf, (31, 34, 42, 225), status_rect, border_radius=10)
            pygame.draw.rect(surf, (75, 78, 92), status_rect, 2, border_radius=10)

            # XP bar is fully contained inside the status box.
            inner_x = status_x + 10
            inner_w = status_width - 20
            exp_y = status_y + 8
            exp_h = 20
            pygame.draw.rect(surf, (50, 50, 60), (inner_x, exp_y, inner_w, exp_h), border_radius=10)
            exp_percent = game_state.exp / game_state.exp_needed if game_state.exp_needed > 0 else 1
            pygame.draw.rect(
                surf, COLOR_EXP,
                (inner_x, exp_y, int(inner_w * max(0, min(1, exp_percent))), exp_h),
                border_radius=10
            )
            exp_text = self.small_font.render(
                f"LV.{game_state.level} ({game_state.exp}/{game_state.exp_needed} XP)",
                True, COLOR_WHITE
            )
            # Clip the XP label so it can never render outside the bar.
            clip_before = surf.get_clip()
            surf.set_clip(pygame.Rect(inner_x + 4, exp_y, inner_w - 8, exp_h))
            surf.blit(exp_text, (inner_x + 7, exp_y + 3))
            surf.set_clip(clip_before)

            # Second row: two compact labels that always stay inside the panel.
            zoom_percent = int((game_state.zoom - MIN_ZOOM) / (MAX_ZOOM - MIN_ZOOM) * 100)
            inv_count = sum(1 for v in inventory.items.values() if v > 0)
            zoom_text = self.small_font.render(f"ZOOM: {zoom_percent}%", True, COLOR_WHITE)
            inv_text = self.small_font.render(f"Inventory: {inv_count} types", True, (205, 205, 205))
            used_text = self.small_font.render(
                f"Used today: {int(game_state.energy_used_today)}",
                True, (205, 205, 205)
            )

            label_y = status_y + 35
            surf.blit(zoom_text, (inner_x + 2, label_y))

            # Inventory follows zoom only when there is enough room; otherwise it goes
            # to the next line instead of escaping the panel.
            if zoom_text.get_width() + 10 + inv_text.get_width() <= inner_w:
                surf.blit(inv_text, (inner_x + zoom_text.get_width() + 12, label_y))
                used_y = label_y + 18
            else:
                surf.blit(inv_text, (inner_x + 2, label_y + 18))
                used_y = label_y

            # Put "Used today" on the lowest available line, clipped to the panel.
            surf.set_clip(status_rect.inflate(-6, -4))
            surf.blit(used_text, (inner_x + max(2, inner_w - used_text.get_width() - 2), used_y))
            surf.set_clip(clip_before)

            # Small Daily Quiz button.
            quiz_button_w, quiz_button_h = 118, 32
            self.daily_quiz_rect = pygame.Rect(
                max(8, SCREEN_WIDTH - quiz_button_w - 10),
                114,
                quiz_button_w,
                quiz_button_h
            )
            pygame.draw.rect(surf, (62, 91, 68), self.daily_quiz_rect, border_radius=8)
            pygame.draw.rect(surf, COLOR_GOLD, self.daily_quiz_rect, 2, border_radius=8)
            quiz_button_text = self.small_font.render("Daily Quiz", True, COLOR_WHITE)
            surf.blit(quiz_button_text, quiz_button_text.get_rect(center=self.daily_quiz_rect.center))

            # Daily quiz reminder

            if not quiz_active and not question_active and not barn_storage_active and not vending_machine_active and not city_market_active and game_state.day_changed and not hasattr(game_state, 'quiz_reminder_shown'):

                game_state.quiz_reminder_shown = True

                reminder = self.small_font.render("📚 Daily Quiz available! 5 questions • Nu. 20 each 📚", True, COLOR_GOLD)

                rem_rect = reminder.get_rect(center=(SCREEN_WIDTH//2, 90))

                bg = pygame.Surface((reminder.get_width()+20, 25))

                bg.fill((0,0,0))

                bg.set_alpha(180)

                surf.blit(bg, (rem_rect.x-10, rem_rect.y-2))

                surf.blit(reminder, rem_rect)



        # Toolbar

        toolbar_y = SCREEN_HEIGHT - 70

        slot_w = 90

        slot_spacing = 15

        total_w = len(inventory.toolbar)*slot_w + (len(inventory.toolbar)-1)*slot_spacing

        start_x = (SCREEN_WIDTH - total_w)//2

        pygame.draw.rect(surf, (20,20,30,200), (start_x-10, toolbar_y-5, total_w+20, 70), border_radius=10)

        for i,item in enumerate(inventory.toolbar):

            x = start_x + i*(slot_w+slot_spacing)

            bg = (60,60,80) if i != inventory.selected_slot else (100,100,140)

            pygame.draw.rect(surf, bg, (x, toolbar_y, slot_w, 60), border_radius=8)

            pygame.draw.rect(surf, COLOR_GOLD if i==inventory.selected_slot else (100,100,120), (x, toolbar_y, slot_w, 60), 2, border_radius=8)

            if item:

                if item.endswith("_seed"):
                    tex=TEX_WHEAT_SEED if item=="wheat_seed" else TEX_CORN_SEED if item=="corn_seed" else TEX_NEW_SEEDS.get(item.replace("_seed",""),TEX_WHEAT_SEED)
                    scaled_seed=pygame.transform.smoothscale(tex,(32,32));surf.blit(scaled_seed,(x+slot_w//2-16,toolbar_y+12))

                count = inventory.items.get(item,0)

                if count>0:

                    cnt_surf = self.small_font.render(str(count), True, COLOR_WHITE)

                    pygame.draw.circle(surf, (50,50,70), (x+slot_w-15, toolbar_y+50), 10)

                    surf.blit(cnt_surf, (x+slot_w-19, toolbar_y+46))



        # Context-sensitive hints

        pt = (player.tx, player.ty)

        hint = ""

        truck_found = False

        for typ, x, y in world.decor:

            if typ == "truck":

                if abs(x - player.tx) <= 2 and abs(y - player.ty) <= 1:

                    hint = "🚛 Press M to go to the City Market! Sell your harvest! 🚛"

                    truck_found = True

                    break

        if not hint:

            for vending in world.vending_machines:

                if abs(vending.x - player.tx) <= 1 and abs(vending.y - player.ty) <= 1:

                    hint = "Press V to buy Energy Drinks! (Restores 50 energy - $10)"

                    break

        if not hint:

            if 14 <= player.tx <= 20 and 1 <= player.ty <= 6:

                hint = "Press B to open Barn Storage! (Move items from inventory to barn)"

            else:

                for tree in world.fruit_trees:

                    if abs(tree.x - player.tx) <= 1 and abs(tree.y - player.ty) <= 1 and tree.has_fruits:

                        hint = "🍊 Press F to harvest fruit! (Costs 10 energy, goes to inventory)"

                        break

        if not hint:

            if pt in world.crops:

                crop = world.crops[pt]

                row_id = crop.get("row_id")

                row_crops = world.get_row_crops(row_id) if row_id is not None else []

                if len(row_crops) == ROW_CROP_COUNT:

                    row_growth = min(c.get("growth", 0.0) for _, c in row_crops)

                    if row_growth >= 1.0:

                        hint = f"🌾 Press H to Harvest FULL ROW! (+{len(row_crops)} {crop['type']})"

                    else:

                        hint = f"🌱 Row growing: {int(row_growth * 100)}%"

                elif crop.get("legacy_single"):

                    if crop.get("growth", 0.0) >= 1.0:

                        hint = "🌾 Press H to Harvest! (Old save crop)"

                    else:

                        hint = f"🌱 Growing: {int(crop.get('growth', 0.0) * 100)}%"

            elif world.tiles[player.ty][player.tx] == TileType.SOIL:

                if FARM_SOIL_Y_MIN <= player.ty <= FARM_SOIL_Y_MAX:

                    row_positions = world.get_row_positions(player.ty)

                    if all(

                        world.tiles[ry][rx] == TileType.SOIL

                        and (rx, ry) not in world.crops

                        for rx, ry in row_positions

                    ):

                        hint = f"🌾 Press P to Plant Row! ({ROW_SEED_REQUIREMENT} real seeds, quiz)"

                    else:

                        hint = "🌾 This row is occupied. Choose an empty row."

                else:

                    hint = "🌾 Stand inside the farm rows to plant."

        if hint:

            hint_surf = self.small_font.render(hint, True, COLOR_WHITE)

            bg = pygame.Surface((hint_surf.get_width()+20, 28))

            bg.fill((0,0,0)); bg.set_alpha(180)

            surf.blit(bg, (SCREEN_WIDTH//2 - hint_surf.get_width()//2 -10, SCREEN_HEIGHT-55))

            surf.blit(hint_surf, (SCREEN_WIDTH//2 - hint_surf.get_width()//2, SCREEN_HEIGHT-50))

# ==========================================

# SAVE/LOAD FUNCTIONS

# ==========================================

def save_game(

    game_state,

    world,

    inventory,

    player,

    quiz,

    barn_storage,

    question_manager=None,

    animals=None,

):

    fruit_data = [{"type":t.tree_type, "x":t.x, "y":t.y, "has_fruits":t.has_fruits, "fruit_regrow_timer":t.fruit_regrow_timer} for t in world.fruit_trees]

    vending_data = [{"x":v.x, "y":v.y} for v in world.vending_machines]

    data = {

        "game_state": {

            "day_time": game_state.day_time, "day": game_state.day,

            "weather": game_state.weather, "weather_timer": game_state.weather_timer,

            "money": game_state.money, "exp": game_state.exp, "level": game_state.level,

            "exp_needed": game_state.exp_needed, "energy": game_state.energy, "max_energy": game_state.max_energy,

            "health": game_state.health, "max_health": game_state.max_health,

            "season": game_state.season.value, "season_timer": game_state.season_timer,

            "achievements": game_state.achievements, "tutorial_shown": game_state.tutorial_shown,

            "zoom": game_state.zoom, "last_day": game_state.last_day,

            "energy_used_today": game_state.energy_used_today,
            "player_name": game_state.player_name,
            "player_grade": game_state.player_grade,
            "player_character": game_state.player_character,
            "certificate_ready": game_state.certificate_ready,
            "certificate_awarded": game_state.certificate_awarded

        },

        "inventory": inventory.items,

        "player": {"x": player.tx, "y": player.ty},

        "quiz": {"quiz_taken_today": quiz.quiz_taken_today, "last_day": quiz.last_day},

        "fruit_trees": fruit_data,

        "vending_machines": vending_data,

        "barn_storage": barn_storage.stored_items,
        "truck_cargo": dict(getattr(game_state, "truck_cargo", {})),

        "world": {

            "crop_system_version": 3,

            "crops": {f"{x},{y}": d for (x,y),d in world.crops.items()},

            "animal_products_timers": world.animal_products,
            "egg_spots": {f"{x},{y}":v for (x,y),v in world.egg_spots.items()},
            "cow_farm_unlocked": world.cow_farm_unlocked,
            "hen_farm_unlocked": world.hen_farm_unlocked,
            "animals": ([{"species":a.species,"x":a.x,"y":a.y,"product_ready":a.product_ready,"product_cooldown":a.product_cooldown,"fed_recently":a.fed_recently} for a in animals] if animals is not None else [])

        }

    }

    if question_manager is not None:

        data["question_manager"] = question_manager.get_state()

    try:
        temp_file = SAVE_FILE + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_file, SAVE_FILE)
        return True
    except Exception as exc:
        print(f"[SAVE ERROR] {exc}")
        try:
            if os.path.exists(SAVE_FILE + ".tmp"):
                os.remove(SAVE_FILE + ".tmp")
        except Exception:
            pass
        return False

def load_game(

    game_state,

    world,

    inventory,

    player,

    quiz,

    barn_storage,

    question_manager=None,

    animals=None,

):

    if not os.path.exists(SAVE_FILE):

        return False

    with open(SAVE_FILE, "r") as f:

        data = json.load(f)

    gs = data["game_state"]

    game_state.day_time = gs["day_time"]

    game_state.day = gs["day"]

    game_state.weather = gs["weather"]

    game_state.weather_timer = gs["weather_timer"]

    game_state.money = gs["money"]

    game_state.exp = gs["exp"]

    game_state.level = gs["level"]

    game_state.exp_needed = gs["exp_needed"]

    # Always use the intended 100/100 base stats.
    # This also repairs older saves that were created when level-ups raised them.
    game_state.max_energy = 100
    game_state.max_health = 100
    game_state.energy = min(float(gs.get("energy", 100)), 100)
    game_state.health = min(float(gs.get("health", 100)), 100)

    game_state.season = Season(gs["season"])

    game_state.season_timer = gs["season_timer"]

    game_state.achievements = gs["achievements"]

    game_state.tutorial_shown = gs.get("tutorial_shown", False)

    game_state.zoom = gs.get("zoom", 1.0)

    game_state.last_day = gs.get("last_day", 1)

    game_state.energy_used_today = gs.get("energy_used_today", 0)
    game_state.player_name = gs.get("player_name", "")
    game_state.player_grade = gs.get("player_grade", "Medium")
    if game_state.player_grade not in ("Easy", "Medium", "Hard"):
        game_state.player_grade = "Medium"
    game_state.player_character = gs.get("player_character", "boy") if gs.get("player_character", "boy") in ("boy", "girl") else "boy"
    game_state.certificate_ready = bool(gs.get("certificate_ready", game_state.level >= MAX_GAME_LEVEL))
    game_state.certificate_awarded = bool(gs.get("certificate_awarded", False))

    game_state.quiz_reminder_shown = False  # Reset reminder when loading

    game_state.update_grass_texture()

    loaded_inventory=data.get("inventory",{})
    for key in ("wheat_seed","corn_seed","carrot_seed","potato_seed","cabbage_seed","tomato_seed","onion_seed","chilli_seed","wheat","corn","carrot","potato","cabbage","tomato","onion","chilli","orange","apple","milk","egg"):loaded_inventory.setdefault(key,0)
    inventory.items=loaded_inventory

    player.tx, player.ty = data["player"]["x"], data["player"]["y"]

    player.x = player.tx * TILE_SIZE

    player.y = player.ty * TILE_SIZE

    player.moving = False

    for td in data.get("fruit_trees", []):

        for tree in world.fruit_trees:

            if tree.x == td["x"] and tree.y == td["y"]:

                tree.has_fruits = td["has_fruits"]

                tree.fruit_regrow_timer = td["fruit_regrow_timer"]

                break

    barn_data = data.get("barn_storage", {})

    for item, amount in barn_data.items():

        if item in barn_storage.stored_items:

            barn_storage.stored_items[item] = amount

    # Restore saved truck cargo as part of CONTINUE/F9.
    game_state.truck_cargo = {k: int(v) for k, v in data.get("truck_cargo", {}).items() if isinstance(v, (int,float)) and int(v) > 0}
    qd = data.get("quiz", {})

    quiz.quiz_taken_today = qd.get("quiz_taken_today", False)

    quiz.last_day = qd.get("last_day", game_state.day)

    quiz.active = False

    quiz.selected_option = -1

    quiz.show_result = False

    quiz.question_queue = []

    quiz.question_index = 0

    quiz.current_question = None

    world.crops.clear()

    for key, cd in data["world"]["crops"].items():

        x,y = map(int, key.split(","))

        # Keep old single-crop saves loadable. New rows always have a numeric row_id.

        if "row_id" not in cd:

            cd["row_id"] = f"legacy_{x}_{y}"

            cd["legacy_single"] = True

        else:

            cd["legacy_single"] = bool(cd.get("legacy_single", False))

        # Migrate old single-crop saves safely.

        if "row_id" not in cd:

            cd["row_id"] = f"legacy_{x}_{y}"

            cd["legacy_single"] = True

        else:

            cd["legacy_single"] = bool(cd.get("legacy_single", False))

        cd.setdefault("growth_stage", 0)
        cd.setdefault("watered", False)
        cd.setdefault("waterings", 0)
        cd.setdefault("growth_timer", 0.0)
        cd.setdefault("needs_water", cd.get("growth", 0.0) < 1.0)
        cd.setdefault("seed_consumed", False)

        world.crops[(x,y)] = cd

        world.tiles[y][x] = TileType.CROP

    world_data=data.get("world",{});world.animal_products=world_data.get("animal_products_timers",world.animal_products)
    for key,val in world_data.get("egg_spots",{}).items():
        try:
            x,y=map(int,key.split(","))
            if (x,y) in world.egg_spots:world.egg_spots[(x,y)]=val
        except Exception:pass
    world.cow_farm_unlocked=bool(world_data.get("cow_farm_unlocked",False))
    world.hen_farm_unlocked=bool(world_data.get("hen_farm_unlocked",False))
    world._apply_animal_farm_lock_collision()
    if animals is not None:
        saved_animals=world_data.get("animals",[])
        for i,a in enumerate(animals):
            if i<len(saved_animals):
                ad=saved_animals[i];a.x=float(ad.get("x",a.x));a.y=float(ad.get("y",a.y));a.product_ready=bool(ad.get("product_ready",a.product_ready));a.product_cooldown=float(ad.get("product_cooldown",a.product_cooldown));a.fed_recently=bool(ad.get("fed_recently",False))

    if question_manager is not None:

        question_manager.load_state(data.get("question_manager", {}))

    return True

# ==========================================

# MAIN GAME CLASS

# ==========================================


class CharacterSetupFlow:
    """First-launch farmer setup: choose boy/girl, enter a name, then choose a difficulty."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.step = 0
        self.character = None
        self.name = ""
        self.difficulty = None
        self.done = False
        self.name_active = False
        self.max_name_length = 18
        # Character-selection background.
        # Resolve it relative to this Python file so it still works even when
        # VS Code/Python is launched with a different working directory.
        self.background_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "assets",
            "character_selection_bg.png"
        )
        self.background = None
        self._load_background()
        self.difficulties = ["Easy", "Medium", "Hard"]
        self.hovered_character = None
        self.hovered_difficulty = None
        self.blink_timer = 0.0

    def _load_background(self):
        """Load the custom character-selection background from the assets folder."""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            self.background_path,
            os.path.join(base_dir, "assets", "farmer_selection_bg.png"),
            os.path.join(base_dir, "character_selection_bg.png"),
            os.path.join(base_dir, "farmer_selection_bg.png"),
            os.path.join("assets", "character_selection_bg.png"),
        ]

        # Remove duplicates while keeping the preferred filename first.
        candidates = list(dict.fromkeys(candidates))

        for path in candidates:
            try:
                if os.path.isfile(path):
                    self.background = pygame.image.load(path).convert()
                    self.background_path = path
                    print(f"[CHARACTER SETUP] Background loaded: {path}")
                    return
            except (pygame.error, OSError) as exc:
                print(f"[CHARACTER SETUP] Could not load background '{path}': {exc}")

        self.background = None
        print(
            "[CHARACTER SETUP] WARNING: No character-selection background found. "
            "Put your image at assets/character_selection_bg.png"
        )

    def _name_box_rect(self):
        card = pygame.Rect(SCREEN_WIDTH//2-300, 175, 600, 230)
        return pygame.Rect(card.x+230, card.y+55, 320, 65)

    def _character_rects(self):
        cx = SCREEN_WIDTH // 2
        card_w, card_h = 260, 300
        gap = 35
        left = pygame.Rect(cx - card_w - gap // 2, 190, card_w, card_h)
        right = pygame.Rect(cx + gap // 2, 190, card_w, card_h)
        return {"girl": left, "boy": right}

    def _continue_rect(self):
        return pygame.Rect(SCREEN_WIDTH // 2 - 105, SCREEN_HEIGHT - 82, 210, 48)

    def _difficulty_rects(self):
        cols = 3
        bw, bh, gap = 150, 64, 18
        total_w = cols * bw + (cols - 1) * gap
        x0 = (SCREEN_WIDTH - total_w) // 2
        y0 = 245
        rects = {}
        for i, difficulty in enumerate(self.difficulties):
            row, col = divmod(i, cols)
            rects[difficulty] = pygame.Rect(x0 + col * (bw + gap), y0 + row * (bh + gap), bw, bh)
        return rects

    def _cute_font(self, size, bold=False):
        """Use a friendly rounded font with safe fallbacks on different systems."""
        for font_name in ("Comic Sans MS", "Arial Rounded MT Bold", "Trebuchet MS", "DejaVu Sans"):
            font = pygame.font.SysFont(font_name, size, bold=bold)
            if font:
                return font
        return pygame.font.Font(None, size)

    def _draw_readable_text(self, surf, font, text, center, color, outline=(42, 55, 48), outline_width=3):
        """Draw cute UI text with a strong outline so it stays readable over the background."""
        shadow = font.render(text, True, outline)
        main = font.render(text, True, color)
        rect = main.get_rect(center=center)
        # Multiple tiny offsets create a clean cartoon-style outline.
        for dx, dy in ((-outline_width, 0), (outline_width, 0), (0, -outline_width), (0, outline_width),
                       (-outline_width, -outline_width), (outline_width, -outline_width),
                       (-outline_width, outline_width), (outline_width, outline_width)):
            surf.blit(shadow, shadow.get_rect(center=(center[0] + dx, center[1] + dy)))
        surf.blit(main, rect)
        return rect

    def _draw_farmer_preview(self, surf, center_x, center_y, character, scale=5):
        z = lambda v: int(v * scale)
        skin = (245, 205, 170)
        hair = (48, 30, 25)
        shoe = (60, 45, 35)
        pygame.draw.ellipse(surf, (25, 45, 25), (center_x-z(16), center_y+z(21), z(32), z(8)))
        pygame.draw.rect(surf, shoe, (center_x-z(8), center_y+z(12), z(6), z(8)))
        pygame.draw.rect(surf, shoe, (center_x+z(2), center_y+z(12), z(6), z(8)))
        if character == "girl":
            kira_dark, kira, blouse, sash = (43,91,86), (62,126,116), (194,52,67), (222,184,83)
            pygame.draw.polygon(surf, kira_dark, [
                (center_x-z(10),center_y-z(4)), (center_x+z(10),center_y-z(4)),
                (center_x+z(13),center_y+z(15)), (center_x-z(13),center_y+z(15))])
            pygame.draw.polygon(surf, kira, [
                (center_x-z(7),center_y-z(3)), (center_x+z(7),center_y-z(3)),
                (center_x+z(10),center_y+z(14)), (center_x-z(10),center_y+z(14))])
            pygame.draw.rect(surf, blouse, (center_x-z(9),center_y-z(13),z(18),z(9)), border_radius=z(2))
            pygame.draw.rect(surf, sash, (center_x-z(10),center_y-z(3),z(20),z(3)))
            pygame.draw.circle(surf, skin, (center_x,center_y-z(20)), z(8))
            pygame.draw.ellipse(surf, hair, (center_x-z(9),center_y-z(28),z(18),z(12)))
            pygame.draw.rect(surf, hair, (center_x-z(10),center_y-z(24),z(4),z(15)))
            pygame.draw.rect(surf, hair, (center_x+z(6),center_y-z(24),z(4),z(15)))
        else:
            gho_dark, gho, sash = (34,62,92), (45,91,130), (188,48,52)
            pygame.draw.polygon(surf, gho_dark, [
                (center_x-z(10),center_y-z(13)), (center_x+z(10),center_y-z(13)),
                (center_x+z(12),center_y+z(15)), (center_x-z(12),center_y+z(15))])
            pygame.draw.polygon(surf, gho, [
                (center_x-z(7),center_y-z(12)), (center_x+z(7),center_y-z(12)),
                (center_x+z(9),center_y+z(14)), (center_x-z(9),center_y+z(14))])
            pygame.draw.rect(surf, sash, (center_x-z(11),center_y-z(3),z(22),z(4)))
            pygame.draw.circle(surf, skin, (center_x,center_y-z(20)), z(8))
            pygame.draw.ellipse(surf, hair, (center_x-z(8),center_y-z(28),z(16),z(10)))
        pygame.draw.ellipse(surf, (211,176,96), (center_x-z(14),center_y-z(30),z(28),z(5)))
        pygame.draw.rect(surf, (226,194,112), (center_x-z(8),center_y-z(35),z(16),z(7)))
        pygame.draw.rect(surf, (160,115,63), (center_x-z(8),center_y-z(30),z(16),z(2)))

    def handle_event(self, event):
        if event.type == pygame.VIDEORESIZE:
            self.width, self.height = event.w, event.h
            return
        if event.type == pygame.MOUSEMOTION:
            pos = event.pos
            self.hovered_character = None
            self.hovered_difficulty = None
            if self.step == 0:
                for c, rect in self._character_rects().items():
                    if rect.collidepoint(pos):
                        self.hovered_character = c
            elif self.step == 2:
                for difficulty, rect in self._difficulty_rects().items():
                    if rect.collidepoint(pos):
                        self.hovered_difficulty = difficulty
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.step == 0:
                for c, rect in self._character_rects().items():
                    if rect.collidepoint(pos):
                        self.character = c
                        self.step = 1
                        self.name_active = False
                        self.blink_timer = 0.0
                        pygame.key.start_text_input()
                        return
            elif self.step == 1:
                if self._name_box_rect().collidepoint(pos):
                    self.name_active = True
                    self.blink_timer = 0.0
                    pygame.key.start_text_input()
                    return
                if self._continue_rect().collidepoint(pos) and self.name.strip():
                    self.name_active = False
                    pygame.key.stop_text_input()
                    self.step = 2
                return
            elif self.step == 2:
                for difficulty, rect in self._difficulty_rects().items():
                    if rect.collidepoint(pos):
                        self.difficulty = difficulty
                        self.done = True
                        pygame.key.stop_text_input()
                        return
        if event.type == pygame.TEXTINPUT and self.step == 1 and self.name_active:
            allowed = "".join(ch for ch in event.text if ch.isalnum() or ch in " -_")
            self.name = (self.name + allowed)[:self.max_name_length]
            return
        if event.type == pygame.KEYDOWN:
            if self.step == 0:
                if event.key in (pygame.K_1, pygame.K_LEFT):
                    self.character = "girl"
                    self.step = 1
                    self.name_active = False
                    pygame.key.start_text_input()
                elif event.key in (pygame.K_2, pygame.K_RIGHT):
                    self.character = "boy"
                    self.step = 1
                    self.name_active = False
                    pygame.key.start_text_input()
                elif event.key == pygame.K_RETURN and self.character:
                    self.step = 1
                    self.name_active = False
                    pygame.key.start_text_input()
            elif self.step == 1:
                if event.key == pygame.K_BACKSPACE and self.name_active:
                    self.name = self.name[:-1]
                elif event.key == pygame.K_ESCAPE:
                    self.name_active = False
                    pygame.key.stop_text_input()
                    self.step = 0
                elif event.key == pygame.K_RETURN and self.name.strip():
                    self.name_active = False
                    pygame.key.stop_text_input()
                    self.step = 2
            elif self.step == 2:
                if event.key == pygame.K_ESCAPE:
                    self.name_active = False
                    pygame.key.start_text_input()
                    self.step = 1
                elif event.key == pygame.K_RETURN and self.difficulty is not None:
                    self.done = True
                else:
                    difficulty_keys = {
                        pygame.K_e: "Easy",
                        pygame.K_m: "Medium",
                        pygame.K_h: "Hard",
                    }
                    if event.key in difficulty_keys:
                        self.difficulty = difficulty_keys[event.key]
                        self.done = True

    def update(self, dt):
        self.blink_timer += dt

    def draw(self, surf):
        # Custom background is the only environment drawn on this screen.
        # No footpaths, sidewalks, walkways, or path-like ground strips are drawn.
        bg = self.background
        surf_w, surf_h = surf.get_size()
        if bg is not None:
            # Cover the entire window without stretching the image.
            scale = max(surf_w / bg.get_width(), surf_h / bg.get_height())
            new_size = (
                max(1, int(bg.get_width() * scale)),
                max(1, int(bg.get_height() * scale))
            )
            bg_scaled = pygame.transform.smoothscale(bg, new_size)
            crop_x = max(0, (bg_scaled.get_width() - surf_w) // 2)
            crop_y = max(0, (bg_scaled.get_height() - surf_h) // 2)
            surf.blit(bg_scaled, (-crop_x, -crop_y))
        else:
            # Safe fallback until assets/character_selection_bg.png is added.
            surf.fill((31, 48, 43))

        # Friendly rounded fonts + dark outlines keep every label readable on bright scenery.
        title_font = self._cute_font(52, bold=True)
        head_font = self._cute_font(32, bold=True)
        body_font = self._cute_font(23, bold=True)
        small_font = self._cute_font(19, bold=True)
        self._draw_readable_text(
            surf, title_font, "CREATE YOUR FARMER",
            (SCREEN_WIDTH//2, 54), (255, 226, 145), (55, 48, 42), 3
        )

        if self.step == 0:
            self._draw_readable_text(surf, head_font, "Choose the farmer you will play as",
                                     (SCREEN_WIDTH//2, 105), (255, 250, 225), (43, 63, 55), 3)
            for character, rect in self._character_rects().items():
                selected = self.character == character
                hovered = self.hovered_character == character
                fill = (82, 112, 92) if selected else (55, 78, 69)
                if hovered:
                    fill = (72, 101, 83)
                pygame.draw.rect(surf, (28, 39, 35), rect.move(0, 5), border_radius=16)
                pygame.draw.rect(surf, fill, rect, border_radius=16)
                pygame.draw.rect(surf, (217, 184, 107) if selected else (92, 119, 100), rect, 3, border_radius=16)
                self._draw_farmer_preview(surf, rect.centerx, rect.centery+25, character, 5)
                label = "GIRL FARMER" if character == "girl" else "BOY FARMER"
                self._draw_readable_text(surf, head_font, label,
                                         (rect.centerx, rect.bottom-34), (255, 250, 225), (43, 63, 55), 3)
            self._draw_readable_text(surf, small_font, "Click a farmer or press 1 for girl / 2 for boy",
                                     (SCREEN_WIDTH//2, SCREEN_HEIGHT-32), (255, 248, 225), (43, 63, 55), 2)

        elif self.step == 1:
            self._draw_readable_text(surf, head_font, "What should we call your farmer?",
                                     (SCREEN_WIDTH//2, 115), (255, 250, 225), (43, 63, 55), 3)
            card = pygame.Rect(SCREEN_WIDTH//2-300, 175, 600, 230)
            pygame.draw.rect(surf, (27, 38, 34), card.move(0, 6), border_radius=18)
            pygame.draw.rect(surf, (57, 79, 68), card, border_radius=18)
            self._draw_farmer_preview(surf, card.x+120, card.centery+20, self.character or "boy", 4)
            name_box = self._name_box_rect()
            pygame.draw.rect(surf, (242, 237, 219), name_box, border_radius=10)
            pygame.draw.rect(
                surf,
                (236, 193, 91) if self.name_active else (213, 177, 99),
                name_box,
                3,
                border_radius=10
            )
            shown = self.name
            if self.name_active and int(self.blink_timer*2) % 2 == 0:
                shown += "|"
            name_surf = head_font.render(shown or "Type your name...", True, (38, 47, 42) if self.name else (110, 116, 109))
            surf.blit(name_surf, (name_box.x+16, name_box.centery-name_surf.get_height()//2))
            info_text = (
                "Type your name • Backspace to delete"
                if self.name_active
                else "Click the name box to start typing • Max 18 characters"
            )
            self._draw_readable_text(surf, small_font, info_text,
                                     (SCREEN_WIDTH//2, card.bottom-25), (255, 248, 225), (43, 63, 55), 2)
            button = self._continue_rect()
            enabled = bool(self.name.strip())
            pygame.draw.rect(surf, (64, 112, 78) if enabled else (75, 78, 74), button, border_radius=10)
            self._draw_readable_text(surf, body_font, "CONTINUE TO DIFFICULTY",
                                     button.center, (255, 250, 235), (43, 63, 55), 2)
            self._draw_readable_text(surf, small_font, "Press Enter to continue  •  Esc to go back",
                                     (SCREEN_WIDTH//2, SCREEN_HEIGHT-25), (255, 248, 225), (43, 63, 55), 2)

        else:
            self._draw_readable_text(surf, head_font, "Choose your difficulty",
                                     (SCREEN_WIDTH//2, 115), (255, 250, 225), (43, 63, 55), 3)
            self._draw_readable_text(
                surf, body_font, f"{self.name}  •  {'Girl Farmer' if self.character == 'girl' else 'Boy Farmer'}",
                (SCREEN_WIDTH//2, 155), (255, 226, 145), (55, 48, 42), 2
            )
            for difficulty, rect in self._difficulty_rects().items():
                selected = self.difficulty == difficulty
                hovered = self.hovered_difficulty == difficulty
                fill = (82, 112, 92) if selected else (55, 78, 69)
                if hovered:
                    fill = (72, 101, 83)
                pygame.draw.rect(surf, fill, rect, border_radius=10)
                pygame.draw.rect(surf, (217,184,107) if selected else (92,119,100), rect, 3, border_radius=10)
                self._draw_readable_text(surf, head_font, difficulty, rect.center,
                                         (255, 250, 225), (43, 63, 55), 3)
            self._draw_readable_text(surf, small_font, "Press E for Easy • M for Medium • H for Hard",
                                     (SCREEN_WIDTH//2, SCREEN_HEIGHT-28), (255, 248, 225), (43, 63, 55), 2)



class TruckCargoUI:
    """Barn -> truck cargo loading screen. It never touches the player's normal inventory."""
    ITEMS = (
        "wheat", "corn", "carrot", "potato", "cabbage", "tomato",
        "onion", "chilli", "orange", "apple", "milk", "egg"
    )

    def __init__(self):
        self.active = False

    def close(self):
        self.active = False

    def _layout(self):
        pw, ph = min(900, SCREEN_WIDTH - 50), min(600, SCREEN_HEIGHT - 50)
        px, py = (SCREEN_WIDTH - pw) // 2, (SCREEN_HEIGHT - ph) // 2
        return px, py, pw, ph

    def _buttons(self):
        px, py, pw, ph = self._layout()
        rows = []
        y = py + 105
        for i, item in enumerate(self.ITEMS):
            col = i % 2
            row = i // 2
            x = px + 25 + col * ((pw - 70) // 2 + 20)
            rect = pygame.Rect(x, y + row * 58, (pw - 70) // 2, 48)
            load = pygame.Rect(rect.right - 90, rect.y + 7, 78, 34)
            rows.append((item, rect, load))
        load_all = pygame.Rect(px + pw // 2 - 90, py + ph - 65, 180, 42)
        close = pygame.Rect(px + pw - 90, py + 18, 65, 32)
        return rows, load_all, close

    def draw(self, surf, barn_storage, truck_cargo):
        if not self.active:
            return

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        surf.blit(overlay, (0, 0))

        px, py, pw, ph = self._layout()
        pygame.draw.rect(surf, (43, 56, 52), (px, py, pw, ph), border_radius=16)
        pygame.draw.rect(surf, (218, 177, 62), (px, py, pw, ph), 3, border_radius=16)

        title_font = pygame.font.Font(None, 42)
        med = pygame.font.Font(None, 25)
        small = pygame.font.Font(None, 20)

        title = title_font.render("TRUCK CARGO", True, (240, 210, 100))
        surf.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, py + 38)))

        info = med.render("Move harvested crops from the BARN into the truck.", True, (235, 235, 220))
        surf.blit(info, info.get_rect(center=(SCREEN_WIDTH // 2, py + 73)))

        for item, rect, load_rect in self._buttons()[0]:
            barn_amount = barn_storage.stored_items.get(item, 0)
            truck_amount = truck_cargo.get(item, 0)

            pygame.draw.rect(surf, (58, 70, 66), rect, border_radius=8)
            pygame.draw.rect(surf, (100, 115, 105), rect, 1, border_radius=8)

            icon = BARN_ITEM_ICONS.get(item)
            if icon:
                surf.blit(pygame.transform.smoothscale(icon, (34, 34)),
                          (rect.x + 8, rect.y + 7))

            label = small.render(
                f"{item.capitalize()}   Barn: {barn_amount}   Truck: {truck_amount}",
                True, (248, 244, 225)
            )
            surf.blit(label, (rect.x + 50, rect.y + 14))

            pygame.draw.rect(surf, (66, 145, 78), load_rect, border_radius=7)
            btxt = small.render("LOAD 1", True, (255, 255, 255))
            surf.blit(btxt, btxt.get_rect(center=load_rect.center))

        rows, load_all, close = self._buttons()
        pygame.draw.rect(surf, (63, 133, 73), load_all, border_radius=8)
        pygame.draw.rect(surf, (215, 185, 95), load_all, 2, border_radius=8)
        txt = med.render("LOAD ALL", True, (255, 255, 255))
        surf.blit(txt, txt.get_rect(center=load_all.center))

        pygame.draw.rect(surf, (145, 65, 65), close, border_radius=7)
        c = small.render("CLOSE", True, (255, 255, 255))
        surf.blit(c, c.get_rect(center=close.center))

        total = sum(int(v) for v in truck_cargo.values())
        total_txt = med.render(f"Truck cargo: {total} item(s)", True, (240, 220, 120))
        surf.blit(total_txt, total_txt.get_rect(center=(SCREEN_WIDTH // 2, py + ph - 92)))

    def handle_click(self, pos, barn_storage, truck_cargo):
        if not self.active:
            return False

        rows, load_all, close = self._buttons()

        if close.collidepoint(pos):
            self.close()
            return True

        for item, rect, load_rect in rows:
            if load_rect.collidepoint(pos):
                if barn_storage.stored_items.get(item, 0) > 0:
                    barn_storage.stored_items[item] -= 1
                    truck_cargo[item] = truck_cargo.get(item, 0) + 1
                return True

        if load_all.collidepoint(pos):
            barn_storage.load_all_to_truck(truck_cargo)
            return True

        return False

MAX_GAME_LEVEL = 10


class FinalCertificateScreen:
    """Final certificate shown once when the player reaches Level 10."""
    def __init__(self):
        self.active = False
        self.closed = False
        self.player_name = "Player"

    def show(self, player_name):
        self.player_name = player_name or "Player"
        self.active = True
        self.closed = False

    def handle_event(self, event):
        if not self.active:
            return False
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            self.active = False
            self.closed = True
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.active = False
            self.closed = True
            return True
        return True

    def draw(self, screen):
        if not self.active:
            return

        sw, sh = screen.get_size()
        screen.fill((35, 100, 48))

        # Soft nature-style background.
        for i in range(18):
            x = (i * 137 + 40) % max(1, sw)
            y = (i * 83 + 25) % max(1, sh)
            pygame.draw.circle(screen, (48, 126, 58), (x, y), 80)

        # Decorative leaves / flowers.
        for x, y in ((35, 40), (sw-35, 45), (45, sh-45), (sw-45, sh-50)):
            pygame.draw.ellipse(screen, (111, 175, 67), (x-28, y-12, 45, 24))
            pygame.draw.ellipse(screen, (78, 145, 61), (x-5, y-30, 45, 24))
            pygame.draw.circle(screen, (250, 225, 110), (x, y), 7)

        cw = min(1050, sw - 70)
        ch = min(650, sh - 70)
        cx = (sw - cw) // 2
        cy = (sh - ch) // 2

        # Certificate paper.
        pygame.draw.rect(screen, (255, 248, 218), (cx, cy, cw, ch), border_radius=24)
        pygame.draw.rect(screen, (226, 174, 66), (cx, cy, cw, ch), 10, border_radius=24)
        pygame.draw.rect(screen, (122, 86, 40), (cx+18, cy+18, cw-36, ch-36), 3, border_radius=18)

        title_font = pygame.font.Font(None, 78)
        sub_font = pygame.font.Font(None, 42)
        text_font = pygame.font.Font(None, 32)
        name_font = pygame.font.Font(None, 64)
        small_font = pygame.font.Font(None, 27)

        title = title_font.render("CERTIFICATE", True, (111, 68, 25))
        screen.blit(title, title.get_rect(center=(sw//2, cy+92)))

        sub = sub_font.render("OF ACHIEVEMENT", True, (151, 101, 31))
        screen.blit(sub, sub.get_rect(center=(sw//2, cy+150)))

        txt = text_font.render("This certificate is proudly awarded to", True, (75, 75, 60))
        screen.blit(txt, txt.get_rect(center=(sw//2, cy+225)))

        name = name_font.render(str(self.player_name), True, (80, 67, 45))
        screen.blit(name, name.get_rect(center=(sw//2, cy+295)))

        pygame.draw.line(screen, (170, 132, 60), (cx+150, cy+340), (cx+cw-150, cy+340), 3)

        ach = text_font.render("For successfully completing all 10 levels of Zhing Nor", True, (75, 75, 60))
        screen.blit(ach, ach.get_rect(center=(sw//2, cy+395)))

        level = sub_font.render("LEVEL 10 COMPLETED", True, (151, 101, 31))
        screen.blit(level, level.get_rect(center=(sw//2, cy+445)))

        con = pygame.font.Font(None, 38).render("CONGRATULATIONS!", True, (128, 88, 30))
        screen.blit(con, con.get_rect(center=(sw//2, cy+505)))

        small = small_font.render("Press ENTER, SPACE or CLICK to close", True, (100, 100, 85))
        screen.blit(small, small.get_rect(center=(sw//2, cy+ch-38)))


class Game:

    def __init__(self):

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)
        self.windowed_size = self.screen.get_size()
        self.fullscreen = False

        pygame.display.set_caption("Zhing Nor")

        self.clock = pygame.time.Clock()

        self.running = True

        self.certificate_screen = FinalCertificateScreen()

        self.dt = 0

        self.world = World(40, 38)

        self.game_state = GameState()

        self.inventory = Inventory()

        self.player = Player(8, 14)

        self.question_manager = QuestionManager()


        # The player chooses difficulty once during setup. The question
        # generator keeps that difficulty active for the whole playthrough.
        self.question_manager.set_difficulty("Medium")
        self.question_manager.set_phase("farm")

        self.quiz = DailyQuiz(

        self.question_manager,

            questions_per_day=5,

        )

        self.barn_storage = BarnStorage()

        self.city_market = CityMarket()
        self.truck_cargo = {
            "wheat": 0,
            "corn": 0,
            "carrot": 0,
            "potato": 0,
            "cabbage": 0,
            "tomato": 0,
            "onion": 0,
            "chilli": 0,
            "orange": 0,
            "apple": 0,
            "milk": 0,
            "egg": 0
        }
        self.truck_cargo_ui = TruckCargoUI()
        self.game_state.truck_cargo = self.truck_cargo

        self.seed_shop=self.world.seed_shop
        self.audio=AudioManager();self.audio.start_music()
        self.mouse_target=None

        self.current_question = None

        self.pending_action = None

        self.active_vending_machine = None

        self.temp_message = None

        self.temp_message_timer = 0

        self.tutorial = Tutorial()

        self.game_state.inventory = self.inventory

        self.world.game_state = self.game_state

                # NEW: rural water tap + bucket beside the barn (tile 20,6 = open grass)

        self.water_tap = WaterTap(14, 5, TILE_SIZE)

        # Restored visible/carryable hose.
        self.hose_system = HoseSystem(TILE_SIZE)

        # Hose/tap interaction: two quick E presses toggle the mounted hose
        # water.  The hose starts dry and remains mounted on the barn wall.
        self._hose_e_last_ms = -9999
        self._hose_double_window_ms = 450

        self.world.collision[5][14] = True

        self.animals = [

            Animal("cow", 31*TILE_SIZE + 15, 24*TILE_SIZE + 15, self.world),

            Animal("cow", 34*TILE_SIZE + 10, 25*TILE_SIZE + 10, self.world),

            Animal("cow", 29*TILE_SIZE + 20, 26*TILE_SIZE + 15, self.world),

            Animal("chicken", 23*TILE_SIZE + 20, 24*TILE_SIZE + 15, self.world),

            Animal("chicken", 25*TILE_SIZE + 15, 25*TILE_SIZE + 20, self.world),

            Animal("chicken", 22*TILE_SIZE + 30, 23*TILE_SIZE + 30, self.world),

        ]

        self.ui = UI()

        self.camera_x, self.camera_y = 0, 0

        self.game_state.quiz_reminder_shown = False

        # ==========================================
        # START WITH MAIN MENU
        # MAIN MENU -> CHARACTER SETUP -> STORY -> FARM
        # ==========================================
        self.game_mode = "menu"
        self.main_menu = MainMenu()
        self.how_to_play = HowToPlayScreen()

        self.highway_scene = None

        self.marketplace_scene = None

        self.player_setup = CharacterSetupFlow(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.story = StoryManager(SCREEN_WIDTH, SCREEN_HEIGHT)




    def _sync_screen_size(self):
        """Keep layout dimensions synchronized with the real Pygame window."""
        global SCREEN_WIDTH, SCREEN_HEIGHT
        w, h = self.screen.get_size()
        if w <= 0 or h <= 0:
            return
        if (w, h) == (SCREEN_WIDTH, SCREEN_HEIGHT):
            return
        SCREEN_WIDTH, SCREEN_HEIGHT = w, h
        for obj in (getattr(self, "player_setup", None), getattr(self, "story", None),
                    getattr(self, "marketplace_scene", None), getattr(self, "highway_scene", None)):
            if obj is not None:
                if hasattr(obj, "width"): obj.width = w
                if hasattr(obj, "height"): obj.height = h
                if hasattr(obj, "screen_w"): obj.screen_w = w
                if hasattr(obj, "screen_h"): obj.screen_h = h
        self.update_camera()

    def update_camera(self):

        self.camera_x = self.player.x + TILE_SIZE//2 - SCREEN_WIDTH//(2*self.game_state.zoom)

        self.camera_y = self.player.y + TILE_SIZE//2 - SCREEN_HEIGHT//(2*self.game_state.zoom)

        max_x = self.world.width * TILE_SIZE - SCREEN_WIDTH / self.game_state.zoom

        max_y = self.world.height * TILE_SIZE - SCREEN_HEIGHT / self.game_state.zoom

        self.camera_x = max(0, min(self.camera_x, max_x))

        self.camera_y = max(0, min(self.camera_y, max_y))

    def _context_mouse_actions(self):
        """Return only the mouse interaction buttons relevant to the player's current location.

        Walking remains keyboard-controlled (WASD/arrows).  The mouse is used only for
        interaction with nearby objects, so the screen is never covered by a permanent
        action bar.
        """
        actions = []
        px, py = self.player.tx, self.player.ty

        # Locked animal farms / gates have priority so the player clearly sees progression.
        locked = self.world.is_near_locked_animal_gate(px, py)
        if locked:
            label, cost = locked
            actions.append((f"UNLOCK ${cost}", "u"))

        # Nearby gates.
        gate_near = None
        for gate in self.world.gates:
            if abs(gate.x - px) <= 1 and abs(gate.y - py) <= 1:
                gate_near = gate
                break
        if gate_near:
            actions.append(("OPEN GATE" if not gate_near.is_open else "CLOSE GATE", "r"))

        # Barn storage.
        if 14 <= px <= 20 and 1 <= py <= 6:
            actions.append(("OPEN BARN", "b"))

        # Seed shop.
        if abs(px - self.seed_shop.x) <= 1 and abs(py - self.seed_shop.y) <= 1:
            actions.append(("OPEN SEED SHOP", "o"))

        # Vending machine.
        for vending in self.world.vending_machines:
            if abs(vending.x - px) <= 1 and abs(vending.y - py) <= 1:
                actions.append(("USE VENDING", "v"))
                break

        # Hose storage and tap connection.
        if self.hose_system.near_storage(px, py):
            if self.hose_system.state == "stored":
                actions.append(("TAKE HOSE", "take_hose"))
            elif self.hose_system.state == "carried":
                actions.append(("HANG HOSE", "take_hose"))

        if self.hose_system.near_tap(px, py):
            if self.hose_system.state == "carried":
                actions.append(("CONNECT HOSE", "connect_hose"))
            elif self.hose_system.state == "connected":
                actions.append(("DISCONNECT HOSE", "connect_hose"))

        # Fruit trees.
        for tree in self.world.fruit_trees:
            if abs(tree.x - px) <= 1 and abs(tree.y - py) <= 1:
                actions.append(("PICK FRUIT", "f"))
                break

        # Animals.  Feeding and milking/egg collection are separate mouse actions.
        cow_near = False
        for animal in self.animals:
            atx, aty = int(animal.x // TILE_SIZE), int(animal.y // TILE_SIZE)
            if animal.species == "cow" and self.world.cow_farm_unlocked and abs(atx-px) <= 2 and abs(aty-py) <= 2:
                cow_near = True
                actions.append(("FEED COW", "g"))
                actions.append(("MILK COW", "e"))
                break

        if (not cow_near and self.world.hen_farm_unlocked and
                self.world.is_inside_chicken_area(px, py)):
            actions.append(("FEED HENS", "g"))
            actions.append(("COLLECT EGGS", "e"))

        # Crop actions are shown only while standing on an actual crop/soil row.
        crop = self.world.crops.get((px, py))
        if crop:
            row_id = crop.get("row_id")
            row_crops = self.world.get_row_crops(row_id) if row_id is not None else []
            if row_crops:
                row_growth = min(c.get("growth", 0.0) for _, c in row_crops)
                if row_growth >= 1.0:
                    actions.append(("HARVEST ROW", "h"))

        # Empty farm soil: allow planting with the currently selected seed.
        if not crop and 0 <= px < self.world.width and 0 <= py < self.world.height:
            if self.world.tiles[py][px] == TileType.SOIL:
                sel = self.inventory.get_selected_item()
                if sel and sel.endswith("_seed") and self.inventory.items.get(sel, 0) > 0:
                    actions.append(("PLANT ROW", "p"))

        # Parked truck: loading is only available when the player is near it.
        # Driving remains a separate action.
        for typ, x, y in self.world.decor:
            if typ == "truck" and abs(x - px) <= 2 and abs(y - py) <= 1:
                actions.append(("OPEN TRUCK CARGO", "t"))
                actions.append(("DRIVE TO HIGHWAY", "m"))
                break

        # Remove duplicate actions while preserving order.
        seen = set()
        return [(label, key) for label, key in actions if not (key in seen or seen.add(key))]

    def _load_truck_from_nearby_position(self):
        """Load everything stored in the barn into the parked truck.

        This action is deliberately available only from the truck interaction
        area. The vending machine and barn storage windows no longer display a
        LOAD TRUCK button.
        """
        px, py = self.player.tx, self.player.ty
        near_truck = False
        for typ, x, y in self.world.decor:
            if typ == "truck" and abs(x - px) <= 2 and abs(y - py) <= 1:
                near_truck = True
                break

        if not near_truck:
            self.show_temporary_message(
                "Stand near the truck to load it!",
                (220, 190, 100),
            )
            return False

        loaded = self.barn_storage.load_all_to_truck(self.truck_cargo)
        self.game_state.truck_cargo = self.truck_cargo
        if loaded:
            total = sum(loaded.values())
            self.audio.play("click")
            self.show_temporary_message(
                f"Truck loaded! {total} item(s) ready for the market.",
                (100, 210, 150),
            )
            return True

        self.show_temporary_message(
            "Nothing is stored in the barn. Store your harvest first!",
            (220, 150, 100),
        )
        return False

    def _mouse_context_rects(self):
        """Build clickable rectangles for the currently available nearby actions."""
        actions = self._context_mouse_actions()
        if not actions:
            return []
        bw, bh, gap = 150, 42, 8
        total = len(actions) * bw + max(0, len(actions)-1) * gap
        sx = max(10, (SCREEN_WIDTH - total) // 2)
        sy = SCREEN_HEIGHT - 112
        return [(pygame.Rect(sx + i*(bw+gap), sy, bw, bh), label, key)
                for i, (label, key) in enumerate(actions)]

    def _mouse_action(self, key):
        if key == "take_hose":
            if self.hose_system.near_storage(self.player.tx, self.player.ty):
                msg = self.hose_system.toggle_take_hang()
                self.water_tap.hose_connected = (self.hose_system.state == "connected")
                if msg:
                    self.show_temporary_message(msg, (100, 190, 230))
                self.audio.play("click")
            return

        if key == "connect_hose":
            if self.hose_system.near_tap(self.player.tx, self.player.ty):
                msg = self.hose_system.toggle_connect()
                self.water_tap.hose_connected = (self.hose_system.state == "connected")
                if msg:
                    self.show_temporary_message(msg, (100, 190, 230))
                self.audio.play("click")
            return

        if key == "l":
            self._load_truck_from_nearby_position()
            return

        if key == "v":
            for vending in self.world.vending_machines:
                if abs(vending.x - self.player.tx) <= 1 and abs(vending.y - self.player.ty) <= 1:
                    self.active_vending_machine = vending
                    vending.open_menu()
                    self.audio.play("click")
                    self.show_temporary_message(
                        "Vending Machine Opened! Buy energy drinks!",
                        (100, 200, 100)
                    )
                    return
            self.show_temporary_message(
                "Stand next to the vending machine!",
                (220, 190, 100)
            )
            return
        if key in ("1", "2"):
            self.inventory.selected_slot = int(key) - 1
            return
        if key.startswith("F"):
            k = getattr(pygame, "K_" + key.lower())
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {"key": k}))
            return
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {"key": getattr(pygame, "K_" + key)}))

    def _handle_mouse_controls(self, pos, button):
        # Only nearby interaction buttons are clickable.  Clicking empty world space
        # does NOT move the player; movement stays entirely on the keyboard.
        if button == 1:
            for rect, label, key in self._mouse_context_rects():
                if rect.collidepoint(pos):
                    self._mouse_action(key)
                    return True

            # Inventory toolbar slots remain mouse-selectable so purchased seeds can be
            # equipped without memorising number keys.
            ty = SCREEN_HEIGHT - 70
            sw, sp = 90, 15
            total = len(self.inventory.toolbar) * sw + max(0, len(self.inventory.toolbar)-1) * sp
            sx = (SCREEN_WIDTH - total) // 2
            if ty <= pos[1] <= ty + 60:
                for i in range(len(self.inventory.toolbar)):
                    r = pygame.Rect(sx + i*(sw+sp), ty, sw, 60)
                    if r.collidepoint(pos):
                        self.inventory.selected_slot = i
                        return True
        return False

    def draw_interaction_prompt(self):
        """Draw a compact context-sensitive mouse interaction panel."""
        if (self.tutorial.active or self.quiz.active or self.current_question or
                self.barn_storage.active or self.active_vending_machine or
                self.city_market.active or self.seed_shop.active):
            return

        rects = self._mouse_context_rects()
        if not rects:
            return

        # Small heading above the buttons.
        title_font = pygame.font.Font(None, 22)
        body_font = pygame.font.Font(None, 20)
        title = title_font.render("NEARBY INTERACTIONS", True, (245, 238, 210))
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 136))
        panel = pygame.Rect(title_rect.x - 14, title_rect.y - 5,
                            title_rect.width + 28, title_rect.height + 10)
        panel_surface = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surface.fill((12, 18, 14, 215))
        self.screen.blit(panel_surface, panel.topleft)
        self.screen.blit(title, title_rect)

        mouse_pos = pygame.mouse.get_pos()
        for rect, label, key in rects:
            hovered = rect.collidepoint(mouse_pos)
            fill = (82, 120, 78) if hovered else (42, 62, 47)
            pygame.draw.rect(self.screen, fill, rect, border_radius=9)
            pygame.draw.rect(self.screen, (205, 190, 125), rect, 2, border_radius=9)
            text = body_font.render(label, True, (248, 244, 225))
            self.screen.blit(text, text.get_rect(center=rect.center))

        hint = pygame.font.Font(None, 17).render(
            "Click a button to interact • WASD / Arrow Keys to walk",
            True, (220, 220, 200)
        )
        self.screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 61)))

    def handle_events(self):

        global SCREEN_WIDTH, SCREEN_HEIGHT

        for event in pygame.event.get():

            # ==========================================
            # WINDOW RESIZE / FULLSCREEN
            # ==========================================
            if event.type == pygame.VIDEORESIZE:
                SCREEN_WIDTH, SCREEN_HEIGHT = max(800, event.w), max(500, event.h)
                self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)
                self.windowed_size = (SCREEN_WIDTH, SCREEN_HEIGHT)
                self._sync_screen_size()
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                if not self.fullscreen:
                    self.windowed_size = self.screen.get_size()
                    self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    self.fullscreen = True
                else:
                    self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
                    self.fullscreen = False
                self._sync_screen_size()
                continue

            # ==========================================
            # MAIN MENU
            # ==========================================
            if event.type == pygame.QUIT:
                save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)
                self.running = False
                continue

            if self.certificate_screen.active:
                self.certificate_screen.handle_event(event)
                if not self.certificate_screen.active:
                    save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)
                continue

            if self.game_mode == "menu":
                action = self.main_menu.handle_event(event)

                if action == "play":
                    # PLAY starts a fresh farmer setup.
                    self.player_setup = CharacterSetupFlow(SCREEN_WIDTH, SCREEN_HEIGHT)
                    self.game_mode = "setup"

                elif action == "continue":
                    # CONTINUE loads the existing save if one exists.
                    if load_game(
                        self.game_state,
                        self.world,
                        self.inventory,
                        self.player,
                        self.quiz,
                        self.barn_storage,
                        self.question_manager,
                        self.animals,
                    ):
                        self.world.game_state = self.game_state
                        self.game_state.inventory = self.inventory
                        self.truck_cargo = dict(getattr(self.game_state, "truck_cargo", {}))
                        self.game_state.truck_cargo = self.truck_cargo
                        self.player.set_profile(
                            self.game_state.player_name,
                            self.game_state.player_grade,
                            self.game_state.player_character,
                        )
                        self.update_camera()
                        self.audio.start_music()
                        self.game_mode = "farm"
                    else:
                        self.main_menu.show_message("No saved game found!")

                elif action == "howto":
                    self.game_mode = "howto"

                elif action == "exit":
                    save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)
                    self.running = False

                continue

            # ==========================================
            # HOW TO PLAY
            # ==========================================
            if self.game_mode == "howto":
                result = self.how_to_play.handle_event(event)
                if result == "back":
                    self.game_mode = "menu"
                continue

            elif self.game_mode == "setup" and self.player_setup:
                self.player_setup.handle_event(event)
                continue
            elif self.game_mode == "story" and self.story:

                self.story.handle_event(event)

                continue

            elif self.game_mode == "highway" and self.highway_scene:

                self.highway_scene.handle_event(event)

                continue

            elif self.game_mode == "market" and self.marketplace_scene:

                status = self.marketplace_scene.handle_event(event)

                if status == "completed":
                    self.truck_cargo = dict(self.marketplace_scene.inv.items)
                    self.game_state.truck_cargo = self.truck_cargo
                    self.game_mode = "farm"
                    self.question_manager.set_phase("farm")
                    self.marketplace_scene = None

                continue

            # Truck cargo window takes priority over farm controls.
            if self.truck_cargo_ui.active:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_t):
                    self.truck_cargo_ui.close()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.truck_cargo_ui.handle_click(event.pos, self.barn_storage, self.truck_cargo):
                        self.game_state.truck_cargo = self.truck_cargo
                        save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)
                continue

            elif event.type == pygame.VIDEORESIZE:

                SCREEN_WIDTH, SCREEN_HEIGHT = event.w, event.h

                self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)

                self.update_camera()

            elif event.type == pygame.MOUSEBUTTONDOWN:

                # Minimize/restore the HUD or open the Daily Quiz.
                if self.game_mode == "farm":
                    ui_action = self.ui.handle_click(event.pos)

                    if ui_action == "daily_quiz":
                        if self.quiz.try_start_quiz(self.game_state.day):
                            self.audio.play("click")
                        elif self.quiz.quiz_taken_today:
                            self.show_temporary_message(
                                "Daily Quiz already completed today!",
                                (220, 190, 90)
                            )
                        continue

                    if ui_action:
                        continue

                # Check exit button first

                exit_rect = pygame.Rect(SCREEN_WIDTH - 65, 5, 55, 30)

                if exit_rect.collidepoint(event.pos):

                    save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)
                    self.running = False

                    return



                if not (self.barn_storage.active or self.active_vending_machine or self.seed_shop.active or self.city_market.active or self.current_question or self.quiz.active or self.tutorial.active):
                    if self._handle_mouse_controls(event.pos,event.button):
                        continue

                if self.barn_storage.active:

                    if self.barn_storage.handle_click(
                        event.pos,
                        self.inventory,
                        self.truck_cargo
                    ):

                        pass

                elif self.active_vending_machine:

                    success, message = self.active_vending_machine.handle_click(event.pos, self.game_state)

                    if message:

                        self.show_temporary_message(message, (100,200,100) if success else (200,100,100))

                    if not self.active_vending_machine.active:

                        self.active_vending_machine = None

                elif self.seed_shop.active:
                    result,msg=self.seed_shop.handle_click(event.pos,self.game_state,self.inventory)
                    if msg:
                        ok,text=msg;self.show_temporary_message(text,(100,210,150) if ok else (220,120,100))
                        if ok:self.audio.play("buy")
                elif self.city_market.active:

                    if self.city_market.handle_click(event.pos, self.game_state, self.inventory):

                        pass

                elif self.current_question and self.current_question.active:

                    if self.current_question.handle_click(event.pos, self.game_state, self.inventory):

                        pass

                elif self.quiz.active:

                    if self.quiz.handle_click(event.pos, self.game_state):

                        pass

            elif event.type == pygame.KEYDOWN:

                if event.key == pygame.K_t:
                    # Near the parked truck, T opens the cargo loading screen.
                    # Elsewhere T keeps its original tutorial behavior.
                    near_truck = any(
                        typ == "truck" and abs(x - self.player.tx) <= 2 and abs(y - self.player.ty) <= 1
                        for typ, x, y in self.world.decor
                    )
                    if (self.game_mode == "farm" and near_truck and
                            not self.tutorial.active and not self.quiz.active and
                            not self.current_question and not self.barn_storage.active and
                            not self.active_vending_machine and not self.city_market.active and
                            not self.seed_shop.active and not self.player.moving):
                        self.truck_cargo_ui.active = not self.truck_cargo_ui.active
                        self.game_state.truck_cargo = self.truck_cargo
                    elif not self.tutorial.active:
                        self.tutorial.start()
                    else:
                        self.tutorial.active = False

                elif event.key == pygame.K_q:

                    self.game_state.zoom_in()

                elif event.key == pygame.K_e:
                    handled=False
                    if not self.tutorial.active and not self.quiz.active and not self.current_question and not self.barn_storage.active and not self.active_vending_machine and not self.city_market.active and not self.seed_shop.active and not self.player.moving:
                        for animal in self.animals:
                            atx=int(animal.x//TILE_SIZE);aty=int(animal.y//TILE_SIZE)
                            if animal.species=="cow" and self.world.cow_farm_unlocked and abs(atx-self.player.tx)<=2 and abs(aty-self.player.ty)<=2:
                                ok,msg=animal.collect_milk(self.game_state,self.inventory);self.show_temporary_message(msg,(100,210,170) if ok else (220,120,100));
                                if ok:self.audio.play("milk")
                                handled=True;break
                        if not handled and self.world.hen_farm_unlocked and self.world.is_inside_chicken_area(self.player.tx,self.player.ty):
                            ok,msg=self.world.collect_egg(self.player.tx,self.player.ty,self.inventory,self.game_state);self.show_temporary_message(msg,(100,210,170) if ok else (220,120,100));
                            if ok:self.audio.play("egg")
                            handled=True
                        if not handled and self.water_tap.player_near(self.player.tx, self.player.ty):
                            # Double-press E near the tap: connect the hose first,
                            # then toggle the tap.  The hose must be marked as
                            # connected on the WaterTap object as well, otherwise
                            # the tap can visually behave as if no hose is attached.
                            now_ms = pygame.time.get_ticks()
                            if now_ms - self._hose_e_last_ms <= self._hose_double_window_ms:
                                self._hose_e_last_ms = -9999

                                # The player must first pick up the hose.
                                # Double-E at the tap then attaches its fixed end
                                # to the actual water tap.
                                if self.hose_system.state == "carried":
                                    self.hose_system.state = "connected"
                                    self.hose_system.spraying = False
                                    self.hose_system.spray.clear()

                                self.water_tap.hose_connected = (
                                    self.hose_system.state == "connected"
                                )

                                # Only allow the hose to spray when it is actually
                                # connected to the tap.
                                if self.water_tap.hose_connected:
                                    self.water_tap.toggle()
                                    self.water_tap.is_open = self.water_tap.open
                                else:
                                    self.show_temporary_message(
                                        "Connect the hose to the tap first.",
                                        (220, 170, 100),
                                    )
                                    handled = True
                                    continue

                                self.hose_system.spray.clear()
                                self.audio.play("water")
                                set_procedural_water_running(self.water_tap.open)
                                self.show_temporary_message(
                                    "Hose water ON." if self.water_tap.open else "Hose water OFF.",
                                    (100, 190, 230) if self.water_tap.open else (200, 200, 120),
                                )
                                handled = True
                            else:
                                self._hose_e_last_ms = now_ms
                                self.show_temporary_water_message = getattr(
                                    self, "show_temporary_message", None
                                )
                                self.show_temporary_message(
                                    "Press E again to connect the hose and use the tap.",
                                    (100, 190, 230),
                                )
                                handled = True
                    if not handled:self.game_state.zoom_out()

                elif event.key == pygame.K_o:
                    if not self.tutorial.active and not self.quiz.active and not self.current_question and not self.barn_storage.active and not self.active_vending_machine and not self.city_market.active:
                        if abs(self.player.tx-self.seed_shop.x)<=1 and abs(self.player.ty-self.seed_shop.y)<=1:self.seed_shop.open();self.audio.play("click")
                        else:self.show_temporary_message("Stand next to the Seed Shop!",(220,200,100))
                elif event.key == pygame.K_u:
                    if not self.tutorial.active and not self.quiz.active and not self.current_question and not self.barn_storage.active and not self.active_vending_machine and not self.city_market.active:
                        ok,msg=self.world.unlock_nearby_area(self.player.tx,self.player.ty,self.game_state)
                        if msg:self.show_temporary_message(msg,(100,210,150) if ok else (230,140,100))
                        if ok:self.audio.play("unlock")
                elif event.key == pygame.K_b:

                    if not self.tutorial.active and not self.quiz.active and not self.current_question and not self.active_vending_machine and not self.city_market.active:

                        if 14 <= self.player.tx <= 20 and 1 <= self.player.ty <= 6:

                            self.barn_storage.active = not self.barn_storage.active

                elif event.key == pygame.K_l:
                    if (self.game_mode == "farm" and not self.tutorial.active and
                            not self.quiz.active and not self.current_question and
                            not self.barn_storage.active and
                            not self.active_vending_machine and
                            not self.city_market.active and
                            not self.seed_shop.active and
                            not self.player.moving):
                        self._load_truck_from_nearby_position()

                elif event.key == pygame.K_m:

                    if self.game_mode == "farm" and not self.tutorial.active and not self.quiz.active and not self.current_question and not self.barn_storage.active and not self.active_vending_machine:

                        if sum(self.truck_cargo.values()) <= 0:
                            self.show_temporary_message("Load your harvest into the truck cargo first! Press T near the truck.", (220, 170, 100))
                            continue

                        truck_found = False

                        for typ, x, y in self.world.decor:

                            if typ == "truck" and abs(x - self.player.tx) <= 2 and abs(y - self.player.ty) <= 1:

                                self.game_mode = "highway"
                                self.question_manager.set_phase("highway")
                                self.audio.play("truck")

                                self.highway_scene = HighwayScene(
                                    SCREEN_WIDTH,
                                    SCREEN_HEIGHT,
                                    TEX_TRUCK,
                                    truck_cargo=self.truck_cargo
                                )
                                self.highway_scene.start()

                                truck_found = True

                                break

                        if not truck_found:

                            self.show_temporary_message("🚛 Stand near the truck to drive to the city market!", (200,200,100))

                elif event.key == pygame.K_v:

                    if not self.tutorial.active and not self.quiz.active and not self.current_question and not self.barn_storage.active and not self.city_market.active:

                        for vending in self.world.vending_machines:

                            if abs(vending.x - self.player.tx) <= 1 and abs(vending.y - self.player.ty) <= 1:

                                self.active_vending_machine = vending

                                self.active_vending_machine.open_menu()

                                self.show_temporary_message("Vending Machine Opened! Buy energy drinks!", (100,200,100))

                                break

                        else:

                            self.show_temporary_message("Stand next to the vending machine!", (200,200,100))

                elif event.key == pygame.K_f:

                    if not self.tutorial.active and not self.quiz.active and not self.current_question and not self.barn_storage.active and not self.active_vending_machine and not self.city_market.active:

                        for tree in self.world.fruit_trees:

                            if abs(tree.x - self.player.tx) <= 1 and abs(tree.y - self.player.ty) <= 1:

                                if self.game_state.energy >= 10:

                                    res = tree.harvest(self.game_state, self.inventory)

                                    if res:

                                        self.show_temporary_message(res, (100,200,100))
                                        self.audio.play("pickup")

                                        self.world.particle_system.emit(tree.x*TILE_SIZE+TILE_SIZE//2, tree.y*TILE_SIZE+TILE_SIZE//2, (255,200,100), 10, 0.5)

                                        break

                                else:

                                    self.show_temporary_message("Not enough energy! Need 10 energy!", (200,100,100))

                elif event.key == pygame.K_F5:

                    save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)

                    self.audio.play("click");self.show_temporary_message("Game Saved!", (100,200,100))

                elif event.key == pygame.K_F9:

                    if load_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals):

                        self.world.game_state = self.game_state

                        self.game_state.inventory = self.inventory
                        self.truck_cargo = dict(getattr(self.game_state, "truck_cargo", {}))
                        self.game_state.truck_cargo = self.truck_cargo

                        self.world.update_grass_texture()

                        self.audio.play("click");self.show_temporary_message("Game Loaded!", (100,200,100))

                elif not self.tutorial.active and not self.quiz.active and not self.current_question and not self.barn_storage.active and not self.active_vending_machine and not self.city_market.active and not self.player.moving:

                    if event.key == pygame.K_g:
                        px,py=self.player.tx,self.player.ty
                        if self.world.cow_farm_unlocked and self.world.is_inside_pasture(px,py):
                            if self.inventory.items.get("wheat",0)>=1 and self.game_state.energy>=2:
                                self.inventory.remove("wheat",1);self.game_state.energy=max(0,self.game_state.energy-2);self.game_state.energy_used_today+=2;cow=next((a for a in self.animals if a.species=="cow" and abs(int(a.x//TILE_SIZE)-px)<=2 and abs(int(a.y//TILE_SIZE)-py)<=2),None)
                                if cow:cow.feed()
                                self.game_state.add_exp(2);self.audio.play("cow");self.show_temporary_message("Cow fed! Press E to milk it.",(100,200,120))
                            elif self.inventory.items.get("wheat",0)<1:self.show_temporary_message("Need 1 wheat to feed the cow!",(200,100,100))
                            else:self.show_temporary_message("Not enough energy! Need 2 energy!",(200,100,100))
                        elif self.world.hen_farm_unlocked and self.world.is_inside_chicken_area(px,py):
                            if self.inventory.items.get("corn",0)>=1 and self.game_state.energy>=2:
                                self.inventory.remove("corn",1);self.game_state.energy=max(0,self.game_state.energy-2);self.game_state.energy_used_today+=2
                                for spot in self.world.egg_spots.values():
                                    if not spot.get("ready",False):spot["ready"]=True;spot["timer"]=0.0;break
                                self.game_state.add_exp(2);self.audio.play("chicken");self.show_temporary_message("Chickens fed! Check the nests and press E to collect an egg.",(100,200,120))
                            elif self.inventory.items.get("corn",0)<1:self.show_temporary_message("Need 1 corn to feed the chickens!",(200,100,100))
                            else:self.show_temporary_message("Not enough energy! Need 2 energy!",(200,100,100))
                        else:self.show_temporary_message("Unlock the Cow Farm or Hen Farm first!",(200,200,100))

                    elif event.key == pygame.K_r:

                        gate = self.world.toggle_nearby_gate(self.player.tx, self.player.ty)

                        if gate:

                            state = "opened" if gate.is_open else "closed"

                            self.show_temporary_message(f"Gate {state}!", (100,200,100))
                            self.audio.play("gate")

                        else:

                            self.show_temporary_message("Stand near a gate to open/close it!", (200,200,100))

                    elif event.key == pygame.K_p:
                        sel = self.inventory.get_selected_item()

                        if not (sel and sel.endswith("_seed")):
                            self.show_temporary_message(
                                "Select a real crop seed first.", (200, 200, 100)
                            )
                        else:
                            crop_type = sel.replace("_seed", "")
                            seed_count = self.inventory.items.get(sel, 0)
                            positions = self.world.get_row_positions(self.player.ty)
                            plant_count = min(seed_count, len(positions))

                            if seed_count <= 0:
                                self.show_temporary_message(
                                    f"You have no {crop_type} seeds!",
                                    (200, 100, 100),
                                )
                            elif self.game_state.energy < ROW_PLANT_ENERGY:
                                self.show_temporary_message(
                                    f"Not enough energy! Need {ROW_PLANT_ENERGY} energy!",
                                    (200, 100, 100),
                                )
                            else:
                                row_y = self.player.ty
                                positions = self.world.get_row_positions(row_y)
                                plant_count = min(seed_count, len(positions))
                                row_positions = positions[:plant_count]

                                row_available = (
                                    plant_count > 0
                                    and all(
                                        self.world.tiles[py][px] == TileType.SOIL
                                        and (px, py) not in self.world.crops
                                        for px, py in row_positions
                                    )
                                )

                                if not row_available:
                                    self.show_temporary_message(
                                        "That farm row is occupied. Choose an empty row.",
                                        (200, 100, 100),
                                    )
                                else:
                                    crop_name = crop_type.capitalize()
                                    title = f"Planting {crop_name} Row - Quick Quiz!"
                                    self.question_manager.set_phase("farm")
                                    q = self.question_manager.get_question(
                                        f"plant_{sel}",
                                        title,
                                        fallback_categories=("plant_general", "general"),
                                    )

                                    if q:
                                        self.pending_action = {
                                            "type": "plant_row",
                                            "seed": sel,
                                            "y": row_y,
                                            "seed_count": plant_count,
                                        }
                                        self.current_question = QuestionPopup(
                                            q, self.on_question_complete
                                        )
                                    else:
                                        self.show_temporary_message(
                                            "No planting questions available.",
                                            (200, 100, 100),
                                        )

                    elif event.key == pygame.K_h:
                        crop = self.world.crops.get((self.player.tx, self.player.ty))

                        if crop:
                            row_id = crop.get("row_id")
                            row_crops = (
                                self.world.get_row_crops(row_id)
                                if row_id is not None else []
                            )
                            legacy_single = (
                                len(row_crops) == 1
                                and row_crops[0][1].get("legacy_single", False)
                            )

                            if row_crops:
                                row_growth = min(
                                    c.get("growth", 0.0) for _, c in row_crops
                                )

                                if row_growth < 1.0:
                                    self.show_temporary_message(
                                        f"🌱 Row growing: {int(row_growth * 100)}% - water the crops to continue.",
                                        (200, 200, 100),
                                    )
                                elif self.game_state.energy < ROW_HARVEST_ENERGY:
                                    self.show_temporary_message(
                                        f"Not enough energy! Need {ROW_HARVEST_ENERGY} energy!",
                                        (200, 100, 100),
                                    )
                                else:
                                    crop_type = crop["type"]
                                    title = f"Harvesting {crop_type.capitalize()} Row - Quick Quiz!"
                                    self.question_manager.set_phase("farm")
                                    q = self.question_manager.get_question(
                                        f"harvest_{crop_type}",
                                        title,
                                        fallback_categories=("harvest_general", "general"),
                                    )

                                    if q:
                                        self.pending_action = {
                                            "type": "harvest_row",
                                            "row_id": row_id,
                                        }
                                        self.current_question = QuestionPopup(
                                            q, self.on_question_complete
                                        )
                                    else:
                                        self.show_temporary_message(
                                            "No harvesting questions available.",
                                            (200, 100, 100),
                                        )
                            else:
                                self.show_temporary_message(
                                    "This crop is not part of a complete planted row.",
                                    (200, 200, 200),
                                )
                        else:
                            self.show_temporary_message(
                                "No crop row here. Stand on a crop and press H.",
                                (200, 200, 200),
                            )

                    elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8):

                        slot = event.key - pygame.K_1

                        if slot < len(self.inventory.toolbar):

                            self.inventory.selected_slot = slot

            if self.tutorial.active:

                self.tutorial.handle_event(event)

    def on_question_complete(self, success):

        if self.pending_action:

            action = self.pending_action

            if success:

                if action["type"] == "plant_row":
                    seed = action["seed"]
                    row_y = action["y"]
                    requested_count = int(
                        action.get("seed_count", 0)
                    )

                    positions = self.world.get_row_positions(row_y)
                    seed_count = self.inventory.items.get(seed, 0)
                    required_seeds = min(seed_count, len(positions), requested_count)
                    row_positions = positions[:required_seeds]

                    # Re-check after the quiz. The quiz only grants permission;
                    # World.plant_row performs the real seed transaction exactly once.
                    row_available = (
                        required_seeds > 0
                        and seed_count >= required_seeds
                        and all(
                            self.world.tiles[py][px] == TileType.SOIL
                            and (px, py) not in self.world.crops
                            for px, py in row_positions
                        )
                    )

                    if row_available:
                        planted, result = self.world.plant_row(
                            row_y,
                            seed,
                            self.game_state,
                            self.inventory,
                        )

                        if planted:
                            self.game_state.add_exp(5);self.audio.play("plant");play_procedural_action("plant")
                            crop_name = seed.replace("_seed", "").capitalize()
                            self.show_temporary_message(
                                f"🌱 {required_seeds} {crop_name} seeds planted! "
                                f"Seeds left: {self.inventory.items.get(seed, 0)}. "
                                f"Use the connected hose to begin growth.",
                                (100, 200, 100),
                            )
                        else:
                            self.show_temporary_message(
                                result if isinstance(result, str) else "Could not plant this row.",
                                (200, 100, 100),
                            )
                    else:
                        crop_name = seed.replace("_seed", "")
                        self.show_temporary_message(
                            f"Not enough {crop_name} seeds or the row is no longer available.",
                            (200, 100, 100),
                        )

                elif action["type"] == "harvest_row":

                    row_id = action.get("row_id")

                    # Capture positions before deletion so harvest effects can

                    # be emitted across the entire row.

                    row_crops_before = self.world.get_row_crops(row_id)

                    harvested, count = self.world.harvest_row(

                        row_id,

                        self.inventory,

                        self.game_state,

                    )

                    if harvested:

                        self.game_state.add_exp(5);self.audio.play("harvest");play_procedural_action("harvest")

                        self.show_temporary_message(

                            f"🌾 Row harvested! +{count} {harvested} "

                            f"-{ROW_HARVEST_ENERGY} energy",

                            (100, 200, 100),

                        )

                        for (px, py), _ in row_crops_before:

                            self.world.particle_system.emit(

                                px * TILE_SIZE + TILE_SIZE // 2,

                                py * TILE_SIZE + TILE_SIZE // 2,

                                (255, 200, 100),

                                3,

                                0.35,

                            )

                    else:

                        self.show_temporary_message(

                            "Harvest failed. Make sure every crop in this row is fully grown.",

                            (200, 100, 100),

                        )

            else:

                self.show_temporary_message(

                    "Wrong answer! Action cancelled.",

                    (200, 100, 100),

                )

        self.current_question = None
        self.pending_action = None

        # Never leave movement locked after answering a farming question.
        self.player.moving = False

    def show_temporary_message(self, msg, color):

        self.temp_message = {"text": msg, "color": color, "timer": 120}



    def _update_mouse_movement(self):
        """Compatibility hook for the mouse-interaction system.

        Movement is intentionally keyboard-only (WASD / arrow keys).
        Mouse clicks are reserved for context-sensitive interactions and
        toolbar selection, so this method deliberately does not move the player.
        """
        return

    def update(self):

        # Main menu only updates its own animations/timers.
        if self.game_mode == "menu":
            self.main_menu.update(self.dt)
            return

        # How-to-play is static for now.
        if self.game_mode == "howto":
            return

        # Lightweight periodic autosave. This supplements F5 and Exit saves.
        if not hasattr(self, "_autosave_timer"):
            self._autosave_timer = 0.0
        if self.game_mode == "farm":
            self._autosave_timer += self.dt
            if self._autosave_timer >= 10.0:
                self._autosave_timer = 0.0
                save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)

        # Final certificate: shown ONLY when Level 10 is reached.
        if (
            self.game_mode == "farm"
            and self.game_state.level >= MAX_GAME_LEVEL
            and not self.game_state.certificate_awarded
            and not self.certificate_screen.active
        ):
            self.game_state.certificate_ready = True
            self.certificate_screen.show(self.game_state.player_name)
            self.game_state.certificate_awarded = True
            save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)
            return

        # Keep the generator synchronized with the active phase/difficulty.
        if self.game_mode in ("farm", "highway", "market"):
            self.question_manager.set_difficulty(self.game_state.player_grade)
            self.question_manager.set_phase(self.game_mode)

        if self.game_mode == "setup" and self.player_setup:
            self.player_setup.update(self.dt)
            if self.player_setup.done:
                self.game_state.player_name = self.player_setup.name
                self.game_state.player_grade = self.player_setup.difficulty
                self.question_manager.set_difficulty(self.game_state.player_grade)
                self.question_manager.reset_history()
                self.question_manager.set_phase("farm")
                self.game_state.player_character = self.player_setup.character
                self.question_manager.set_difficulty(self.game_state.player_grade)
                self.question_manager.set_phase("farm")
                self.player.set_profile(
                    self.game_state.player_name,
                    self.game_state.player_grade,
                    self.game_state.player_character,
                )
                self.player_setup = None
                self.game_mode = "story"
                self.story.start()

                # Save the newly created farmer immediately.
                save_game(
                    self.game_state, self.world, self.inventory, self.player,
                    self.quiz, self.barn_storage, self.question_manager, self.animals
                )
            return

        if self.game_mode == "story" and self.story:

            status = self.story.update(self.dt)

            if status == "finished":

                self.game_mode = "farm"
                self.question_manager.set_phase("farm")

                self.story = None

                self.audio.start_music()
                self.show_temporary_message(

                    "Welcome home. Grow a harvest and save the family farm!",

                    (100, 220, 120),

                )

            return

        if self.game_mode == "highway" and self.highway_scene:

            status = self.highway_scene.update(self.dt)

            if status == "arrived":

                self.highway_scene = None

                self.game_mode = "market"
                self.question_manager.set_phase("marketplace")

                self.marketplace_scene = MarketplaceScene(
                    SCREEN_WIDTH,
                    SCREEN_HEIGHT,
                    self.game_state,
                    truck_cargo=self.truck_cargo,
                    inventory=self.inventory,
                    truck_texture=TEX_TRUCK
                )

                self.marketplace_scene.start()

            return

        if self.temp_message:

            self.temp_message["timer"] -= 1

            if self.temp_message["timer"] <= 0:

                self.temp_message = None

        if not self.tutorial.active and not self.quiz.active and not self.current_question:

            self.game_state.update(self.dt)

            self._update_mouse_movement()
            self.player.update(self.dt, self.world)
            update_procedural_farm_ambience(self.dt)

            # Continuous movement while a direction key is held down

            if (not self.barn_storage.active and not self.active_vending_machine

                    and not self.city_market.active and not self.seed_shop.active and not self.player.moving):

                keys = pygame.key.get_pressed()

                is_run = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]

                if keys[pygame.K_LEFT] or keys[pygame.K_a]:

                    self.player.start_move(-1, 0, self.world, is_run)

                elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:

                    self.player.start_move(1, 0, self.world, is_run)

                elif keys[pygame.K_UP] or keys[pygame.K_w]:

                    self.player.start_move(0, -1, self.world, is_run)

                elif keys[pygame.K_DOWN] or keys[pygame.K_s]:

                    self.player.start_move(0, 1, self.world, is_run)

            for a in self.animals:
                a.update(self.dt);a.update_product(self.dt)
            self.world.update_animal_products(self.dt,self.inventory)

            self.world.update_fruit_trees(self.dt)

            season_factor = 1.2 if self.game_state.season == Season.SUMMER else 0.5 if self.game_state.season == Season.WINTER else 1.0

            weather_factor = 1.2 if self.game_state.weather == "rainy" else 0.8 if self.game_state.weather == "stormy" else 1.0

            self.world.update_crops(self.dt, weather_factor, season_factor)

            self.world.particle_system.update(self.dt)

            # NEW POND: lightweight water/wildlife/vegetation animation.
            if hasattr(self.world, "pond"):
                self.world.pond.update(self.dt)
            if hasattr(self.world, "cherry_tree"):
                self.world.cherry_tree.update(self.dt)
            if hasattr(self.world, "meadow_decor"):
                self.world.meadow_decor.update(self.dt)

            self.water_tap.update(self.dt)

            self.hose_system.update(
                self.dt,
                self.world,
                self.water_tap,
                self.player,
                False,
                self.camera_x,
                self.camera_y,
                self.game_state.zoom,
            )
            self.hose_system.sync_crop_watering(self.world, self.player)

            if self.game_state.season == Season.AUTUMN and random.random()<0.02:

                fx = random.randint(0, self.world.width*TILE_SIZE)

                fy = random.randint(0, self.world.height*TILE_SIZE)

                self.world.particle_system.emit(fx, fy, (200,120,40), 1, 1.0)

            self.update_camera()

            # Daily Quiz is started manually from the HUD button.
            # It no longer opens automatically every morning.

    def draw(self):

        self._sync_screen_size()

        # ==========================================
        # MAIN MENU
        # ==========================================
        if self.game_mode == "menu":
            self.main_menu.draw(self.screen)
            pygame.display.flip()
            return

        # ==========================================
        # HOW TO PLAY
        # ==========================================
        if self.game_mode == "howto":
            self.how_to_play.draw(self.screen)
            pygame.display.flip()
            return

        if self.game_mode == "setup" and self.player_setup:
            self.player_setup.draw(self.screen)
            pygame.display.flip()
            return

        if self.game_mode == "story" and self.story:

            self.story.draw(self.screen)

            pygame.display.flip()

            return

        if self.game_mode == "highway" and self.highway_scene:

            self.highway_scene.draw(self.screen)

            pygame.display.flip()

            return
        if self.game_mode == "market" and self.marketplace_scene:
            # Update the marketplace every frame so keyboard movement,
            # customers, dialogue timers, and animations actually run.
            status = self.marketplace_scene.update(self.dt)

            if status == "completed":
                # Keep any unsold cargo changes made in the marketplace.
                self.truck_cargo = dict(self.marketplace_scene.inv.items)
                self.game_state.truck_cargo = self.truck_cargo
                self.game_mode = "farm"
                self.question_manager.set_phase("farm")
                self.marketplace_scene = None
                return

            self.marketplace_scene.draw(self.screen)
            pygame.display.flip()
            return
        self.world.draw(self.screen, self.camera_x, self.camera_y, self.game_state, self.game_state.zoom)

        self.water_tap.draw(self.screen, self.camera_x, self.camera_y, self.game_state.zoom, self.player)

        self.hose_system.draw(
            self.screen,
            self.camera_x,
            self.camera_y,
            self.game_state.zoom,
            self.player,
            self.water_tap,
        )

        for a in self.animals:

            a.draw(self.screen, self.camera_x, self.camera_y, self.game_state.zoom)

        self.player.draw(self.screen, self.camera_x, self.camera_y, self.game_state.zoom)

        self.world.particle_system.draw(self.screen, self.camera_x, self.camera_y, self.game_state.zoom)

        self.ui.draw(self.screen, self.game_state, self.inventory, self.player, self.world, self.quiz.active, self.current_question is not None, self.barn_storage.active, self.active_vending_machine is not None, self.city_market.active or self.seed_shop.active)
        self.draw_interaction_prompt()

        if self.barn_storage.active:

            self.barn_storage.draw_storage_ui(self.screen, self.game_state, self.inventory)

        if self.truck_cargo_ui.active:
            self.truck_cargo_ui.draw(self.screen, self.barn_storage, self.truck_cargo)

        if self.active_vending_machine:

            self.active_vending_machine.draw_menu(self.screen, self.game_state)

        if self.seed_shop.active:self.seed_shop.draw(self.screen,self.game_state,self.inventory)

        if self.city_market.active:

            self.city_market.draw_market_ui(self.screen, self.game_state, self.inventory)

        if self.temp_message:

            font = pygame.font.Font(None, 28)

            msg_surf = font.render(self.temp_message["text"], True, self.temp_message["color"])

            msg_rect = msg_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//3))

            bg = pygame.Surface((msg_surf.get_width()+40, msg_surf.get_height()+20))

            bg.fill((0,0,0)); bg.set_alpha(200)

            self.screen.blit(bg, (msg_rect.x-20, msg_rect.y-10))

            self.screen.blit(msg_surf, msg_rect)

        if self.current_question and self.current_question.active:

            self.current_question.draw(self.screen)

        elif self.quiz.active:

            self.quiz.draw(self.screen)

        if self.tutorial.active:

            self.tutorial.draw(self.screen)

        light = self.game_state.get_light_factor()

        if light < 0.8:

            dark = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)

            dark.fill((0,0,0, int((1-light)*150)))

            self.screen.blit(dark, (0,0))

        if self.game_state.weather == "rainy":

            for _ in range(100):

                x = random.randint(0, SCREEN_WIDTH)

                y = random.randint(0, SCREEN_HEIGHT)

                pygame.draw.line(self.screen, (180,220,255), (x,y), (x-2,y+4), 1)

        # Final certificate is the ONLY completion overlay.
        if self.certificate_screen.active:
            self.certificate_screen.draw(self.screen)

        pygame.display.flip()

    def run(self):

        while self.running:

            self.dt = self.clock.tick(FPS) / 1000.0

            self.handle_events()

            self.update()

            self.draw()

        save_game(self.game_state, self.world, self.inventory, self.player, self.quiz, self.barn_storage, self.question_manager, self.animals)
        pygame.quit()

        sys.exit()

if __name__ == "__main__":

    game = Game()

    game.run()