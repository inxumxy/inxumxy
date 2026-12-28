"""Aurora Runner — pixel-art 2D anime auto-battler for the GitHub profile banner.

Renders a seamless 12 s loop as animated GIF (960x300 final, drawn at 480x150 logical, 2x nearest).

Modes:
  python game.py still  <t> <out.png>      # single frame (960x300)
  python game.py big    <t> <out.png>      # single frame upscaled 2x more (1920x600) for inspection
  python game.py sheet  <out.png>          # contact sheet of 8 timestamps
  python game.py gif    <out.gif>          # full animated GIF
"""
import math
import os
import sys
import random
from PIL import Image

# ------------------------------------------------------------------ palette
PAL = {
    ".": None,
    "H": (240, 244, 255), "h": (190, 202, 246), "d": (134, 148, 214), "D": (88, 100, 170),
    "s": (255, 226, 205), "S": (232, 176, 150),
    "e": (255, 54, 92), "w": (255, 255, 255),
    "b": (24, 28, 56), "B": (52, 62, 124), "o": (255, 209, 102),
    "r": (41, 216, 242), "R": (13, 143, 179),
    "k": (247, 251, 255), "K": (169, 192, 234),
    "t": (59, 44, 92),
    "p": (14, 16, 34), "P": (56, 68, 128),
    "g": (120, 230, 255), "G": (60, 140, 190),
    "m": (160, 170, 200), "M": (90, 100, 140),
    "c": (24, 30, 64), "C": (58, 68, 128),
    "E": (255, 70, 90), "F": (255, 150, 80),
}

LOGW, LOGH = 480, 150
GY = 124  # ground top y
FPS = 20
LOOP = 12.0
NFRAMES = int(FPS * LOOP)  # 240


def check(rows, name=""):
    w = len(rows[0])
    for i, r in enumerate(rows):
        if len(r) != w:
            raise SystemExit(f"{name}: row {i} width {len(r)} != {w}: {r!r}")
    return rows


def blank(w=LOGW, h=LOGH):
    return [[None] * w for _ in range(h)]


def put_color(grid, rows, ox, oy, palette, scale=1):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            col = palette.get(ch)
            if col is None:
                continue
            for sy in range(scale):
                for sx in range(scale):
                    px, py = ox + x * scale + sx, oy + y * scale + sy
                    if 0 <= px < len(grid[0]) and 0 <= py < len(grid):
                        grid[py][px] = col


def px(grid, x, y, col):
    if 0 <= x < LOGW and 0 <= y < LOGH:
        grid[y][x] = col


def rect(grid, x, y, w, h, col):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(LOGW, x + w), min(LOGH, y + h)
    for yy in range(y0, y1):
        row = grid[yy]
        for xx in range(x0, x1):
            row[xx] = col


def mix(c1, c2, a):
    return (int(round(c1[0] + (c2[0] - c1[0]) * a)),
            int(round(c1[1] + (c2[1] - c1[1]) * a)),
            int(round(c1[2] + (c2[2] - c1[2]) * a)))


def line(grid, x0, y0, x1, y1, c_main, c_shade=None):
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        t = i / max(1, n)
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        for dx in (0, 1):
            for dy in (0, 1):
                cx, cy = x + dx, y + dy
                if 0 <= cx < LOGW and 0 <= cy < LOGH:
                    grid[cy][cx] = c_shade if (dx == 1 and dy == 1 and c_shade) else c_main


