"""Draws the zoo's carved signs, their painted-wood blocks and the small sign blocks (docs/zoo/DESIGN.md section 15).

    tools/.venv/Scripts/python.exe tools/assets/make_zoo_signs.py [--preview DIR]

Writes, under realworldassets/assets/realworldassets:
  config/zoo/carvings.json            the carvings: the gate's name sign, the pylons' medallions, the halls' name boards and
                                      the zones' monument signs, 16 voxels a block, drawn here pixel by pixel
  blocktypes/zoo/zoopaint.json        the paint: plain painted-wood cubes the carvings are chiselled from
  blocktypes/zoo/zoolabel.json        a small label on a stake or on a wall (plants, trees, statues, samples)
  blocktypes/zoo/zoopanel.json        an interpretive panel: a title board over a text board on two posts, two blocks high
  shapes/block/zoo/*.json, textures/block/zoo/*.png

The letters are our own (a 5 x 7 pixel alphabet, its corners cut when it is enlarged), the animals are polygons drawn here.
A carving is a picture with a depth: each pixel names its paint and how far it stands back from the front of its block
(hex, 0 the front). The builder (ZooSigns.cs) chisels it out of vanilla's chiselled block.
"""
import argparse
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
RWA = HERE.parent.parent / "realworldassets" / "assets" / "realworldassets"

# the paints: muted, in vanilla's range
PAINT = {
    "cream": "#dccfae", "gold": "#c79a43", "bark": "#3b2a1f", "brown": "#5a3f2b", "rust": "#9a5430", "tan": "#b08d5f",
    "pine": "#2f4630", "leaf": "#557340", "sage": "#8b9673", "sky": "#86a5b1", "water": "#3f6f86", "snow": "#dcdfdc",
    "stone": "#7b7c77", "slate": "#51585c", "sand": "#cdb382", "black": "#262320", "red": "#a13d2c",
}
KEYS = {"cream": "c", "gold": "g", "bark": "k", "brown": "b", "rust": "r", "tan": "t", "pine": "p", "leaf": "l", "sage": "s",
        "sky": "y", "water": "w", "snow": "n", "stone": "o", "slate": "a", "sand": "d", "black": "x", "red": "e"}

FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10011 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "111 010 010 010 010 010 111", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "&": "01100 10010 10100 01000 10101 10010 01101", "-": "000 000 000 111 000 000 000", "'": "1 1 0 0 0 0 0",
}
SPACE = 3   # a word gap in font pixels


