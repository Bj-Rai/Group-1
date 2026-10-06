"""
player_setup.py
================
Pre-game flow: PLAYER NAME -> CLASS (7-12) SELECTION -> CHARACTER (GIRL/BOY) SELECTION.

Self-contained: only depends on pygame. Drop into your project folder next
to main.py. Character images are loaded from:
    assets/characters/girl.png
    assets/characters/boy.png
(falls back to a drawn placeholder if missing, so nothing crashes.)

Usage (see main.py patch notes):
    self.player_setup = PlayerSetupFlow(SCREEN_WIDTH, SCREEN_HEIGHT)
    ...
    self.player_setup.handle_event(event)
    self.player_setup.update(dt)
    self.player_setup.draw(self.screen)
    if self.player_setup.done:
        name = self.player_setup.name
        grade = self.player_setup.grade          # int 7..12
        character = self.player_setup.character  # "girl" or "boy"
"""

import os
import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

GOLD = (241, 196, 15)
WHITE = (255, 255, 255)
PANEL_BG = (30, 30, 45)


def _char_image_path(name):
    candidates = [
        os.path.join(BASE_DIR, "assets", "characters", f"{name}.png"),
        os.path.join(BASE_DIR, "assets", "characters", f"{name}.jpg"),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def _load_char_image(name, size=(140, 190)):
    path = _char_image_path(name)
    if path:
        try:
            img = pygame.image.load(path).convert_alpha()
            return pygame.transform.smoothscale(img, size)
        except Exception as exc:
            print(f"[player_setup] Could not load {path}: {exc}")
    # Fallback placeholder so missing art never crashes the game.
    surf = pygame.Surface(size, pygame.SRCALPHA)
    body_col = (200, 90, 110) if name == "girl" else (60, 100, 170)
    pygame.draw.rect(surf, body_col, (size[0]//2 - 35, 70, 70, 100), border_radius=10)
    pygame.draw.circle(surf, (230, 190, 160), (size[0]//2, 50), 34)
    font = pygame.font.Font(None, 22)
    label = font.render(name.upper(), True, (255, 255, 255))
    surf.blit(label, (size[0]//2 - label.get_width()//2, size[1] - 24))
    return surf


class Step:
    NAME = "name"
    GRADE = "grade"
    CHARACTER = "character"
    DONE = "done"


class PlayerSetupFlow:
    def __init__(self, screen_w, screen_h):
        self.sw, self.sh = screen_w, screen_h
        self.step = Step.NAME
        self.done = False

        self.name = ""
        self.grade = None
        self.character = None

        self.font_title = pygame.font.Font(None, 48)
        self.font_med = pygame.font.Font(None, 30)
        self.font_small = pygame.font.Font(None, 22)

        # --- name entry ---
        self.name_box = pygame.Rect(screen_w//2 - 220, screen_h//2 - 20, 440, 50)
        self.cursor_visible = True
        self.cursor_timer = 0.0
        self.name_error = ""

        # --- grade grid ---
        self.grades = [7, 8, 9, 10, 11, 12]
        self.grade_rects = {}
        cols = 3
        gw, gh, gap = 150, 90, 20
        start_x = screen_w//2 - (cols*gw + (cols-1)*gap)//2
        start_y = screen_h//2 - 60
        for i, g in enumerate(self.grades):
            col, row = i % cols, i // cols
            rect = pygame.Rect(start_x + col*(gw+gap), start_y + row*(gh+gap), gw, gh)
            self.grade_rects[g] = rect

        # --- character select ---
        self.girl_img = _load_char_image("girl")
        self.boy_img = _load_char_image("boy")
        card_w, card_h = 220, 300
        self.girl_rect = pygame.Rect(screen_w//2 - card_w - 30, screen_h//2 - card_h//2, card_w, card_h)
        self.boy_rect = pygame.Rect(screen_w//2 + 30, screen_h//2 - card_h//2, card_w, card_h)

        self.continue_rect = pygame.Rect(screen_w//2 - 90, screen_h - 90, 180, 46)

    # ------------------------------------------------------------------
    def update(self, dt):
        self.cursor_timer += dt
        if self.cursor_timer >= 0.5:
            self.cursor_timer = 0.0
            self.cursor_visible = not self.cursor_visible

    # ------------------------------------------------------------------
    def handle_event(self, event):
        if self.done:
            return

        if self.step == Step.NAME:
            self._handle_name_event(event)
        elif self.step == Step.GRADE:
            self._handle_grade_event(event)
        elif self.step == Step.CHARACTER:
            self._handle_character_event(event)

    def _handle_name_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self._submit_name()
            elif event.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
                self.name_error = ""
            elif event.unicode and event.unicode.isprintable() and len(self.name) < 18:
                self.name += event.unicode
                self.name_error = ""
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.continue_rect.collidepoint(event.pos):
                self._submit_name()

    def _submit_name(self):
        cleaned = self.name.strip()
        if not cleaned:
            self.name_error = "Please enter a name."
            return
        self.name = cleaned
        self.step = Step.GRADE

    def _handle_grade_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            for g, rect in self.grade_rects.items():
                if rect.collidepoint(event.pos):
                    self.grade = g
                    self.character = "boy"
                    self.done = True
                    return
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.step = Step.NAME

    def _handle_character_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.girl_rect.collidepoint(event.pos):
                self.character = "girl"
            elif self.boy_rect.collidepoint(event.pos):
                self.character = "boy"
            elif self.continue_rect.collidepoint(event.pos) and self.character:
                self.done = True
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.step = Step.GRADE

    # ------------------------------------------------------------------
    def draw(self, surf):
        surf.fill((22, 26, 38))
        if self.step == Step.NAME:
            self._draw_name(surf)
        elif self.step == Step.GRADE:
            self._draw_grade(surf)
        elif self.step == Step.CHARACTER:
            self._draw_character(surf)

    def _draw_name(self, surf):
        title = self.font_title.render("Welcome, Farmer!", True, GOLD)
        surf.blit(title, (self.sw//2 - title.get_width()//2, self.sh//2 - 140))
        sub = self.font_med.render("What is your name?", True, WHITE)
        surf.blit(sub, (self.sw//2 - sub.get_width()//2, self.sh//2 - 80))

        pygame.draw.rect(surf, PANEL_BG, self.name_box, border_radius=8)
        pygame.draw.rect(surf, GOLD, self.name_box, 2, border_radius=8)
        display = self.name + ("|" if self.cursor_visible else "")
        txt = self.font_med.render(display, True, WHITE)
        surf.blit(txt, (self.name_box.x + 14, self.name_box.y + 10))

        if self.name_error:
            err = self.font_small.render(self.name_error, True, (230, 100, 100))
            surf.blit(err, (self.sw//2 - err.get_width()//2, self.name_box.bottom + 10))

        pygame.draw.rect(surf, (60, 140, 60), self.continue_rect, border_radius=8)
        pygame.draw.rect(surf, GOLD, self.continue_rect, 2, border_radius=8)
        cont = self.font_med.render("Continue", True, WHITE)
        surf.blit(cont, cont.get_rect(center=self.continue_rect.center))

        hint = self.font_small.render("Press ENTER to continue", True, (180, 180, 180))
        surf.blit(hint, (self.sw//2 - hint.get_width()//2, self.name_box.bottom + 40))

    def _draw_grade(self, surf):
        title = self.font_title.render("Select Your Class", True, GOLD)
        surf.blit(title, (self.sw//2 - title.get_width()//2, self.sh//2 - 180))
        sub = self.font_small.render("Questions will match your class level.", True, (200, 200, 200))
        surf.blit(sub, (self.sw//2 - sub.get_width()//2, self.sh//2 - 130))

        mouse = pygame.mouse.get_pos()
        for g, rect in self.grade_rects.items():
            hovered = rect.collidepoint(mouse)
            fill = (70, 100, 150) if hovered else PANEL_BG
            pygame.draw.rect(surf, fill, rect, border_radius=10)
            pygame.draw.rect(surf, GOLD, rect, 2, border_radius=10)
            label = self.font_title.render(f"{g}", True, WHITE)
            surf.blit(label, label.get_rect(center=rect.center))

    def _draw_character(self, surf):
        title = self.font_title.render("Choose Your Character", True, GOLD)
        surf.blit(title, (self.sw//2 - title.get_width()//2, self.girl_rect.y - 70))

        for key, rect, img in (("girl", self.girl_rect, self.girl_img), ("boy", self.boy_rect, self.boy_img)):
            selected = self.character == key
            pygame.draw.rect(surf, PANEL_BG, rect, border_radius=12)
            pygame.draw.rect(surf, GOLD if selected else (100, 100, 120), rect, 4 if selected else 2, border_radius=12)
            surf.blit(img, (rect.centerx - img.get_width()//2, rect.y + 20))
            label = self.font_med.render(key.upper(), True, WHITE)
            surf.blit(label, (rect.centerx - label.get_width()//2, rect.bottom - 40))

        if self.character:
            pygame.draw.rect(surf, (60, 140, 60), self.continue_rect, border_radius=8)
            pygame.draw.rect(surf, GOLD, self.continue_rect, 2, border_radius=8)
            cont = self.font_med.render("Start Game", True, WHITE)
            surf.blit(cont, cont.get_rect(center=self.continue_rect.center))