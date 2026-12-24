"""Skins of the reworked rodents (make_rodents_f3.py; docs/reviews/graphics/rodents-f3.md).

Painted texel by texel on the badger family's atlas (make_badger_lib.Atlas): each texel knows where it lies on the animal at rest. The value
structure is vanilla's: light along the back, a dark line low on the flank, dark lower legs, the slabs of shoulder and thigh with a light front
rim and a dark rear one, and one-texel strokes along the fur from vanilla's bear and raccoon brushwork (make_badger_lib.strokes), in colour
steps (ramp) rather than blends, as a hand-pixelled skin is. Each skin is a palette set and a few marks drawn bigger than life: the hoary
marmot's silver mantle and black-and-white face, the yellow-bellied marmot's yellow flanks and white brow bar, the pika's pale-rimmed round
ears, the ground squirrel's silver shoulders and dappled back, the beaver's orange teeth and scaly paddle, the mountain beaver's white ear spot.
"""
import numpy as np

from make_badger_lib import ramp, smooth, strokes

# palettes, dark to light (sRGB)
PAL = {
    # hoary marmot: grizzled grey, silver mantle, rusty rear, black cap and feet, white face band
    "grey": [(40, 38, 36), (62, 59, 55), (86, 82, 77), (110, 106, 99), (136, 132, 124), (162, 158, 150), (190, 187, 180), (218, 216, 210)],
    "silver": [(108, 106, 102), (140, 138, 132), (170, 168, 162), (196, 194, 188), (218, 217, 212), (236, 235, 231)],
    "rust": [(58, 40, 28), (82, 58, 40), (108, 78, 54), (134, 100, 70), (158, 122, 88), (182, 148, 112)],
    "black": [(18, 16, 15), (28, 25, 23), (40, 36, 33), (54, 49, 45), (70, 64, 59)],
    "white": [(176, 172, 164), (204, 201, 194), (226, 224, 218), (242, 241, 237)],
    # yellow-bellied marmot: tawny grizzled brown, yellow-orange belly and neck, dark brown face
    "tawny": [(46, 34, 24), (70, 52, 36), (96, 72, 50), (122, 94, 66), (148, 118, 84), (174, 144, 106), (200, 172, 134), (224, 202, 168)],
    "yellow": [(126, 82, 26), (160, 108, 36), (192, 136, 52), (216, 162, 72), (234, 188, 102), (244, 212, 140)],
    "brown": [(26, 20, 16), (40, 30, 23), (56, 43, 33), (74, 57, 44), (94, 74, 58)],
    # pika: warm buff head, grey-brown back, pale belly
    "buff": [(70, 52, 34), (100, 76, 50), (130, 102, 70), (160, 128, 90), (188, 156, 114), (212, 184, 142)],
    "pikaback": [(52, 46, 40), (76, 68, 58), (100, 90, 77), (124, 113, 97), (148, 137, 119), (172, 162, 144)],
    "pale": [(150, 140, 122), (180, 170, 152), (206, 198, 180), (228, 222, 206)],
    # ground squirrel: grey-brown dappled back, silver shoulders, buff belly
    "gsback": [(52, 40, 30), (78, 61, 46), (104, 84, 64), (130, 108, 84), (156, 134, 106), (182, 161, 132), (208, 192, 164), (232, 222, 200)],
    "gsbelly": [(130, 108, 80), (160, 136, 104), (186, 164, 130), (210, 190, 158), (230, 214, 186)],
    # beaver: rich dark brown, glossy; paler under
    "beaver": [(34, 21, 13), (52, 32, 20), (72, 46, 29), (94, 62, 39), (118, 80, 50), (142, 99, 63), (166, 120, 78)],
    "beaverpale": [(82, 64, 50), (104, 84, 66), (128, 106, 86), (150, 128, 106), (172, 152, 130)],
    "scale": [(22, 22, 24), (34, 34, 37), (48, 48, 52), (64, 64, 68), (82, 82, 86)],
    "teeth": [(150, 70, 16), (192, 100, 26), (222, 132, 40), (240, 162, 70)],
    # mountain beaver: dark brown with a rufous cast, fine grizzle
    "mtb": [(32, 24, 19), (48, 36, 28), (66, 50, 38), (86, 66, 50), (108, 84, 64), (132, 104, 80), (156, 126, 98)],
    "pink": [(110, 84, 78), (140, 110, 102), (168, 138, 128), (192, 164, 152)],
}
PAL = {k: np.array(v, float) for k, v in PAL.items()}


def _base(n):
    return n.replace("L ", "").replace("R ", "")


class Ctx:
    """One face: where every texel lies (world P, head-local q), the strokes, and the helpers to put colours."""
    def __init__(self, rig, t, seed):
        self.t = t
        self.n = _base(t["name"])
        if "lid" in t["tags"]:
            self.n = self.n.split(" ")[0]          # a mass's stacked top boxes are painted as the mass
        self.f = t["face"]
        self.P, self.F = t["P"], t["F"]
        self.h, self.w = t["h"], t["w"]
        self.x, self.y, self.dz = self.P[..., 0], self.P[..., 1], np.abs(self.P[..., 2] - 8)
        self.side = self.f in ("north", "south")
        self.top = self.f == "up"
        self.down = self.f == "down"
        self.rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(self.f[0])])
        back = 1 if self.f == "south" else -1
        # strokes at two thirds of the first pass's strength: beside vanilla's raccoon the coats read busy (yard sheets, 2026-12-21)
        self.s = 0.66 * strokes(self.w, self.h, self.rng, slant=0.45 * back if self.side else 0, length=(2, 5), horizontal=self.top or self.down, mix=0.3)
        self.out = np.zeros((self.h, self.w, 4))
        self.out[..., 3] = 255
        self.tags = t["tags"]

    def put(self, mask, col):
        m = np.broadcast_to(np.asarray(mask, bool), (self.h, self.w))
        col = np.asarray(col, float)
        col = np.broadcast_to(col, (self.h, self.w, 3))
        self.out[..., :3] = np.where(m[..., None], col, self.out[..., :3])

    def local(self, M):
        """Texel places in a part's own box coordinates (0..size from its corner), M the inverse of its world matrix."""
        return self.P @ M[:3, :3].T + M[:3, 3]