# ------------------------------------------------------------------ pixel font (3x5)
GLYPHS = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    "A": ["111", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["111", "100", "100", "100", "111"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "111", "100", "111"],
    "F": ["111", "100", "111", "100", "100"],
    "G": ["111", "100", "101", "101", "111"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["111", "010", "010", "010", "110"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["110", "101", "101", "101", "101"],
    "O": ["111", "101", "101", "101", "111"],
    "P": ["111", "101", "111", "100", "100"],
    "R": ["111", "101", "111", "110", "101"],
    "S": ["111", "100", "111", "001", "111"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "-": ["000", "000", "111", "000", "000"],
    "!": ["010", "010", "010", "000", "010"],
    ":": ["000", "010", "000", "010", "000"],
    " ": ["000", "000", "000", "000", "000"],
}


def text_w(s, scale=1, spacing=1):
    return (len(s) * (3 + spacing) - spacing) * scale


def draw_text(grid, x, y, s, col, scale=1, spacing=1, shadow=None, anchor="left"):
    if anchor == "right":
        x = x - text_w(s, scale, spacing)
    elif anchor == "center":
        x = x - text_w(s, scale, spacing) // 2
    cx = x
    for ch in s.upper():
        g = GLYPHS.get(ch, GLYPHS[" "])
        for ry, row in enumerate(g):
            for rx, b in enumerate(row):
                if b == "1":
                    if shadow:
                        for dy in range(scale):
                            for dx in range(scale):
                                px(grid, cx + rx * scale + dx + scale, y + ry * scale + dy + scale, shadow)
        cx += (3 + spacing) * scale
    cx = x
    for ch in s.upper():
        g = GLYPHS.get(ch, GLYPHS[" "])
        for ry, row in enumerate(g):
            for rx, b in enumerate(row):
                if b == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            px(grid, cx + rx * scale + dx, y + ry * scale + dy, col)
        cx += (3 + spacing) * scale


# ------------------------------------------------------------------ hero parts
HEAD = check([
    "..HHHHHHHHH..",
    ".HHHHHHHHHHH.",
    "HHHHHHHHHHHHH",
    "HHHHHHHHHHHHH",
    "HHHHHHHHHHHHH",
    "HHhhHHHHHhhHH",
    "HhHHsssHsssHh",
    "Hsssssssssssh",
    "Hsssesssesssh",
    "HsssesssesssH",
    "HsssssssssssH",
    ".HsssssssssH.",
    "..HsssssssH..",
], "HEAD")

BACK_HAIR = check([
    "....HHHHHHH..",
    "..HHHHHHHHHH.",
    ".HHHHHHHHHHHH",
    "HHhHHHHHHHHHH",
    "hhhHHHHHHHHHh",
    "dhhHHHHHHHHHh",
    "ddhHHHHHHHHh.",
    ".ddhHHHHHHHh.",
    ".ddhHHHHHHHh.",
    "..ddhHHHHHHh.",
    "..ddhHHHHHHh.",
    "..ddhhHHHHhh.",
    "...ddhHHHHhh.",
    "...ddhHHHHh..",
    "...dddhHHHh..",
    "....ddhHHHh..",
    "....dddhHHh..",
    ".....ddhHHh..",
    ".....dddhHh..",
    "......ddhHh..",
    "......ddhh...",
    ".......ddh...",
    ".......dd....",
    "........d....",
], "BACK_HAIR")

PONYTAIL = check([
    "HHHh.....",
    "HHHhh....",
    ".HHHhh...",
    ".HHHhh...",
    "..HHhh...",
    "..HHhhh..",
    "...HHhh..",
    "...HHhh..",
    "....HHhh.",
    "....HHhh.",
    ".....HHh.",
    ".....HHh.",
    "......HHh",
    "......hh.",
    ".......hh",
    ".......h.",
], "PONYTAIL")

SCARF = check([
    "..rrrrrrrrr..",
    ".rRrrrrrrrrr.",
    "rrRrrrrrrrRR.",
    "rRrrrrrRRRR..",
    "rRrrrR.......",
    "RrRR.........",
], "SCARF")

SCARF_TAIL = check([
    "..rrrr......",
    ".rRrrrrr....",
    "rrRrrrrrr...",
    "rRrrrrrRrr..",
    "rRrr..rRrrr.",
    "RR.....RRrr.",
    "........RR..",
], "SCARF_TAIL")

TORSO = check([
    ".bBBBBBBB..",
    "bBBbbbbBBb.",
    "bBbbbbbbBb.",
    "bBbgggbBbb.",
    "bBbbbbbbb..",
    ".bbbbob....",
    ".bBBbbbb...",
    ".bbbbbb....",
    "..bbbbb....",
    "..bbbb.....",
    "..bbb......",
], "TORSO")

SKIRT = check([
    ".bbbbbbbbbb..",
    ".bBbbbbbBbb..",
    "bbbBbbbbbbBb.",
    "bBbbbbBbbbbb.",
    "bBbbbBbbbBb..",
], "SKIRT")

LEG_FWD = ["..sss", "..sss", "..PPP", "..ppP", "...pp", "...pp", "...pp", "...pp", "...pp", "..ppp"]
LEG_BACK = [".sss.", ".ss..", ".PP..", ".pp..", ".pp..", "ppP..", "ppP..", "ppP..", "ppP..", "pppP."]
LEG_MID_F = [".sss.", ".sss.", ".PPP.", ".ppP.", ".ppP.", ".ppP.", ".ppP.", ".ppP.", ".ppP.", ".pppP"]
LEG_MID_B = [".sss.", ".ss..", ".PP..", ".pp..", ".pp..", ".pp..", ".pp..", ".pp..", ".pp..", ".ppp."]

LEG_FRAMES = [
    (LEG_FWD, 14, LEG_BACK, 12, 0),
    (LEG_MID_F, 15, LEG_MID_B, 11, -1),
    (LEG_BACK, 15, LEG_FWD, 9, 0),
    (LEG_MID_B, 14, LEG_MID_F, 12, -1),
]

ARM = check([
    ".bB..",
    "bBB..",
    ".bB..",
    "..bB.",
    "..sss",
    "..ss.",
], "ARM")


def draw_hero(grid, ox, oy, frame=0, attack_lunge=0):
    """ox,oy: sprite origin (top-left of 48x44 box). feet bottom at oy+42."""
    front, fx, back, bx, dy = LEG_FRAMES[frame % 4]
    oy2 = oy + dy
    # hair flutter: ponytail shifts with run frame
    fl = [0, 1, 0, -1][frame % 4]
    put_color(grid, PONYTAIL, ox + 1 + (1 if fl > 0 else 0), oy2 + 7 + (1 if fl < 0 else 0), PAL)
    put_color(grid, BACK_HAIR, ox + 6, oy2 + 1, PAL)
    put_color(grid, back, ox + bx, oy + 33, PAL)
    put_color(grid, front, ox + fx, oy + 33, PAL)
    put_color(grid, SKIRT, ox + 9, oy2 + 27, PAL)
    put_color(grid, TORSO, ox + 10, oy2 + 17, PAL)
    put_color(grid, SCARF, ox + 9, oy2 + 13, PAL)
    put_color(grid, SCARF_TAIL, ox + 3 + (1 if fl > 0 else 0), oy2 + 16, PAL)
    put_color(grid, HEAD, ox + 9, oy2 + 3, PAL)
    # katana: ready diagonal
    line(grid, ox + 23, oy2 + 23, ox + 42, oy2 + 9, PAL["k"], PAL["K"])
    for i in range(4):
        pxx, pyy = ox + 22 - i, oy2 + 24 + i
        if 0 <= pyy < LOGH and 0 <= pxx < LOGW:
            grid[pyy][pxx] = PAL["t"]
    put_color(grid, ARM, ox + 17, oy2 + 20, PAL)
    # bright edge on blade when attacking
    if attack_lunge > 0:
        line(grid, ox + 23, oy2 + 23, ox + 42, oy2 + 9, (200, 245, 255), (169, 220, 250))
        put_color(grid, ARM, ox + 17, oy2 + 20, PAL)


# ------------------------------------------------------------------ bot sprites
WALKER_A = check([
    "......mm......",
    "......mm......",
    "....CCCCCC....",
    "...CCCCCCCC...",
    "..CCCCCCCCCC..",
    "..CCcccEeccC..",
    "..CCcccccccC..",
    "..CCCCCCCCCC..",
    "...CCCCCCCC...",
    "..MMM...MMM...",
    ".MMMM...MMMM..",
], "WALKER_A")

WALKER_B = check([
    "......mm......",
    "......mm......",
    "....CCCCCC....",
    "...CCCCCCCC...",
    "..CCCCCCCCCC..",
    "..CCcccEeccC..",
    "..CCcccccccC..",
    "..CCCCCCCCCC..",
    "...CCCCCCCC...",
    "...MMM..MMM...",
    "..MMMM..MMMM..",
], "WALKER_B")

DRONE_A = check([
    "...gggggggggg...",
    "..g..........g..",
    ".......gg.......",
    "....CCCCCCCC....",
    "..CCCCCCCCCCCC..",
    ".CCcccEeeEcccCC.",
    "..CCCCCCCCCCCC..",
    "....cccccccc....",
    ".....c....c.....",
], "DRONE_A")

DRONE_B = check([
    "..g..........g..",
    "...gggggggggg...",
    ".......gg.......",
    "....CCCCCCCC....",
    "..CCCCCCCCCCCC..",
    ".CCcccEeeEcccCC.",
    "..CCCCCCCCCCCC..",
    "....cccccccc....",
    ".....c....c.....",
], "DRONE_B")

HEAVY_A = check([
    "......mmmmmmmm......",
    "....CCCCCCCCCCCC....",
    "...CCCCCCCCCCCCCC...",
    "..CCCCccccccccCCCC..",
    ".CCCCccccccccccCCCC.",
    ".CCCcccEeeeeecccCCC.",
    ".CCCccccccccccccCCC.",
    ".CCCCccccccccccCCCC.",
    "..CCCCCCCCCCCCCCCC..",
    "..CCCCCCCCCCCCCCCC..",
    "..CCCCC......CCCCC..",
    "..CCCC........CCCC..",
    "..CCCC........CCCC..",
    "..MMMM........MMMM..",
    "..MMMM........MMMM..",
    ".MMMMM........MMMMM.",
], "HEAVY_A")

HEAVY_B = check([
    "......mmmmmmmm......",
    "....CCCCCCCCCCCC....",
    "...CCCCCCCCCCCCCC...",
    "..CCCCccccccccCCCC..",
    ".CCCCccccccccccCCCC.",
    ".CCCcccEeeeeecccCCC.",
    ".CCCccccccccccccCCC.",
    ".CCCCccccccccccCCCC.",
    "..CCCCCCCCCCCCCCCC..",
    "..CCCCCCCCCCCCCCCC..",
    "..CCCCC......CCCCC..",
    "..CCCC........CCCC..",
    "..CCCC........CCCC..",
    "..MMMM........MMMM..",
    ".MMMMM........MMMMM.",
    ".MMMMM........MMMMM.",
], "HEAVY_B")

BOTS = {
    "walker": {"a": WALKER_A, "b": WALKER_B, "w": 28, "h": 22, "hp_w": 24, "scale": 2},
    "drone": {"a": DRONE_A, "b": DRONE_B, "w": 32, "h": 18, "hp_w": 22, "scale": 2},
    "heavy": {"a": HEAVY_A, "b": HEAVY_B, "w": 40, "h": 32, "hp_w": 34, "scale": 2},
}


def flash_rows(rows, col):
    out = []
    for r in rows:
        out.append("".join(col if ch not in "._" and ch != "." else ch for ch in r))
    return out


# ------------------------------------------------------------------ static background
SKY_STOPS = [(0, (4, 3, 15)), (28, (7, 8, 38)), (60, (12, 11, 50)), (92, (21, 13, 62)), (124, (36, 18, 76))]


def sky_row(y):
    for i in range(len(SKY_STOPS) - 1):
        y0, c0 = SKY_STOPS[i]
        y1, c1 = SKY_STOPS[i + 1]
        if y0 <= y <= y1:
            a = (y - y0) / (y1 - y0)
            return mix(c0, c1, a)
    return SKY_STOPS[-1][1]


def build_static_base():
    grid = blank()
    for y in range(GY):
        c = sky_row(y)
        grid[y] = [c] * LOGW
    for y in range(GY, LOGH):
        grid[y] = [(0, 0, 0)] * LOGW

    # --- ringed planet (static) ---
    cx, cy, R = 386, 36, 19
    phi = math.radians(-18)
    rx, ry = 33, 8

    def ring_pt(th):
        ex, ey = rx * math.cos(th), ry * math.sin(th)
        return (cx + ex * math.cos(phi) - ey * math.sin(phi), cy + ex * math.sin(phi) + ey * math.cos(phi))

    # back half of ring
    for i in range(160):
        th = 2 * math.pi * i / 160
        if math.sin(th) <= 0.05:
            x, y = ring_pt(th)
            px(grid, int(round(x)), int(round(y)), (124, 58, 237))
    # planet body
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            d2 = dx * dx + dy * dy
            if d2 > R * R:
                continue
            nx, ny = dx / R, dy / R
            lit = -(nx * 0.62 + ny * 0.72)
            if lit > 0.42:
                col = (222, 212, 255)
            elif lit > 0.08:
                col = (178, 160, 250)
            elif lit > -0.32:
                col = (132, 104, 226)
            else:
                col = (92, 66, 176)
            # subtle bands
            if (dy % 9) in (0, 1) and lit <= 0.42:
                col = mix(col, (40, 24, 90), 0.16)
            px(grid, cx + dx, cy + dy, col)
    # front half of ring (bright)
    for i in range(220):
        th = 2 * math.pi * i / 220
        if math.sin(th) > 0.05:
            x, y = ring_pt(th)
            col = (240, 171, 252) if (i // 5) % 2 == 0 else (192, 132, 252)
            px(grid, int(round(x)), int(round(y)), col)
            if i % 7 == 0:
                px(grid, int(round(x)), int(round(y)) + 1, (124, 58, 237))
    return grid


# ------------------------------------------------------------------ stars / aurora
_rng = random.Random(41)
STARS = []
for _ in range(84):
    STARS.append({
        "x": _rng.randint(2, LOGW - 3),
        "y": _rng.randint(2, 96),
        "c": _rng.choice([(255, 255, 255), (199, 210, 254), (165, 243, 252), (245, 208, 254)]),
        "ph": _rng.random() * math.tau,
        "k": _rng.choice([3, 4, 5, 6, 8]),
        "big": _rng.random() < 0.16,
    })

AURORA = [
    {"y0": 30, "amp": 5.0, "wl": 160, "ph": 0.0, "k": 1,
     "cols": [(12, 36, 70), (18, 66, 110), (36, 130, 170), (18, 66, 110), (12, 36, 70)], "alpha": 0.72},
    {"y0": 44, "amp": 6.5, "wl": 240, "ph": 1.9, "k": 1,
     "cols": [(28, 18, 72), (54, 30, 130), (104, 56, 205), (54, 30, 130), (28, 18, 72)], "alpha": 0.6},
    {"y0": 58, "amp": 5.5, "wl": 160, "ph": 3.4, "k": 1,
     "cols": [(46, 20, 80), (92, 30, 140), (178, 70, 190), (92, 30, 140), (46, 20, 80)], "alpha": 0.45},
]


def draw_stars(grid, t):
    for s in STARS:
        b = 0.5 + 0.5 * math.sin(math.tau * s["k"] * t / LOOP + s["ph"])
        if b < 0.22:
            continue
        col = s["c"] if b >= 0.6 else mix((10, 10, 40), s["c"], 0.45)
        if s["big"] and b >= 0.45:
            px(grid, s["x"], s["y"], col)
            px(grid, s["x"] + 1, s["y"], col)
            px(grid, s["x"], s["y"] + 1, col)
            px(grid, s["x"] + 1, s["y"] + 1, mix(col, (20, 20, 60), 0.4))
        else:
            px(grid, s["x"], s["y"], col)


def draw_aurora(grid, t):
    for rb in AURORA:
        shift = math.tau * rb["k"] * t / LOOP
        for x in range(0, LOGW):
            yc = rb["y0"] + rb["amp"] * math.sin(math.tau * x / rb["wl"] + rb["ph"] + shift) \
                 + 2.4 * math.sin(math.tau * x / (rb["wl"] * 0.37) + rb["ph"] * 2.3 - shift * 2)
            yi = int(round(yc))
            for kk in range(-2, 3):
                y = yi + kk
                if 0 <= y < GY:
                    base = grid[y][x]
                    grid[y][x] = mix(base, rb["cols"][kk + 2], rb["alpha"])


# ------------------------------------------------------------------ skylines
def build_far():
    r = random.Random(7)
    P = 90
    bs = []
    x = 0
    while x < P - 6:
        w = r.randint(8, 15)
        if x + w > P:
            w = P - x
        h = r.randint(18, 40)
        wins = []
        for wy in range(4, h - 2, 4):
            for wx in range(2, w - 2, 3):
                v = r.random()
                if v < 0.10:
                    wins.append((wx, wy, (64, 84, 150)))
                elif v < 0.13:
                    wins.append((wx, wy, (90, 190, 220)))
                elif v < 0.15:
                    wins.append((wx, wy, (190, 120, 220)))
        spire = r.random() < 0.3
        bs.append({"x": x, "w": w, "h": h, "wins": wins, "spire": spire})
        x += w + r.choice([0, 1, 2])
    return P, bs


def build_mid():
    r = random.Random(19)
    P = 132
    bs = []
    x = 0
    neon_cols = [(34, 211, 238), (244, 114, 182), (167, 139, 250), (255, 209, 102)]
    while x < P - 8:
        w = r.randint(13, 24)
        if x + w > P:
            w = P - x
        h = r.randint(34, 68)
        wins = []
        for wy in range(5, h - 3, 6):
            for wx in range(3, w - 3, 3):
                v = r.random()
                if v < 0.11:
                    wins.append((wx, wy, (92, 108, 190)))
                elif v < 0.14:
                    wins.append((wx, wy, (86, 197, 224)))
                elif v < 0.16:
                    wins.append((wx, wy, (214, 126, 230)))
        signs = []
        if r.random() < 0.55:
            sx = r.randint(2, max(3, w - 5))
            sy = r.randint(8, max(9, h - 22))
            sh = r.randint(7, 14)
            sc = r.choice(neon_cols)
            signs.append((sx, sy, 2, sh, sc))
        if r.random() < 0.4 and w > 16:
            sx = r.randint(2, w - 8)
            sy = r.randint(6, max(7, h - 18))
            sc = r.choice(neon_cols)
            signs.append((sx, sy, 5, 2, sc))
        antenna = r.random() < 0.35
        bs.append({"x": x, "w": w, "h": h, "wins": wins, "signs": signs, "antenna": antenna,
                   "aph": r.random() * math.tau})
        x += w + r.choice([0, 1, 2, 3])
    return P, bs


FAR_P, FAR_B = build_far()
MID_P, MID_B = build_mid()
FAR_SPEED = 15.0
MID_SPEED = 33.0
GROUND_SPEED = 55.0
LAMP_P = 132
LAMP_SPEED = GROUND_SPEED


def draw_far(grid, t):
    scroll = (FAR_SPEED * t) % FAR_P
    for rep in range(-1, 7):
        base = rep * FAR_P - scroll
        for b in FAR_B:
            x0 = int(round(base + b["x"]))
            if x0 > LOGW or x0 + b["w"] < 0:
                continue
            rect(grid, x0, GY - b["h"], b["w"], b["h"], (18, 24, 62))
            rect(grid, x0, GY - b["h"], b["w"], 1, (32, 42, 96))
            if b["spire"]:
                rect(grid, x0 + b["w"] // 2, GY - b["h"] - 5, 1, 5, (18, 24, 62))
                px(grid, x0 + b["w"] // 2, GY - b["h"] - 6, (231, 90, 110))
            for (wx, wy, c) in b["wins"]:
                px(grid, x0 + wx, GY - b["h"] + wy, c)


def draw_mid(grid, t):
    scroll = (MID_SPEED * t) % MID_P
    for rep in range(-1, 6):
        base = rep * MID_P - scroll
        for b in MID_B:
            x0 = int(round(base + b["x"]))
            if x0 > LOGW or x0 + b["w"] < 0:
                continue
            rect(grid, x0, GY - b["h"], b["w"], b["h"], (11, 15, 44))
            rect(grid, x0, GY - b["h"], b["w"], 1, (28, 34, 86))
            rect(grid, x0, GY - b["h"], 1, b["h"], (17, 22, 60))
            if b["antenna"]:
                ax = x0 + b["w"] - 4
                rect(grid, ax, GY - b["h"] - 7, 1, 7, (34, 40, 96))
                blink = math.sin(math.tau * 2 * t + b["aph"]) > 0.1
                if blink:
                    px(grid, ax, GY - b["h"] - 8, (255, 90, 110))
                    px(grid, ax, GY - b["h"] - 7, (255, 90, 110))
            for (sx, sy, sw, sh, sc) in b["signs"]:
                gx, gy = x0 + sx, GY - b["h"] + sy
                dim = mix(sc, (11, 15, 44), 0.55)
                if sw >= sh:
                    rect(grid, gx - 1, gy - 1, sw + 2, sh + 2, dim)
                else:
                    rect(grid, gx - 1, gy - 1, sw + 2, sh + 2, dim)
                rect(grid, gx, gy, sw, sh, sc)
                # bright core
                rect(grid, gx, gy, sw, 1, mix(sc, (255, 255, 255), 0.35))
            for (wx, wy, c) in b["wins"]:
                px(grid, x0 + wx, GY - b["h"] + wy, c)


def draw_lamps(grid, t):
    scroll = (LAMP_SPEED * t) % LAMP_P
    for rep in range(-1, 6):
        x = int(round(rep * LAMP_P - scroll + 24))
        if x < -12 or x > LOGW + 4:
            continue
        # pole
        rect(grid, x, GY - 30, 2, 30, (16, 22, 58))
        rect(grid, x, GY - 30, 1, 30, (28, 36, 88))
        # arm
        rect(grid, x, GY - 31, 7, 1, (16, 22, 58))
        # lamp head
        rect(grid, x + 5, GY - 32, 4, 2, (150, 240, 255))
        px(grid, x + 6, GY - 33, (120, 230, 255))
        px(grid, x + 7, GY - 33, (120, 230, 255))


def draw_ground(grid, t):
    scroll = GROUND_SPEED * t
    # neon curb line
    for x in range(LOGW):
        wx = int(x + scroll)
        col = (46, 230, 245)
        if (wx // 22) % 3 == 2:
            col = (192, 132, 252)
        px(grid, x, GY, mix(col, (255, 255, 255), 0.35))
        px(grid, x, GY + 1, col)
        px(grid, x, GY + 2, mix(col, (10, 14, 40), 0.6))
    # sidewalk
    rect(grid, 0, GY + 3, LOGW, 5, (23, 32, 76))
    for x in range(LOGW):
        wx = int(x + scroll)
        if wx % 33 == 0:
            rect(grid, x, GY + 3, 1, 5, (15, 21, 56))
    # road
    rect(grid, 0, GY + 8, LOGW, LOGH - GY - 8, (8, 11, 30))
    for x in range(LOGW):
        wx = int(x + scroll)
        if wx % 33 == 0:
            rect(grid, x, GY + 8, 1, LOGH - GY - 8, (13, 19, 48))
        # lane dashes
        if wx % 30 < 13:
            rect(grid, x, GY + 14, 1, 2, (62, 76, 140))
            px(grid, x, GY + 14, (86, 104, 176))
        if wx % 33 < 4:
            px(grid, x, GY + 22, (26, 36, 84))
    # bottom vignette
    rect(grid, 0, LOGH - 4, LOGW, 4, (4, 6, 20))
    rect(grid, 0, LOGH - 2, LOGW, 2, (3, 4, 14))


# ------------------------------------------------------------------ choreography
SPEED = {"walker": 60.0, "drone": 70.0, "heavy": 50.0}
ENGAGE_X = {"walker": 92.0, "drone": 92.0, "heavy": 86.0}
HOVER_DY = {"drone": 38}

# each encounter: id, kind, hits [(t, dmg, crit)], die_t
ENCOUNTERS = [
    {"id": 0, "kind": "walker", "hits": [(1.15, "24", False), (1.75, "31", False)], "die": 1.75},
    {"id": 1, "kind": "drone", "hits": [(2.90, "38", False)], "die": 2.90},
    {"id": 2, "kind": "walker", "hits": [(4.05, "22", False), (4.65, "29", False)], "die": 4.65},
    {"id": 3, "kind": "heavy", "hits": [(5.90, "41", False), (6.50, "35", False), (7.10, "58", True)], "die": 7.10},
    {"id": 4, "kind": "drone", "hits": [(8.35, "34", False)], "die": 8.35},
    {"id": 5, "kind": "drone", "hits": [(8.95, "36", False)], "die": 8.95},
    {"id": 6, "kind": "heavy", "hits": [(10.25, "44", False), (10.80, "39", False), (11.35, "63", True)], "die": 11.35},
]

SPAWN_X = 486.0


def _derive(e):
    """Precompute loop-relative timings. Lifetime starts at spawn (may be negative)."""
    sp = SPEED[e["kind"]]
    xe = ENGAGE_X[e["kind"]]
    arrive = e["hits"][0][0] - 0.30
    spawn = arrive - (SPAWN_X - xe) / sp
    e["spawn"] = spawn
    e["arrive_r"] = arrive - spawn
    e["die_r"] = e["die"] - spawn
    e["end_r"] = e["die_r"] + 0.60
    e["hits_r"] = [(th - spawn, dmg, crit) for (th, dmg, crit) in e["hits"]]
    return e


for _e in ENCOUNTERS:
    _derive(_e)


def enemy_state(e, t):
    """Return (lifetime_time, x) or None if outside lifetime. Cyclic in LOOP."""
    a = (t - e["spawn"]) % LOOP
    if a >= e["end_r"]:
        return None
    sp = SPEED[e["kind"]]
    xe = ENGAGE_X[e["kind"]]
    if a < e["arrive_r"]:
        x = SPAWN_X - sp * a
    else:
        x = xe
    return a, x


# ------------------------------------------------------------------ fx
def rnd(seed, n=1):
    r = random.Random(seed)
    return [r.random() for _ in range(n)]


HIT_COLORS = [(255, 255, 255), (165, 243, 252), (255, 224, 130), (192, 132, 252)]
BLAST_COLORS = [(255, 255, 255), (255, 224, 130), (255, 150, 80), (255, 100, 120), (120, 230, 255), (192, 132, 252)]


def draw_sparks(grid, cx, cy, age, seed):
    if age < 0 or age > 0.30:
        return
    r = random.Random(seed)
    for i in range(7):
        ang = r.random() * math.tau
        spd = 46 + r.random() * 70
        col = r.choice(HIT_COLORS)
        life = 0.16 + r.random() * 0.14
        if age > life:
            continue
        x = cx + math.cos(ang) * spd * age
        y = cy + math.sin(ang) * spd * age + 60 * age * age
        sz = 2 if r.random() < 0.45 else 1
        rect(grid, int(round(x)), int(round(y)), sz, sz, col)


def draw_blast(grid, cx, cy, age, seed, big=False):
    if age < 0:
        return
    if age > (0.42 if not big else 0.55):
        return
    r = random.Random(seed)
    n = 22 if big else 15
    for i in range(n):
        ang = r.random() * math.tau
        spd = (40 + r.random() * 90) * (1.25 if big else 1.0)
        col = r.choice(BLAST_COLORS)
        life = 0.22 + r.random() * 0.22
        if age > life:
            continue
        x = cx + math.cos(ang) * spd * age
        y = cy + math.sin(ang) * spd * age + 40 * age * age
        sz = 3 if (big and r.random() < 0.5) else (2 if r.random() < 0.55 else 1)
        rect(grid, int(round(x)), int(round(y)), sz, sz, col)
    if age < 0.16:
        rad = 6 + age * 130
        n2 = 26
        for i in range(n2):
            ang = math.tau * i / n2
            px(grid, int(round(cx + math.cos(ang) * rad)), int(round(cy + math.sin(ang) * rad * 0.82)), (255, 244, 200))


def slash_angles(style):
    if style == 0:
        return -118, 106, 28, 33  # start, span, radius inner, outer
    if style == 1:
        return 22, -98, 28, 33
    return -150, 160, 24, 36


def draw_slash(grid, cx, cy, prog, style):
    """prog 0..1"""
    a0, span, r0, r1 = slash_angles(style)
    tip = a0 + span * prog
    trail = 95 if style < 2 else 140
    steps = 60
    for i in range(steps):
        a = tip - trail * (i / steps)
        # only within path bounds
        tt = (a - a0) / span
        if tt < 0 or tt > 1:
            continue
        ang = math.radians(a)
        for rr in range(r0, r1):
            x = int(round(cx + math.cos(ang) * rr))
            y = int(round(cy + math.sin(ang) * rr))
            dist = (i / steps)  # 0 at tip, 1 oldest
            if dist < 0.10:
                col = (255, 255, 255)
            elif dist < 0.34:
                col = (150, 244, 255)
            elif dist < 0.62:
                col = (86, 180, 235)
            else:
                col = (72, 70, 160)
            px(grid, x, y, col)
    # bright tip
    ang = math.radians(tip)
    for rr in range(r0 - 1, r1 + 1):
        px(grid, int(round(cx + math.cos(ang) * rr)), int(round(cy + math.sin(ang) * rr)), (255, 255, 255))


# ------------------------------------------------------------------ frame render
BASE = build_static_base()
BLACK = (0, 0, 0)


def shift_grid(grid, dx, dy):
    if dx == 0 and dy == 0:
        return grid
    out = []
    for y in range(LOGH):
        sy = (y - dy) % LOGH
        row = grid[sy]
        if dx > 0:
            out.append([row[(x - dx) % LOGW] for x in range(LOGW)])
        elif dx < 0:
            out.append([row[(x - dx) % LOGW] for x in range(LOGW)])
        else:
            out.append(list(row))
    return out


def render_frame(t, debug_offsets=False):
    t = t % LOOP
    grid = [list(r) for r in BASE]

    draw_stars(grid, t)
    draw_aurora(grid, t)
    draw_far(grid, t)
    draw_mid(grid, t)
    draw_lamps(grid, t)
    draw_ground(grid, t)

    # ---------------- hero attack windows
    hero_lunge = 0.0
    active_slash = None  # (progress, style)
    for e in ENCOUNTERS:
        hits = e["hits"]
        for hi, (th, dmg, crit) in enumerate(hits):
            if th - 0.18 <= t <= th + 0.12:
                p = (t - (th - 0.18)) / 0.30
                l = math.sin(math.pi * max(0.0, min(1.0, p)))
                if l > hero_lunge:
                    hero_lunge = l
                style = 2 if crit else hi
                # style: 0 up-diag, 1 down-diag, 2 big finisher
                active_slash = (max(0.0, min(1.0, p)), style)

    def enemy_oy(e, kind, info):
        if kind == "drone":
            return GY - 50 + int(round(2.0 * math.sin(math.tau * 9 * t / LOOP + e["id"] * 1.7)))
        return GY - info["h"]

    # ---------------- draw enemies (behind hero? hero in front)
    for e in ENCOUNTERS:
        kind = e["kind"]
        st = enemy_state(e, t)
        if st is None:
            continue
        a, ex = st
        alive = a < e["die_r"]
        bx0 = int(round(ex))
        info = BOTS[kind]
        w, h = info["w"], info["h"]
        sc = info["scale"]
        if alive:
            # walk / hover cycle
            fr = int((t * (10 if kind != "heavy" else 6) + e["id"] * 0.37)) % 2
            rows = info["a"] if fr == 0 else info["b"]
            oy = enemy_oy(e, kind, info)
            # hit flash
            flash = 0
            for (th, dmg, crit) in e["hits_r"]:
                if th <= a < th + 0.12:
                    flash = 1
            # knockback small
            kx = 0
            for (th, dmg, crit) in e["hits_r"]:
                if th <= a < th + 0.16:
                    kx = int(round(3 * math.sin(math.pi * (a - th) / 0.16)))
            if flash:
                draw_rows = ["".join("W" if ch != "." else "." for ch in r) for r in rows]
                put_color(grid, draw_rows, bx0 + kx, oy, {**PAL, "W": (255, 255, 255)}, scale=sc)
            else:
                put_color(grid, rows, bx0 + kx, oy, PAL, scale=sc)

            # enemy hp bar
            hpw = info["hp_w"]
            total = len(e["hits_r"])
            done = sum(1 for (th, d, c) in e["hits_r"] if th <= a)
            frac = max(0.0, 1.0 - done / total)
            barx = bx0 + w // 2 - hpw // 2
            bary = oy - 7
            rect(grid, barx - 1, bary - 1, hpw + 2, 5, (12, 10, 34))
            rect(grid, barx, bary, hpw, 3, (52, 24, 70))
            fw = int(round(hpw * frac))
            if fw > 0:
                rect(grid, barx, bary, fw, 3, (255, 86, 120))
                rect(grid, barx, bary, fw, 1, (255, 150, 170))
        else:
            # explosion
            cx = bx0 + w // 2
            if kind == "drone":
                cy = GY - 41
            else:
                cy = GY - h // 2
            big = kind == "heavy"
            draw_blast(grid, cx, cy, a - e["die_r"], 1000 + e["id"], big=big)

    # ---------------- hero
    hero_ox = 56 + int(round(7 * hero_lunge))
    hero_oy = GY - 42
    run_frame = int(t * 12) % 4
    draw_hero(grid, hero_ox, hero_oy, run_frame, attack_lunge=hero_lunge)

    # ---------------- slash fx (in front of hero, behind or over enemies)
    if active_slash is not None:
        prog, style = active_slash
        # place arc in front of hero torso
        scx = 56 + 30 + int(round(7 * hero_lunge))
        scy = GY - 26
        draw_slash(grid, scx, scy, max(0.05, prog), style)

    # ---------------- hit sparks (at blade contact point on enemy)
    for e in ENCOUNTERS:
        kind = e["kind"]
        st = enemy_state(e, t)
        if st is None:
            continue
        a, ex = st
        info = BOTS[kind]
        oy = enemy_oy(e, kind, info)
        for hi, (th, dmg, crit) in enumerate(e["hits_r"]):
            age = a - th
            if 0 <= age <= 0.34:
                hx = int(round(ex)) + 10 + (hi * 2)
                hy = oy + info["h"] // 2
                draw_sparks(grid, hx, hy, age, 500 + e["id"] * 10 + hi)

    # ---------------- damage numbers (topmost of world layer)
    for e in ENCOUNTERS:
        kind = e["kind"]
        st = enemy_state(e, t)
        if st is None:
            continue
        a, ex = st
        info = BOTS[kind]
        oy = enemy_oy(e, kind, info)
        for hi, (th, dmg, crit) in enumerate(e["hits_r"]):
            age = a - th
            if -0.01 <= age <= 0.60:
                p = age / 0.60
                rise = int(round(18 * p))
                x = int(round(ex)) + info["w"] // 2
                y = oy - 16 - rise
                if crit:
                    txt = "CRIT " + dmg
                    col = (255, 224, 130) if p < 0.82 else (200, 170, 90)
                    if p > 0.90:
                        continue
                    draw_text(grid, x, y, txt, col, scale=2, spacing=1, shadow=(40, 20, 70), anchor="center")
                else:
                    col = (255, 255, 255) if p < 0.82 else (170, 180, 210)
                    draw_text(grid, x, y, dmg, col, scale=2, spacing=1, shadow=(40, 20, 70), anchor="center")

    # ---------------- screen shake on heavy death
    shake_x = shake_y = 0
    for e in ENCOUNTERS:
        if e["kind"] == "heavy":
            age = t - e["die"]
            if 0 <= age < 0.30:
                amp = 2 if age < 0.18 else 1
                shake_x = int(round(amp * math.sin(age * 90)))
                shake_y = int(round(amp * math.cos(age * 70)))
    if shake_x or shake_y:
        grid = shift_grid(grid, shake_x, shake_y)

    # ---------------- HUD
    # HP bar
    draw_text(grid, 10, 8, "HP", (159, 243, 255), scale=1, spacing=1, shadow=(10, 14, 40))
    bx, by, bw, bh = 26, 8, 74, 6
    rect(grid, bx - 1, by - 1, bw + 2, bh + 2, (16, 22, 58))
    rect(grid, bx, by, bw, bh, (30, 16, 48))
    rect(grid, bx, by, bw, bh, (24, 34, 78))
    rect(grid, bx, by, bw, 3, (94, 234, 212))
    rect(grid, bx, by, bw, 1, (170, 250, 240))
    rect(grid, bx, by + 3, bw, 3, (34, 190, 210))
    # HP text
    draw_text(grid, bx + bw + 6, 8, "100", (159, 243, 255), scale=1, spacing=1, shadow=(10, 14, 40))

    # KILLS counter
    kills = sum(1 for e in ENCOUNTERS if e["die"] <= t)
    draw_text(grid, 372, 8, "KILLS", (154, 166, 226), scale=1, spacing=1, shadow=(10, 14, 40))
    draw_text(grid, 470, 8, "%02d" % kills, (255, 224, 130), scale=1, spacing=1, shadow=(10, 14, 40), anchor="right")

    # center tag
    blink = int(t * 2) % 2 == 0
    draw_text(grid, LOGW // 2, 8, "AUTO-BATTLE", (150, 170, 220), scale=1, spacing=1, shadow=(10, 14, 40), anchor="center")
    dotx = LOGW // 2 + text_w("AUTO-BATTLE", 1, 1) // 2 + 6
    rect(grid, dotx, 10, 4, 4, (255, 86, 120) if blink else (90, 40, 70))

    return grid


def grid_to_img(grid, scale=2):
    img = Image.new("RGB", (LOGW, LOGH))
    flat = [c if c is not None else (0, 0, 0) for row in grid for c in row]
    img.putdata(flat)
    if scale != 1:
        img = img.resize((LOGW * scale, LOGH * scale), Image.NEAREST)
    return img


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    mode = sys.argv[1]
    if mode in ("still", "big"):
        t = float(sys.argv[2])
        out = sys.argv[3]
        img = grid_to_img(render_frame(t), 2 if mode == "still" else 4)
        img.save(out)
        print("saved", out, img.size)
    elif mode == "sheet":
        out = sys.argv[2]
        times = [0.0, 1.18, 2.2, 3.95, 5.95, 7.12, 8.40, 11.40]
        imgs = [grid_to_img(render_frame(t), 1) for t in times]
        W, H = LOGW, LOGH
        sheet = Image.new("RGB", (W * 2, H * 4), (0, 0, 0))
        for i, im in enumerate(imgs):
            sheet.paste(im, ((i % 2) * W, (i // 2) * H))
        sheet.save(out)
        print("saved", out)
    elif mode == "gif":
        out = sys.argv[2]
        frames = []
        for i in range(NFRAMES):
            t = i / FPS
            frames.append(grid_to_img(render_frame(t), 2))
        print("frames rendered:", len(frames))
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=True, disposal=1)
        print("saved", out, os.path.getsize(out), "bytes")
    else:
        print("unknown mode")


if __name__ == "__main__":
    main()