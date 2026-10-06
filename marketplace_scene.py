""" 
marketplace_scene.py — Zhing Nor Bhutanese Town Market 
14-stall two-row layout + player stall + carry/place products. 
API: MarketplaceScene(w, h, game_state, truck_cargo=None, inventory=None) 
     .start() .update(dt) -> "running"|"completed" .draw(surf) .handle_event(event[, dt]) 
""" 
 
import pygame 
import math 
import random 
import os 
from enum import Enum, auto 
from typing import Dict, List, Optional, Tuple 
 
# ============================================================================= 
# CONFIG 
# ============================================================================= 
MAP_W, MAP_H = 2400, 1400 
CAM_LERP = 0.12 
FLAG_COLORS = [(215, 40, 40), (235, 195, 40), (40, 145, 70), (40, 95, 195), (245, 245, 245)] 
 
PRODUCE = { 
    "wheat":   {"name": "Wheat",   "price": 15, "color": (210, 175, 85),  "stall": "grain"}, 
    "corn":    {"name": "Corn",    "price": 20, "color": (235, 195, 70),  "stall": "veg"}, 
    "orange":  {"name": "Oranges", "price": 25, "color": (230, 135, 35),  "stall": "fruit"}, 
    "apple":   {"name": "Apples",  "price": 30, "color": (200, 45, 45),   "stall": "fruit"}, 
    "milk":    {"name": "Milk",    "price": 40, "color": (240, 240, 235), "stall": "dairy"}, 
    "egg":     {"name": "Eggs",    "price": 15, "color": (230, 215, 175), "stall": "dairy"}, 
    "potato":  {"name": "Potato",  "price": 18, "color": (180, 140, 90),  "stall": "veg"}, 
    "carrot":  {"name": "Carrot",  "price": 16, "color": (230, 120, 40),  "stall": "veg"}, 
    "tomato":  {"name": "Tomato",  "price": 22, "color": (210, 50, 45),   "stall": "veg"}, 
    "cabbage": {"name": "Cabbage", "price": 28, "color": (90, 160, 70),   "stall": "veg"}, 
} 
 
# 7 TOTAL STALLS — one clean market row: player stall + 6 vendors. 
# The player stall sits beside the dedicated truck loading bay. 
_STALL_W, _STALL_H = 155, 105 
_STALL_GAP = 28 
_TOTAL_STALLS = 7 
_MARKET_TOTAL_W = _TOTAL_STALLS * _STALL_W + (_TOTAL_STALLS - 1) * _STALL_GAP 
_MARKET_START_X = int((MAP_W - _MARKET_TOTAL_W) / 2) 
 
def _stall_x(i): 
    return _MARKET_START_X + i * (_STALL_W + _STALL_GAP) 
 
# The truck has a dedicated unloading bay at the far-left side of the market. 
# Put the player's stall directly in front of that bay, then start the 
# six vendor stalls to its right. This keeps the truck + My Stall as one 
# obvious loading area instead of separating them across the whole market. 
_PLAYER_STALL_X = 365 
STALL_LAYOUT = [ 
    ("mine",   "My Stall",   "You",      False, (48,82,125),    _PLAYER_STALL_X, 415, _STALL_W, _STALL_H, "veg",   True,  "boy.png"), 
    ("veg1",   "Vegetables", "Karma",    False, (140,55,50),   _stall_x(0), 415, _STALL_W, _STALL_H, "veg",   False, "boy1.png"), 
    ("fruit1", "Fruits",     "Pema",     True,  (70,120,90),    _stall_x(1), 415, _STALL_W, _STALL_H, "fruit", False, "girl1.png"), 
    ("grain1", "Grains",     "Dorji",    False, (90,70,50),     _stall_x(2), 415, _STALL_W, _STALL_H, "grain", False, "boy2.png"), 
    ("dairy1", "Dairy",      "Choden",   True,  (150,100,70),   _stall_x(3), 415, _STALL_W, _STALL_H, "dairy", False, "girl5.png"), 
    ("fresh1", "Farm Fresh", "Wangchuk", False, (55,95,135),   _stall_x(4), 415, _STALL_W, _STALL_H, "veg",   False, "boy3.png"), 
    ("orch1",  "Orchard",    "Deki",     True,  (160,95,125),   _stall_x(5), 415, _STALL_W, _STALL_H, "fruit", False, "girl3.png"), 
] 
 
# Customers — unique names + unique sprites (do not reuse vendor names) 
BUYERS = [ 
    {"name": "Buyer_A", "female": False, "clothing": (55, 95, 135),  "qty": (1, 3), "speed": 55, "sprite": "boy3.png"}, 
    {"name": "Buyer_B", "female": True,  "clothing": (165, 70, 105), "qty": (1, 2), "speed": 50, "sprite": "girl2.png"}, 
    {"name": "Buyer_C", "female": False, "clothing": (100, 75, 55),  "qty": (2, 4), "speed": 52, "sprite": "boy5.png"}, 
    {"name": "Buyer_D", "female": True,  "clothing": (80, 110, 140), "qty": (1, 3), "speed": 48, "sprite": "girl4.png"}, 
    {"name": "Buyer_E", "female": False, "clothing": (120, 80, 60),  "qty": (1, 2), "speed": 50, "sprite": "boy6.png"}, 
] 
 
DEBUG = False 
 
# ============================================================================= 
# CHARACTER PNG SYSTEM 
# ============================================================================= 
CHARACTER_SCALE = 1.1 
CHARACTER_TARGET_H = 78 
 
# Loaded by FILENAME so each stall can pick a unique PNG 
# Drop more PNGs into assets/characters/ and list them here to use them. 
VENDOR_FILES = [ 
    "boy1.png", "boy2.png", "boy3.png", "boy4.png", "boy5.png", "boy6.png", 
    "girl1.png", "girl2.png", "girl3.png", "girl4.png", "girl5.png", "girl6.png", "boy.png", 
] 
PLAYER_SPRITE = "boy1.png" 
 
CHARACTER_IMAGES = {}  # filename -> Surface 
 
def _make_fallback_surface(name="?"): 
    surf = pygame.Surface((40, 60), pygame.SRCALPHA) 
    pygame.draw.rect(surf, (180, 120, 80), (8, 15, 24, 35), border_radius=4) 
    pygame.draw.circle(surf, (220, 180, 150), (20, 12), 10) 
    return surf 
 
def _character_asset_folders(): 
    """Find the project's character folder reliably, regardless of the cwd.""" 
    here = os.path.abspath(os.path.dirname(__file__)) 
    roots = [ 
        os.getcwd(), 
        here, 
        os.path.dirname(here), 
        os.path.dirname(os.path.dirname(here)), 
    ] 
    folders = [] 
    for root in roots: 
        for rel in ( 
            os.path.join("assets", "characters"), 
            os.path.join("progress", "assets", "characters"), 
        ): 
            folder = os.path.abspath(os.path.join(root, rel)) 
            if os.path.isdir(folder) and folder not in folders: 
                folders.append(folder) 
    # If marketplace_scene.py itself lives inside .../progress/assets/..., 
    # walk a few parents and check for assets/characters. 
    cur = here 
    for _ in range(5): 
        candidate = os.path.join(cur, "assets", "characters") 
        if os.path.isdir(candidate) and os.path.abspath(candidate) not in folders: 
            folders.append(os.path.abspath(candidate)) 
        cur = os.path.dirname(cur) 
    return folders 
 
def load_character_images(): 
    """Load PNG characters with robust project-path + case-insensitive lookup.""" 
    global CHARACTER_IMAGES 
    CHARACTER_IMAGES.clear() 
 
    folders = _character_asset_folders() 
    if not folders: 
        print("[characters] ERROR: assets/characters folder was not found.") 
        print("[characters] cwd:", os.getcwd()) 
        print("[characters] module:", os.path.abspath(__file__)) 
        return 
 
    folder = folders[0] 
    print("[characters] Using:", folder) 
 
    wanted = set(VENDOR_FILES) 
    wanted.add(PLAYER_SPRITE) 
 
    # Load every PNG so newly added buyer/seller sprites work automatically. 
    try: 
        discovered = [fn for fn in os.listdir(folder) if fn.lower().endswith(".png")] 
        wanted.update(discovered) 
    except OSError as e: 
        print("[characters] Could not list folder:", e) 
        discovered = [] 
 
    # Case-insensitive filename map. 
    disk_names = {} 
    for fn in discovered: 
        disk_names[fn.lower()] = fn 
 
    loaded_count = 0 
    for requested in sorted(wanted): 
        actual = disk_names.get(requested.lower(), requested) 
        path = os.path.join(folder, actual) 
        if not os.path.isfile(path): 
            continue 
        try: 
            img = pygame.image.load(path).convert_alpha() 
            ow, oh = img.get_size() 
            if oh <= 0: 
                continue 
 
            # Keep the sprite's aspect ratio and put its feet on the ground. 
            scale = (CHARACTER_TARGET_H / float(oh)) * CHARACTER_SCALE 
            new_w = max(8, int(ow * scale)) 
            new_h = max(8, int(oh * scale)) 
            img = pygame.transform.smoothscale(img, (new_w, new_h)) 
 
            # Store both requested and actual spelling. 
            CHARACTER_IMAGES[requested] = img 
            CHARACTER_IMAGES[actual] = img 
            CHARACTER_IMAGES[actual.lower()] = img 
            loaded_count += 1 
            print(f"[characters] OK {actual} -> {new_w}x{new_h}") 
        except Exception as e: 
            print(f"[characters] FAILED {path}: {e}") 
 
    print(f"[characters] Loaded {loaded_count} PNG sprite(s).") 
 
def get_character_image(filename): 
    """Return a loaded character image using case-insensitive filename lookup.""" 
    if filename: 
        img = CHARACTER_IMAGES.get(filename) 
        if img is None: 
            img = CHARACTER_IMAGES.get(filename.lower()) 
        if img is not None: 
            return img 
    return _make_fallback_surface(filename or "?") 
 
 
# ============================================================================= 
# PRODUCT ICONS — recognizable shapes (PNG optional) 
# ============================================================================= 
# Drop PNGs into assets/products/ named: carrot.png, potato.png, tomato.png, 
# apple.png, orange.png, egg.png, milk.png, wheat.png, corn.png, cabbage.png 
# If a PNG exists it is used; otherwise a drawn icon is used. 
 
PRODUCT_IMAGES = {}  # key -> Surface 
PRODUCT_ICON_SIZE = 22 
 