def ragged(c, depth, rough=(-2, -1, 1, 2, 2)):
    """Alpha of a fur plane: whole at the hinge, uneven hair ends (at most `depth` texels missing) at the free edge (the last rows)."""
    h, w = c.h, c.w
    al = np.full((h, w), 255.0)
    cut = []
    while len(cut) < w:
        cc = c.rng.integers(0, depth + 1) if not cut else int(max(0, min(depth, cut[-1] + c.rng.choice(rough))))
        cut.append(cc)
    for i in range(w):
        if cut[i]:
            al[h - cut[i]:, i] = 0
    return al


def painter(rig, skin, young):
    M = rig.matrices()
    Hinv = np.linalg.inv(M["head"])
    hs = rig.parts["head"]["size"]
    trunk = [n for n in rig.parts if n.split(" ")[0] in ("body", "abdomen", "rump")]          # the masses and their stacked tops
    cs = np.concatenate([c for n, c in rig.corners().items() if n in trunk])
    ylo, yhi = float(cs[:, 1].min()), float(cs[:, 1].max())
    xlo, xhi = float(cs[:, 0].min()), float(cs[:, 0].max())
    mc = rig.corners().get("mouth")
    G = dict(mouth_y=float(mc[:, 1].min()) if mc is not None else 0.0, ylo=ylo, yhi=yhi, xlo=xlo, xhi=xhi, hs=hs, young=young, rig=rig, M=M)
    # the whole skull (the head box and its rolled slabs) in the head's own frame, and the top of the head box's sides (f3-5)
    hq = np.concatenate([c @ Hinv[:3, :3].T + Hinv[:3, 3] for n, c in rig.corners().items() if n.split(" ")[0] == "head"])
    G["hq"] = (hq.min(0), hq.max(0))
    if "head top" in rig.parts:
        tq = rig.corners()["head top"] @ Hinv[:3, :3].T + Hinv[:3, 3]
        G["side_top"] = float(tq[:, 1].min())
    else:
        G["side_top"] = float(hs[1])
    if mc is not None:
        G["mouth_top_q"] = float((mc @ Hinv[:3, :3].T + Hinv[:3, 3])[:, 1].max())
    kind = skin.split("-")[0]
    fn = {"marmot": paint_marmot, "pika": paint_pika, "groundsquirrel": paint_gs, "beaver": paint_beaver, "mountainbeaver": paint_mtb}[kind]
    seed = sum(map(ord, skin))

    def paint(t):
        c = Ctx(rig, t, seed)
        c.continuous = kind != "groundsquirrel"      # (the ground squirrel, 4.15 in f3-1, keeps its per-face brushwork)
        if c.continuous:
            c.s = coat_field(c, seed)
        c.q = c.local(Hinv)
        c.G = G
        c.ht = np.clip((c.y - ylo) / max(yhi - ylo, 1e-6), 0, 1)      # height on the trunk, 0 at the belly to 1 on the back
        fn(c, skin)
        return c.out
    return paint


# ------------------------------------------------------------------------------------------------ shared marks

def legs(c, pal_coat, pal_dark, top_lvl=0.45, foot_lvl=0.25, knee=2.2):
    """Slab on top in the coat with a light front rim and a dark rear one, running into dark lower legs and feet."""
    n = c.n
    F = c.F
    if "feet" in n:
        c.put(True, ramp(pal_dark, foot_lvl + 0.25 * c.s + 0.15 * c.top))
        return True
    if "shin" in n:
        c.put(True, ramp(pal_dark, foot_lvl + 0.12 + 0.25 * c.s))
        c.put(c.y + 0.5 * c.s > knee * 0.8, ramp(pal_coat, 0.30 + 0.2 * c.s))
        return True
    if "leg" in n:
        u = F[..., 0]                                               # 0 front edge of the slab, 1 rear (on side faces)
        lv = top_lvl + 0.22 * c.s + (0.14 * (u < 0.2) - 0.16 * (u > 0.8)) * c.side
        lv = lv - 0.18 * smooth(knee + 0.6, knee - 0.6, c.y)
        c.put(True, ramp(pal_coat, lv))
        c.put(c.y + 0.6 * c.s < knee - 0.4, ramp(pal_dark, foot_lvl + 0.18 + 0.25 * c.s))
        if c.top:
            c.put(True, ramp(pal_coat, top_lvl - 0.1 + 0.2 * c.s) * 0.8)       # a ledge the sun hits: down to the side's value
        return True
    return False