def glyph(ch, s):
    """A letter enlarged s times, each outer corner of the pixel drawing cut."""
    rows = FONT[ch].split()
    w, h = len(rows[0]), 7
    on = lambda x, y: 0 <= x < w and 0 <= y < h and rows[y][x] == "1"
    g = [[on(x // s, y // s) for x in range(w * s)] for y in range(h * s)]
    if s >= 2:
        for y in range(h):
            for x in range(w):
                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    cx = x * s if sx < 0 else x * s + s - 1
                    cy = y * s if sy < 0 else y * s + s - 1
                    side, vert, diag = on(x + sx, y), on(x, y + sy), on(x + sx, y + sy)
                    if on(x, y) and not side and not vert and not diag:
                        g[cy][cx] = False           # an outer corner cut
                    if not on(x, y) and side and vert:
                        g[cy][cx] = True            # an inner corner filled
    return g


def text_width(t, s, gap=1):
    n = 0
    for ch in t:
        n += (SPACE if ch == " " else len(FONT[ch].split()[0]) + gap) * s
    return n - gap * s


class Carving:
    def __init__(self, code, w, h):
        self.code, self.w, self.h = code, w, h
        self.W, self.H = w * 16, h * 16
        self.c = [[None] * self.W for _ in range(self.H)]
        self.d = [[0] * self.W for _ in range(self.H)]

    def put(self, x, y, col, z):
        if 0 <= x < self.W and 0 <= y < self.H:
            self.c[y][x], self.d[y][x] = col, z

    def rect(self, x0, y0, x1, y1, col, z):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, col, z)

    def board(self, arch, col, frame, line):
        """The board itself: an arched top (arch pixels lower at the ends), a frame standing out, a thin line inside it."""
        top = [round(arch * (1 - math.cos(math.pi * (x + 0.5 - self.W / 2) / self.W))) for x in range(self.W)]
        inside = lambda x, y: 0 <= x < self.W and 0 <= y < self.H and y >= top[x]
        for y in range(self.H):
            for x in range(self.W):
                if not inside(x, y):
                    continue
                e = min(x, self.W - 1 - x, self.H - 1 - y)
                e = min(e, min((y - top[q]) + abs(q - x) * 0.4 for q in range(max(0, x - 9), min(self.W, x + 10))))
                if e < 3:
                    self.put(x, y, frame, 2)
                elif line and 4 <= e < 5:
                    self.put(x, y, line, 5)
                else:
                    self.put(x, y, col, 6)
        self.top = top

    def inner(self, x, y, m=6):
        return m <= x < self.W - m and y < self.H - m and y >= self.top[x] + m

    def text(self, t, cx, y, s, col, z, gap=1, shadow=None):
        x = round(cx - text_width(t, s, gap) / 2)
        for ch in t:
            if ch == " ":
                x += SPACE * s
                continue
            g = glyph(ch, s)
            for yy, row in enumerate(g):
                for xx, v in enumerate(row):
                    if v:
                        if shadow:
                            self.put(x + xx + 1, y + yy + 1, shadow, 6) if self.d[min(self.H - 1, y + yy + 1)][min(self.W - 1, x + xx + 1)] != z else None
            for yy, row in enumerate(g):
                for xx, v in enumerate(row):
                    if v:
                        self.put(x + xx, y + yy, col, z)
            x += (len(g[0]) // s + gap) * s

    def poly(self, pts, box, col, z, flip=False, clip=None):
        """A polygon given in a 100 x 100 drawing fitted to the box (x0, y0, w, h)."""
        x0, y0, w, h = box
        k = 8
        im = Image.new("L", (w * k, h * k), 0)
        d = ImageDraw.Draw(im)
        d.polygon([((100 - x if flip else x) * w * k / 100, y * h * k / 100) for x, y in pts], fill=255)
        im = im.resize((w, h), Image.BOX)
        for y in range(h):
            for x in range(w):
                if im.getpixel((x, y)) > 120 and (clip is None or clip(x0 + x, y0 + y)):
                    self.put(x0 + x, y0 + y, col, z)

    def strokes(self, lines, box, width, col, z, flip=False):
        x0, y0, w, h = box
        k = 8
        im = Image.new("L", (w * k, h * k), 0)
        d = ImageDraw.Draw(im)
        for ln in lines:
            d.line([((100 - x if flip else x) * w * k / 100, y * h * k / 100) for x, y in ln], fill=255, width=int(width * k), joint="curve")
        im = im.resize((w, h), Image.BOX)
        for y in range(h):
            for x in range(w):
                if im.getpixel((x, y)) > 105:
                    self.put(x0 + x, y0 + y, col, z)

    def conifer(self, x, base, h, col, z):
        for i in range(h):
            y = base - h + i
            half = (i * 0.34) * (0.72 + 0.28 * ((i % 4) / 3))
            for dx in range(-round(half), round(half) + 1):
                if self.inner(x + dx, y, 5):
                    self.put(x + dx, y, col, z)
        for yy in (base, base + 1):
            if self.inner(x, yy, 5):
                self.put(x, yy, "bark", z + 1)

    def json(self):
        return {"code": self.code, "size": [self.w, self.h], "back": getattr(self, "back", 0),
                "paint": ["".join(KEYS[c] if c else "." for c in r) for r in self.c],
                "depth": ["".join(format(v, "x") for v in r) for r in self.d]}

    def preview(self, k=5):
        im = Image.new("RGB", (self.W, self.H), "#5d6a72")
        for y in range(self.H):
            for x in range(self.W):
                if not self.c[y][x]:
                    continue
                r, g, b = (int(PAINT[self.c[y][x]][i:i + 2], 16) for i in (1, 3, 5))
                z = self.d[y][x]
                f = 1.0
                up = self.d[y - 1][x] if y and self.c[y - 1][x] else 15
                lf = self.d[y][x - 1] if x and self.c[y][x - 1] else 15
                if up > z or lf > z:
                    f *= 1.14
                if up < z:
                    f *= 0.72
                elif lf < z:
                    f *= 0.82
                im.putpixel((x, y), tuple(min(255, int(v * f)) for v in (r, g, b)))
        return im.resize((self.W * k, self.H * k), Image.NEAREST)


# ------------------------------------------------------------------ the drawings (100 x 100, facing left)

BEAR = [(3, 47), (6, 40), (11, 36), (15, 33), (16, 27), (21, 25), (24, 29), (30, 27), (38, 19), (46, 18), (54, 24), (66, 25), (80, 27),
        (91, 35), (96, 48), (96, 60), (93, 70), (94, 84), (96, 93), (94, 97), (82, 97), (81, 88), (77, 74), (70, 68), (70, 82), (72, 93),
        (70, 97), (59, 97), (58, 84), (56, 70), (46, 70), (43, 82), (43, 93), (41, 97), (29, 97), (29, 92), (32, 84), (30, 68), (27, 58),
        (20, 57), (12, 56), (5, 54)]
BEAR_NEAR = [(30, 60), (38, 54), (46, 58), (46, 70), (43, 82), (43, 93), (41, 97), (29, 97), (29, 92), (32, 84), (30, 68)]

ELK = [(9, 46), (13, 41), (19, 38), (21, 34), (27, 33), (30, 39), (34, 48), (41, 53), (54, 53), (68, 51), (80, 51), (88, 55), (92, 61), (89, 63),
       (88, 72), (84, 78), (86, 87), (87, 100), (82, 100), (80, 88), (76, 79), (72, 74), (70, 85), (71, 100), (66, 100), (65, 86), (62, 73), (48, 73),
       (45, 84), (46, 100), (41, 100), (40, 86), (36, 73), (33, 84), (34, 100), (29, 100), (28, 84), (29, 70), (25, 60), (21, 51), (15, 50), (10, 50)]
ELK_MANE = [(21, 34), (27, 33), (30, 39), (34, 48), (39, 53), (37, 64), (29, 68), (25, 60), (21, 51), (19, 42)]
ANTLER = [[(25, 35), (26, 26), (33, 18), (43, 11), (53, 8)], [(26, 27), (19, 24), (13, 25)], [(28, 23), (24, 16), (18, 13)],
          [(34, 17), (32, 9), (28, 4)], [(42, 11), (42, 4), (40, 0)], [(50, 9), (54, 3)]]
OAK = [(46, 98), (47, 68), (38, 62), (22, 63), (9, 55), (5, 42), (12, 29), (24, 22), (33, 11), (48, 5), (64, 9), (76, 18), (89, 25), (96, 39), (92, 54),
       (78, 62), (62, 63), (54, 69), (55, 98)]
PEAK = [(0, 100), (20, 55), (30, 62), (52, 6), (66, 36), (74, 28), (100, 100)]
PEAK_SNOW = [(41, 34), (52, 6), (63, 30), (60, 40), (55, 33), (51, 45), (47, 36)]


def bear(c, box, flip=False, z=2):
    c.poly(BEAR, box, "brown", z + 1, flip)
    c.poly(BEAR_NEAR, box, "bark", z, flip)
    x0, y0, w, h = box
    ex = 14.5
    c.put(x0 + round((100 - ex if flip else ex) * w / 100), y0 + round(39 * h / 100), "cream", z)


def elk(c, box, flip=False, z=2):
    c.strokes(ANTLER, box, 1.25, "cream", z, flip)
    c.poly(ELK, box, "tan", z + 1, flip)
    c.poly(ELK_MANE, box, "brown", z, flip)


def ridge(c, base, amp, seed, col, z, snow=None, snowline=0, x0=0, x1=None):
    """A mountain skyline: a jagged line from the sum of a few triangle waves; snow above the snow line."""
    rnd = random.Random(seed)
    peaks = []
    x = x0 - 10
    while x < (x1 or c.W) + 20:
        peaks.append((x, rnd.uniform(0.45, 1.0) * amp, rnd.uniform(0.8, 1.25)))
        x += rnd.randint(17, 30)
    for x in range(x0, x1 or c.W):
        ht = max(p - abs(x - px) * s * 0.85 for px, p, s in peaks)
        ht = max(ht, amp * 0.18) + rnd.choice((0, 0, 1))
        for y in range(round(base - ht), base + 1):
            if c.inner(x, y, 5):
                white = snow and (base - y) > snowline + 2 * math.sin(x * 1.7) + 1.5 * math.sin(x * 0.6) and (base - y) > ht - amp * 0.42
                c.put(x, y, snow if white else col, z)


def gate():
    c = Carving("gate", 17, 5)
    c.board(13, "pine", "bark", "gold")
    base = 36
    # the sky, the Cascades, the forest at their foot
    for y in range(0, base + 1):
        for x in range(c.W):
            if c.inner(x, y, 5):
                c.put(x, y, "sky", 6)
    mid = c.W // 2
    c.poly([(0, 100), (50, 0), (100, 100)], (mid - 46, 6, 92, 33), "slate", 5, clip=lambda x, y: c.inner(x, y, 5))
    ridge(c, base, 21, 11, "stone", 5, "snow", 10)
    # the big peak in the middle, snow down its gullies
    for y in range(6, base + 1):
        half = (y - 6) * 1.18
        for x in range(round(mid - half), round(mid + half) + 1):
            if not c.inner(x, y, 5):
                continue
            t = (y - 6) + 3.2 * math.sin(x * 0.9) + 2.2 * math.sin(x * 0.37 + 1)
            c.put(x, y, "snow" if t < 15 else "slate" if x > mid + 2 * math.sin(y) else "stone", 4)
    rnd = random.Random(5)
    for x in range(7, c.W - 6, 4):
        c.conifer(x + rnd.randint(-1, 1), base, rnd.randint(8, 13), "leaf", 4)
    for x in range(9, c.W - 8, 6):
        if 24 < x < 74 or 196 < x < 250:
            continue
        c.conifer(x + rnd.randint(-2, 2), base + 1, rnd.randint(10, 17), "pine", 3)
    # the meadow the animals stand on
    for x in range(c.W):
        for y in range(base + 1, base + 4):
            if c.inner(x, y, 5):
                c.put(x, y, "leaf" if y < base + 3 else "gold", 3 if y < base + 3 else 4)
    bear(c, (28, 14, 42, 25), flip=True)
    elk(c, (204, 8, 38, 31))
    c.text("REAL WORLD ZOO", mid, 42, 3, "cream", 2, shadow="bark")
    c.text("WILD PLACES OF THE WEST", mid, 66, 1, "gold", 3)
    for s in (-1, 1):
        for i in range(34):
            c.put(mid + s * (76 + i), 69, "gold", 5)
    return c


def museum():
    """The museum's name over its doors: the gate sign's board and mountains, the elk and the bear on a dusk meadow."""
    c = Carving("museum", 17, 5)
    c.board(13, "brown", "bark", "gold")
    base, mid = 36, 17 * 8
    for y in range(0, base + 1):
        for x in range(c.W):
            if c.inner(x, y, 5):
                c.put(x, y, "sand" if y < 24 else "gold", 6)
    ridge(c, base, 24, 23, "slate", 5, "snow", 13)
    ridge(c, base, 13, 31, "pine", 4)
    rnd = random.Random(9)
    for x in range(8, c.W - 6, 5):
        if 24 < x < 74 or 196 < x < 250:
            continue
        c.conifer(x + rnd.randint(-2, 2), base + 1, rnd.randint(10, 18), "pine", 3)
    for x in range(c.W):
        for y in range(base + 1, base + 4):
            if c.inner(x, y, 5):
                c.put(x, y, "leaf" if y < base + 3 else "gold", 3 if y < base + 3 else 4)
    elk(c, (30, 8, 38, 31), flip=True)
    bear(c, (200, 14, 42, 25))
    c.text("REAL WORLD MUSEUM", mid, 43, 2, "cream", 2, shadow="bark")
    c.text("NATURAL HISTORY OF THE WEST", mid, 64, 1, "gold", 3)
    return c


def floorplan():
    """The museum's floor plan: the title and the board the builder carves the plan into (from the plan itself)."""
    c = Carving("floorplan", 11, 6)
    c.board(0, "pine", "bark", None)
    c.text("FLOOR PLAN", 88, 5, 1, "cream", 2, shadow="bark")
    for s in (-1, 1):
        for i in range(34):
            c.put(87 + s * (36 + i), 8, "gold", 4)
    return c


def medallion(code, draw):
    c = Carving(code, 3, 3)
    for y in range(48):
        for x in range(48):
            r = math.hypot(x - 23.5, y - 23.5)
            if r > 23.6:
                continue
            c.put(x, y, "bark" if r > 20.6 else "gold" if 19 < r <= 20 else "pine", 2 if r > 20.6 else 5 if 19 < r <= 20 else 6)
    for y in range(34, 48):
        for x in range(48):
            if math.hypot(x - 23.5, y - 23.5) < 19:
                c.put(x, y, "leaf", 5)
    draw(c)
    c.back = 7
    return c


def lines_board(code, w, h, lines, icon=None, col="pine", arch=3):
    """A name board: the lines in cream, an icon at the left (the reader's) if there is one."""
    c = Carving(code, w, h)
    c.board(arch, col, "bark", "gold" if h > 1 else None)
    x0 = 8 + (25 if icon else 0)
    if icon:
        icon(c)
    cx = (x0 + c.W - 8) / 2
    gap = 2 if h < 3 else 4
    tot = sum(7 * ls for _, ls in lines) + gap * (len(lines) - 1)
    y = (16 * h + (arch if h > 1 else 0)) // 2 - tot // 2
    for t, ls in lines:
        if text_width(t, ls) > c.W - 8 - x0 + 2:
            raise SystemExit(f"{code}: \"{t}\" is {text_width(t, ls)} wide, {c.W - 6 - x0} fit")
        c.text(t, cx, y, ls, "cream", 2, shadow="bark")
        y += 7 * ls + gap
    return c


IB = (7, 8, 22, 18)   # the icon's box


def ic_conifers(c):
    c.conifer(12, 26, 15, "leaf", 4); c.conifer(25, 26, 13, "leaf", 4); c.conifer(18, 27, 19, "sage", 3)


def ic_wave(c):
    for i in range(22):
        for yb, col, z in ((13, "sky", 4), (18, "water", 4), (23, "sky", 4)):
            y = yb + round(1.6 * math.sin(i * 0.57))
            c.put(7 + i, y, "cream", 3); c.put(7 + i, y + 1, col, z); c.put(7 + i, y + 2, col, z)


def ic_oak(c):
    c.poly(OAK, IB, "gold", 3)
    c.poly([(46, 98), (47, 66), (54, 66), (55, 98)], IB, "brown", 3)


def ic_cactus(c):
    for x0, y0, x1, y1 in ((16, 9, 20, 25), (9, 12, 12, 19), (12, 17, 16, 19), (24, 11, 27, 18), (20, 16, 24, 18)):
        c.rect(x0, y0, x1, y1, "leaf", 3)
    for y in range(11, 25, 3):
        c.put(18, y, "cream", 2)
    c.rect(7, 25, 28, 25, "sand", 3)


def ic_mesa(c):
    c.poly([(0, 100), (14, 66), (24, 62), (24, 18), (78, 18), (78, 62), (88, 66), (100, 100)], (6, 8, 25, 16), "rust", 4)
    c.rect(12, 11, 25, 11, "sand", 3)
    c.rect(12, 15, 25, 15, "brown", 4)
    c.rect(6, 24, 30, 24, "sand", 4)
    for x in (8, 14, 21, 28):
        for dx, y in ((0, 22), (-1, 23), (0, 23), (1, 23), (-1, 24), (0, 24), (1, 24)):
            c.put(x + dx, y, "sage", 3)


def ic_peak(c):
    c.poly(PEAK, (6, 8, 25, 18), "stone", 4)
    c.poly(PEAK_SNOW, (6, 8, 25, 18), "snow", 3)


def mapboard():
    """The site map's frame: the title, the board the builder carves the map into (from the plan itself), its compass."""
    c = Carving("map", 5, 5)
    c.board(0, "pine", "bark", None)
    c.text("ZOO MAP", 40, 5, 1, "cream", 2, shadow="bark")
    for s in (-1, 1):
        for i in range(8):
            c.put(39 + s * (24 + i), 8, "gold", 4)
    return c


def goodbye():
    c = Carving("goodbye", 7, 2)
    c.board(3, "pine", "bark", "gold")
    c.text("THANK YOU", 56, 9, 1, "cream", 2, shadow="bark")
    c.text("HAPPY TRAILS", 56, 18, 1, "gold", 2, shadow="bark")
    return c


def carvings():
    z = lambda code, lines, icon: lines_board("zone-" + code, 6, 2, [(t, 1) for t in lines], icon, "brown")
    return [
        gate(),
        medallion("medallion-bear", lambda c: bear(c, (7, 14, 34, 23), flip=True)),
        medallion("medallion-elk", lambda c: elk(c, (8, 7, 33, 30))),
        lines_board("hall-animals", 7, 3, [("HALL OF", 1), ("ANIMALS", 2)], None, "brown", 5),
        lines_board("hall-birds", 7, 3, [("BIRD", 1), ("HOUSE", 2)], None, "pine", 5),
        lines_board("room-large", 7, 1, [("LARGE ANIMALS", 1)], None, "brown", 0), lines_board("room-medium", 7, 1, [("MEDIUM ANIMALS", 1)], None, "brown", 0),
        lines_board("room-small", 7, 1, [("SMALL ANIMALS", 1)], None, "brown", 0), lines_board("room-reptiles", 9, 1, [("REPTILES & AMPHIBIANS", 1)], None, "brown", 0),
        lines_board("hall-plants", 11, 3, [("PLANT", 1), ("CONSERVATORY", 2)], None, "pine", 5),
        lines_board("hall-wood", 11, 3, [("HALL OF", 1), ("WOOD & EARTH", 2)], None, "brown", 5),
        z("nwforests", ["NORTHWEST", "FORESTS"], ic_conifers), z("coast", ["PACIFIC", "COAST"], ic_wave),
        z("california", ["CALIFORNIA"], ic_oak), z("deserts", ["THE", "DESERTS"], ic_cactus),
        z("greatbasin", ["GREAT", "BASIN"], ic_mesa), z("sierra", ["THE", "SIERRA"], ic_peak),
        mapboard(), lines_board("directory", 5, 1, [("DIRECTORY", 1)], None, "pine", 0), lines_board("modkey", 5, 1, [("MOD KEY", 1)], None, "pine", 0), goodbye(),
        museum(), floorplan(),
        lines_board("room-hall", 5, 1, [("GREAT HALL", 1)], None, "brown", 0), lines_board("room-birds", 5, 1, [("BIRD HOUSE", 1)], None, "pine", 0),
        lines_board("room-plants", 9, 1, [("PLANT CONSERVATORY", 1)], None, "pine", 0), lines_board("room-wood", 7, 1, [("WOOD & EARTH", 1)], None, "brown", 0),
    ]


# ------------------------------------------------------------------ the blocks

def paint_texture(hexcol, seed):
    """Painted board: the colour with a faint horizontal grain (32 x 32, wraps)."""
    rnd = random.Random(seed)
    base = [int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]
    im = Image.new("RGB", (32, 32))
    row = [rnd.uniform(-1, 1) for _ in range(32)]
    for y in range(32):
        streak, left = 0.0, 0
        for x in range(32):
            if left <= 0:
                streak, left = rnd.uniform(-1, 1), rnd.randint(4, 11)
            left -= 1
            f = 1 + 0.020 * row[y] + 0.022 * streak + 0.008 * rnd.uniform(-1, 1)
            im.putpixel((x, y), tuple(max(0, min(255, round(v * f))) for v in base))
    return im


def el(name, x0, y0, z0, x1, y1, z1, tex):
    """A shape element with every face mapped one to one (a face wider than the texture is stretched over it)."""
    u = lambda a, b: round(min(16, b - a), 2)
    dx, dy, dz = u(x0, x1), u(y0, y1), u(z0, z1)
    f = lambda w, h: {"texture": "#" + tex, "uv": [0, 0, w, h]}
    return {"name": name, "from": [x0, y0, z0], "to": [x1, y1, z1],
            "faces": {"north": f(dx, dy), "south": f(dx, dy), "east": f(dz, dy), "west": f(dz, dy), "up": f(dx, dz), "down": f(dx, dz)}}


def shape(*els):
    t = lambda c: f"realworldassets:block/zoo/paint/{c}"
    used = sorted({e["faces"]["north"]["texture"][1:] for e in els})
    return {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16,
            "textures": {c: t(c) for c in used}, "elements": list(els)}


SHAPES = {
    "label": shape(el("stake", 7.25, 0, 7.6, 8.75, 8, 8.6, "bark"), el("edge", 2, 4, 8.5, 14, 10.5, 9, "bark"),
                   el("plate", 2.5, 4.5, 8.9, 13.5, 10, 9.35, "brown")),
    "labelwall": shape(el("edge", -4, 3.5, 0, 20, 12.5, 0.6, "bark"), el("plate", -3.4, 4.1, 0.5, 19.4, 11.9, 0.95, "brown")),
    "panelbody": shape(el("postw", -2.5, 0, 6.6, 0, 16, 8.6, "bark"), el("poste", 16, 0, 6.6, 18.5, 16, 8.6, "bark"),
                       el("board", -3, 3, 8.5, 19, 16, 9.3, "brown"), el("foot", -3.6, 2, 8.4, 19.6, 3, 10, "bark"),
                       el("sidew", -3.6, 3, 8.4, -3, 16, 10, "bark"), el("sidee", 19, 3, 8.4, 19.6, 16, 10, "bark")),
    "paneltitle": shape(el("postw", -2.5, 0, 6.6, 0, 5.5, 8.6, "bark"), el("poste", 16, 0, 6.6, 18.5, 5.5, 8.6, "bark"),
                        el("band", -3, 0, 8.5, 19, 5.5, 9.3, "pine"), el("line", -3, 0, 9.2, 19, 0.35, 9.4, "gold"),
                        el("sidew", -3.6, 0, 8.4, -3, 5.5, 10, "bark"), el("sidee", 19, 0, 8.4, 19.6, 5.5, 10, "bark"),
                        el("cap", -4.5, 5.5, 5.8, 20.5, 6.6, 11, "bark")),
    "panellist": shape(el("board", -7, 0.3, 0, 23, 15.7, 0.9, "brown")),
}

SOUNDS = {"place": "block/planks", "hit": "block/planks", "break": "block/planks", "walk": "walk/wood"}


def sign_block(code, parts, allowed, shapes, text, boxes):
    ang = {"north": 0, "east": 270, "south": 180, "west": 90}
    groups = ([{"code": "part", "states": parts}] if parts else []) + [{"code": "attachment", "states": ["ground", "wall"]},
                                                                       {"code": "side", "loadFromProperties": "abstract/horizontalorientation"}]
    b = {"code": code, "class": "BlockSign", "entityclass": "Sign", "variantgroups": groups}
    if allowed:
        b["allowedVariants"] = allowed
    b["attributesByType"] = {k: dict({"handbook": {"exclude": True}, "verticalAlign": "Middle"}, **v) for k, v in text.items()}
    b["shapebytype"] = {f"{k}-{s}": {"base": f"realworldassets:block/zoo/{v}", "rotateY": a} for k, v in shapes.items() for s, a in ang.items()}
    b.update({"blockmaterial": "Wood", "lightAbsorption": 0, "sidesolid": {"all": False}, "sideopaque": {"all": False},
              "faceCullMode": "NeverCull", "replaceable": 500, "resistance": 3, "rainPermeable": True, "sounds": SOUNDS})
    bx = {}
    for k, v in boxes.items():
        for s, a in ang.items():
            bx[f"{k}-{s}"] = dict(v, rotateY=a if "-wall" in k else 0)
    b["selectionboxbytype"] = bx
    b["collisionboxbytype"] = bx
    return b


def text_area(w, h, dy, width, font, bold=False):
    """The text quad (voxels) and its pixels: the renderer's texture is always 100 high, so the width keeps the aspect."""
    return {"maxWidth": width, "maxHeight": 100, "fontSize": font, "boldFont": bold, "textVoxelOffsetY": dy, "textVoxelWidth": w, "textVoxelHeight": h}


def blocks():
    box = lambda x1, y1, z1, x2, y2, z2: {"x1": x1, "y1": y1, "z1": z1, "x2": x2, "y2": y2, "z2": z2}
    paint = {"code": "zoopaint", "variantgroups": [{"code": "color", "states": sorted(PAINT)}],
             "attributes": {"handbook": {"exclude": True}}, "shape": {"base": "game:block/basic/cube"},
             "textures": {"all": {"base": "realworldassets:block/zoo/paint/{color}"}},
             "blockmaterial": "Wood", "replaceable": 90, "resistance": 2, "lightAbsorption": 99, "sounds": SOUNDS, "drops": []}
    label = sign_block("zoolabel", None, None, {"*-ground": "label", "*-wall": "labelwall"},
                       {"*-ground-*": text_area(10, 5, -1.75, 200, 24), "*-wall-*": text_area(22, 8, -1, 275, 30)},
                       {"*-ground": box(0.15, 0, 0.45, 0.85, 0.65, 0.6), "*-wall": box(0, 0.22, 0, 1, 0.78, 0.06)})
    panel = sign_block("zoopanel", ["body", "title", "list"], ["zoopanel-body-ground-*", "zoopanel-title-ground-*", "zoopanel-list-wall-*"],
                       {"*-body-ground": "panelbody", "*-title-ground": "paneltitle", "*-list-wall": "panellist"},
                       {"*-body-*": text_area(20.4, 12, 0.5, 170, 12), "*-title-*": text_area(20.5, 5, -6.2, 410, 44, True),
                        "*-list-*": text_area(28, 15, -1, 187, 13)},
                       {"*-body-ground": box(0, 0, 0.4, 1, 1, 0.62), "*-title-ground": box(0, 0, 0.4, 1, 0.42, 0.62), "*-list-wall": box(0, 0, 0, 1, 1, 0.06)})
    return {"zoopaint": paint, "zoolabel": label, "zoopanel": panel}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    cs = carvings()
    write(RWA / "config/zoo/carvings.json", json.dumps({"_": "written by tools/assets/make_zoo_signs.py", "paint": {v: "realworldassets:zoopaint-" + k for k, v in KEYS.items()},
                                                        "carvings": [c.json() for c in cs]}, indent=0) + "\n")
    for name, b in blocks().items():
        write(RWA / f"blocktypes/zoo/{name}.json", json.dumps(b, indent=2) + "\n")
    for name, sh in SHAPES.items():
        write(RWA / f"shapes/block/zoo/{name}.json", json.dumps(sh, indent=2) + "\n")
    (RWA / "textures/block/zoo/paint").mkdir(parents=True, exist_ok=True)
    for i, (name, col) in enumerate(PAINT.items()):
        paint_texture(col, 900 + i).save(RWA / f"textures/block/zoo/paint/{name}.png")
    if a.preview:
        out = Path(a.preview)
        g = cs[0].preview(6)
        rest = [c.preview(5) for c in cs[1:]]
        W = max(g.width, 1632)
        x = y = 0
        pos, rowh, y = [], 0, g.height + 20
        for im in rest:
            if x + im.width > W:
                x, y, rowh = 0, y + rowh + 16, 0
            pos.append((x, y)); x += im.width + 16; rowh = max(rowh, im.height)
        sheet = Image.new("RGB", (W, y + rowh), "#404a50")
        sheet.paste(g, (0, 0))
        for im, p in zip(rest, pos):
            sheet.paste(im, p)
        out.mkdir(parents=True, exist_ok=True)
        sheet.save(out / "carvings.png")