def _draw_icon_surface(key): 
    """Build a recognizable icon surface for one produce type (no plain circles).""" 
    s = PRODUCT_ICON_SIZE 
    surf = pygame.Surface((s, s), pygame.SRCALPHA) 
    cx, cy = s // 2, s // 2 
 
    if key == "carrot": 
        # orange tapered carrot + green leaves 
        pygame.draw.polygon(surf, (230, 120, 35), [(cx, 4), (cx + 6, 18), (cx - 6, 18)]) 
        pygame.draw.polygon(surf, (200, 95, 25), [(cx, 6), (cx + 4, 18), (cx - 4, 18)]) 
        pygame.draw.line(surf, (55, 140, 50), (cx - 3, 4), (cx - 5, 0), 2) 
        pygame.draw.line(surf, (55, 140, 50), (cx, 3), (cx, -1), 2) 
        pygame.draw.line(surf, (55, 140, 50), (cx + 3, 4), (cx + 5, 0), 2) 
    elif key == "potato": 
        pygame.draw.ellipse(surf, (170, 130, 75), (3, 5, 16, 13)) 
        pygame.draw.ellipse(surf, (150, 110, 60), (3, 5, 16, 13), 1) 
        pygame.draw.circle(surf, (120, 90, 50), (8, 10), 1) 
        pygame.draw.circle(surf, (120, 90, 50), (14, 12), 1) 
        pygame.draw.circle(surf, (120, 90, 50), (11, 14), 1) 
    elif key == "tomato": 
        pygame.draw.circle(surf, (210, 45, 40), (cx, cy + 1), 8) 
        pygame.draw.circle(surf, (180, 30, 30), (cx, cy + 1), 8, 1) 
        pygame.draw.polygon(surf, (50, 140, 50), [(cx, cy - 7), (cx - 4, cy - 3), (cx + 4, cy - 3)]) 
        pygame.draw.line(surf, (80, 50, 20), (cx, cy - 8), (cx, cy - 5), 1) 
    elif key == "cabbage": 
        pygame.draw.circle(surf, (80, 150, 70), (cx, cy), 9) 
        pygame.draw.circle(surf, (100, 170, 90), (cx - 2, cy - 1), 5) 
        pygame.draw.arc(surf, (60, 120, 50), (cx - 8, cy - 8, 16, 16), 0.5, 2.5, 2) 
        pygame.draw.arc(surf, (60, 120, 50), (cx - 6, cy - 6, 12, 12), 3.0, 5.5, 2) 
    elif key == "apple": 
        pygame.draw.circle(surf, (200, 40, 40), (cx, cy + 1), 8) 
        pygame.draw.circle(surf, (160, 25, 25), (cx, cy + 1), 8, 1) 
        pygame.draw.line(surf, (90, 55, 25), (cx, cy - 7), (cx + 1, cy - 10), 2) 
        pygame.draw.ellipse(surf, (50, 140, 50), (cx + 1, cy - 10, 6, 4)) 
    elif key == "orange": 
        pygame.draw.circle(surf, (235, 140, 40), (cx, cy), 8) 
        pygame.draw.circle(surf, (200, 110, 25), (cx, cy), 8, 1) 
        pygame.draw.line(surf, (180, 90, 20), (cx - 4, cy - 4), (cx + 4, cy + 4), 1) 
        pygame.draw.line(surf, (180, 90, 20), (cx + 4, cy - 4), (cx - 4, cy + 4), 1) 
        pygame.draw.circle(surf, (50, 130, 50), (cx, cy - 8), 2) 
    elif key == "corn": 
        # ear of corn 
        pygame.draw.ellipse(surf, (235, 195, 60), (cx - 5, 2, 10, 18)) 
        pygame.draw.ellipse(surf, (200, 160, 40), (cx - 5, 2, 10, 18), 1) 
        for yy in range(5, 18, 3): 
            pygame.draw.line(surf, (210, 170, 45), (cx - 3, yy), (cx + 3, yy), 1) 
        pygame.draw.polygon(surf, (50, 130, 50), [(cx - 6, 4), (cx - 9, 0), (cx - 3, 2)]) 
        pygame.draw.polygon(surf, (50, 130, 50), [(cx + 6, 4), (cx + 9, 0), (cx + 3, 2)]) 
    elif key == "wheat": 
        # grain sack 
        pygame.draw.rect(surf, (200, 175, 110), (4, 6, 14, 14), border_radius=2) 
        pygame.draw.rect(surf, (160, 130, 70), (4, 6, 14, 14), 1, border_radius=2) 
        pygame.draw.polygon(surf, (180, 150, 90), [(4, 8), (11, 2), (18, 8)]) 
        pygame.draw.line(surf, (140, 100, 50), (6, 12), (16, 12), 1) 
        text_s = font(9).render("W", True, (100, 70, 30)) 
        surf.blit(text_s, (cx - text_s.get_width() // 2, 10)) 
    elif key == "egg": 
        # upright egg shape 
        pygame.draw.ellipse(surf, (245, 235, 210), (cx - 5, 3, 10, 16)) 
        pygame.draw.ellipse(surf, (210, 195, 160), (cx - 5, 3, 10, 16), 1) 
        pygame.draw.ellipse(surf, (255, 250, 235), (cx - 3, 5, 5, 6)) 
    elif key == "milk": 
        # bottle 
        pygame.draw.rect(surf, (240, 240, 245), (cx - 5, 6, 10, 14), border_radius=2) 
        pygame.draw.rect(surf, (180, 180, 190), (cx - 5, 6, 10, 14), 1, border_radius=2) 
        pygame.draw.rect(surf, (220, 220, 230), (cx - 3, 2, 6, 5)) 
        pygame.draw.rect(surf, (160, 160, 170), (cx - 3, 2, 6, 5), 1) 
        pygame.draw.rect(surf, (100, 150, 200), (cx - 4, 10, 8, 4)) 
    elif key == "cabbage": 
        pass  # already handled 
    else: 
        # generic produce bag with initial 
        col = PRODUCE.get(key, {}).get("color", (180, 140, 80)) 
        pygame.draw.ellipse(surf, col, (3, 4, 16, 14)) 
        pygame.draw.ellipse(surf, tuple(max(0, c - 40) for c in col), (3, 4, 16, 14), 1) 
        name = PRODUCE.get(key, {}).get("name", "?")[:1] 
        t = font(12).render(name, True, (40, 30, 20)) 
        surf.blit(t, (cx - t.get_width() // 2, cy - t.get_height() // 2)) 
    return surf 
 
def load_product_images(): 
    """Load optional PNGs from assets/products/; fill rest with drawn icons.""" 
    global PRODUCT_IMAGES 
    PRODUCT_IMAGES.clear() 
    candidates = [ 
        os.path.join("assets", "products"), 
        os.path.join("progress", "assets", "products"), 
    ] 
    folder = None 
    for c in candidates: 
        if os.path.isdir(c): 
            folder = c 
            break 
    for key in PRODUCE: 
        fname = key + ".png" 
        loaded = False 
        if folder: 
            path = os.path.join(folder, fname) 
            try: 
                img = pygame.image.load(path).convert_alpha() 
                img = pygame.transform.smoothscale(img, (PRODUCT_ICON_SIZE, PRODUCT_ICON_SIZE)) 
                PRODUCT_IMAGES[key] = img 
                print(f"[products] loaded {fname}") 
                loaded = True 
            except Exception: 
                pass 
        if not loaded: 
            PRODUCT_IMAGES[key] = _draw_icon_surface(key) 
 
def get_product_image(key): 
    if key in PRODUCT_IMAGES: 
        return PRODUCT_IMAGES[key] 
    return _draw_icon_surface(key) 
 
def draw_product_icon(surf, key, x, y): 
    """Blit recognizable product icon centered at (x,y).""" 
    img = get_product_image(key) 
    surf.blit(img, (int(x - img.get_width() // 2), int(y - img.get_height() // 2))) 
 
# ============================================================================= 
# HELPERS 
# ============================================================================= 
def font(size): 
    return pygame.font.Font(None, size) 
 
def text(surf, msg, pos, col=(255, 255, 255), size=18, center=False): 
    img = font(size).render(str(msg), True, col) 
    if center: 
        surf.blit(img, (pos[0] - img.get_width() // 2, pos[1] - img.get_height() // 2)) 
    else: 
        surf.blit(img, pos) 
 
def shadow_ellipse(surf, rect, alpha=70): 
    s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA) 
    pygame.draw.ellipse(s, (20, 14, 8, alpha), (0, 0, rect[2], rect[3])) 
    surf.blit(s, (rect[0], rect[1])) 
 
# ============================================================================= 
# CAMERA 
# ============================================================================= 
class Camera: 
    def __init__(self, screen_w, screen_h, map_w, map_h): 
        self.sw, self.sh = screen_w, screen_h 
        self.mw, self.mh = map_w, map_h 
        self.x = 0.0 
        self.y = 0.0 
 
    def follow(self, tx, ty, dt): 
        want_x = tx - self.sw / 2 
        want_y = ty - self.sh / 2 
        self.x += (want_x - self.x) * CAM_LERP 
        self.y += (want_y - self.y) * CAM_LERP 
        self.x = max(0, min(self.mw - self.sw, self.x)) 
        self.y = max(0, min(self.mh - self.sh, self.y)) 
 
    def world_to_screen(self, wx, wy): 
        return wx - self.x, wy - self.y 
 
# ============================================================================= 
# PRAYER FLAGS / BUILDINGS / TREES 
# ============================================================================= 
class PrayerFlag: 
    def __init__(self, x, y, color, phase, w=15, h=18): 
        self.x, self.y, self.color, self.phase = x, y, color, phase 
        self.w, self.h = w, h 
        self.wave = 0.0 
 
    def update(self, t): 
        self.wave = math.sin(t * 2.4 + self.phase) * 5.0 
 
    def draw(self, surf, cam): 
        sx, sy = cam.world_to_screen(self.x, self.y) 
        if sx < -40 or sx > cam.sw + 40: 
            return 
        wy = sy + self.wave * 0.4 
        pts = [(sx, wy), (sx + self.w, wy + 3 + self.wave * 0.25), 
               (sx + self.w - 2, wy + self.h + self.wave * 0.2), (sx + 1, wy + self.h - 2)] 
        pygame.draw.polygon(surf, self.color, pts) 
        pygame.draw.polygon(surf, (35, 25, 15), pts, 1) 
 
class FlagString: 
    def __init__(self, x0, y0, x1, y1, count=18): 
        self.flags = []  # no prayer flags in market/park 
        for i in range(count): 
            t = i / max(1, count - 1) 
            x = x0 + (x1 - x0) * t 
            y = y0 + (y1 - y0) * t + math.sin(t * math.pi) * 12 
            self.flags.append(PrayerFlag(x, y, FLAG_COLORS[i % 5], i * 0.4)) 
 
    def update(self, t): 
        for f in self.flags: 
            f.update(t) 
 
    def draw(self, surf, cam): 
        for i in range(len(self.flags) - 1): 
            a, b = self.flags[i], self.flags[i + 1] 
            ax, ay = cam.world_to_screen(a.x, a.y) 
            bx, by = cam.world_to_screen(b.x, b.y) 
            pygame.draw.line(surf, (65, 50, 30), (ax, ay), (bx, by), 2) 
        for f in self.flags: 
            f.draw(surf, cam) 
 
 
# ============================================================================= 
# PARK DECORATIONS (flower beds, benches, lamps, paths — no houses) 
# ============================================================================= 
class FlowerBed: 
    """Clean, consistent garden island with an even flower layout.""" 
    def __init__(self, x, y, w=170, h=92, palette=None, density=0.65): 
        self.x, self.y, self.w, self.h = x, y, w, h 
        self.palette = palette or [(238,92,120),(255,165,185),(196,102,220), 
                                   (255,198,72),(242,122,75),(255,235,120)] 
        self.rect = pygame.Rect(int(x-4), int(y-4), int(w+8), int(h+8)) 
        rng = random.Random(int(x*17+y*31)) 
        # Consistent rounded-oval outline. Every bed uses the same proportions. 
        self.outline=[] 
        n=20 
        for i in range(n): 
            a=math.tau*i/n 
            rr=1.0 + rng.uniform(-0.018,0.018) 
            self.outline.append((x+w/2+math.cos(a)*(w*.47)*rr, 
                                 y+h/2+math.sin(a)*(h*.40)*rr)) 
 
        # Even, deliberately organized flower rows. 
        self.flowers=[] 
        rows = [ 
            (-0.28, [-0.34,-0.11,0.12,0.35]), 
            ( 0.00, [-0.42,-0.20,0.02,0.24,0.46]), 
            ( 0.28, [-0.34,-0.11,0.12,0.35]), 
        ] 
        for ri,(ny,xs) in enumerate(rows): 
            for ci,nx in enumerate(xs): 
                fx=x+w/2+nx*w*.39 
                fy=y+h/2+ny*h*.39 
                col=self.palette[(ci+ri*2)%len(self.palette)] 
                self.flowers.append((fx,fy,col,4 if (ci+ri)%2==0 else 3)) 
 
        # A few evenly spaced leaves/shrubs fill the gaps without clutter. 
        self.leaves=[] 
        for nx,ny in [(-.40,-.08),(.40,-.08),(-.38,.25),(.38,.25)]: 
            self.leaves.append((x+w/2+nx*w*.42,y+h/2+ny*h*.40, 
                                (55,133,58),6)) 
        self.pebbles=[] 
        for i in range(12): 
            a=math.tau*i/12 
            self.pebbles.append((x+w/2+math.cos(a)*w*.43, 
                                 y+h/2+math.sin(a)*h*.35,3)) 
 
    def draw(self,surf,cam): 
        pts=[cam.world_to_screen(x,y) for x,y in self.outline] 
        if not pts:return 
        # Grass halo, neat soil bed, and pale stone edging. 
        pygame.draw.polygon(surf,(66,124,57),[(int(x),int(y)) for x,y in pts]) 
        inner=[(int(sum(x for x,y in pts)/len(pts)+(x-sum(x for x,y in pts)/len(pts))*.965), 
                int(sum(y for x,y in pts)/len(pts)+(y-sum(y for x,y in pts)/len(pts))*.90)) for x,y in pts] 
        pygame.draw.polygon(surf,(111,78,47),inner) 
        soil=[] 
        cx=sum(x for x,y in inner)/len(inner); cy=sum(y for x,y in inner)/len(inner) 
        for x,y in inner: 
            soil.append((int(cx+(x-cx)*.94),int(cy+(y-cy)*.88))) 
        pygame.draw.polygon(surf,(145,102,60),soil) 
        # Even stone edging. 
        for i,(px,py) in enumerate(pts): 
            if i%2==0: 
                pygame.draw.circle(surf,(190,180,150),(int(px),int(py)),3) 
 
        for lx,ly,col,r in self.leaves: 
            sx,sy=cam.world_to_screen(lx,ly) 
            pygame.draw.ellipse(surf,col,(int(sx-r),int(sy-r*.55),int(r*2.2),int(r))) 
        for px,py,r in self.pebbles: 
            sx,sy=cam.world_to_screen(px,py) 
            pygame.draw.circle(surf,(188,170,132),(int(sx),int(sy)),r) 
        for fx,fy,col,r in self.flowers: 
            sx,sy=cam.world_to_screen(fx,fy) 
            pygame.draw.line(surf,(42,110,48),(int(sx),int(sy+2)),(int(sx),int(sy+7)),1) 
            for a in range(0,360,72): 
                rad=math.radians(a) 
                pygame.draw.circle(surf,col,(int(sx+math.cos(rad)*(r+1)),int(sy+math.sin(rad)*(r+1)*.72)),max(2,r-1)) 
            pygame.draw.circle(surf,(255,225,85),(int(sx),int(sy)),2) 
 
 
class FountainGarden: 
    """Compact three-tier fountain with controlled, believable water movement.""" 
    def __init__(self, cx, cy): 
        self.cx, self.cy = cx, cy 
        self.water_phase = 0.0 
        self.spark_phase = 0.0 
        self.flowers, self.shrubs, self.rocks = [], [], [] 
        self.fountain_collision = pygame.Rect(cx - 80, cy - 122, 160, 132) 
 
        cols = [(238,92,120),(255,165,185),(190,105,220),(255,198,72), 
                (245,135,65),(255,235,120),(105,165,225),(255,250,240)] 
        for ox, oy in [(-122,-35),(-108,62),(108,-35),(122,62),(-72,88),(72,88)]: 
            for j, dx in enumerate((-10, 0, 10)): 
                self.flowers.append((cx+ox+dx, cy+oy+(j%2)*5, 
                                     cols[(j + int(abs(ox))) % len(cols)], 3 + (j%2))) 
        for ox, oy, sc in [(-125,5,.82), (125,5,.82), (-88,82,.72), (88,82,.72)]: 
            self.shrubs.append((cx+ox, cy+oy, sc)) 
        for ox, oy, r in [(-137,40,5),(-104,-45,5),(137,40,5),(104,-45,5),(-55,101,4),(55,101,4)]: 
            self.rocks.append((cx+ox,cy+oy,r)) 
 
    def update(self, dt): 
        self.water_phase = (self.water_phase + dt * 2.2) % math.tau 
        self.spark_phase = (self.spark_phase + dt * 2.8) % math.tau 
 
    def _flower(self, surf, cam, x, y, col, r): 
        sx, sy = cam.world_to_screen(x, y) 
        pygame.draw.line(surf, (42,110,48), (int(sx),int(sy+2)), (int(sx),int(sy+7)), 1) 
        for a in range(0,360,72): 
            rad=math.radians(a) 
            pygame.draw.circle(surf,col,(int(sx+math.cos(rad)*(r+1)),int(sy+math.sin(rad)*(r+1)*.72)),max(2,r-1)) 
        pygame.draw.circle(surf,(255,225,85),(int(sx),int(sy)),2) 
 
    def _shrub(self, surf, cam, x, y, sc): 
        sx, sy = cam.world_to_screen(x,y) 
        r=max(5,int(12*sc)) 
        shadow_ellipse(surf,(sx-r,sy+2,r*2,7),45) 
        for ox,oy,rr,col in [(-.45,-.05,.78,(42,105,48)),(.20,-.22,1,(57,132,57)),(.55,.04,.72,(76,150,66))]: 
            pygame.draw.circle(surf,col,(int(sx+ox*r),int(sy+oy*r)),max(4,int(r*rr))) 
 
    def _basin(self, surf, sx, sy, w, h): 
        pygame.draw.ellipse(surf,(82,61,43),(int(sx-w/2),int(sy-h/2),int(w),int(h))) 
        pygame.draw.ellipse(surf,(154,137,104),(int(sx-w/2+3),int(sy-h/2-2),int(w-6),int(h-4))) 
        pygame.draw.ellipse(surf,(224,211,181),(int(sx-w/2+7),int(sy-h/2+1),int(w-14),int(h-7))) 
        pygame.draw.ellipse(surf,(28,143,198),(int(sx-w*.37),int(sy-h*.22),int(w*.74),int(h*.44))) 
        # calm water highlight and inner rim 
        pygame.draw.arc(surf,(126,218,239),(int(sx-w*.32),int(sy-h*.18),int(w*.64),int(h*.34)),0,math.pi,2) 
        pygame.draw.arc(surf,(213,247,250),(int(sx-w*.24),int(sy-h*.11),int(w*.48),int(h*.22)),0,math.pi,1) 
 
    def _water_curtain(self, surf, sx, top_y, bottom_y, width=2, phase=0.0): 
        """Short, nearly vertical water sheet with restrained natural variation.""" 
        length=max(1,bottom_y-top_y) 
        pts=[] 
        for i in range(9): 
            q=i/8 
            # Only a tiny lateral drift; water should fall under gravity, not wave. 
            drift=math.sin(self.water_phase*1.25+phase)*0.45*(q*q) 
            y=top_y+length*q 
            half=width*(0.72+0.28*q) 
            pts.append((sx+drift-half,y)) 
        right=[] 
        for i in range(8,-1,-1): 
            q=i/8 
            drift=math.sin(self.water_phase*1.25+phase)*0.45*(q*q) 
            y=top_y+length*q 
            half=width*(0.72+0.28*q) 
            right.append((sx+drift+half,y)) 
        pygame.draw.polygon(surf,(67,185,221),[(int(x),int(y)) for x,y in pts+right]) 
        # narrow bright core, broken near the bottom like splashing water 
        pygame.draw.line(surf,(192,239,249), 
                         (int(sx-0.7),int(top_y+2)), 
                         (int(sx-0.45),int(bottom_y-4)),1) 
        pygame.draw.line(surf,(111,211,235), 
                         (int(sx+1.0),int(top_y+4)), 
                         (int(sx+1.0),int(bottom_y-5)),1) 
 
    def _impact(self, surf, sx, sy, phase=0.0, width=18): 
        # Small splash crown + ripple; no dangling strands. 
        pygame.draw.arc(surf,(172,234,247),(int(sx-width/2),int(sy-3),width,8),0,math.pi,1) 
        pulse=(math.sin(self.water_phase*2.0+phase)+1)*0.5 
        rw=int(width*0.65+pulse*3) 
        pygame.draw.arc(surf,(202,245,250),(int(sx-rw),int(sy),rw*2,7),0,math.pi,1) 
        for dx,dy in [(-6,-2),(0,-4),(6,-2)]: 
            pygame.draw.circle(surf,(166,229,244),(int(sx+dx),int(sy+dy)),1) 
 
    def _top_spray(self, surf, sx, sy): 
        # Controlled fountain jet: short arcs that rise and return to the top bowl. 
        for spread in (-9,-4,0,4,9): 
            pts=[] 
            for k in range(7): 
                q=k/6 
                x=sx+spread*q 
                y=sy-2-10*math.sin(math.pi*q) 
                pts.append((int(x),int(y))) 
            pygame.draw.lines(surf,(87,202,232),False,pts,2) 
        pygame.draw.circle(surf,(219,247,250),(int(sx),int(sy-2)),2) 
 
    def draw(self, surf, cam, t): 
        sx, sy = cam.world_to_screen(self.cx,self.cy) 
 
        # Fountain island and shallow stone plaza. 
        pygame.draw.ellipse(surf,(58,115,53),(int(sx-158),int(sy-78),316,156)) 
        pygame.draw.ellipse(surf,(83,140,64),(int(sx-148),int(sy-68),296,136)) 
        pygame.draw.ellipse(surf,(103,88,65),(int(sx-112),int(sy-70),224,126)) 
        pygame.draw.ellipse(surf,(217,204,174),(int(sx-103),int(sy-63),206,112)) 
        pygame.draw.ellipse(surf,(237,225,198),(int(sx-94),int(sy-56),188,98)) 
 
        for x,y,sc in self.shrubs: self._shrub(surf,cam,x,y,sc) 
        for x,y,r in self.rocks: 
            px,py=cam.world_to_screen(x,y) 
            pygame.draw.ellipse(surf,(105,99,83),(int(px-r),int(py-r*.45),2*r,int(r))) 
        for flower in self.flowers: self._flower(surf,cam,*flower) 
 
        # Main basin at the back/lower level. 
        shadow_ellipse(surf,(sx-88,sy+22,176,24),65) 
        self._basin(surf,sx,sy+7,176,58) 
 
        # Lower pedestal, with the middle tier brought much closer to the main basin. 
        pygame.draw.ellipse(surf,(91,67,47),(int(sx-24),int(sy-32),48,13)) 
        pygame.draw.rect(surf,(132,96,62),(int(sx-15),int(sy-28),30,35),border_radius=5) 
        pygame.draw.rect(surf,(195,157,106),(int(sx-9),int(sy-27),18,31),border_radius=4) 
        pygame.draw.ellipse(surf,(170,131,87),(int(sx-21),int(sy-34),42,11)) 
 
        # Middle tier: closer to the main basin than before. 
        mid_y=sy-58 
        pygame.draw.rect(surf,(126,92,60),(int(sx-7),int(mid_y+15),14,29),border_radius=4) 
        pygame.draw.rect(surf,(191,151,99),(int(sx-4),int(mid_y+16),8,27),border_radius=3) 
        self._basin(surf,sx,mid_y,112,32) 
 
        # Upper tier with a compact stem. 
        upper_y=sy-94 
        pygame.draw.rect(surf,(137,100,65),(int(sx-4),int(upper_y+13),8,25),border_radius=3) 
        self._basin(surf,sx,upper_y,76,25) 
        pygame.draw.rect(surf,(157,118,76),(int(sx-2),int(upper_y-17),4,17),border_radius=2) 
        pygame.draw.circle(surf,(236,198,91),(int(sx),int(upper_y-20)),5) 
        pygame.draw.circle(surf,(255,231,154),(int(sx-1),int(upper_y-22)),2) 
 
        # Upper -> middle: three short, almost vertical sheets. 
        for xoff,ph in [(-9,0.0),(0,1.2),(9,2.3)]: 
            self._water_curtain(surf,sx+xoff,upper_y+12,mid_y-11,2,ph) 
        self._impact(surf,sx,mid_y-10,0.3,22) 
 
        # Middle -> main: five slightly wider streams, kept close to the bowl. 
        for xoff,ph in [(-18,0.0),(-9,.6),(0,1.2),(9,1.8),(18,2.4)]: 
            self._water_curtain(surf,sx+xoff,mid_y+14,sy-22,2.3,ph) 
        self._impact(surf,sx,sy-20,1.0,32) 
 
        self._top_spray(surf,sx,upper_y-2) 
 
        # Gentle main-basin ripple and a few bright surface glints. 
        pulse=math.sin(self.water_phase*1.6) 
        rw=28+int((pulse+1)*2) 
        pygame.draw.arc(surf,(150,229,242),(int(sx-rw),int(sy+1),rw*2,8),0,math.pi,1) 
        for i in range(5): 
            px=sx+math.sin(self.spark_phase+i*1.9)*(20+(i%2)*11) 
            py=sy+3+(i%3) 
            pygame.draw.circle(surf,(225,249,252),(int(px),int(py)),1) 
 
 
class Bench: 
    """Wooden garden bench with curved arms, slats and a soft ground shadow.""" 
    def __init__(self, x, y): 
        self.x, self.y = x, y 
        self.rect = pygame.Rect(x - 25, y - 3, 50, 18) 
 
    def draw(self, surf, cam): 
        sx, sy = cam.world_to_screen(self.x, self.y) 
        if sx < -70 or sx > cam.sw + 70: 
            return 
        shadow_ellipse(surf, (sx - 27, sy + 7, 54, 12), 55) 
        wood_dark = (91, 55, 30) 
        wood = (151, 96, 48) 
        wood_light = (184, 122, 64) 
        # back posts 
        pygame.draw.rect(surf, wood_dark, (int(sx-21), int(sy-12), 5, 25), border_radius=2) 
        pygame.draw.rect(surf, wood_dark, (int(sx+16), int(sy-12), 5, 25), border_radius=2) 
        # backrest slats 
        for yy in (-10, -4): 
            pygame.draw.rect(surf, wood, (int(sx-22), int(sy+yy), 44, 5), border_radius=2) 
            pygame.draw.line(surf, wood_light, (int(sx-19), int(sy+yy+1)), (int(sx+18), int(sy+yy+1)), 1) 
        # seat slats 
        for yy in (4, 9): 
            pygame.draw.rect(surf, wood, (int(sx-24), int(sy+yy), 48, 5), border_radius=2) 
            pygame.draw.line(surf, wood_light, (int(sx-20), int(sy+yy+1)), (int(sx+20), int(sy+yy+1)), 1) 
        # feet 
        pygame.draw.rect(surf, wood_dark, (int(sx-17), int(sy+13), 5, 8), border_radius=1) 
        pygame.draw.rect(surf, wood_dark, (int(sx+12), int(sy+13), 5, 8), border_radius=1) 
        # arm rests 
        pygame.draw.line(surf, wood_dark, (int(sx-24), int(sy-5)), (int(sx-20), int(sy+4)), 3) 
        pygame.draw.line(surf, wood_dark, (int(sx+24), int(sy-5)), (int(sx+20), int(sy+4)), 3) 
 
class Lamp: 
    def __init__(self, x, y): 
        self.x, self.y = x, y 
        self.rect = pygame.Rect(x - 5, y - 30, 10, 34) 
 
    def draw(self, surf, cam): 
        sx, sy = cam.world_to_screen(self.x, self.y) 
        if sx < -30 or sx > cam.sw + 30: 
            return 
        shadow_ellipse(surf, (sx-9, sy+2, 18, 7), 45) 
        pygame.draw.rect(surf, (74, 58, 43), (int(sx-2), int(sy-27), 4, 29), border_radius=2) 
        pygame.draw.line(surf, (112, 88, 56), (int(sx), int(sy-27)), (int(sx), int(sy-33)), 2) 
        pygame.draw.polygon(surf, (88, 68, 45), [(int(sx-9),int(sy-27)),(int(sx+9),int(sy-27)),(int(sx+6),int(sy-34)),(int(sx-6),int(sy-34))]) 
        pygame.draw.rect(surf, (255, 219, 125), (int(sx-5), int(sy-30), 10, 7), border_radius=2) 
        pygame.draw.rect(surf, (255, 241, 176), (int(sx-3), int(sy-29), 6, 5), border_radius=1) 
 
class ParkPath: 
    """Clean landscaped walkway. 
 
    The old path renderer used several independent thick polygons and sharp 
    miter joins.  When paths met, those polygons produced blocky/stacked 
    rectangles.  This version samples only a few intentional curve points and 
    builds ONE continuous ribbon, so the walkway reads as a real paved path. 
    """ 
    def __init__(self, points, width=38): 
        self.points = [(float(x), float(y)) for x, y in points] 
        self.width = float(width) 
 
    @staticmethod 
    def _sample_cubic(p0, p1, p2, p3, steps=18): 
        out=[] 
        for i in range(steps + 1): 
            t=i/float(steps) 
            u=1.0-t 
            x=(u**3)*p0[0] + 3*(u**2)*t*p1[0] + 3*u*(t**2)*p2[0] + (t**3)*p3[0] 
            y=(u**3)*p0[1] + 3*(u**2)*t*p1[1] + 3*u*(t**2)*p2[1] + (t**3)*p3[1] 
            out.append((x,y)) 
        return out 
 
    def _curve_points(self): 
        # Two points = straight path. Four points = one deliberate gentle curve. 
        if len(self.points) <= 2: 
            return self.points[:] 
        if len(self.points) == 4: 
            return self._sample_cubic(*self.points, steps=20) 
 
        # For longer paths, connect each pair with a controlled cubic.  The 
        # control points stay aligned with the segment direction, preventing 
        # the old exaggerated zig-zag/wiggle effect. 
        result=[self.points[0]] 
        for i in range(len(self.points)-1): 
            a=self.points[i] 
            b=self.points[i+1] 
            if i == 0: 
                prev=a 
            else: 
                prev=self.points[i-1] 
            if i+2 < len(self.points): 
                nxt=self.points[i+2] 
            else: 
                nxt=b 
            d1=math.hypot(b[0]-prev[0], b[1]-prev[1]) or 1.0 
            d2=math.hypot(nxt[0]-a[0], nxt[1]-a[1]) or 1.0 
            # Small tangent length = broad, calm bends rather than wiggles. 
            k=min(d1,d2)*0.18 
            t1=((b[0]-prev[0])/d1, (b[1]-prev[1])/d1) 
            t2=((nxt[0]-a[0])/d2, (nxt[1]-a[1])/d2) 
            c1=(a[0]+t1[0]*k, a[1]+t1[1]*k) 
            c2=(b[0]-t2[0]*k, b[1]-t2[1]*k) 
            seg=self._sample_cubic(a,c1,c2,b,steps=10) 
            result.extend(seg[1:]) 
        return result 
 
    @staticmethod 
    def _ribbon(pts, half): 
        if len(pts) < 2: 
            return [] 
        left=[] 
        right=[] 
        for i,(x,y) in enumerate(pts): 
            if i == 0: 
                dx=pts[1][0]-x; dy=pts[1][1]-y 
            elif i == len(pts)-1: 
                dx=x-pts[i-1][0]; dy=y-pts[i-1][1] 
            else: 
                # Average the incoming and outgoing unit directions. This 
                # gives smooth joins without drawing ugly circles. 
                ax= x-pts[i-1][0]; ay=y-pts[i-1][1] 
                bx= pts[i+1][0]-x; by=pts[i+1][1]-y 
                la=max(1.0,math.hypot(ax,ay)); lb=max(1.0,math.hypot(bx,by)) 
                dx=ax/la + bx/lb 
                dy=ay/la + by/lb 
                if abs(dx)+abs(dy) < 0.01: 
                    dx=bx; dy=by 
            ln=max(1.0,math.hypot(dx,dy)) 
            nx=-dy/ln; ny=dx/ln 
            left.append((x+nx*half,y+ny*half)) 
            right.append((x-nx*half,y-ny*half)) 
        return left + right[::-1] 
 
    def draw(self, surf, cam): 
        world_pts=self._curve_points() 
        pts=[cam.world_to_screen(x,y) for x,y in world_pts] 
        if len(pts)<2: 
            return 
 
        # Wide, continuous stone foundation and slightly inset paving. 
        outer=self._ribbon(pts,(self.width+8)/2.0) 
        inner=self._ribbon(pts,self.width/2.0) 
        pygame.draw.polygon(surf,(130,112,86),[(int(x),int(y)) for x,y in outer]) 
        pygame.draw.polygon(surf,(225,216,192),[(int(x),int(y)) for x,y in inner]) 
 
        # Soft inner highlight follows the centerline. No circular joints. 
        pygame.draw.lines(surf,(239,232,214),False, 
                          [(int(x),int(y)) for x,y in pts],2) 
 
        # Small paving seams: short crosswise marks only on long, mostly 
        # straight portions. They never create rings or dots at corners. 
        accum=0.0 
        next_mark=58.0 
        for i in range(len(pts)-1): 
            ax,ay=pts[i]; bx,by=pts[i+1] 
            dx=bx-ax; dy=by-ay 
            seg_len=math.hypot(dx,dy) 
            if seg_len < 1: 
                continue 
            while accum + seg_len >= next_mark: 
                q=(next_mark-accum)/seg_len 
                x=ax+dx*q; y=ay+dy*q 
                nx=-dy/seg_len; ny=dx/seg_len 
                half=self.width*0.38 
                pygame.draw.line(surf,(207,197,174), 
                                 (int(x-nx*half),int(y-ny*half)), 
                                 (int(x+nx*half),int(y+ny*half)),1) 
                next_mark += 58.0 
            accum += seg_len 
 
        # A subtle darker edge on the outside of the path; no decorative 
        # circles, rings, or repeated blocks. 
        edge=self._ribbon(pts,(self.width+2)/2.0) 
        if len(edge)>1: 
            # Use only the first/last boundary sections to avoid over-drawing. 
            pygame.draw.line(surf,(174,159,130), 
                             (int(edge[0][0]),int(edge[0][1])), 
                             (int(edge[1][0]),int(edge[1][1])),1) 
            pygame.draw.line(surf,(174,159,130), 
                             (int(edge[-1][0]),int(edge[-1][1])), 
                             (int(edge[-2][0]),int(edge[-2][1])),1) 
 
 
class Tree: 
    def __init__(self, x, y, scale=1.0): 
        self.x, self.y, self.scale = x, y, scale 
        self.phase = random.uniform(0, 6) 
 
    def draw(self, surf, cam, t): 
        sx, sy = cam.world_to_screen(self.x, self.y) 
        if sx < -50 or sx > cam.sw + 50: 
            return 
        sway = math.sin(t * 1.1 + self.phase) * 2.5 
        s = self.scale 
        shadow_ellipse(surf, (sx - 14 * s, sy + 4, 28 * s, 10 * s), 55) 
        pygame.draw.rect(surf, (85, 55, 30), (sx - 4 * s, sy - 26 * s, 8 * s, 26 * s)) 
        cy = sy - 26 * s + sway 
        for i, (r, col) in enumerate([(16 * s, (40, 105, 50)), (12 * s, (55, 125, 60)), (8 * s, (70, 145, 70))]): 
            pygame.draw.circle(surf, col, (int(sx + sway * 0.3), int(cy - i * 5 * s)), int(r)) 
 
# ============================================================================= 
# MARKET STALL 
# ============================================================================= 
class MarketStall: 
    def __init__(self, sid, label, owner, female, clothing, x, y, w, h, pkey, is_player=False, sprite_file="boy1.png"): 
        self.id, self.label = sid, label 
        self.owner_name, self.owner_female = owner, female 
        self.owner_clothing = clothing 
        self.sprite_file = sprite_file 
        self.x, self.y, self.w, self.h = x, y, w, h 
        self.is_player = is_player 
        # collision = counter body only (leave path clear) 
        self.collision = pygame.Rect(x + 12, y + 48, w - 24, h - 55) 
        self.owner_x = x + w // 2 
        self.owner_y = y + 78  # feet line; sprite is anchored by its bottom 
        self.anim = random.uniform(0, 8) 
        self.products = [k for k, v in PRODUCE.items() if v["stall"] == pkey] 
        # display stock on this stall (for player stall this is placed goods) 
        self.display = {} 
        if not is_player: 
            for k in self.products: 
                self.display[k] = random.randint(2, 6) 
 
    def update(self, dt): 
        self.anim += dt 
 
    def add_product(self, key, qty=1): 
        self.display[key] = self.display.get(key, 0) + qty 
 
    def take_product(self, key, qty=1): 
        have = self.display.get(key, 0) 
        if have < qty: 
            return False 
        self.display[key] = have - qty 
        if self.display[key] <= 0: 
            del self.display[key] 
        return True 
 
    def draw(self, surf, cam, stock_fallback=None): 
        """Simple outdoor market stall ONLY — awning + counter + crates. No house.""" 
        sx, sy = cam.world_to_screen(self.x, self.y) 
        if sx + self.w < -40 or sx > cam.sw + 40: 
            return 
        w, h = self.w, self.h 
 
        # Strong ground contact shadow: keeps the stall visually planted. 
        shadow_ellipse(surf, (sx - 10, sy + h - 4, w + 20, 18), 82) 
        pygame.draw.line(surf, (91, 72, 51), 
                         (int(sx + 2), int(sy + h - 2)), 
                         (int(sx + w - 2), int(sy + h - 2)), 3) 
 
        # --- two short poles only (not a building) --- 
        pole = (100, 65, 35) 
        pygame.draw.rect(surf, pole, (sx + 6, sy - 28, 6, 70)) 
        pygame.draw.rect(surf, pole, (sx + w - 12, sy - 28, 6, 70)) 
 
        # --- flat striped fabric awning (not a roof) --- 
        top, bot = sy - 32, sy + 6 
        stripe_sets = [ 
            [(200, 55, 55), (250, 245, 235)], [(45, 125, 85), (250, 245, 235)], 
            [(50, 95, 165), (250, 245, 235)], [(185, 125, 40), (250, 245, 235)], 
            [(145, 65, 125), (250, 245, 235)], [(210, 95, 50), (250, 245, 235)], 
            [(40, 105, 105), (250, 245, 235)], 
        ] 
        colors = stripe_sets[hash(self.id) % len(stripe_sets)] 
        if self.is_player: 
            colors = [(20, 130, 70), (255, 250, 200)]  # bold green canopy for player 
        n = 9 
        for i in range(n): 
            t0, t1 = i / n, (i + 1) / n 
            x0 = sx - 8 + (w + 16) * t0 
            x1 = sx - 8 + (w + 16) * t1 
            col = colors[0] if i % 2 == 0 else colors[1] 
            pygame.draw.polygon(surf, col, [ 
                (x0 + 2, top), (x1 - 2, top), (x1 + 2, bot), (x0 - 2, bot) 
            ]) 
        pygame.draw.line(surf, (70, 45, 25), (sx - 10, top), (sx + w + 10, top), 2) 
        pygame.draw.line(surf, (70, 45, 25), (sx - 12, bot), (sx + w + 12, bot), 2) 
 
        # small name sign on awning 
        sw = min(120, w - 8) 
        sign = pygame.Rect(int(sx + w / 2 - sw / 2), int(top - 18), sw, 16) 
        pygame.draw.rect(surf, (255, 245, 210) if self.is_player else (240, 225, 190), sign, border_radius=2) 
        pygame.draw.rect(surf, (40, 100, 55) if self.is_player else (90, 55, 28), sign, 2, border_radius=2) 
        text(surf, self.label, (sign.centerx, sign.centery), (40, 70, 40) if self.is_player else (50, 30, 15), 11, center=True) 
        if self.is_player: 
            # unique farm badge under sign 
            badge = pygame.Rect(int(sx + w / 2 - 28), int(top + 4), 56, 12) 
            pygame.draw.rect(surf, (40, 90, 50), badge, border_radius=2) 
            text(surf, "YOUR FARM", (badge.centerx, badge.centery), (255, 240, 180), 10, center=True) 
 
        # --- VENDOR: feet on ground BEHIND counter --- 
        if not self.is_player: 
            ox, oy = cam.world_to_screen(self.owner_x, self.owner_y) 
            _draw_person(surf, ox, oy, self.owner_clothing, self.owner_female, 
                         self.anim, False, self.owner_name, sprite_name=self.sprite_file) 
 
        # --- wooden COUNTER in front of vendor (covers legs) --- 
        cy = sy + 42 
        ch = h - 48 
        pygame.draw.rect(surf, (88, 55, 28), (sx + 10, cy + 10, 8, ch - 10)) 
        pygame.draw.rect(surf, (88, 55, 28), (sx + w - 18, cy + 10, 8, ch - 10)) 
        pygame.draw.rect(surf, (155, 110, 60), (sx + 2, cy, w - 4, ch - 4), border_radius=3) 
        pygame.draw.rect(surf, (100, 65, 32), (sx + 2, cy, w - 4, ch - 4), 2, border_radius=3) 
        pygame.draw.rect(surf, (180, 130, 72), (sx, cy - 5, w, 9), border_radius=2) 
 
        # crates + RECOGNIZABLE product icons (not circles) 
        keys = [k for k, q in self.display.items() if q > 0][:4] 
        if not keys and stock_fallback: 
            keys = [k for k in self.products if stock_fallback.get(k, 0) > 0][:4] 
        for i, key in enumerate(keys): 
            if key not in PRODUCE: 
                continue 
            qty = self.display.get(key, 0) or (stock_fallback or {}).get(key, 0) 
            if qty <= 0: 
                continue 
            # crate base 
            bx = sx + 8 + (i % 2) * (w // 2 - 4) 
            by = cy + 8 + (i // 2) * 28 
            pygame.draw.rect(surf, (120, 78, 42), (bx, by + 10, 52, 14), border_radius=2) 
            pygame.draw.rect(surf, (80, 50, 25), (bx, by + 10, 52, 14), 1, border_radius=2) 
            # show up to 3 individual product icons 
            n_show = min(3, max(1, qty)) 
            for j in range(n_show): 
                px = bx + 12 + j * 16 
                py = by + 6 
                draw_product_icon(surf, key, px, py) 
            text(surf, f"x{qty}", (bx + 46, by - 2), (255, 255, 255), 10, center=True) 
 
 
# ============================================================================= 
# CHARACTER DRAW 
# ============================================================================= 
def _draw_person(surf, sx, sy, clothing, female, anim, walking, name=None, sprite_name=None): 
    """Draw a grounded PNG character; fallback remains available if an asset is missing.""" 
    if sprite_name: 
        img = get_character_image(sprite_name) 
        iw, ih = img.get_size() 
        blit_x = int(sx - iw / 2) 
        blit_y = int(sy - ih) 
 
        shadow_ellipse(surf, (sx - 15, sy + 1, 30, 9), 65) 
        surf.blit(img, (blit_x, blit_y)) 
 
        if name and name != "You": 
            label = font(12).render(str(name), True, (255, 255, 255)) 
            bg = pygame.Surface((label.get_width()+8, label.get_height()+4), pygame.SRCALPHA) 
            bg.fill((20, 16, 10, 155)) 
            surf.blit(bg, (int(sx-label.get_width()/2-4), blit_y-label.get_height()-6)) 
            surf.blit(label, (int(sx-label.get_width()/2), blit_y-label.get_height()-4)) 
        return 
 
    # Visible procedural fallback. 
    bob = math.sin(anim) * (1.0 if walking else 0.2) 
    draw_y = sy + bob 
    skin, hair = (220, 178, 148), (25, 18, 12) 
    shadow_ellipse(surf, (sx-14, draw_y+2, 28, 8), 65) 
    pygame.draw.rect(surf, clothing, (sx-12, draw_y-30, 24, 34), border_radius=3) 
    pygame.draw.circle(surf, skin, (int(sx), int(draw_y-40)), 10) 
    pygame.draw.ellipse(surf, hair, (sx-10, draw_y-50, 20, 14)) 
    if female: 
        pygame.draw.rect(surf, clothing, (sx-14, draw_y-26, 28, 30), border_radius=4) 
    if name: 
        text(surf, name, (sx, draw_y-60), (255,255,255), 12, center=True) 
 
 
# ============================================================================= 
# TRUCK - CLEAN POLISHED VERSION 
# ============================================================================= 
class DeliveryTruck: 
    """Clean, polished 2D farm produce truck — ONE coherent vehicle.""" 
    def __init__(self, park_x, park_y, texture=None): 
        self.park_x, self.park_y = park_x, park_y 
        self.x, self.y = float(park_x - 400), float(park_y) 
        # Use the exact farm-scene truck artwork when the main game passes it in.
        # The old procedural truck remains as a standalone fallback.
        self.texture = texture 
        self.w, self.h = texture.get_size() if texture is not None else (285, 112)
        self._refresh_collision() 
 
    def _refresh_collision(self): 
        # Collision follows the visible body while leaving transparent margins.
        if self.texture is not None:
            self.collision = pygame.Rect(
                int(self.x) + int(self.w * 0.06),
                int(self.y) + int(self.h * 0.40),
                int(self.w * 0.88),
                int(self.h * 0.42),
            )
        else:
            self.collision = pygame.Rect(int(self.x) + 8, int(self.y) + 28, self.w - 18, self.h - 35) 
 
    def update_arrive(self, dt): 
        if self.x < self.park_x: 
            self.x = min(self.park_x, self.x + 160 * dt) 
            self._refresh_collision() 
            return False 
        self._refresh_collision() 
        return True 
 
    def snap(self): 
        self.x = self.park_x 
        self._refresh_collision() 
 
    def draw(self, surf, cam, x=None, y=None): 
        tx = self.x if x is None else x 
        ty = self.y if y is None else y 
        sx, sy = cam.world_to_screen(tx, ty) 
        if sx + self.w < -80 or sx > cam.sw + 80: 
            return

        # When running from the full game, draw the exact same truck texture
        # used beside the farm and on the highway. This keeps the vehicle
        # visually identical across farm -> highway -> market.
        if self.texture is not None:
            shadow_ellipse(
                surf,
                (sx + 18, sy + self.h - 10, self.w - 36, 18),
                110
            )
            img = self.texture
            if img.get_size() != (self.w, self.h):
                img = pygame.transform.smoothscale(img, (self.w, self.h))
            surf.blit(img, (int(sx), int(sy)))
            return 
 
        # Ground shadow 
        shadow_ellipse(surf, (sx + 8, sy + self.h - 2, self.w - 16, 18), 115) 
 
        # Chassis 
        pygame.draw.rect(surf, (47, 48, 50), (sx + 14, sy + 70, self.w - 28, 15), border_radius=4) 
        pygame.draw.rect(surf, (85, 84, 78), (sx + 22, sy + 78, self.w - 44, 6), border_radius=2) 
 
        # CAB 
        cab_x, cab_y, cab_w, cab_h = sx + 10, sy + 20, 82, 58 
        pygame.draw.rect(surf, (47, 126, 69), (cab_x, cab_y, cab_w, cab_h), border_radius=8) 
        pygame.draw.rect(surf, (28, 82, 47), (cab_x, cab_y, cab_w, cab_h), 3, border_radius=8) 
        pygame.draw.polygon(surf, (56, 140, 76), [ 
            (cab_x + 5, cab_y + 3), (cab_x + 18, cab_y - 10), 
            (cab_x + cab_w - 8, cab_y - 10), (cab_x + cab_w, cab_y + 8), 
            (cab_x + cab_w, cab_y + 18), (cab_x + 5, cab_y + 18) 
        ]) 
 
        # Windshield + side window 
        pygame.draw.polygon(surf, (154, 211, 231), [ 
            (cab_x + 12, cab_y + 7), (cab_x + 43, cab_y + 4), 
            (cab_x + 47, cab_y + 27), (cab_x + 12, cab_y + 27) 
        ]) 
        pygame.draw.polygon(surf, (139, 201, 225), [ 
            (cab_x + 51, cab_y + 4), (cab_x + 69, cab_y + 7), 
            (cab_x + 70, cab_y + 27), (cab_x + 51, cab_y + 27) 
        ]) 
        pygame.draw.line(surf, (235, 248, 255), (cab_x + 18, cab_y + 7), (cab_x + 18, cab_y + 24), 2) 
 
        # Decorative farm stripe + small leaf emblem 
        pygame.draw.rect(surf, (224, 184, 58), (cab_x + 7, cab_y + 32, cab_w - 14, 6), border_radius=2) 
        pygame.draw.rect(surf, (181, 56, 48), (cab_x + 7, cab_y + 38, cab_w - 14, 4), border_radius=2) 
        pygame.draw.circle(surf, (245, 210, 82), (cab_x + 62, cab_y + 48), 6) 
        pygame.draw.line(surf, (50, 115, 55), (cab_x + 62, cab_y + 48), (cab_x + 68, cab_y + 43), 2) 
 
        # Front bumper/headlight/mirror 
        pygame.draw.rect(surf, (67, 68, 70), (cab_x - 6, cab_y + 49, cab_w + 10, 9), border_radius=3) 
        pygame.draw.circle(surf, (255, 242, 170), (cab_x + 9, cab_y + 48), 7) 
        pygame.draw.circle(surf, (255, 255, 225), (cab_x + 9, cab_y + 48), 3) 
        pygame.draw.rect(surf, (45, 45, 48), (cab_x - 8, cab_y + 13, 7, 13), border_radius=2) 
        pygame.draw.rect(surf, (120, 188, 208), (cab_x - 7, cab_y + 14, 4, 8), border_radius=1) 
 
        # CARGO BED 
        bed_x, bed_y, bed_w, bed_h = sx + 96, sy + 30, 180, 52 
        pygame.draw.rect(surf, (176, 126, 68), (bed_x, bed_y, bed_w, bed_h), border_radius=5) 
        pygame.draw.rect(surf, (104, 67, 34), (bed_x, bed_y, bed_w, bed_h), 3, border_radius=5) 
        pygame.draw.rect(surf, (218, 171, 104), (bed_x - 3, bed_y - 8, bed_w + 6, 11), border_radius=3) 
        pygame.draw.rect(surf, (124, 82, 40), (bed_x - 3, bed_y - 8, bed_w + 6, 11), 1, border_radius=3) 
 
        # Cargo crates + visible produce 
        crates = [ 
            (bed_x + 10, bed_y + 8, "carrot"), (bed_x + 60, bed_y + 8, "tomato"), 
            (bed_x + 110, bed_y + 8, "apple"), (bed_x + 145, bed_y + 7, "corn"), 
            (bed_x + 35, bed_y + 31, "potato"), (bed_x + 92, bed_y + 30, "cabbage"), 
            (bed_x + 145, bed_y + 30, "egg"), 
        ] 
        for px, py, key in crates: 
            pygame.draw.rect(surf, (123, 79, 40), (px - 4, py + 9, 39, 15), border_radius=2) 
            pygame.draw.rect(surf, (88, 56, 29), (px - 4, py + 9, 39, 15), 1, border_radius=2) 
            draw_product_icon(surf, key, px + 13, py + 7) 
 
        # Wheels, aligned to the bottom 
        wheel_y = int(sy + self.h - 2) 
        for wx in (sx + 38, sx + 70, sx + 198, sx + 232): 
            pygame.draw.circle(surf, (28, 28, 31), (int(wx), wheel_y), 16) 
            pygame.draw.circle(surf, (63, 64, 68), (int(wx), wheel_y), 12) 
            pygame.draw.circle(surf, (175, 175, 178), (int(wx), wheel_y), 7) 
            pygame.draw.circle(surf, (92, 92, 98), (int(wx), wheel_y), 3) 
 
        # Little farm label on cargo side 
        text(surf, "FARM FRESH", (bed_x + bed_w // 2, bed_y + bed_h - 7), (255, 238, 174), 10, center=True) 
 
 
class NPCState(Enum): 
    WALK = auto() 
    IDLE = auto() 
    BROWSE = auto() 
    LEAVE = auto() 
    GONE = auto() 
 
class MarketNPC: 
    def __init__(self, tmpl, spawn, targets): 
        self.name = tmpl["name"] 
        self.female = tmpl["female"] 
        self.clothing = tmpl["clothing"] 
        self.qty_range = tmpl["qty"] 
        self.speed = tmpl["speed"] 
        self.sprite_file = tmpl.get("sprite", "boy1.png") 
        self.x, self.y = float(spawn[0]), float(spawn[1]) 
        self.targets = list(targets) 
        self.ti = 0 
        self.state = NPCState.WALK 
        self.anim = random.uniform(0, 8) 
        self.idle = 0.0 
        # Used by the Talk-to-customers goal so one customer counts once.
        self.talked = False 
 
    def set_leave(self, map_w): 
        self.state = NPCState.LEAVE 
        self.targets = [(random.choice([-40, map_w + 40]), self.y)] 
        self.ti = 0 
 
    def update(self, dt, obstacles, bounds): 
        self.anim += dt * 4 
        if self.state == NPCState.GONE: 
            return 
        if self.state in (NPCState.IDLE, NPCState.BROWSE): 
            self.idle -= dt 
            if self.idle <= 0: 
                self.ti += 1 
                if self.ti >= len(self.targets): 
                    self.state = NPCState.LEAVE 
                    self.targets = [(random.choice([-50, bounds.right + 30]), self.y)] 
                    self.ti = 0 
                else: 
                    self.state = NPCState.WALK 
            return 
        tx, ty = self.targets[self.ti] if self.ti < len(self.targets) else (self.x, self.y) 
        dx, dy = tx - self.x, ty - self.y 
        dist = math.hypot(dx, dy) 
        if dist < 14: 
            if self.state == NPCState.LEAVE: 
                self.state = NPCState.GONE 
            else: 
                # Stay at each shop long enough for the player to notice and
                # walk over to talk.  BROWSE is used for stall visits.
                self.state = random.choice([NPCState.IDLE, NPCState.BROWSE]) 
                self.idle = random.uniform(3.2, 5.0) 
                self.x, self.y = tx, ty 
            return 
        step = self.speed * dt 
        nx = self.x + (dx / dist) * step 
        ny = self.y + (dy / dist) * step 
        test = pygame.Rect(int(nx) - 10, int(ny) - 8, 20, 18) 
        blocked = any(r.colliderect(test) for r in obstacles) 
        if bounds.collidepoint(nx, ny) and not blocked: 
            self.x, self.y = nx, ny 
        else: 
            # try axis-separated slide (around obstacles), NEVER push into them 
            tx = self.x + (dx / dist) * step 
            ty = self.y 
            test_x = pygame.Rect(int(tx) - 10, int(ty) - 8, 20, 18) 
            if bounds.collidepoint(tx, ty) and not any(r.colliderect(test_x) for r in obstacles): 
                self.x = tx 
            else: 
                tx2 = self.x 
                ty2 = self.y + (dy / dist) * step 
                test_y = pygame.Rect(int(tx2) - 10, int(ty2) - 8, 20, 18) 
                if bounds.collidepoint(tx2, ty2) and not any(r.colliderect(test_y) for r in obstacles): 
                    self.y = ty2 
                else: 
                    # stuck — skip this waypoint 
                    self.ti = min(self.ti + 1, max(0, len(self.targets) - 1)) 
 
    def draw(self, surf, cam): 
        sx, sy = cam.world_to_screen(self.x, self.y) 
        if sx < -40 or sx > cam.sw + 40: 
            return 
        _draw_person(surf, sx, sy, self.clothing, self.female, self.anim, 
                     self.state in (NPCState.WALK, NPCState.LEAVE), 
                     self.name, sprite_name=self.sprite_file) 
 
# ============================================================================= 
# SYSTEMS 
# ============================================================================= 
class DOpt: 
    def __init__(self, label, action, data=None): 
        self.label, self.action, self.data = label, action, data 
 
class Dialogue: 
    def __init__(self): 
        self.session = None 
 
    @property 
    def active(self): 
        return self.session is not None 
 
    def open(self, title, text_str, options, source=None): 
        self.session = {"title": title, "text": text_str, "options": options, "source": source} 
 
    def close(self): 
        self.session = None 
 
    def choose(self, idx): 
        if not self.session or idx < 0 or idx >= len(self.session["options"]): 
            return None 
        o = self.session["options"][idx] 
        return o.action, o.data, self.session["source"] 
 
    def draw(self, surf, sw, sh): 
        if not self.session: 
            return 
        s = self.session 
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA) 
        ov.fill((0, 0, 0, 130)) 
        surf.blit(ov, (0, 0)) 
        box = pygame.Rect(70, sh - 280, sw - 140, 240) 
        pygame.draw.rect(surf, (45, 30, 20), box, border_radius=10) 
        pygame.draw.rect(surf, (170, 125, 40), box, 3, border_radius=10) 
        text(surf, s["title"], (90, sh - 268), (255, 205, 50), 17) 
        text(surf, s["text"], (90, sh - 238), (255, 255, 255), 14) 
        for i, o in enumerate(s["options"]): 
            y = sh - 200 + i * 36 
            pygame.draw.rect(surf, (60, 45, 30), (90, y, sw - 200, 30), border_radius=5) 
            pygame.draw.rect(surf, (125, 95, 55), (90, y, sw - 200, 30), 2, border_radius=5) 
            text(surf, f"{i + 1}. {o.label}", (100, y + 5), (225, 215, 185), 13) 
 
class Inventory: 
    def __init__(self, cargo): 
        self.items = {} 
        for k, v in (cargo or {}).items(): 
            if k in PRODUCE and isinstance(v, (int, float)) and int(v) > 0: 
                self.items[k] = int(v) 
 
    def has(self, k, q=1): 
        return self.items.get(k, 0) >= q 
 
    def qty(self, k): 
        return self.items.get(k, 0) 
 
    def remove(self, k, q): 
        if not self.has(k, q): 
            return False 
        self.items[k] -= q 
        if self.items[k] <= 0: 
            del self.items[k] 
        return True 
 
    def value(self): 
        return sum(q * PRODUCE[k]["price"] for k, q in self.items.items()) 
 
class Seller: 
    def __init__(self, inv, gs): 
        self.inv, self.gs = inv, gs 
        self.earned = 0 
        self.sold = {} 
 
    def sell(self, key, qty): 
        if key not in PRODUCE or not self.inv.has(key, qty): 
            return False, "Not enough" 
        price = PRODUCE[key]["price"] * qty 
        self.inv.remove(key, qty) 
        self.gs.money = getattr(self.gs, "money", 0) + price 
        self.earned += price 
        self.sold[key] = self.sold.get(key, 0) + qty 
        return True, f"Sold {qty} {PRODUCE[key]['name']} +Nu.{price}" 
 
    def sell_from_display(self, stall, key, qty): 
        """Sell from player stall display stock.""" 
        if key not in PRODUCE or not stall.take_product(key, qty): 
            return False, "Not on your stall" 
        price = PRODUCE[key]["price"] * qty 
        self.gs.money = getattr(self.gs, "money", 0) + price 
        self.earned += price 
        self.sold[key] = self.sold.get(key, 0) + qty 
        return True, f"Sold {qty} {PRODUCE[key]['name']} +Nu.{price}" 
 
class Goal: 
    def __init__(self, gtype, need, item=None): 
        self.gtype, self.need, self.item = gtype, need, item 
        self.have, self.done = 0, False 
 
    def on_sell(self, key, qty, money): 
        if self.gtype == "sell" and self.item == key and not self.done: 
            self.have = min(self.need, self.have + qty) 
            self.done = self.have >= self.need 
        if self.gtype == "earn" and not self.done: 
            self.have = min(self.need, self.have + money) 
            self.done = self.have >= self.need 
 
    def on_talk(self): 
        if self.gtype == "talk" and not self.done: 
            self.have = min(self.need, self.have + 1) 
            self.done = self.have >= self.need 
 
    def label(self): 
        m = "OK" if self.done else "[]" 
        if self.gtype == "sell": 
            return f"{m} Sell {self.need} {PRODUCE[self.item]['name']} ({self.have}/{self.need})" 
        if self.gtype == "earn": 
            return f"{m} Earn Nu.{self.need} ({self.have}/{self.need})" 
        return f"{m} Talk to {self.need} customers ({self.have}/{self.need})" 
 
class Goals: 
    def __init__(self, inv): 
        self.list = [] 
        items = list(inv.items.items()) 
        random.shuffle(items) 
        for k, q in items[:3]: 
            self.list.append(Goal("sell", max(1, min(4, q)), k)) 
        est = inv.value() 
        self.list.append(Goal("earn", max(80, int(est * 0.35 // 50) * 50 or 100))) 
        self.list.append(Goal("talk", 3)) 
 
    def on_sell(self, k, q, m): 
        for g in self.list: 
            g.on_sell(k, q, m) 
 
    def on_talk(self): 
        for g in self.list: 
            g.on_talk() 
 
    def done_count(self): 
        return sum(1 for g in self.list if g.done) 
 
class Notify: 
    def __init__(self): 
        self.msg, self.t, self.col = "", 0.0, (255, 255, 255) 
 
    def show(self, m, d=2.0, c=(255, 255, 255)): 
        self.msg, self.t, self.col = m, d, c 
 
    def update(self, dt): 
        if self.t > 0: 
            self.t -= dt 
 
    def draw(self, surf, sw): 
        if self.t <= 0: 
            return 
        ov = pygame.Surface((380, 30), pygame.SRCALPHA) 
        ov.fill((0, 0, 0, 160)) 
        surf.blit(ov, (sw // 2 - 190, 70)) 
        text(surf, self.msg, (sw // 2, 85), self.col, 14, center=True) 
 
# ============================================================================= 
# PLAYER 
# ============================================================================= 
class Player: 
    def __init__(self, x, y): 
        self.x, self.y = float(x), float(y) 
        self.speed = 140.0 
        self.anim = 0.0 
        self.clothing = (48, 82, 125) 
        self.carrying = None  # produce key or None 
 
    def update(self, dt, keys, obstacles, bounds, locked): 
        self.anim += dt 
        if locked: 
            return 
        dx = dy = 0 
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: 
            dx = -1 
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: 
            dx = 1 
        if keys[pygame.K_UP] or keys[pygame.K_w]: 
            dy = -1 
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: 
            dy = 1 
        if not dx and not dy: 
            return 
        length = math.hypot(dx, dy) or 1 
        nx = self.x + dx / length * self.speed * dt 
        ny = self.y + dy / length * self.speed * dt 
        test = pygame.Rect(nx - 9, ny - 7, 18, 16) 
        if bounds.collidepoint(nx, ny) and not any(r.colliderect(test) for r in obstacles): 
            self.x, self.y = nx, ny 
 
    def draw(self, surf, cam, moving): 
        sx, sy = cam.world_to_screen(self.x, self.y) 
        _draw_person(surf, sx, sy, self.clothing, False, self.anim, moving, 
                     name=None, sprite_name=PLAYER_SPRITE) 
        # carried product icon in front of player 
        if self.carrying and self.carrying in PRODUCE: 
            draw_product_icon(surf, self.carrying, sx + 16, sy - 10) 
            text(surf, PRODUCE[self.carrying]["name"][:8], (sx + 16, sy - 28), (255, 255, 255), 11, center=True) 
 
# ============================================================================= 
# TOWN 
# ============================================================================= 
# ============================================================================= 
# MAIN SCENE 
# ============================================================================= 
class MarketplaceScene: 
    def __init__(self, screen_w, screen_h, game_state, truck_cargo=None, inventory=None, truck_texture=None): 
        self.sw, self.sh = screen_w, screen_h 
        self.gs = game_state 
 
        src = truck_cargo if truck_cargo is not None else inventory 
        raw = src if isinstance(src, dict) else (getattr(src, "items", {}) if src else {}) 
        self.inv = Inventory(raw) 
        if hasattr(game_state, "truck_cargo"): 
            game_state.truck_cargo = dict(self.inv.items) 
 
        self.cam = Camera(screen_w, screen_h, MAP_W, MAP_H) 
        self.time = 0.0 
 
        self.buildings = []  # NO houses 
        self.flags = []  # NO prayer flags in market or park 
 
        self.stalls = [MarketStall(*s) for s in STALL_LAYOUT] 
        self.player_stall = next((s for s in self.stalls if s.is_player), self.stalls[-1]) 
 
        # Dedicated truck bay: matches the visible UNLOAD / PICK UP zone 
        # drawn at world x=60..340, y=610..710. 
        self.truck = DeliveryTruck(60, 598, texture=truck_texture) 
 
        # --- PARK: open lawn + clear paths + beds ONLY in grass (never on sidewalks) --- 
        # Layout idea: 
        #   ======== MAIN PATH (y≈790) ======== 
        #      grass gap 
        #   [bed]  [bed]  [bed]  [bed]     ← upper gardens in grass 
        #      grass 
        #   left branch          right branch 
        #      grass 
        #   [bed]     [bed]     [bed]      ← lower gardens 
        #   ======== lower path ======== 
        # ========================= PARK / GARDEN ========================= 
        # Clean, readable paths: a main promenade, a central axis to the fountain, 
        # and two curved side loops. No path cuts through a flower bed. 
        # Organic garden layout: paths branch like a real park, not a grid. 
        # PARK: clean, intentional layout. Paths are mostly straight with gentle 
        # turns, so they feel designed rather than wiggly or rectangular. 
        # Clean park layout: one straight promenade, one straight central axis, 
        # and two broad symmetrical side curves.  The curves are intentional 
        # landscape bends, not a sequence of little zig-zags. 
        self.park_paths = [ 
            ParkPath([(70,790),(2330,790)], 44), 
            ParkPath([(1200,790),(1200,1165)], 42), 
            ParkPath([(500,790),(450,875),(470,980),(590,1085)], 38), 
            ParkPath([(1900,790),(1950,875),(1930,980),(1810,1085)], 38), 
            ParkPath([(590,1085),(820,1120),(1200,1135),(1580,1120),(1810,1085)], 40), 
        ] 
 
        # Mini gardens live in clear grass pockets. None overlap the main promenade 
        # or the branching paths, and all beds keep the same size/proportions. 
        bw, bh = 170, 92 
        self.flower_beds = [ 
            FlowerBed(180,900,bw,bh,[(238,92,120),(255,198,72),(255,235,120),(190,105,220)]), 
            FlowerBed(680,900,bw,bh,[(105,165,225),(255,165,185),(255,198,72),(238,92,120)]), 
            FlowerBed(1720,900,bw,bh,[(238,92,120),(255,165,185),(255,198,72),(105,165,225)]), 
            FlowerBed(2220,900,bw,bh,[(190,105,220),(255,198,72),(255,235,120),(238,92,120)]), 
            FlowerBed(250,1080,bw,bh,[(255,198,72),(245,125,70),(190,105,220),(255,235,120)]), 
            FlowerBed(700,1210,bw,bh,[(255,165,185),(105,165,225),(255,198,72),(238,92,120)]), 
            FlowerBed(1700,1210,bw,bh,[(238,92,120),(190,105,220),(255,235,120),(255,165,185)]), 
            FlowerBed(2150,1080,bw,bh,[(105,165,225),(238,92,120),(255,165,185),(255,198,72)]), 
        ] 
 
        self.fountain_garden = FountainGarden(MAP_W // 2, 1010) 
 
        # Benches sit on open grass beside paths — never on a flower bed or path. 
        self.benches = [ 
            Bench(340,850), Bench(850,850), Bench(1550,850), Bench(2060,850), 
            Bench(360,1180), Bench(2040,1180), 
        ] 
        self.lamps = [ 
            Lamp(145,785), Lamp(500,785), Lamp(900,800), Lamp(1500,795), Lamp(1910,790), 
            Lamp(1035,1135), Lamp(1370,1135), 
        ] 
        self.trees = [ 
            Tree(110,875,1.0), Tree(135,1090,.88), Tree(175,1260,.78), 
            Tree(2090,875,1.0), Tree(2065,1090,.88), Tree(2025,1260,.78), 
            Tree(520,1245,.72), Tree(850,1285,.66), Tree(1550,1285,.66), Tree(1880,1245,.72), 
        ] 
 
        self.obstacles = [s.collision for s in self.stalls] 
        self.obstacles.append(self.truck.collision) 
        self.obstacles.extend([fb.rect for fb in self.flower_beds]) 
        self.obstacles.extend([b.rect for b in self.benches]) 
        self.obstacles.append(self.fountain_garden.fountain_collision) 
        self.bounds = pygame.Rect(20, 280, MAP_W - 40, MAP_H - 320) 
 
        # Start between the dedicated truck bay and My Stall. 
        self.player = Player(390, 680) 
 
        self.npcs: List[MarketNPC] = [] 
        self.spawn_t = 2.95 
        self.next_buyer = 0 
        # patrol: market plaza + park paths 
        self.patrol = [ 
            (520, 650), (800, 650), (1100, 650), (1450, 650), (1780, 650), 
            (500, 790), (900, 790), (1200, 790), (1500, 790), (1900, 790), 
            (760, 1030), (1200, 930), (1640, 1030), (900, 1180), (1500, 1180), 
        ] 
 
        self.dialogue = Dialogue() 
        self.seller = Seller(self.inv, game_state) 
        self.goals = Goals(self.inv) 
        self.notify = Notify() 
 
        self.phase = "arrive" 
        self.timer = 0.0 
        self.near = None 
 
        random.seed(7) 
        self.street_spots = [(random.randint(0, MAP_W), random.randint(500, 900), 
                              random.randint(-8, 8), random.randint(2, 5)) for _ in range(220)] 
        random.seed() 
 
        if not hasattr(game_state, "marketplace_objectives"): 
            game_state.marketplace_objectives = {} 
        game_state.marketplace_objectives["goals"] = [ 
            {"type": g.gtype, "item": g.item, "need": g.need, "have": g.have, "done": g.done} 
            for g in self.goals.list 
        ] 
 
        load_character_images() 
        load_product_images() 
        if not CHARACTER_IMAGES: 
            print("[characters] WARNING: no PNG sprites loaded; fallback characters will be used.") 
        print("=== MARKET 14-STALL LAYOUT READY ===") 
        print("Player stall:", self.player_stall.label, "at", self.player_stall.x, self.player_stall.y) 
 
    def start(self): 
        pass 
 
    def _stall_visit_point(self, stall):
        """Return a safe customer position directly in front of a stall."""
        return (stall.x + stall.w * 0.5, stall.y + stall.h + 30)

    def _make_customer_route(self, i):
        """Build a real shopping route: entrance -> player stall -> vendor stalls -> park -> exit.

        The old routes only pointed customers at random open ground, so they
        never actually visited a stall.  Every new customer now has concrete
        stall-front waypoints.
        """
        player_point = self._stall_visit_point(self.player_stall)
        vendor_stalls = [s for s in self.stalls if not s.is_player]
        # Rotate the vendor list so different customers visit different shops first.
        rotated = vendor_stalls[i % len(vendor_stalls):] + vendor_stalls[:i % len(vendor_stalls)]
        chosen = rotated[:2] if len(rotated) >= 2 else rotated
        entry = [(90, 665), (500, 665), (1050, 665), (1550, 665), (2250, 665)][i % 5]
        park_stop = self.patrol[(i * 3) % len(self.patrol)]
        route = [entry, player_point]
        route.extend(self._stall_visit_point(s) for s in chosen)
        route.extend([park_stop, (MAP_W + 50, 665)])
        return route

    def _spawn_initial_buyers(self): 
        """Put several buyers into the market immediately and send them to real stalls.""" 
        self.npcs.clear() 
        self.spawn_t = 0.0 
        for i in range(3): 
            tmpl = BUYERS[(self.next_buyer + i) % len(BUYERS)] 
            self.next_buyer += 1 
            route = self._make_customer_route(i)
            self.npcs.append(MarketNPC(tmpl, route[0], route[1:])) 
 
    def _near(self): 
        """Closest interactable: truck, stall front, or customer.""" 
        best, found = 90, None 
        # truck / unload zone 
        tx, ty = self.truck.park_x + 100, self.truck.park_y + 45 
        d = math.hypot(tx - self.player.x, ty - self.player.y) 
        if d < best: 
            best, found = d, ("truck", None) 
        # stalls — interact at FRONT of counter (not behind) 
        for s in self.stalls: 
            front_x = s.x + s.w // 2 
            front_y = s.y + s.h + 10 
            d = math.hypot(front_x - self.player.x, front_y - self.player.y) 
            if d < best: 
                best, found = d, ("stall", s) 
        # customers 
        for n in self.npcs: 
            if n.state in (NPCState.IDLE, NPCState.BROWSE, NPCState.WALK): 
                d = math.hypot(n.x - self.player.x, n.y - self.player.y) 
                if d < best: 
                    best, found = d, ("npc", n) 
        return found 
 
    def _open_stall(self, s): 
        if s.is_player: 
            # player stall: place carried item OR manage display 
            if self.player.carrying: 
                key = self.player.carrying 
                opts = [ 
                    DOpt(f"Place 1 {PRODUCE[key]['name']} on stall", "place1", key), 
                    DOpt("Keep carrying", "leave", None), 
                ] 
                self.dialogue.open("My Stall", f"Place {PRODUCE[key]['name']} on your stall?", opts, s) 
            else: 
                lines = [] 
                if s.display: 
                    for k, q in s.display.items(): 
                        lines.append(f"{PRODUCE[k]['name']}: {q}") 
                else: 
                    lines.append("Stall is empty. Carry goods from the truck.") 
                opts = [DOpt("OK", "leave", None)] 
                self.dialogue.open("My Stall", " | ".join(lines), opts, s) 
            return 
        # NPC vendor — unique greeting + optional sell 
        greetings = { 
            "veg": "Kuzuzangpo! Fresh vegetables from my garden.", 
            "fruit": "Kuzuzangpo! Sweet fruits today.", 
            "grain": "Kuzuzangpo! Best grains in the valley.", 
            "dairy": "Kuzuzangpo! Fresh milk and eggs.", 
        } 
        pkey = "veg" 
        for k, v in PRODUCE.items(): 
            if k in s.products: 
                pkey = v["stall"] 
                break 
        msg = greetings.get(pkey, "Kuzuzangpo! Welcome to my stall.") 
        opts = [] 
        for key in s.products: 
            info = PRODUCE[key] 
            opts.append(DOpt(f"Sell 1 {info['name']} (have {self.inv.qty(key)}) - Nu.{info['price']}", "sell1", key)) 
        opts.append(DOpt("Just looking — goodbye", "leave", None)) 
        self.dialogue.open(f"{s.owner_name} — {s.label}", msg, opts, s) 
 
    def _open_npc(self, n): 
        # A real interaction counts toward the Talk-to-customers goal once.
        if not getattr(n, "talked", False):
            n.talked = True
            self.goals.on_talk()

        # customer: prefer buying from player stall display 
        display_keys = [k for k, q in self.player_stall.display.items() if q > 0] 
        if display_keys: 
            key = random.choice(display_keys) 
            need = min(random.randint(*n.qty_range), self.player_stall.display.get(key, 1)) 
            total = need * PRODUCE[key]["price"] 
            self.dialogue.open(n.name, f"I'd like {need} {PRODUCE[key]['name']} from your stall. Nu.{total}?", 
                               [DOpt(f"Sell {need} (+Nu.{total})", "sell_display", (key, need)), 
                                DOpt("Not now", "leave", None)], n) 
            return 
        # fallback: sell from truck cargo inventory 
        avail = [k for k, v in self.inv.items.items() if v > 0] 
        if not avail: 
            self.dialogue.open(n.name, "Sold out today — stock your stall!", 
                               [DOpt("OK", "leave", None)], n) 
            return 
        key = random.choice(avail) 
        need = min(random.randint(*n.qty_range), self.inv.qty(key)) 
        total = need * PRODUCE[key]["price"] 
        self.dialogue.open(n.name, f"I'd like {need} {PRODUCE[key]['name']}. Nu.{total}?", 
                           [DOpt(f"Sell {need} (+Nu.{total})", "selln", (key, need)), 
                            DOpt("Not now", "leave", None)], n) 
 
    def _open_truck(self): 
        avail = [k for k, v in self.inv.items.items() if v > 0] 
        if self.player.carrying: 
            self.dialogue.open("Truck", f"You are carrying {PRODUCE[self.player.carrying]['name']}.", 
                               [DOpt("Put back", "drop", None), DOpt("Keep", "leave", None)], None) 
            return 
        if not avail: 
            self.dialogue.open("Truck", "No more cargo left.", 
                               [DOpt("OK", "leave", None)], None) 
            return 
        opts = [DOpt(f"Pick up 1 {PRODUCE[k]['name']} (x{self.inv.qty(k)})", "pickup", k) for k in avail[:4]] 
        opts.append(DOpt("Leave", "leave", None)) 
        self.dialogue.open("Unload Cargo", "Pick up goods to carry to your stall.", opts, None) 
 
    def _result(self, action, data, source): 
        if action == "leave": 
            self.dialogue.close() 
        elif action == "sell1": 
            ok, msg = self.seller.sell(data, 1) 
            self.notify.show(msg, c=(100, 230, 100) if ok else (230, 100, 100)) 
            if ok: 
                self.goals.on_sell(data, 1, PRODUCE[data]["price"]) 
            self.dialogue.close() 
        elif action == "selln": 
            key, qty = data 
            ok, msg = self.seller.sell(key, qty) 
            self.notify.show(msg, c=(100, 230, 100) if ok else (230, 100, 100)) 
            if ok: 
                self.goals.on_sell(key, qty, PRODUCE[key]["price"] * qty) 
                self.goals.on_talk() 
                if isinstance(source, MarketNPC): 
                    source.set_leave(MAP_W) 
            self.dialogue.close() 
        elif action == "sell_display": 
            key, qty = data 
            ok, msg = self.seller.sell_from_display(self.player_stall, key, qty) 
            self.notify.show(msg, c=(100, 230, 100) if ok else (230, 100, 100)) 
            if ok: 
                self.goals.on_sell(key, qty, PRODUCE[key]["price"] * qty) 
                self.goals.on_talk() 
                if isinstance(source, MarketNPC): 
                    source.set_leave(MAP_W) 
            self.dialogue.close() 
        elif action == "pickup": 
            if self.inv.has(data, 1): 
                self.inv.remove(data, 1) 
                self.player.carrying = data 
                self.notify.show(f"Carrying {PRODUCE[data]['name']}", c=(120, 200, 255)) 
            self.dialogue.close() 
        elif action == "place1": 
            key = data 
            if self.player.carrying == key: 
                self.player_stall.add_product(key, 1) 
                self.player.carrying = None 
                self.notify.show(f"Placed {PRODUCE[key]['name']} on your stall", c=(100, 230, 100)) 
            self.dialogue.close() 
        elif action == "drop": 
            if self.player.carrying: 
                self.inv.items[self.player.carrying] = self.inv.items.get(self.player.carrying, 0) + 1 
                self.notify.show("Put back in cargo", c=(200, 200, 120)) 
                self.player.carrying = None 
            self.dialogue.close() 
 
    def handle_event(self, event, dt=None): 
        if event.type != pygame.KEYDOWN: 
            return "running" 
        if self.phase in ("arrive", "unload"): 
            if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e): 
                if self.phase == "arrive": 
                    self.phase, self.timer = "unload", 0.0 
                    self.truck.snap() 
                else: 
                    self.phase, self.timer = "shop", 0.0 
                    self._spawn_initial_buyers() 
            return "running" 
        if self.phase == "summary": 
            if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE): 
                return "completed" 
            return "running" 
        if self.dialogue.active: 
            if event.key == pygame.K_ESCAPE: 
                self.dialogue.close() 
            elif pygame.K_1 <= event.key <= pygame.K_4: 
                r = self.dialogue.choose(event.key - pygame.K_1) 
                if r: 
                    self._result(*r) 
            return "running" 
        if event.key == pygame.K_ESCAPE: 
            self.phase = "summary" 
            return "running" 
        if event.key == pygame.K_e and self.near: 
            kind, obj = self.near 
            if kind == "truck": 
                self._open_truck() 
            elif kind == "stall": 
                self._open_stall(obj) 
            else: 
                self._open_npc(obj) 
        return "running" 
 
    def update(self, dt): 
        self.timer += dt 
        self.time += dt 
        self.notify.update(dt) 
        self.fountain_garden.update(dt) 
        for f in self.flags: 
            f.update(self.time) 
 
        if self.phase == "arrive": 
            if self.truck.update_arrive(dt) or self.timer > 3.0: 
                self.truck.snap() 
                self.phase, self.timer = "unload", 0.0 
            self.cam.follow(self.truck.x + 100, self.truck.y, dt) 
            return "running" 
        if self.phase == "unload": 
            if self.timer > 1.5: 
                self.phase, self.timer = "shop", 0.0 
            self.cam.follow(self.player.x, self.player.y, dt) 
            return "running" 
        if self.phase == "summary": 
            return "running" 
 
        # keep truck obstacle in sync with its current position 
        self.truck._refresh_collision() 
        self.obstacles = [s.collision for s in self.stalls] 
        self.obstacles.append(self.truck.collision) 
        self.obstacles.extend([fb.rect for fb in self.flower_beds]) 
        self.obstacles.extend([b.rect for b in self.benches]) 
        self.obstacles.append(self.fountain_garden.fountain_collision) 
 
        locked = self.dialogue.active 
        keys = pygame.key.get_pressed() 
        self.player.update(dt, keys, self.obstacles, self.bounds, locked) 
        self.cam.follow(self.player.x, self.player.y, dt) 
        self.near = self._near() 
 
        self.spawn_t += dt 
        if len(self.npcs) < 5 and self.next_buyer < len(BUYERS) + 8 and self.spawn_t > 4.0: 
            self.spawn_t = 0.0 
            i = self.next_buyer
            tmpl = BUYERS[i % len(BUYERS)] 
            self.next_buyer += 1 
            route = self._make_customer_route(i)
            self.npcs.append(MarketNPC(tmpl, route[0], route[1:])) 
 
        for n in self.npcs: 
            n.update(dt, self.obstacles, self.bounds) 
        self.npcs = [n for n in self.npcs if n.state != NPCState.GONE] 
        for s in self.stalls: 
            s.update(dt) 
        return "running" 
 
    def _draw_sky_mountains(self, surf): 
        # Soft daytime sky gradient. 
        for i in range(220): 
            t=i/220 
            r=int(150+(225-150)*t); g=int(190+(238-190)*t); b=int(218+(248-218)*t) 
            pygame.draw.line(surf,(r,g,b),(0,i),(self.sw,i)) 
 
        # Distant mountain layers. 
        far=[(0,175),(140,118),(280,155),(430,92),(590,145),(760,105), 
             (930,145),(1100,92),(1270,138),(1450,100),(self.sw,145), 
             (self.sw,220),(0,220)] 
        pygame.draw.polygon(surf,(122,151,139),far) 
        near=[(0,205),(170,155),(340,185),(520,130),(690,178),(850,135), 
              (1030,180),(1190,125),(1370,170),(self.sw,140),(self.sw,235),(0,235)] 
        pygame.draw.polygon(surf,(94,132,103),near) 
 
        # Snow/light caps on a few distant peaks. 
        for pts in [ 
            [(410,101),(430,92),(450,105),(437,101),(428,108)], 
            [(1170,135),(1190,125),(1210,138),(1195,134),(1187,141)], 
        ]: 
            pygame.draw.polygon(surf,(232,239,225),pts) 
 
        # Warm sun with subtle halo. 
        pygame.draw.circle(surf,(255,226,122),(self.sw-150,82),34) 
        pygame.draw.circle(surf,(255,236,157),(self.sw-150,82),25) 
        pygame.draw.circle(surf,(255,244,184),(self.sw-150,82),17) 
 
        # Small soft clouds. 
        def cloud(x,y,s=1.0): 
            c=(246,249,244) 
            pygame.draw.ellipse(surf,c,(int(x-38*s),int(y),int(76*s),int(22*s))) 
            pygame.draw.circle(surf,c,(int(x-20*s),int(y-7*s)),int(17*s)) 
            pygame.draw.circle(surf,c,(int(x+2*s),int(y-12*s)),int(22*s)) 
            pygame.draw.circle(surf,c,(int(x+24*s),int(y-5*s)),int(16*s)) 
        cloud(210,75,.9); cloud(690,48,1.15); cloud(1120,92,.8) 
 
        # Crows are drawn here BEFORE stalls, so they appear behind the market. 
        self._draw_crows(surf) 
 
    def _draw_crows(self, surf): 
        t=self.time 
        for i,(wx,wy,sc) in enumerate([(340,345,1.0),(700,350,.8),(1080,330,.9), 
                                       (1460,350,.75),(1810,340,1.0)]): 
            sx,sy=self.cam.world_to_screen(wx,wy) 
            flap=math.sin(t*5+i)*3 
            pygame.draw.arc(surf,(48,50,42), 
                            (int(sx-9*sc),int(sy-3*sc),int(18*sc),int(10*sc)), 
                            math.radians(200),math.radians(340),2) 
            pygame.draw.arc(surf,(48,50,42), 
                            (int(sx-2*sc),int(sy-3*sc),int(18*sc),int(10*sc)), 
                            math.radians(200),math.radians(340),2) 
            pygame.draw.circle(surf,(42,43,37),(int(sx+4*sc),int(sy+flap*.25)),max(2,int(3*sc))) 
            pygame.draw.polygon(surf,(42,43,37),[ 
                (int(sx+7*sc),int(sy+flap*.25)), 
                (int(sx+12*sc),int(sy+flap*.25+1)), 
                (int(sx+7*sc),int(sy+flap*.25+2))]) 
 
    def _draw_ground(self, surf): 
        # Upper market ground starts BELOW the mountain horizon.
        # The old value (100) painted over the lower part of the sky and all
        # distant scenery, leaving a giant flat brown block behind the stalls.
        ground_horizon = 235
        surf.fill((168, 148, 115), (0, ground_horizon, self.sw, self.sh - ground_horizon)) 
        # Lower park grass 
        grass_top = 720 - self.cam.y 
        if grass_top < self.sh: 
            y0 = max(0, int(grass_top)) 
            pygame.draw.rect(surf, (95, 145, 75), (0, y0, self.sw, self.sh - y0)) 
            # soft blend strip 
            for i in range(24): 
                t = i / 24 
                col = ( 
                    int(168 + (95 - 168) * t), 
                    int(148 + (145 - 148) * t), 
                    int(115 + (75 - 115) * t), 
                ) 
                yy = y0 - 24 + i 
                if 0 <= yy < self.sh: 
                    pygame.draw.line(surf, col, (0, yy), (self.sw, yy)) 
        # market plaza strip 
        plaza_top = 520 - self.cam.y 
        plaza_bot = 700 - self.cam.y 
        if plaza_bot > 0 and plaza_top < self.sh: 
            y0 = max(0, int(plaza_top)) 
            y1 = min(self.sh, int(plaza_bot)) 
            pygame.draw.rect(surf, (186, 168, 138), (0, y0, self.sw, y1 - y0)) 
        for x, y, c, r in self.street_spots: 
            sx, sy = self.cam.world_to_screen(x, y) 
            if 0 <= sx < self.sw and 0 <= sy < self.sh: 
                pygame.draw.circle(surf, (max(0, 150 + c), max(0, 132 + c), max(0, 100 + c)), 
                                   (int(sx), int(sy)), r) 
 
    def _draw_unload_zone(self, surf): 
        zx, zy = self.cam.world_to_screen(60, 610) 
        if -120 < zx < self.sw: 
            pygame.draw.rect(surf, (120, 105, 80), (zx, zy, 280, 100), 2) 
            pygame.draw.rect(surf, (145, 125, 92), (zx + 4, zy + 28, 272, 64), 1) 
            text(surf, "UNLOAD / PICK UP", (zx + 140, zy + 12), (90, 75, 55), 13, center=True) 
 
    def _draw_hud(self, surf): 
        panel_h = 18 + 18 * len(self.goals.list) 
        s = pygame.Surface((250, panel_h + 8), pygame.SRCALPHA) 
        s.fill((40, 28, 16, 200)) 
        surf.blit(s, (6, 6)) 
        pygame.draw.rect(surf, (110, 85, 25), (6, 6, 250, panel_h + 8), 2, border_radius=6) 
        text(surf, "Market Goals", (14, 10), (255, 200, 50), 14) 
        y = 28 
        for g in self.goals.list: 
            col = (80, 200, 80) if g.done else (220, 210, 180) 
            text(surf, g.label(), (14, y), col, 12) 
            y += 17 
        pygame.draw.rect(surf, (40, 28, 16), (self.sw - 110, 6, 100, 26), border_radius=5) 
        pygame.draw.rect(surf, (110, 85, 25), (self.sw - 110, 6, 100, 26), 2, border_radius=5) 
        text(surf, f"Nu. {getattr(self.gs, 'money', 0)}", (self.sw - 60, 19), (255, 200, 50), 14, center=True) 
        text(surf, "[ESC] End", (self.sw - 100, 38), (200, 200, 200), 12) 
        if self.player.carrying: 
            text(surf, f"Carrying: {PRODUCE[self.player.carrying]['name']}", 
                 (self.sw // 2, 28), (180, 230, 255), 14, center=True) 
        if self.near and not self.dialogue.active: 
            kind, obj = self.near 
            if kind == "truck": 
                hint = "[E] Pick up cargo" if not self.player.carrying else "[E] Truck" 
            elif kind == "stall": 
                if obj.is_player: 
                    hint = "[E] Place product" if self.player.carrying else "[E] My Stall" 
                else: 
                    hint = f"[E] Talk to {obj.owner_name}" 
            else: 
                hint = f"[E] Talk to {obj.name}" 
            text(surf, hint, (self.sw // 2, self.sh - 36), (255, 255, 255), 15, center=True) 
        self.notify.draw(surf, self.sw) 
 
    def _draw_summary(self, surf): 
        surf.fill((16, 12, 22)) 
        text(surf, "MARKET DAY COMPLETE!", (self.sw // 2, 70), (255, 200, 50), 28, center=True) 
        panel = pygame.Rect(self.sw // 2 - 240, 120, 480, 300) 
        pygame.draw.rect(surf, (40, 30, 45), panel, border_radius=10) 
        pygame.draw.rect(surf, (255, 200, 50), panel, 3, border_radius=10) 
        lines = [ 
            f"Earned: Nu. {self.seller.earned}", 
            f"Total money: Nu. {getattr(self.gs, 'money', 0)}", 
            f"Goals: {self.goals.done_count()}/{len(self.goals.list)}", 
            "", "Sold:", 
        ] 
        if self.seller.sold: 
            for k, q in self.seller.sold.items(): 
                lines.append(f"  {PRODUCE[k]['name']}: {q}") 
        else: 
            lines.append("  (nothing)") 
        y = 140 
        for line in lines: 
            text(surf, line, (panel.x + 24, y), (220, 215, 225), 15) 
            y += 24 
        text(surf, "Press ENTER to return to the farm", 
             (self.sw // 2, panel.bottom + 20), (200, 200, 200), 14, center=True) 
 
    def draw(self, surf): 
        if self.phase == "summary": 
            self._draw_summary(surf) 
            return 
 
        self._draw_sky_mountains(surf) 
        self._draw_ground(surf) 
        self._draw_unload_zone(surf) 
 
        # no houses/buildings 
        for f in self.flags: 
            f.draw(surf, self.cam) 
 
        # park paths (under everything else in park) 
        for p in getattr(self, 'park_paths', []): 
            p.draw(surf, self.cam) 
 
        # centerpiece garden + fountain 
        self.fountain_garden.draw(surf, self.cam, self.time) 
 
        # flower beds 
        for fb in getattr(self, 'flower_beds', []): 
            fb.draw(surf, self.cam) 
 
        for t in self.trees: 
            t.draw(surf, self.cam, self.time) 
 
        for b in getattr(self, 'benches', []): 
            b.draw(surf, self.cam) 
        for lp in getattr(self, 'lamps', []): 
            lp.draw(surf, self.cam) 
 
        # market stalls 
        for s in self.stalls: 
            s.draw(surf, self.cam, self.inv.items) 
 
        self.truck.draw(surf, self.cam) 
 
        # Y-sort characters so lower on screen draws in front 
        draw_list = [(n.y, "npc", n) for n in self.npcs] 
        if self.phase == "shop": 
            draw_list.append((self.player.y, "player", self.player)) 
        draw_list.sort(key=lambda t: t[0]) 
        keys = pygame.key.get_pressed() if self.phase == "shop" else None 
        for _, kind, obj in draw_list: 
            if kind == "npc": 
                obj.draw(surf, self.cam) 
            else: 
                moving = any(keys[k] for k in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, 
                                                pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)) 
                moving = moving and not self.dialogue.active 
                obj.draw(surf, self.cam, moving) 
 
        if self.phase == "arrive": 
            text(surf, "Arriving in town...", (self.sw // 2, 40), (255, 255, 255), 22, center=True) 
            text(surf, "Press ENTER", (self.sw // 2, self.sh - 30), (200, 200, 200), 13, center=True) 
        elif self.phase == "unload": 
            text(surf, "Unloading cargo...", (self.sw // 2, 40), (255, 255, 255), 20, center=True) 
            text(surf, "Press ENTER to explore", (self.sw // 2, self.sh - 30), (200, 200, 200), 13, center=True) 
        else: 
            self._draw_hud(surf) 
            self.dialogue.draw(surf, self.sw, self.sh) 
 
        if DEBUG: 
            text(surf, f"player ({int(self.player.x)},{int(self.player.y)}) carry={self.player.carrying}", 
                 (8, self.sh - 18), (255, 255, 0), 12)