def eye(c, at_x, at_y, adult=True, ring=None, core=(44, 37, 33)):
    """The eye wraps the skull's corner (side face near the front edge, front face near the side edge), as vanilla's hare's does.
    at_x: distance of its rear edge from the head's front (units), at_y: its middle's height over the head's underside. Adults: a 2x2
    black core (1 x 1 unit) with a catch-light and a ring; young: one dark-mid texel (stepcheck's young-eye rule)."""
    if c.n != "head":
        return
    q = c.q
    hs = c.G["hs"]
    hx, hy = q[..., 0], q[..., 1]
    dzs = np.minimum(q[..., 2], hs[2] - q[..., 2])               # distance in from the nearer side
    if adult:
        if c.side:
            core = (hx > at_x - 1.0) & (hx < at_x) & (np.abs(hy - at_y) < 0.5)
            rim = (hx > at_x - 1.5) & (hx < at_x + 0.5) & (np.abs(hy - at_y) < 1.0)
            cl = core & (hy > at_y) & (hx < at_x - 0.5)
        elif c.f == "west":
            core = (dzs < 0.5) & (np.abs(hy - at_y) < 0.5)
            rim = (dzs < 1.0) & (np.abs(hy - at_y) < 1.0)
            cl = core & (hy > at_y) & (dzs < 0.25)
        else:
            return
        if ring is not None:
            c.put(rim & ~core, ring)
        c.put(core, (12, 10, 10))
        c.put(cl, (98, 92, 88))
    else:
        if c.side:
            core_m = (hx > at_x - 0.5) & (hx < at_x) & (np.abs(hy - at_y) < 0.25)
            rim = (hx > at_x - 1.0) & (hx < at_x + 0.5) & (np.abs(hy - at_y) < 0.75)
        elif c.f == "west":
            core_m = (dzs < 0.25) & (np.abs(hy - at_y) < 0.25)
            rim = (dzs < 0.75) & (np.abs(hy - at_y) < 0.75)
        else:
            return
        if ring is not None:
            c.put(rim & ~core_m, ring)
        c.put(core_m, core)


def fur_alpha(c):
    """Every fur plane gets ragged free edges."""
    if "fur" not in c.tags:
        return
    n = c.n
    if "coat" in c.tags or n.startswith(("skirt", "bib")):
        c.out[..., 3] = ragged(c, 2)
    elif n.startswith("cheek"):
        free = c.F[..., 0]
        cut = np.array([0, 0.3, 0.6, 0.3, 0, 0.3])[np.arange(c.h) % 6][:, None]
        c.out[..., 3] = np.where(free > 1 - cut, 0, 255)


def _hash(*a):
    """A value in -1..1 for each integer tuple (numpy arrays), the same wherever it is asked."""
    h = np.zeros(np.broadcast(*a).shape, np.uint64)
    for i, v in enumerate(a):
        h = h ^ (np.asarray(v).astype(np.int64).astype(np.uint64) * np.uint64((73856093, 19349663, 83492791, 2654435761)[i % 4]))
        h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177)
    return ((h >> np.uint64(8)) % np.uint64(10007)).astype(float) / 5003.0 - 1.0


def coat_field(c, seed):
    """The coat's brushwork as one field over the whole animal (f3-3: painted per box, the stacked tops read as boards): every texel
    takes its stroke from where it lies at rest on the texel grid (2 a unit, z mirrored), so a step's riser carries what the flank at
    that height and length carries and the boxes' edges vanish. Strokes run down the flanks and along the back, 2 to 4 texels long."""
    ix = np.floor(c.x * 2).astype(int)
    iy = np.floor(c.y * 2).astype(int)
    iz = np.floor(np.abs(c.P[..., 2] - 8) * 2).astype(int)
    if c.top or c.down:
        lane, along = iz, ix                         # strokes along the back, toward the tail
    elif c.side:
        lane, along = ix, -iy                        # down the flank
    else:
        lane, along = iz, -iy
    L = 3
    sh = np.floor((_hash(lane, seed, 7) + 1) * 1.5).astype(int)
    stroke = _hash(lane, np.floor_divide(along + sh, L), seed)
    fine = _hash(ix, iy, iz, seed + 1)
    return 0.66 * (0.75 * stroke + 0.25 * fine)


def trunk_value(c, base=0.5, top=0.18, belly=0.22):
    """Light along the back, darker low on the flank: +top at the spine, -belly at the belly line. (No lighter lip on the tops of
    stacked boxes in the continuous coats: the game's face shading is enough, f3-3.)"""
    v = base + top * smooth(0.55, 0.95, c.ht) - belly * smooth(0.45, 0.08, c.ht)
    if c.top and not getattr(c, "continuous", False):
        v = v + 0.06
    if c.down:
        v = v - 0.12
    return v


# ------------------------------------------------------------------------------------------------ marmots

# f3-6: the coats as the lagomorphs' (make_lagomorphs_paint.py): smooth tones from spine to belly and along the body, then single hair
# tips, dark or light, one texel each (agouti), every texel its own faint shade; no strokes of 2 to 4 texels (they read as camouflage)
COATS = {
    "hoary": dict(back=(82, 78, 73), flank=(132, 128, 120), low=(150, 146, 138), under=(124, 120, 112), dusk=(36, 34, 32), tick=(228, 226, 220),
                  mantle=(196, 194, 188), rback=(110, 80, 54), rflank=(142, 106, 74), tipd=(46, 34, 26)),
    "yellow": dict(back=(98, 76, 54), flank=(134, 106, 76), low=(146, 116, 84), under=(196, 142, 62), dusk=(44, 34, 26), tick=(186, 164, 128),
                   yellow=(212, 156, 72), ylow=(190, 136, 58), rback=(92, 70, 50), rflank=(122, 96, 70), tipd=(52, 40, 30)),
}


