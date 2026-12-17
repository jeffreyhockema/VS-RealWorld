"""Writes the zoo's building templates: realworldassets/assets/realworldassets/config/zoo/templates/<code>.json.

    tools/.venv/Scripts/python.exe tools/assets/make_zoo_templates.py

The templates are hand-tuned here, as voxel drawings in a few primitives (box, row, roof), and stamped by the /rw zoo
builder (realworldassets/src/Zoo/ZooTemplate.cs). Look: national-park rustic (Timberline Lodge, the Ahwahnee): river-stone
piers, heavy Douglas-fir logs, red cedar shake roofs, ponderosa pine plank infill; our woods, vanilla stone.

Template format (docs/zoo/DESIGN.md section 8):
  size      [w, h, d]: x (east), y (up), z (south); the front faces north (z = 0); y = 0 is the ground layer
  origin    [x, z]: the cell that lands on the placement point (the middle of the front)
  palette   char -> block code, or a list of codes (one picked per cell by a position hash: river-stone mixes)
  layers    h layers bottom up, each d rows (z = 0 first) of w chars; '.' leaves the cell as it is, '_' sets air
  signs     wall or ground signs: at [x, y, z], code (game:sign-wall-south etc.), lines, font
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "realworldassets" / "assets" / "realworldassets" / "config" / "zoo" / "templates"

# the materials (DESIGN.md section 4)
FRAME = "douglasfir"      # logs, beams
ROOF = "redcedar"         # shakes: plank stairs and slabs
WALL = "ponderosapine"    # plank infill
ROCK = "granite"          # river stone
RA = "realworldassets"

# river-stone masonry: one stone (granite cobble) in the walls; the base course granite with some moss (moss only low down)
STONE = [f"game:cobblestone-{ROCK}"]
BASE = [f"game:cobblestone-{ROCK}"] * 2 + [f"game:mossycobblestone-{ROCK}"]


class T:
    def __init__(self, code, w, h, d):
        self.code, self.w, self.h, self.d = code, w, h, d
        self.v = [[["." for _ in range(w)] for _ in range(d)] for _ in range(h)]
        self.palette = {}
        self.signs = []

    def pal(self, ch, codes):
        self.palette[ch] = codes
        return ch

    def set(self, x, y, z, ch):
        if 0 <= x < self.w and 0 <= y < self.h and 0 <= z < self.d:
            self.v[y][z][x] = ch

    def box(self, x0, y0, z0, x1, y1, z1, ch):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                for x in range(min(x0, x1), max(x0, x1) + 1):
                    self.set(x, y, z, ch)

    def sign(self, x, y, z, code, lines, font=20):
        self.signs.append({"at": [x, y, z], "code": code, "text": "\n".join(lines), "font": font})

    def json(self, origin):
        return {"code": self.code, "size": [self.w, self.h, self.d], "origin": origin, "palette": self.palette,
                "layers": [["".join(r) for r in layer] for layer in self.v], "signs": self.signs}


def gate():
    """The grand entry gate: two river-stone pylons with a log lintel and a cedar shake gable over the 7-wide drive,
    a walk-through beside each under a log lintel and a slab roof, outer piers and low wing walls."""
    W, H, D = 41, 19, 11
    t = T("gate", W, H, D)
    s = t.pal("s", STONE)
    b = t.pal("b", BASE)
    cap = t.pal("c", f"game:cobblestoneslab-{ROCK}-down-free")
    dry = t.pal("d", f"game:drystone-{ROCK}")
    logx = t.pal("L", f"{RA}:log-placed-{FRAME}-we")
    logy = t.pal("P", f"{RA}:log-placed-{FRAME}-ud")
    plank = t.pal("p", f"{RA}:planks-{WALL}-ud")
    rn = t.pal("n", f"{RA}:plankstairs-{ROOF}-up-south-free")   # north slope: climbs to the south (the high side)
    rs = t.pal("S", f"{RA}:plankstairs-{ROOF}-up-north-free")   # south slope
    ridge = t.pal("r", f"{RA}:plankslab-{ROOF}-down-free")
    slab = t.pal("l", f"{RA}:plankslab-{ROOF}-down-free")
    # knee braces: upside-down stairs, the solid back toward the pylon they hang from
    bw = t.pal("w", f"{RA}:plankstairs-{FRAME}-down-west-free")
    be = t.pal("e", f"{RA}:plankstairs-{FRAME}-down-east-free")
    # inner pylons: x 12..16 and 24..28, z 3..7, y 1..9, a battered base course (z 2..8) of darker stone, y 1..2
    for x0 in (12, 24):
        t.box(x0, 1, 2, x0 + 4, 2, 8, b)
        t.box(x0, 0, 2, x0 + 4, 0, 8, b)          # footing in the ground layer
        t.box(x0, 3, 3, x0 + 4, 9, 7, s)
        t.box(x0, 10, 3, x0 + 4, 10, 3, cap)
        t.box(x0, 10, 7, x0 + 4, 10, 7, cap)
    # outer piers: x 4..7 and 33..36, z 4..6, y 1..6, capped
    for x0 in (4, 33):
        t.box(x0, 0, 4, x0 + 3, 1, 6, b)
        t.box(x0, 2, 4, x0 + 3, 6, 6, s)
        t.box(x0, 7, 4, x0 + 3, 7, 6, cap)
    # wing walls: drystone x 0..3 and 37..40 at z 5, y 1..3, capped
    for x0 in (0, 37):
        t.box(x0, 1, 5, x0 + 3, 3, 5, dry)
        t.box(x0, 4, 5, x0 + 3, 4, 5, cap)
    # walk-throughs (x 8..10 and 30..32): a log lintel at y 5 over z 4..6 and a slab roof at y 6 over z 3..7
    for x0 in (8, 30):
        t.box(x0 - 1, 5, 4, x0 + 3, 5, 6, logx)
        t.box(x0 - 1, 6, 3, x0 + 3, 6, 7, slab)
    # the main lintel: two Douglas-fir logs, x 11..29, z 4..6, y 10..11; knee braces under it at the drive's edges
    t.box(11, 10, 4, 29, 11, 6, logx)
    t.box(17, 9, 4, 17, 9, 6, bw)
    t.box(23, 9, 4, 23, 9, 6, be)
    # the frieze: a ponderosa plank band over the lintel, x 11..29, z 3..7, y 12
    t.box(11, 12, 3, 29, 12, 7, plank)
    # the shake gable roof, ridge east-west at z 5: eaves at z 1 and 9 (y 12), one up per block, ridge slab y 16
    for k, z in enumerate((1, 2, 3, 4)):
        t.box(10, 12 + k, z, 30, 12 + k, z, rn)
    for k, z in enumerate((9, 8, 7, 6)):
        t.box(10, 12 + k, z, 30, 12 + k, z, rs)
    t.box(10, 16, 5, 30, 16, 5, ridge)
    t.box(11, 13, 5, 29, 15, 5, plank)          # the ridge's core, so no gap shows between the two top courses
    # under the roof: fill the gable triangle at both ends with planks and the inside with air kept as is (the frieze
    # closes it from below); gable ends at x 10 and 30
    for x in (10, 30):
        for k, (z0, z1) in enumerate(((2, 8), (3, 7), (4, 6))):
            t.box(x, 13 + k, z0, x, 13 + k, z1, plank)
        t.set(x, 12, 2, plank); t.set(x, 12, 8, plank)
    # log posts at the frieze corners down onto the pylons (corner posts read as the timber frame)
    for x in (12, 28):
        for z in (3, 7):
            t.set(x, 11, z, logy)
    # the name board: a Douglas-fir framed plank board hung on the lintel's face over the drive (planks x 18..22, y 7..9,
    # z 3, log posts x 17 and 23), one wall sign per LETTER at a big font so it reads from the forecourt: REAL, WORLD, ZOO
    # on three rows (readers face south: east is their left, so a word runs from high x to low x)
    t.box(18, 7, 3, 22, 9, 3, t.pal("q", f"{RA}:planks-{FRAME}-ud"))
    t.box(17, 7, 3, 17, 9, 3, logy)
    t.box(23, 7, 3, 23, 9, 3, logy)
    for y, word, x0 in ((9, "REAL", 21), (8, "WORLD", 22), (7, "ZOO", 21)):
        for k, ch in enumerate(word):
            t.sign(x0 - k, y, 2, "game:sign-wall-south", [ch], 64)
    # the drive and walk-throughs are left to the site's ground ('.' in the ground layer)
    return t.json([20, 0])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (gate,):
        j = f()
        p = OUT / f"{j['code']}.json"
        p.write_text(json.dumps(j, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {p.relative_to(HERE.parent.parent).as_posix()}")


if __name__ == "__main__":
    main()
