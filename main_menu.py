import pygame
import math
import os

# Import OpenCV for video playback
try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False
    print("WARNING: opencv-python not installed. Video background will fall back to gradient.")

class MainMenu:
    def __init__(self):
        self.buttons = []
        self._built_size = None
        self.message = ""
        self.message_timer = 0.0
        self.phase = 0.0
        
        # --- VIDEO BACKGROUND SETUP ---
        self.video_cap = None
        self.video_frame_cache = None
        self.video_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "menu_background.mp4")
        
        if HAS_CV2 and os.path.exists(self.video_path):
            self.video_cap = cv2.VideoCapture(self.video_path)
            if not self.video_cap.isOpened():
                print(f"WARNING: Could not open video file {self.video_path}")
                self.video_cap = None

    def _get_video_frame(self, width, height):
        """Reads a frame from the video, scales it, and loops it."""
        if self.video_cap is None:
            return None
            
        ret, frame = self.video_cap.read()
        
        # If video ends, loop back to the beginning
        if not ret:
            self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.video_cap.read()
            if not ret:
                return None
                
        # Convert BGR (OpenCV format) to RGB (Pygame format)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Scale video to fill window while maintaining aspect ratio (Cover mode)
        h, w, _ = frame.shape
        scale = max(width / w, height / h)
        new_w, new_h = int(w * scale), int(h * scale)
        frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
        
        # Center crop to fit window exactly
        start_x = (new_w - width) // 2
        start_y = (new_h - height) // 2
        frame = frame[start_y:start_y+height, start_x:start_x+width]
        
        # Convert to Pygame surface
        # Note: OpenCV uses numpy arrays, Pygame needs the data transposed
        frame_surface = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        return frame_surface

    def _build(self, w, h):
        bw = min(340, int(w * 0.42))
        bh = 58
        gap = 22
        top = int(h * 0.55) - (4 * bh + 3 * gap) // 2
        labels = [("PLAY", "play"), ("CONTINUE", "continue"),
                  ("HOW TO PLAY", "howto"), ("EXIT", "exit")]
        self.buttons = [MenuButton(w//2 - bw//2, top + i*(bh+gap), bw, bh, lab, act)
                        for i, (lab, act) in enumerate(labels)]
        self._built_size = (w, h)

    def update(self, dt):
        self.phase += dt
        if self.message_timer > 0:
            self.message_timer -= dt
        for b in self.buttons:
            b.update(dt)

    def show_message(self, msg):
        self.message = msg
        self.message_timer = 2.0

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.rect.collidepoint(event.pos):
                    return b.action
        return None

    def draw(self, surf):
        w, h = surf.get_size()
        if self._built_size != (w, h):
            self._build(w, h)
            
        # --- DRAW BACKGROUND (Video or Fallback) ---
        video_surf = self._get_video_frame(w, h)
        if video_surf:
            surf.blit(video_surf, (0, 0))
        else:
            # Fallback to gradient if video fails
            for y in range(h):
                t = y / max(1, h)
                r = int(30 + 20 * t)
                g = int(40 + 30 * t)
                b = int(35 + 25 * t)
                pygame.draw.line(surf, (r, g, b), (0, y), (w, y))

        # Draw semi-transparent overlay so buttons are easier to read over video
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100)) # Adjust alpha (100) to make video darker/lighter
        surf.blit(overlay, (0, 0))

        # --- DRAW BUTTONS & UI ---
        font_big = pygame.font.Font(None, 54)
        title = font_big.render("ZHING NOR", True, (255, 255, 255))
        surf.blit(title, (w//2 - title.get_width()//2, int(h * 0.15)))

        for b in self.buttons:
            b.draw(surf)

        if self.message_timer > 0:
            font_msg = pygame.font.Font(None, 36)
            msg_surf = font_msg.render(self.message, True, (255, 100, 100))
            surf.blit(msg_surf, (w//2 - msg_surf.get_width()//2, h - 100))


class MenuButton:
    def __init__(self, x, y, w, h, label, action):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.action = action
        self.hovered = False

    def update(self, dt):
        mouse_pos = pygame.mouse.get_pos()
        self.hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surf):
        color = (139, 69, 19) if not self.hovered else (160, 82, 45) # SaddleBrown / Lighter Brown
        pygame.draw.rect(surf, color, self.rect, border_radius=8)
        pygame.draw.rect(surf, (255, 255, 255), self.rect, 2, border_radius=8)
        
        font = pygame.font.Font(None, 36)
        text = font.render(self.label, True, (255, 255, 255))
        surf.blit(text, (self.rect.centerx - text.get_width()//2, self.rect.centery - text.get_height()//2))


class HowToPlayScreen:
    def __init__(self):
        pass
        
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Simple click anywhere to go back for now, or implement a specific back button rect
            return "back"
        return None
        
    def draw(self, surf):
        w, h = surf.get_size()
        surf.fill((20, 20, 20))
        font = pygame.font.Font(None, 48)
        title = font.render("HOW TO PLAY", True, (255, 255, 255))
        surf.blit(title, (w//2 - title.get_width()//2, 50))
        
        font_small = pygame.font.Font(None, 32)
        instructions = [
            "WASD / Arrows: Move",
            "E: Interact / Water Tap",
            "F: Pick up / Put down Bucket",
            "P: Plant Seeds",
            "H: Harvest Crops",
            "M: Go to Market",
            "",
            "Press ESC or Click to go Back"
        ]
        for i, line in enumerate(instructions):
            text = font_small.render(line, True, (200, 200, 200))
            surf.blit(text, (w//2 - text.get_width()//2, 150 + i * 40))
        def update(self, dt):
            """Update screen logic (animations, timers, etc.)."""
            pass