def _lerp(a, b, t):
    t = np.asarray(t, float)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def marmot_coat(c, hoary, young, u):
    """One colour per texel of the trunk, neck, fringes and tail, from where it lies on the animal at rest (so boxes and slabs join)."""
    k = {n: np.array(v, float) for n, v in COATS["hoary" if hoary else "yellow"].items()}
    ix = np.floor(c.x * 2).astype(int)
    iy = np.floor(c.y * 2).astype(int)
    iz = np.floor((c.P[..., 2] - 8) * 2).astype(int)                   # not mirrored: on the back a mirrored grain made glyphs
    seed = 911 if hoary else 577
    h1 = _hash(ix, iy, iz, seed)                                       # -1..1, the same wherever it is asked
    h2 = _hash(ix, iy, iz, seed + 3)
    ht = c.ht
    soft = 0.65 if young else 1.0                                      # the pup: its parent's pattern, softer
    # spine to belly: the dark grizzled back, the flank, a paler low flank
    col = _lerp(k["flank"], k["back"], smooth(0.45, 0.97, ht + 0.03 * h2) * soft + (1 - soft) * 0.35)
    col = _lerp(col, k["low"], 0.6 * smooth(0.36, 0.1, ht))
    light_share, dark_share = 0.16, 0.26
    if hoary:
        # the frosted mantle over the shoulders and upper back, grizzled grey-black behind, warming to brown on the rump and tail
        m = smooth(0.46, 0.2, u + 0.05 * h2) * smooth(0.3, 0.62, ht + 0.05 * h1)
        if c.n == "neck":
            m = np.maximum(m, 0.8 * smooth(0.3, 0.6, ht))
        col = _lerp(col, k["mantle"], 0.9 * m)
        light_share = 0.16 + 0.22 * m
        dark_share = 0.26 * (1 - 0.6 * m)
        r = smooth(0.62, 0.95, u + 0.05 * h2)
        rc = _lerp(k["rflank"], k["rback"], smooth(0.45, 0.97, ht))
        if c.n.startswith("tail"):
            r = np.ones_like(ht)
            rc = _lerp(k["rflank"], k["rback"], 0.6 + 0.2 * c.top)
        col = _lerp(col, rc, 0.85 * r)
    else:
        # buff-yellow on the lower flanks and the belly, blended into the flank over two or three texels; less of it at the rump
        y = smooth(0.48, 0.26, ht + 0.06 * h2) * (1 - 0.6 * smooth(0.85, 1.0, u))
        if c.n == "neck" and not c.top:
            y = np.maximum(y, smooth(0.68, 0.48, ht + 0.06 * h2))          # the throat
        yc = _lerp(k["yellow"], k["ylow"], smooth(0.2, 0.0, ht))
        if c.n.startswith("tail"):
            y = np.zeros_like(ht)
            col = _lerp(k["flank"], k["back"], 0.5 + 0.3 * c.top)
        col = _lerp(col, yc, y)
        dark_share = 0.26 * (1 - 0.7 * y)
        light_share = 0.16 * (1 - 0.5 * y)
    if c.down:
        col = _lerp(col, k["under"], 0.8)
        dark_share = dark_share * 0.4
    if c.n.startswith("tail"):
        xhi = c.G["xhi"]
        tip = smooth(xhi + (4.4 if not young else 3.2), xhi + (6.0 if not young else 4.4), c.x + 0.3 * h1)
        col = _lerp(col, k["tipd"], 0.8 * tip)                             # the dark tail tip, fading in
    if c.n.startswith(("skirt", "bib")):
        col = col * 0.94                                                   # hair hanging in its own shadow
    # every texel its own faint shade, a whisper of the fur's direction, then the hair tips
    col = col * (1 + 0.03 * h1 + 0.035 * c.s / 0.66)[..., None]
    uu = (_hash(ix, iy, iz, seed + 7) + 1) / 2
    par = (ix + iy + iz) % 2 == 0
    dark = (uu < dark_share * soft) & par
    light = (uu > 1 - light_share * soft) & ~dark
    col = np.where(dark[..., None], col * 0.76 + k["dusk"] * 0.24, col)
    col = np.where(light[..., None], col * 0.72 + k["tick"] * 0.28, col)
    return np.clip(col, 0, 255)


