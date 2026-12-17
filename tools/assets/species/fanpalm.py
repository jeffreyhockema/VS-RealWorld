"""California fan palm textures and shapes (docs/vegetation/species/fanpalm.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py fanpalm
    tools/.venv/Scripts/python.exe tools/assets/species/fanpalm.py --shapes     # the shapes only

The palm is built like the Joshua tree: hand-written generators (worldgen/treegen/fanpalm-*.json) and blocks with shapes
of their own, since vanilla's leaf and branchy shapes cannot make a fan palm.

- Trunk: the log block. Bark from the shared wood style (_woodstyle.py SPECIES["fanpalm"]: fine vertical fibres from
  vanilla's bald cypress and kapok bark) with the rings of old leaf bases laid over it here: a dark groove and a lit lip
  every 7-10 px, unevenly spaced, thinning and breaking now and then.
- Crown: the leaves block, shape shapes/block/tree/fanpalm/crown.json, one block per tree. Fourteen big fronds (2.5-2.9
  blocks long) radiate from the block's centre at golden-angle azimuths (four steep, six spreading, four drooping), each
  two planes of one whole fan on its petiole folded along the midrib (_leafstyle.py "fan", recoloured here to
  fronds/fan.png and the yellower fronds/fan-old.png for the lowest three); three freshly dead brown fronds hang under
  them. Nothing in the crown is tinted (spec "leavesMapsInShape" with no maps on the elements): see FAN_STOPS.
- Skirt: the branchy block, shape shapes/block/tree/fanpalm/skirt.json, the "petticoat" of dead fronds: a core of thatch
  and two rings of planes hanging down outside it, each reaching 0.75 block below the block, so a stack of skirt blocks is
  one shaggy skirt with a ragged hem. No colour maps: dead fronds are straw-grey whatever the climate. The skirt and
  thatch pixels are vanilla's aged thatch (grassroofing/thatch/aged*), the brown dead fronds vanilla's hay bundle,
  recoloured.
- Sapling: shapes/block/tree/fanpalm/sapling.json, four small fans on short stalks (fronds/fan.png).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import _woodstyle  # noqa: E402
from texlib import lum, save, vanilla  # noqa: E402
from mods import CONTENT  # noqa: E402

SID = "fanpalm"
SHAPES = CONTENT / "shapes" / "block" / "tree" / SID
T = f"realworldassets:block/tree/{SID}/"
# the colour maps a frond gets only with frond(maps=True); the crown's and the sapling's fans are drawn in colour and
# untinted (see FAN_STOPS)
CLIMATE = "climateDarkerPlantTint"
SEASON = "realworldSeasonalYuccaGreen"


# ---------------------------------------------------------------- bark rings
def rings(a, seed):
    """Lays horizontal leaf-scar rings over a bark texture (RGBA float, rows = height): a dark groove row and a lit lip
    below it, every 7-10 px, each ring broken in a place or two and a little uneven in strength."""
    rng = np.random.default_rng(seed)
    n = a.shape[0]
    out = a.copy()
    y = int(rng.integers(0, 4))
    while y < n:
        k = rng.uniform(0.7, 0.8)
        brk = np.ones(n)
        for _ in range(int(rng.integers(0, 3))):   # gaps in the groove
            x0 = int(rng.integers(n)); w = int(rng.integers(2, 6))
            brk[[(x0 + i) % n for i in range(w)]] = 0
        wav = np.round(np.sin(np.arange(n) / n * 2 * math.pi * rng.integers(1, 3) + rng.uniform(0, 6)) * rng.uniform(0, 0.8)).astype(int)
        for x in range(n):
            yy = (y + wav[x]) % n
            if brk[x]:
                out[yy, x, :3] *= k * rng.uniform(0.95, 1.05)
                out[(yy + 1) % n, x, :3] *= rng.uniform(1.06, 1.12)          # the lit lip of the scar below
            out[(yy - 1) % n, x, :3] *= rng.uniform(0.9, 0.97)               # the shade over the groove
        y += int(rng.integers(7, 11))
    out[..., :3] = np.clip(out[..., :3], 0, 255)
    return out


def ring_barks(out):
    from PIL import Image
    for name, seed in (("bark", 11), ("bark2", 12), ("bark-h", 13), ("bark2-h", 14)):
        p = out / f"{name}.png"
        a = np.asarray(Image.open(p).convert("RGBA"), dtype=np.float64)
        if name.endswith("-h"):  # -h barks are turned a quarter (rows run along the log): ring them upright
            a = np.rot90(a, 1)
            a = np.rot90(rings(a, seed), 3)
        else:
            a = rings(a, seed)
        save(np.ascontiguousarray(a), p)


# ---------------------------------------------------------------- dead fronds
def _strands(w, h, seed, fronds, top=(0, 6), length=(0.62, 1.0), spread=(0.6, 1.5), width=(3, 5)):
    """The alpha mask and light of dead fronds hanging down a w x h texture: each frond a bundle of strands from a narrow
    top (the folded fan) splaying a little toward ragged ends; strands alternately lit and shaded (the folds), darker at
    the top. Returns (A bool, light float)."""
    rng = np.random.default_rng(seed)
    A = np.zeros((h, w), bool); Lt = np.zeros((h, w))
    xs = (np.arange(fronds) + rng.uniform(0.1, 0.9, fronds)) * w / fronds
    for f, cx in enumerate(xs):
        y0 = int(rng.integers(*top))
        ns = int(rng.integers(*width)) + 2
        sp = rng.uniform(*spread)
        lean = rng.uniform(-0.06, 0.06)
        tone = rng.uniform(-0.08, 0.08)
        for s in range(ns):
            off = s - (ns - 1) / 2
            L = int(h * rng.uniform(*length))
            lit = (0.72 if s % 2 == 0 else 0.5) + tone
            wob = rng.uniform(0, 6.28)
            for y in range(y0, min(h, y0 + L)):
                t = (y - y0) / max(1, h - y0)
                x = cx + off * (0.45 + sp * t) + lean * (y - y0) + 0.4 * math.sin(y / 5.0 + wob)
                xi = int(round(x)) % w
                v = lit * (0.7 + 0.3 * min(1.0, t * 3)) + rng.uniform(-0.05, 0.05)
                if not A[y, xi] or Lt[y, xi] < v:
                    A[y, xi] = True; Lt[y, xi] = v
        # the folded base: a short dark cross at the top of the frond (the petiole's end)
        for x in range(int(cx - 1), int(cx + 2)):
            for y in range(y0, y0 + 2):
                if 0 <= y < h:
                    A[y, x % w] = True; Lt[y, x % w] = 0.32
    return A, Lt


def _from_vanilla(src, A, Lt, mean, std, seed):
    """Colours a mask from a vanilla texture's pixels (tiled, rolled by seed): each pixel keeps the vanilla pixel's hue
    and jitter, its lightness moved by Lt (the fold shading), then the whole set to the target mean colour and spread."""
    rng = np.random.default_rng(seed)
    h, w = A.shape
    s = src
    s = np.tile(s, (int(math.ceil(h / s.shape[0])), int(math.ceil(w / s.shape[1])), 1))[:h, :w]
    s = np.roll(s, (int(rng.integers(h)), int(rng.integers(w))), (0, 1))
    col = s[..., :3] * (0.55 + 0.9 * Lt)[..., None]
    m = col[A].mean(0)
    col = col * (_woodstyle.hexc(mean) / np.maximum(m, 1e-3))
    L = lum(np.concatenate([col, np.full((h, w, 1), 255.0)], 2)) * 255
    Lm = L[A].mean()
    k = std / max(L[A].std(), 1e-6)
    col = Lm / np.maximum(L, 1e-3)[..., None] * col + ((L - Lm) * k / np.maximum(L, 1e-3))[..., None] * col
    out = np.zeros((h, w, 4))
    out[..., :3] = np.clip(col, 14, 235)
    out[..., 3] = A * 255
    return out


def skirt(out):
    thatch = (vanilla("block/plant/grassroofing/thatch/aged1") + vanilla("block/plant/grassroofing/thatch/aged2")) / 2
    # the hanging dead fronds: weathered straw-grey (photos: #9e9a93 to #87756b, olive-brown and grey in shade)
    A, Lt = _strands(32, 64, 701, fronds=6)
    save(_from_vanilla(thatch, A, Lt, "#878075", 26, 5), out / "fronds" / "skirt.png")
    A, Lt = _strands(32, 64, 702, fronds=6, top=(2, 10), length=(0.5, 0.9))
    save(_from_vanilla(thatch, A, Lt, "#7b7469", 26, 6), out / "fronds" / "skirt2.png")
    # the core of the skirt: dead leaf bases pressed down in layers, opaque thatch with a shadow band under each layer
    rng = np.random.default_rng(703)
    t = thatch.copy()
    for y0 in (0, 8, 16, 24):
        y0 = (y0 + int(rng.integers(0, 3))) % 32
        for x in range(32):
            d = int(rng.integers(0, 2))
            t[(y0 + d) % 32, x, :3] *= 0.62
            t[(y0 + d + 1) % 32, x, :3] *= 0.8
            t[(y0 + d - 1) % 32, x, :3] *= 1.08
    A = np.ones((32, 32), bool)
    save(_from_vanilla(t, A, np.full((32, 32), 0.6) + (lum(t) - lum(t).mean()) * 0.6, "#776d60", 24, 7), out / "thatch.png")
    # the newest dead fronds under the crown: brown, from vanilla's hay bundle (photos: #4f2811 to #624e41)
    A, Lt = _strands(32, 64, 704, fronds=3, width=(5, 8), spread=(1.4, 2.4), length=(0.6, 0.95))
    save(_from_vanilla(vanilla("block/hay/normal-side"), A, Lt, "#4e3a2a", 22, 8), out / "fronds" / "deadfrond.png")


# ---------------------------------------------------------------- shapes

def _origin(name, o, children, **rot):
    e = {"name": name, "from": [0.0, 0.0, 0.0], "to": [0.0, 0.0, 0.0], "rotationOrigin": o, "faces": {}}
    e.update(rot)
    e["children"] = children
    return e


def _r(x):
    return round(float(x), 3)


def frond(name, az, tilt, size, base=(8.0, 8.0, 8.0), maps=False, wind=(0, 2, 2, 0), cross=90.0, fold=None, tex="#fan"):
    """One fan frond standing on the point base (the petiole's foot), tilted `tilt` degrees from upright toward its
    azimuth `az` (0 = north... any way round), `size` px tall and wide: two planes of the frond texture, either crossed
    at `cross` degrees (the sapling's small fans) or, with `fold`, folded that many degrees along the midrib, the V of a
    costapalmate fan (the crown's fronds: one fan seen from most sides, not a ball)."""
    bx, by, bz = base
    h = size
    planes = []
    angles = (0.0, cross) if fold is None else (-fold / 2, fold / 2)
    for i, ry in enumerate(angles):
        e = {"name": f"{name}{'ab'[i]}", "from": [_r(bx - h / 2), _r(by), _r(bz)], "to": [_r(bx + h / 2), _r(by + h), _r(bz)],
             "shade": False, "rotationOrigin": [_r(bx), _r(by), _r(bz)], "rotationY": ry}
        if maps:
            e["climateColorMap"] = CLIMATE
            e["seasonColorMap"] = SEASON
        e["faces"] = {"north": {"texture": tex, "uv": [0.0, 0.0, 64.0, 64.0],
                                "windMode": list(wind), "windData": [0, 1, 1, 0]}}
        planes.append(e)
    tilt_el = _origin(f"{name}tilt", [_r(bx), _r(by), _r(bz)], planes, rotationX=_r(-tilt))
    return _origin(f"{name}az", [_r(bx), _r(by), _r(bz)], [tilt_el], rotationY=_r(az))


def frond_droop(name, az, tilt, size, fold, droop, split=0.64, tex="#fan", base=(8.0, 8.0, 8.0), wind=(0, 2, 2, 0)):
    """A crown frond: like frond() with a fold, but each half of the V is two quads, the petiole and inner blade tilted
    `tilt` degrees from upright, the outer blade (above `split` of the height) bent `droop` degrees further out, so the
    segment tips hang as a Washingtonia's do and the fan reads flat and open against the sky, not as a cone."""
    bx, by, bz = base
    h = size
    ys = by + h * split
    vs = 64.0 * (1 - split)
    halves = []
    for i, ry in enumerate((-fold / 2, fold / 2)):
        lower = {"name": f"{name}{'ab'[i]}", "from": [_r(bx - h / 2), _r(by), _r(bz)], "to": [_r(bx + h / 2), _r(ys), _r(bz)],
                 "shade": False, "faces": {"north": {"texture": tex, "uv": [0.0, _r(vs), 64.0, 64.0],
                                                     "windMode": list(wind), "windData": [0, 1, 1, 0]}}}
        upper = {"name": f"{name}{'ab'[i]}tip", "from": [_r(bx - h / 2), _r(ys), _r(bz)], "to": [_r(bx + h / 2), _r(by + h), _r(bz)],
                 "shade": False, "rotationOrigin": [_r(bx), _r(ys), _r(bz)], "rotationX": _r(-droop),
                 "faces": {"north": {"texture": tex, "uv": [0.0, 0.0, 64.0, _r(vs)],
                                     "windMode": list(wind), "windData": [0, 1, 1, 0]}}}
        halves.append(_origin(f"{name}{'ab'[i]}fold", [_r(bx), _r(by), _r(bz)], [lower, upper], rotationY=_r(ry)))
    tilt_el = _origin(f"{name}tilt", [_r(bx), _r(by), _r(bz)], halves, rotationX=_r(-tilt))
    return _origin(f"{name}az", [_r(bx), _r(by), _r(bz)], [tilt_el], rotationY=_r(az))


def hanging(name, az, r, width, height, top, tilt, tex, uv):
    """A dead frond plane hanging from height `top` at distance r from the block's centre, swung `tilt` degrees outward
    at its foot, facing out."""
    p = {"name": name, "from": [_r(8 - width / 2), _r(top - height), _r(8 + r)], "to": [_r(8 + width / 2), _r(top), _r(8 + r)],
         "shade": False, "gradientShade": True, "rotationOrigin": [8.0, _r(top), _r(8 + r)], "rotationX": _r(tilt),
         "faces": {"south": {"texture": tex, "uv": uv, "windMode": [0, 0, 0, 0]}}}
    return _origin(f"{name}az", [8.0, 8.0, 8.0], [p], rotationY=_r(az))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent="\t", ensure_ascii=False)
        f.write("\n")


def shapes():
    rng = np.random.default_rng(7)
    # ---- the crown: an open spray of fans radiating from the top of the trunk, and three brown dead ones under them
    # One block is the whole head of fronds (the generators put one crown block on the skirt): eleven big fans (2.7-3.0
    # blocks from petiole foot to blade tip) round the block's centre, spaced by the golden angle so there are gaps
    # between them all round. Each is a shallow V whose outer third bends down (frond_droop): one young frond near upright,
    # the rest from 40 degrees off upright to well below level, so the crown is a sphere about 5 m across with each fan's
    # outline against the sky, wider than the skirt (in-game review 2026-12-12: the fourteen steep fans of pass 2 read
    # as a head of lettuce). The lowest three are yellowing (fan-old.png).
    # graphics r3 (coordinator, full-res 01): the head read as a small flat plate on a tall trunk. Now sixteen fans, longer
    # (52-58 px, about 3.4 blocks), from near upright to hanging (8-160 degrees), so the head is a full round ball of fans
    # about 7 m across, and the lowest three droop into the top of the skirt (yellowing, fan-old.png)
    els = []
    tilts = [8, 22, 34, 44, 52, 60, 68, 76, 84, 92, 100, 110, 120, 134, 148, 160]
    for i, tilt in enumerate(tilts):
        az = (i * 137.5) % 360
        els.append(frond_droop(f"Frond{i + 1}", az + rng.uniform(-8, 8), tilt + rng.uniform(-4, 4), rng.uniform(52, 58),
                               fold=rng.uniform(18, 28), droop=12 if tilt < 20 else rng.uniform(14, 22) if tilt < 60 else rng.uniform(28, 38),
                               tex="#fanold" if tilt >= 118 else "#fan"))
    for i, az in enumerate((30, 160, 260)):
        els.append(hanging(f"Dead{i + 1}", az + rng.uniform(-10, 10), 3.5, 12, 24, 9, -rng.uniform(10, 22), "#deadfrond",
                           [0.0, 0.0, 32.0, 64.0]))
    # the skirt below draws from the same generator: replay the pass-3 crown's draws (eleven fronds, three dead) on a fresh
    # one, so the skirt stays exactly as it was
    rng = np.random.default_rng(7)
    for tilt in [14, 32, 44, 54, 64, 74, 84, 96, 106, 118, 130]:
        rng.uniform(-8, 8), rng.uniform(-4, 4), rng.uniform(43, 48), rng.uniform(18, 28)
        if tilt >= 20:
            rng.uniform(0, 1)
    for _ in range(3):
        rng.uniform(-10, 10), rng.uniform(10, 22)
    crown = {
        "editor": {"allAngles": True, "singleTexture": False},
        "textureWidth": 64, "textureHeight": 64,
        "textureSizes": {"largeleaves": [64, 64], "smallleaves": [32, 32], "branch": [16, 16], "deadfrond": [32, 64],
                         "fan": [64, 64], "fanold": [64, 64]},
        "textures": {"largeleaves": T + "leaves-large", "smallleaves": T + "leaves-small1", "branch": T + "branch",
                     "fan": T + "fronds/fan", "fanold": T + "fronds/fan-old",
                     "deadfrond": T + "fronds/deadfrond"},
        "elements": els,
    }
    write_json(SHAPES / "crown.json", crown)

    # ---- the skirt: a thatch core and two rings of hanging dead fronds
    core = {"name": "Core", "from": [3.0, 0.0, 3.0], "to": [13.0, 16.0, 13.0], "gradientShade": True,
            "faces": {f: {"texture": "#thatch", "uv": [0.0, 0.0, 20.0, 32.0], "windMode": [0, 0, 0, 0]}
                      for f in ("north", "east", "south", "west")}}
    core["faces"]["down"] = {"texture": "#thatch", "uv": [0.0, 0.0, 20.0, 20.0], "windMode": [0, 0, 0, 0]}
    els = [core]
    for i in range(8):
        els.append(hanging(f"Outer{i + 1}", i * 45 + rng.uniform(-9, 9), 6.0 + rng.uniform(0, 0.8), 16, 32,
                           20 + rng.uniform(-1, 1.5), -rng.uniform(9, 14), "#skirt", [0.0, 0.0, 32.0, 64.0]))
    for i in range(8):
        v0 = float(rng.integers(0, 12))
        els.append(hanging(f"Inner{i + 1}", i * 45 + 22.5 + rng.uniform(-8, 8), 5.0, 14, 26, 18 + rng.uniform(-1, 1),
                           -rng.uniform(4, 8), "#skirt2", [2.0, v0, 30.0, v0 + 52.0]))
    skirt_shape = {
        "editor": {"allAngles": True, "singleTexture": False},
        "textureWidth": 32, "textureHeight": 64,
        "textureSizes": {"skirt": [32, 64], "skirt2": [32, 64], "thatch": [32, 32]},
        "textures": {"skirt": T + "fronds/skirt", "skirt2": T + "fronds/skirt2", "thatch": T + "thatch"},
        "elements": els,
    }
    write_json(SHAPES / "skirt.json", skirt_shape)

    # ---- the sapling: four small fans on short stalks from the ground
    els = []
    for i, (az, tilt) in enumerate(((20, 18), (130, 34), (240, 28), (300, 44))):
        els.append(frond(f"Fan{i + 1}", az, tilt, 12 + 2 * (i % 2), base=(8.0, 0.0, 8.0), wind=(0, 1, 1, 0), cross=90.0))
    sap = {
        "editor": {"allAngles": True, "singleTexture": False},
        "textureWidth": 64, "textureHeight": 64,
        "textureSizes": {"largeleaves": [64, 64], "fan": [64, 64]},
        "textures": {"largeleaves": T + "leaves-large", "fan": T + "fronds/fan"},
        "elements": els,
    }
    write_json(SHAPES / "sapling.json", sap)


def date_texture():
    """The date (itemtypes/food/fanpalmdate.json, on vanilla's olive shape): vanilla's olive texture recoloured to the ripe
    fruit's glossy black-brown (photos and descriptions: black to dark red-brown when ripe)."""
    a = vanilla("item/food/fruit/olive")
    save(_woodstyle.gain(a, _woodstyle.hexc("#3c2618"), contrast=1.15, hue=0.4), CONTENT / "textures" / "item" / "food" / "fanpalmdate.png")


# ---------------------------------------------------------------- the coloured fans

# The fronds are NOT tinted by the colour maps. In a hot dry oasis (24-32 C, rain 0.1) the shader's season weight is
# 0-0.33, so the climate map decides the colour, and vanilla's three plant climate maps are there straw (#eed163),
# sage grey (#abbda6) or yellow (#b5bd1f): none is a palm's olive green. So the fan is drawn in colour (vanilla keeps
# untinted coloured textures for cacti and flowers) and is the same green everywhere, as an evergreen palm is.
# Stops from the photos (docs/vegetation/reviews/photo-fanpalm.md: sunlit #63743b and #5c6a58, shaded #444d31,
# backlit #6d6b30), the pale threads straw-white; fan-old.png, yellower, is for the lowest fronds, which yellow before
# they die and join the skirt.
FAN_STOPS = {
    "fan": [(0.16, "#1e2614"), (0.30, "#34421e"), (0.42, "#4e5e2c"), (0.55, "#667838"), (0.68, "#7e8e44"),
            (0.80, "#96a052"), (0.88, "#bcb88a")],
    "fan-old": [(0.16, "#2a2614"), (0.30, "#46421e"), (0.42, "#646028"), (0.55, "#7e7832"), (0.68, "#988e3e"),
                (0.80, "#ac9e4c"), (0.88, "#c4b88a")],
}


def fan_textures(out):
    import _leafstyle
    for name, stops in FAN_STOPS.items():
        a = _leafstyle.texture(64, 31 if name == "fan" else 47, _leafstyle.SPECIES[SID])
        t = a[..., 0] / 255.0
        st = [(p, tuple(_woodstyle.hexc(c))) for p, c in stops]
        from texlib import gradient
        img = gradient(t, st, alpha=a[..., 3])
        save(img, Path(out) / "fronds" / f"{name}.png")


def make(out):
    """Writes the species' wood, skirt and dead-frond textures into the folder out and its shapes (make_tree.py adds the
    leaf textures: the fan fronds of _leafstyle.py)."""
    out = Path(out)
    _woodstyle.write(out, SID)
    ring_barks(out)
    skirt(out)
    fan_textures(out)
    date_texture()
    shapes()


if __name__ == "__main__":
    if "--shapes" in sys.argv:
        fan_textures(CONTENT / "textures" / "block" / "tree" / SID)
        shapes()
    else:
        make(CONTENT / "textures" / "block" / "tree" / SID)
