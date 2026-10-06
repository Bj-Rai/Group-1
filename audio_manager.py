"""
Central audio manager for the farm / highway / marketplace game.

Expects sound files in:  <same folder as 1.py>/assets/sounds/
(matches your existing 'progress/assets/sounds/' folder)

Every public method is crash-safe: missing files, bad mixer state, or
unknown sound names print a clear one-time warning and are skipped —
they never stop the game from running.
"""

import os
import pygame


class AudioManager:
    # Folder(s) we'll search for sound files, in order.
    SOUND_DIR_CANDIDATES = [
        os.path.join("assets", "sounds"),
        os.path.join("progress", "assets", "sounds"),
    ]

    EXTENSIONS = (".wav", ".mp3", ".ogg")

    # logical name -> candidate base filenames (no extension), tried in order
    ALIASES = {
        "correct":            ["correct_answer", "Correct_Answer"],
        "wrong":               ["wrong_answer", "Wrong_Answer"],
        "checkpoint":          ["Checkpoint", "checkpoint"],
        "footsteps":           ["footsteps"],
        "transition":          ["transition"],
        "wind":                ["wind"],
        "light":               ["traffic_light_beep"],
        "traffic_light_beep":  ["traffic_light_beep"],
        "birds":               ["birds", "Birds"],
        # These have no dedicated file yet — they'll just warn once and
        # skip until you drop a matching .wav in assets/sounds/.
        "click":       ["click"],
        "unlock":      ["unlock"],
        "milk":        ["milk"],
        "egg":         ["egg"],
        "cow":         ["cow"],
        "chicken":     ["chicken"],
        "gate":        ["gate"],
        "buy":         ["buy"],
        "pickup":      ["pickup"],
        "truck":       ["truck"],
        "plant":       ["plant"],
        "harvest":     ["harvest"],
        "water":       ["water"],
        "camera":      ["camera"],
        "arrive":      ["arrive", "Checkpoint"],
        "crash":       ["crash"],
    }

    MUSIC_ALIASES = {
        "farm":        ["farm_music", "menu_music"],   # falls back to menu_music.mp3
        "highway":     ["highway_music"],
        "marketplace": ["marketplace_music"],
        "menu":        ["menu_music"],
    }

    DEFAULT_COOLDOWNS = {
        "footsteps": 0.22,  # prevents spamming a footstep sound every frame
    }

    def __init__(self):
        self.enabled = True
        self._warned = set()
        self._sounds = {}
        self._loops = {}
        self._loop_channels = {}
        self._last_play_time = {}
        self._current_music_key = None

        self.sfx_volume = 0.8
        self.music_volume = 0.55
        self.loop_volume = 0.5

        self.sound_dir = self._find_sound_dir()

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(max(16, pygame.mixer.get_num_channels()))
            # Reserve channels 0 and 1 exclusively for looping ambience
            # (birds/wind) so one-shot sfx never steal or cut them off.
            pygame.mixer.set_reserved(2)
            self._loop_channels = {
                "wind": pygame.mixer.Channel(0),
                "birds": pygame.mixer.Channel(1),
            }
            print(f"[AUDIO] Mixer ready: {pygame.mixer.get_init()}")
        except Exception as e:
            self.enabled = False
            print(f"[AUDIO] ERROR: could not initialize mixer: {e}")
            return

        if self.sound_dir:
            print(f"[AUDIO] Using sound folder: {self.sound_dir}")
        else:
            print(
                "[AUDIO] WARNING: no assets/sounds folder found. "
                f"Looked in {self.SOUND_DIR_CANDIDATES} (cwd={os.getcwd()})"
            )

    # ---------------- internal helpers ----------------

    def _find_sound_dir(self):
        for c in self.SOUND_DIR_CANDIDATES:
            if os.path.isdir(c):
                return c
        return None

    def _resolve_path(self, base_names):
        if not self.sound_dir:
            return None
        for base in base_names:
            for ext in self.EXTENSIONS:
                p = os.path.join(self.sound_dir, base + ext)
                if os.path.isfile(p):
                    return p
        # case-insensitive fallback (Windows/mac vs Linux filename casing)
        try:
            files = os.listdir(self.sound_dir)
        except Exception:
            return None
        lower_map = {f.lower(): f for f in files}
        for base in base_names:
            for ext in self.EXTENSIONS:
                key = (base + ext).lower()
                if key in lower_map:
                    return os.path.join(self.sound_dir, lower_map[key])
        return None

    def _warn_once(self, key, msg):
        if key not in self._warned:
            self._warned.add(key)
            print(msg)

    def _load_sound(self, name):
        if name in self._sounds:
            return self._sounds[name]
        if not self.enabled:
            return None
        candidates = self.ALIASES.get(name, [name])
        path = self._resolve_path(candidates)
        if not path:
            self._warn_once(
                f"sfx:{name}",
                f"[AUDIO] WARNING: sound '{name}' not found "
                f"(tried {candidates} in {self.sound_dir}). Skipping."
            )
            self._sounds[name] = None
            return None
        try:
            snd = pygame.mixer.Sound(path)
            self._sounds[name] = snd
            print(f"[AUDIO] loaded sfx '{name}' -> {path}")
            return snd
        except Exception as e:
            self._warn_once(f"sfx_err:{name}", f"[AUDIO] ERROR loading '{path}': {e}")
            self._sounds[name] = None
            return None

    # ---------------- one-shot sound effects ----------------

    def play(self, name, volume_scale=1.0, cooldown=0.0):
        if not self.enabled or not name:
            return
        effective_cooldown = max(cooldown, self.DEFAULT_COOLDOWNS.get(name, 0.0))
        if effective_cooldown > 0:
            now = pygame.time.get_ticks() / 1000.0
            last = self._last_play_time.get(name, -999.0)
            if now - last < effective_cooldown:
                return
            self._last_play_time[name] = now
        snd = self._load_sound(name)
        if snd is None:
            return
        try:
            snd.set_volume(max(0.0, min(1.0, self.sfx_volume * volume_scale)))
            snd.play()
        except Exception as e:
            self._warn_once(f"sfx_play_err:{name}", f"[AUDIO] ERROR playing '{name}': {e}")

    # ---------------- looping ambience (birds, wind, etc.) ----------------

    def start_loop(self, name, volume_scale=1.0):
        if not self.enabled:
            return
        snd = self._load_sound(name)
        if snd is None:
            return
        ch = self._loop_channels.get(name)
        try:
            if ch is None:
                ch = pygame.mixer.find_channel(True)
            if ch.get_busy():
                return  # already looping — don't restart it
            snd.set_volume(max(0.0, min(1.0, self.loop_volume * volume_scale)))
            ch.play(snd, loops=-1)
            self._loops[name] = ch
        except Exception as e:
            self._warn_once(f"loop_err:{name}", f"[AUDIO] ERROR starting loop '{name}': {e}")

    def set_loop_volume(self, name, volume_scale=1.0):
        ch = self._loops.get(name) or self._loop_channels.get(name)
        if ch is None:
            return
        try:
            ch.set_volume(max(0.0, min(1.0, self.loop_volume * volume_scale)))
        except Exception:
            pass

    def stop_loop(self, name, fade_ms=300):
        ch = self._loops.get(name) or self._loop_channels.get(name)
        if ch is not None:
            try:
                ch.fadeout(fade_ms)
            except Exception:
                pass
        self._loops.pop(name, None)

    def stop_all_loops(self, fade_ms=300):
        names = set(self._loops.keys()) | set(self._loop_channels.keys())
        for name in names:
            self.stop_loop(name, fade_ms)

    # ---------------- background music ----------------

    def play_music(self, key, loop=True, fade_ms=500):
        if not self.enabled:
            return
        if self._current_music_key == key and pygame.mixer.music.get_busy():
            return
        candidates = self.MUSIC_ALIASES.get(key, [key])
        path = self._resolve_path(candidates)
        if not path:
            self._warn_once(
                f"music:{key}",
                f"[AUDIO] WARNING: music '{key}' not found "
                f"(tried {candidates} in {self.sound_dir}). No music will play."
            )
            return
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(self.music_volume)
            pygame.mixer.music.play(-1 if loop else 0, fade_ms=fade_ms)
            self._current_music_key = key
            print(f"[AUDIO] playing music '{key}' -> {path}")
        except Exception as e:
            self._warn_once(f"music_err:{key}", f"[AUDIO] ERROR playing music '{path}': {e}")

    def stop_music(self, fade_ms=400):
        try:
            pygame.mixer.music.fadeout(fade_ms)
        except Exception:
            pass
        self._current_music_key = None

    def transition_to(self, key, fade_ms=500):
        """Crossfade the background music when switching scenes."""
        if self._current_music_key == key:
            return
        try:
            pygame.mixer.music.fadeout(fade_ms)
        except Exception:
            pass
        self.play_music(key, fade_ms=fade_ms)