def paint_marmot(c, skin):
    hoary = "hoary" in skin
    young = c.G["young"]
    n, s = c.n, c.s
    xlo, xhi = c.G["xlo"], c.G["xhi"]
    u = np.clip((c.x - xlo) / (xhi - xlo), 0, 1)                   # 0 at the chest's front, 1 at the rump
    coat, dark = (PAL["grey"], PAL["black"]) if hoary else (PAL["tawny"], PAL["brown"])
    if "leg" in n and not any(x in n for x in ("shin", "feet")):
        # the shoulder and thigh slabs in the coat (f3-5: a flat brushed box on the flank), a light front rim and a dark rear one,
        # the lower leg dark below the knee
        knee = 1.8 if not young else 1.4
        col = marmot_coat(c, hoary, young, u)
        if c.side:
            f = c.F[..., 0]
            col = col * (1 + 0.06 * (f < 0.2) - 0.08 * (f > 0.8))[..., None]
        col = col * (1 - 0.14 * smooth(knee + 0.6, knee - 0.6, c.y))[..., None]
        if c.top:
            col = col * 0.85
        c.put(True, col)
        c.put(c.y + 0.3 * c.s < knee - 0.4, ramp(dark, (0.22 if hoary else 0.3) + 0.18 + 0.12 * c.s))
        return
    s0 = c.s
    c.s = 0.5 * s0                                                      # the legs' strokes at half strength, as the coat's (f3-6)
    if legs(c, coat, dark, top_lvl=0.42, foot_lvl=0.22 if hoary else 0.3, knee=1.8 if not young else 1.4):
        return
    c.s = s0
    trunkish = n in ("body", "abdomen", "rump", "neck") or "coat" in c.tags or n.startswith(("skirt", "bib"))
    if trunkish or n.startswith("tail"):
        c.put(True, marmot_coat(c, hoary, young, u))
        if n.startswith(("skirt", "bib")):
            c.out[..., 3] = ragged(c, 1, rough=(-1, 0, 0, 1))          # a fringe of fur, not teeth (f3-5)
        elif n == "tail fur":
            r = c.rng.random((c.h, c.w))
            c.out[..., 3] = np.where((np.abs(c.F[..., 2] - 0.5) > 0.36) & (r < 0.5) | (c.F[..., 0] > 0.88) & (r < 0.6), 0, 255)
        else:
            fur_alpha(c)
        return
    # ---- the head (f3-5: soft tones, not bars; the f3-4 face read as a badger's, hard black and white bars wrapped round a long head)
    # Every texel of the skull, cheeks, ears and muzzle takes its tone from where it lies on the skull (head frame, fx 0 at the front
    # to 1 at the back, fy 0 under the jaw line to 1 on the crown, fz 0 at a side to 1 on the midline), one ramp per animal, so a
    # mark fades over two or three texels instead of stopping at a box edge. No pure black: the darkest is the ramp's second step.
    q = c.q
    q0, q1 = c.G["hq"]
    hs = c.G["hs"]
    fx = np.clip((q[..., 0] - q0[0]) / (q1[0] - q0[0]), 0, 1)
    fy = np.clip((q[..., 1] - q0[1]) / (q1[1] - q0[1]), 0, 1)
    zm = (q0[2] + q1[2]) / 2
    fz = np.clip(1 - np.abs(q[..., 2] - zm) / ((q1[2] - q0[2]) / 2), 0, 1)
    eye_y = c.G["side_top"] - (0.6 if not young else 0.45)            # high on the side, just under the skull's rolled edge
    ey = (eye_y - q0[1]) / (q1[1] - q0[1])
    mt = (c.G["mouth_top_q"] - q0[1]) / (q1[1] - q0[1])                # the muzzle's top on the face
    front = smooth(0.32, 0.04, fx)                                      # the face: the skull's front and the forehead's cut
    mid = smooth(0.15, 0.55, fz)                                        # toward the midline (between the eyes)
    if hoary:
        # grizzled grey; the cheeks pale; a dark grey-black cap from the crown down between the eyes, fading into grey behind
        # and down the sides; a white band across the face before the eyes, and the muzzle white
        v = 0.5 + 0.24 * smooth(ey - 0.05, ey - 0.4, fy)
        crown = smooth(ey + 0.08 - 0.2 * fz, ey + 0.3 - 0.2 * fz, fy) * (1 - 0.6 * smooth(0.4, 0.95, fx))
        mask = front * mid * smooth(mt + 0.08, mt + 0.18, fy)
        dark = np.maximum(crown, mask)
        v = v * (1 - 0.82 * dark) + (0.1 if not young else 0.24) * dark          # the pup's cap softer (a dark patch on its small skull read as an eye)
        band = front * smooth(0.0, 0.4, fz) * smooth(mt + 0.14, mt + 0.06, fy)        # just over the muzzle, under the mask
        pal, pale = PAL["grey"], PAL["white"]
    else:
        # brown face; the crown darker; buff cheeks; a pale band between the eyes; the muzzle pale
        v = 0.4 + 0.26 * smooth(ey - 0.05, ey - 0.4, fy)
        crown = smooth(ey + 0.05 - 0.2 * fz, ey + 0.3 - 0.2 * fz, fy) * (1 - 0.5 * smooth(0.45, 1.0, fx))
        v = v - 0.16 * crown - 0.1 * front * smooth(ey - 0.3, ey, fy)
        band = front * smooth(0.3, 0.7, fz) * smooth(mt - 0.02, mt + 0.06, fy) * smooth(mt + 0.34, mt + 0.2, fy)   # a blaze between the eyes
        pal, pale = PAL["tawny"], PAL["pale"]
    if n == "head":
        c.put(True, ramp(pal, v + 0.2 * s))
        if hoary:
            c.put(band + 0.35 * s > 0.5, ramp(pale, 0.45 + 0.25 * band + 0.25 * s))
        else:
            c.put(band + 0.35 * s > 0.45, ramp(pal, 0.8 + 0.1 * band + 0.12 * s))
        if c.down:
            c.put(True, ramp(pale, 0.35 + 0.3 * s) if hoary else ramp(pal, 0.6 + 0.2 * s))
        # (the pup's one eye texel: dark-mid, stepcheck's 0.35 of the head ground)
        if "lid" not in c.tags:
            eye(c, 1.4 if not young else 1.3, eye_y, adult=not young, core=(74, 65, 58) if hoary else ((66, 54, 45) if young else (44, 37, 33)))
        return
    if n == "cheek":
        c.put(True, ramp(PAL["silver"] if hoary else pal, (0.4 if hoary else 0.6) + 0.3 * s))
        fur_alpha(c)
        return
    if n == "ear":
        # small and round, the dark of the crown softened: dark grey (hoary), brown (yellow-bellied)
        c.put(True, ramp(pal, 0.22 + 0.2 * s))
        return
    if n == "mouth":
        # a short square muzzle: white lips, chin and nose pad, the bridge above a light grey (hoary); pale buff, the bridge
        # tawny (yellow-bellied); so the muzzle is not one white block
        y0 = c.G["mouth_y"]
        hi = smooth(1.0, 1.9, c.y - y0 + 0.4 * s)                        # 0 on the lips, 1 up on the bridge
        if hoary:
            c.put(True, ramp(pale, 0.55 + 0.3 * s))
            c.put(c.top | (hi > 0.5) & c.side, ramp(pal, 0.66 + 0.16 * s))
        else:
            c.put(True, ramp(pal, 0.8 + 0.14 * s))
            c.put(c.top | (hi > 0.5) & c.side, ramp(pal, 0.6 + 0.16 * s))
        return
    if n == "nose":
        c.put(True, (78, 66, 62) if c.top else (58, 50, 47))
        return
    if n == "jaw":
        c.put(True, ramp(pale, 0.4 + 0.3 * s) if hoary else ramp(pal, 0.78 + 0.14 * s))
        return
    c.put(True, ramp(coat, 0.5 + 0.2 * s))


# ------------------------------------------------------------------------------------------------ pika

PIKA = dict(back=(112, 100, 86), flank=(142, 120, 92), low=(166, 148, 120), under=(198, 188, 168), dusk=(52, 46, 40), tick=(200, 190, 170))


def pika_coat(c, ht, young):
    """The pika's one coat (f3-8, as the marmots' f3-6): grey-brown along the back, warmer on the flanks, paler low and under, in
    smooth tones from where each texel lies, then single-texel hair tips, every texel its own faint shade."""
    k = {n: np.array(v, float) for n, v in PIKA.items()}
    ix = np.floor(c.x * 2).astype(int)
    iy = np.floor(c.y * 2).astype(int)
    iz = np.floor((c.P[..., 2] - 8) * 2).astype(int)
    seed = 433
    h1 = _hash(ix, iy, iz, seed)
    h2 = _hash(ix, iy, iz, seed + 3)
    soft = 0.7 if young else 1.0
    ht = np.asarray(ht, float) + 0.03 * h2
    col = _lerp(k["flank"], k["back"], smooth(0.5, 0.95, ht))
    col = _lerp(col, k["low"], smooth(0.34, 0.12, ht))
    col = _lerp(col, k["under"], smooth(0.16, 0.02, ht))
    if c.down:
        col = _lerp(col, k["under"], 0.85)
    col = col * (1 + 0.03 * h1 + 0.03 * c.s / 0.66)[..., None]
    uu = (_hash(ix, iy, iz, seed + 7) + 1) / 2
    par = (ix + iy + iz) % 2 == 0
    pale = smooth(0.2, 0.05, ht)
    dark = (uu < 0.24 * soft * (1 - pale)) & par
    light = (uu > 1 - 0.14 * soft) & ~dark
    col = np.where(dark[..., None], col * 0.78 + k["dusk"] * 0.22, col)
    col = np.where(light[..., None], col * 0.74 + k["tick"] * 0.26, col)
    return np.clip(col, 0, 255)


def paint_pika(c, skin):
    young = c.G["young"]
    n, s = c.n, c.s
    xlo, xhi = c.G["xlo"], c.G["xhi"]
    u = np.clip((c.x - xlo) / (xhi - xlo), 0, 1)
    if legs(c, PAL["buff"], PAL["pale"], top_lvl=0.45, foot_lvl=0.45, knee=1.0):
        if "feet" in n or "shin" in n:
            c.put(True, ramp(PAL["pale"], 0.35 + 0.25 * c.s))
        return
    if n in ("body", "abdomen", "rump", "neck") or "coat" in c.tags or n.startswith(("skirt", "bib")):
        # f3-8: one coat from the back to the belly (a brown front half and a grey lid behind read as a two-tone crate)
        c.put(True, pika_coat(c, c.ht, young))
        if n.startswith("skirt"):
            c.out[..., 3] = ragged(c, 1, rough=(-1, 0, 0, 1))
        else:
            fur_alpha(c)
        return
    q = c.q
    hs = c.G["hs"]
    hy = q[..., 1]
    if n == "head":
        # the same coat, by height on the skull: the crown as the back, the cheeks as the flank, pale under the chin
        q0, q1 = c.G["hq"]
        fy = np.clip((hy - q0[1]) / (q1[1] - q0[1]), 0, 1)
        c.put(True, pika_coat(c, 0.08 + 0.9 * fy, young))
        # small, round and dark as the hare's (f3-3: the 2x2 eye wrapping the corner read as a tall bar): one texel on each face
        # of the skull's corner, darkest for the adult, dark-mid for the young (stepcheck), in a ring of darker buff
        eye(c, 1.3, hs[1] * 0.6, adult=False, ring=ramp(PAL["buff"], np.array(0.3)) if not young else None, core=(30, 24, 22) if not young else (64, 54, 47))
        return
    if n.startswith("ear"):
        # small round ears (f3-7, kept): the inner face warm buff, a little lighter than the head, a one-texel darker rim; the back
        # the darker grey-brown all over (a lighter middle on it read, on the far ear, as a hole); every texel opaque (f3-8: the
        # round outline is now two crossed plates, not cut corners)
        nm = c.t["name"].replace(" cross", "")
        Mi = np.linalg.inv(c.G["M"][nm])
        sz = np.asarray(c.G["rig"].parts[nm]["size"], float)
        lq = c.local(Mi)
        a = (lq[..., 2] - sz[2] / 2) / (2 * sz[2]) + 0.5                # across the whole disc, 0..1
        b = lq[..., 1] / sz[1]
        rim_m = (a < 0.25) | (a > 0.75) | (b < 0.25) | (b > 0.75)
        rim = ramp(PAL["pikaback"], 0.35 + 0.1 * s)
        c.put(True, rim)
        if c.f == "west":                                              # the inner face, open forward
            c.put(~rim_m, ramp(PAL["buff"], 0.58 + 0.1 * s))
        elif c.f == "east":
            c.put(True, ramp(PAL["pikaback"], 0.3 + 0.1 * s))
        return
    if n == "mouth":
        # f3-9: a small pale-buff pad, its rim the cheek's coat, a one-texel dark split lip down the middle under the nose
        q0, q1 = c.G["hq"]
        fy = np.clip((hy - q0[1]) / (q1[1] - q0[1]), 0, 1)
        c.put(True, pika_coat(c, 0.08 + 0.9 * fy, young))
        if c.f == "west":
            c.put(True, ramp(PAL["buff"], 0.86 + 0.12 * s))
            dz = np.abs(c.P[..., 2] - 8)
            top = c.G["mouth_top_q"]
            lip = (dz < 0.26) & (hy < top - 0.55) & (hy > top - 0.95)       # one texel, under the nose's
            c.put(lip, (112, 90, 74) if not young else (126, 102, 84))
        elif c.down:
            c.put(True, ramp(PAL["buff"], 0.75 + 0.12 * s))
        return
    if n == "nose":
        # tiny and dark brown, not black
        c.put(True, (92, 70, 60) if c.top else (68, 50, 43))
        return
    c.put(True, ramp(PAL["buff"], 0.5 + 0.2 * s))


# ------------------------------------------------------------------------------------------------ ground squirrel

def paint_gs(c, skin):
    young = c.G["young"]
    n, s = c.n, c.s
    xlo, xhi = c.G["xlo"], c.G["xhi"]
    u = np.clip((c.x - xlo) / (xhi - xlo), 0, 1)
    if legs(c, PAL["gsback"], PAL["gsbelly"], top_lvl=0.42, foot_lvl=0.35, knee=1.6):
        if "feet" in n:
            c.put(True, ramp(PAL["gsbelly"], 0.45 + 0.2 * c.s))
        return
    if n in ("body", "abdomen", "rump", "neck"):
        v = trunk_value(c, 0.48, 0.14, 0.2)
        c.put(True, ramp(PAL["gsback"], v + 0.2 * s))
        if not c.down:
            # dappled: pale flecks and dark spots in staggered rows across the back
            i, j = np.indices((c.h, c.w))
            r = c.rng.random((c.h, c.w))
            fleck = ((i + 2 * (j // 3)) % 3 == 0) & (j % 3 == 0) & (r < 0.75) & (c.ht > 0.35)
            dark = ((i + 2 * (j // 3)) % 3 == 1) & (j % 3 == 1) & (r < 0.6) & (c.ht > 0.35)
            c.put(fleck, ramp(PAL["gsback"], v + 0.34))
            c.put(dark, ramp(PAL["gsback"], v - 0.26))
        # the silvery mantle on the sides of the neck and shoulders, a dark wedge between over the nape
        mantle = smooth(0.42, 0.18, u + 0.05 * s) * smooth(0.25, 0.5, c.ht)
        c.put((mantle + 0.2 * s > 0.5) & (c.dz > 0.6), ramp(PAL["gsback"], 0.82 + 0.15 * s))
        c.put((mantle > 0.4) & (c.dz <= 0.6) & c.top, ramp(PAL["gsback"], 0.2 + 0.15 * s))
        c.put((c.ht < 0.22 + 0.08 * s) | c.down, ramp(PAL["gsbelly"], 0.45 + 0.25 * s))
        return
    if n.startswith("tail"):
        if "fur" in c.tags:
            # the feathered hair: grizzled centre, a dark band, a pale fringe; ragged ends
            a = c.F[..., 2] if c.top else c.F[..., 1]
            k = np.abs(a - 0.5) * 2
            c.put(True, ramp(PAL["gsback"], 0.45 + 0.25 * s))
            c.put(k > 0.5, ramp(PAL["gsback"], 0.14 + 0.12 * s))
            c.put(k > 0.78, ramp(PAL["gsbelly"], 0.85 + 0.15 * s))
            r = c.rng.random((c.h, c.w))
            c.out[..., 3] = np.where((k > 0.86) & (r < 0.45) | (c.F[..., 0] > 0.9) & (r < 0.4), 0, 255)
            return
        c.put(True, ramp(PAL["gsback"], 0.42 + 0.25 * s))
        return
    q = c.q
    hs = c.G["hs"]
    hy = q[..., 1]
    if n == "head":
        c.put(True, ramp(PAL["gsback"], 0.5 + 0.08 * smooth(0.4, 0.9, hy / hs[1]) + 0.2 * s))
        c.put(hy < 0.9 + 0.3 * s, ramp(PAL["gsbelly"], 0.55 + 0.2 * s))
        if c.down:
            c.put(True, ramp(PAL["gsbelly"], 0.6 + 0.2 * s))
        eye(c, 1.15, hs[1] * 0.6, adult=not young, ring=ramp(PAL["gsbelly"], np.array(1.0)))
        return
    if n == "ear":
        c.put(True, ramp(PAL["gsback"], 0.35 + 0.2 * s))
        return
    if n == "mouth":
        c.put(True, ramp(PAL["gsback"], 0.55 + 0.2 * s))
        c.put(c.down | ((c.F[..., 1] < 0.4) & c.side), ramp(PAL["gsbelly"], 0.6 + 0.2 * s))
        return
    if n == "nose":
        c.put(True, (58, 46, 42))
        return
    if n == "jaw":
        c.put(True, ramp(PAL["gsbelly"], 0.6 + 0.2 * s))
        return
    c.put(True, ramp(PAL["gsback"], 0.5 + 0.2 * s))


# ------------------------------------------------------------------------------------------------ beaver

def paint_beaver(c, skin):
    young = c.G["young"]
    n, s = c.n, c.s
    if legs(c, PAL["beaver"], PAL["scale"], top_lvl=0.45, foot_lvl=0.35, knee=1.8):
        if "back feet" in c.t["name"] and c.top:
            # webbed: dark grey skin with the toes' lines
            c.put(True, ramp(PAL["scale"], 0.5 + 0.2 * c.s))
            c.put((np.arange(c.h)[:, None] % 2 == 0) & (c.F[..., 0] < 0.6), ramp(PAL["scale"], np.array(0.2)))
        return
    if n in ("body", "abdomen", "rump", "neck") or "coat" in c.tags or n.startswith("skirt"):
        v = trunk_value(c, 0.48, 0.22, 0.22)
        c.put(True, ramp(PAL["beaver"], v + 0.26 * s))
        c.put((c.ht < 0.22 + 0.1 * s) | c.down, ramp(PAL["beaverpale"], 0.35 + 0.25 * s))
        if n.startswith("skirt"):
            c.put(True, ramp(PAL["beaver"], 0.4 + 0.25 * s))
        fur_alpha(c)
        return
    if n == "tail end":
        # the paddle: a diamond lattice of dark scales
        i, j = np.indices((c.h, c.w))
        c.put(True, ramp(PAL["scale"], 0.55 + 0.15 * s))
        c.put(((i + j) % 4 == 0) | ((i - j) % 4 == 0), ramp(PAL["scale"], np.array(0.15)))
        return
    if n == "tail":
        c.put(True, ramp(PAL["beaver"], 0.4 + 0.25 * s))
        return
    if n == "teeth":
        c.put(True, ramp(PAL["teeth"], 0.6 + 0.2 * s))
        c.put(np.abs(c.F[..., 2] - 0.5) < 0.12, (60, 30, 12))
        return
    q = c.q
    hs = c.G["hs"]
    hy = q[..., 1]
    if n == "head":
        # (the kit's head brushed softer: its one-texel eye must be the only dark mark on it, stepcheck)
        c.put(True, ramp(PAL["beaver"], 0.42 + 0.06 * smooth(0.4, 0.9, hy / hs[1]) + (0.12 if young else 0.24) * s))
        if c.down:
            c.put(True, ramp(PAL["beaverpale"], 0.35 + 0.2 * s))
        eye(c, 1.3, hs[1] * 0.62, adult=not young, ring=ramp(PAL["beaver"], np.array(0.62)) if young else None)
        return
    if n == "ear":
        c.put(True, ramp(PAL["beaver"], 0.22 + 0.2 * s))
        return
    if n == "mouth":
        c.put(True, ramp(PAL["beaver"], 0.45 + 0.24 * s))
        c.put(c.down | ((c.F[..., 1] < 0.35) & c.side), ramp(PAL["beaverpale"], 0.4 + 0.2 * s))
        return
    if n == "nose":
        c.put(True, (26, 20, 18))
        return
    if n == "jaw":
        c.put(True, ramp(PAL["beaverpale"], 0.35 + 0.2 * s))
        return
    c.put(True, ramp(PAL["beaver"], 0.45 + 0.2 * s))


# ------------------------------------------------------------------------------------------------ mountain beaver

def paint_mtb(c, skin):
    young = c.G["young"]
    n, s = c.n, c.s
    if legs(c, PAL["mtb"], PAL["pink"], top_lvl=0.45, foot_lvl=0.45, knee=1.2):
        if "feet" in n:
            c.put(True, ramp(PAL["pink"], 0.45 + 0.25 * c.s))
        return
    if n in ("body", "abdomen", "rump", "neck") or "coat" in c.tags or n.startswith(("skirt", "bib")):
        v = trunk_value(c, 0.5, 0.2, 0.24)
        c.put(True, ramp(PAL["mtb"], v + 0.28 * s))
        fur_alpha(c)
        return
    if n.startswith("tail"):
        c.put(True, ramp(PAL["mtb"], 0.35 + 0.2 * s))
        return
    q = c.q
    hs = c.G["hs"]
    hx, hy = q[..., 0], q[..., 1]
    if n == "head":
        c.put(True, ramp(PAL["mtb"], 0.48 + 0.2 * s))
        if c.side:
            # the white spot below the ear
            c.put((hx > hs[0] - 1.3) & (hx < hs[0] - 0.8) & (hy > hs[1] - 1.6) & (hy < hs[1] - 1.1), ramp(PAL["white"], np.array(0.3)))
        eye(c, 1.2, hs[1] * 0.62, adult=not young)
        return
    if n == "ear":
        c.put(True, ramp(PAL["mtb"], 0.3 + 0.2 * s))
        return
    if n == "mouth":
        c.put(True, ramp(PAL["mtb"], 0.5 + 0.2 * s))
        return
    if n == "nose":
        c.put(True, ramp(PAL["pink"], np.array(0.1)))
        return
    c.put(True, ramp(PAL["mtb"], 0.45 + 0.2 * s))
