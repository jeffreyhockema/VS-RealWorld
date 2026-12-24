"""American badger (Taxidea taxus): shapes and skins, adult (dog and sow) and kit. See make_badger_lib.py for how a shape is written and
docs/reviews/graphics/badger-f2.md for the measures (photo badger-70, Point Reyes, a walking animal side on: 785 px nose to rump, 345 px
high, head 0.21 of the length, legs 0.3 of the height).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_badger.py            writes the shapes and skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_badger_entity.py     entities, creature items, lang (both species)
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_badger_sheet.py      offline sheets

Model units; client size 0.7 (45 texels a block). The animal faces -x, its left side is +z, the ground is y = 0.
"""
import copy
import math

import numpy as np

import make_badger_lib as L
from make_badger_lib import WC, mirror, part, ramp, smooth, strokes

SHAPES = WC / "shapes/entity/animal/badger"
TEX = WC / "textures/entity/animal/badger"

# ---------------------------------------------------------------- shape


def parts(kit=False):
    """The adult; the kit has its own proportions (scaled down by the entity): bigger head, shorter trunk, muzzle and tail."""
    P = []
    a = P.append
    dx = -2.5 if kit else 0.0             # the kit's hindquarters sit this much further forward
    w = 6.0 if kit else 7.5
    th = 1.0 if kit else 0.0               # and its trunk is this much shallower
    # trunk: two masses tilted against each other, the back an arch
    a(part("body", None, (6.4, 5.0, 8), (6.5 - th, 5.0 - th, w - 0.5), (-3.25, -2.5 + th * 0.7, -(w - 0.5) / 2), (0, 0, 11)))
    a(part("abdomen", "body", (9.0 - th * 0.5, 5.25 - th * 0.4, 8), (5.5 + dx + th * 1.5, 5.5 - th, w), (-0.7, -2.75 + th * 0.7, -w / 2), (0, 0, -7)))
    a(part("rump", "abdomen", (13.3 + dx, 4.9, 8), (3.5, 5.0 - th, w - 1.0), (-0.9, -2.65 + th * 0.7, -(w - 1) / 2), (0, 0, -24)))
    # neck and head
    a(part("neck", "body", (4.2, 5.0 - th * 0.35, 8), (2.5, 4.0 - th * 0.5, 6.0 - th * 1.06), (-1.7, -2.05 + th * 0.4, -3.0 + th * 0.53), (0, 0, 20)))
    hw, hh = 5.0, 3.0
    a(part("head", "neck", (1.9, 4.6, 8), (3.5, hh, hw), (-2.9, -1.6, -hw / 2), (0, 0, 13)))
    mu = 1.5 if kit else 2.0
    a(part("mouth", "head", (-0.7, 3.9, 8), (mu + 0.6, 1.5, 2.5), (-mu, -0.95, -1.25), (0, 0, 21)))
    a(part("nose", "mouth", (-mu - 0.6, 3.6, 8), (0.5, 0.5, 1.5), (-0.4, -0.35, -0.75), (0, 0, 14)))
    a(part("jaw", "mouth", (-0.4, 2.9, 8), (mu + 0.2, 0.5, 2.0), (-mu + 0.1, -0.35, -1.0), (0, 0, 13)))
    ear = part("L ear", "head", (1.75, 5.35, 10.2), (1.0, 1.5, 1.5), (-0.5, -0.5, -0.75), (14, 12, 13))
    P += [ear, mirror(ear)]
    ch = part("L cheek", "head", (2.1, 4.6, 10.4), (0, 3.0, 1.5), (0, -2.2, 0), (0, 50, 13), faces=["west"])
    P += [ch, mirror(ch)]
    # tail: short, bushy, two flat fringes
    tl = 2.0 if kit else 3.0
    a(part("tail", "rump", (15.6 + dx, 5.1, 8), (tl, 1.5, 2.0), (-0.3, -0.9, -1.0), (0, 0, -30)))
    a(part("tail end", "tail", (15.6 + dx + (tl - 0.6) * 0.87, 5.1 - (tl - 0.6) * 0.5, 8), (1.5, 1.0, 1.5), (0, -0.6, -0.75), (0, 0, -42)))
    a(part("tail fur", "tail", (15.6 + dx, 5.1, 8), (tl + 1.5, 0, 3.0), (0.2, -0.3, -1.5), (0, 0, -30), faces=["up"]))
    a(part("tail fur 2", "tail", (15.6 + dx, 5.1, 8), (tl + 1.5, 2.5, 0), (0.2, -1.7, 0), (0, 0, -30), faces=["north"]))
    # legs
    zf, zh = w / 2 - 1.05, w / 2 - 0.85
    legs = []
    legs.append(part("L front leg", "body", (4.6, 4.6, 8 + zf), (2.5, 3.5, 2.0), (-1.25, -3.0, -0.6), (-5, 0, 16)))
    legs.append(part("L front shin", "L front leg", (5.35, 2.2, 8 + zf + 0.5), (2.0, 2.0, 1.5), (-1.0, -1.65, -0.65), (-3, 0, -20)))
    legs.append(part("L front feet", "L front shin", (4.75, 0.75, 8 + zf + 0.45), (2.5, 1.0, 2.5), (-1.7, -0.75, -1.2), (0, 6, 0)))
    for i, (z, y) in enumerate(((-0.95, 7), (-0.32, 2), (0.32, -2), (0.95, -7))):
        legs.append(part(f"L claw {i + 1}", "L front feet", (3.25 - (0.12 if i in (1, 2) else 0), 0.55, 8 + zf + 0.5 + z), (1.0 if kit else 1.5, 0.5, 0.35),
                         (-0.9 if kit else -1.4, -0.3, -0.17), (0, y + 6, 17)))
    legs.append(part("L back leg", "rump", (12.9 + dx, 4.7, 8 + zh), (3.5, 3.5, 2.0), (-1.75, -3.0, -0.9), (-4, 0, -12)))
    legs.append(part("L back shin", "L back leg", (12.8 + dx, 2.2, 8 + zh + 0.1), (2.0, 2.0, 1.5), (-0.7, -1.7, -0.7), (0, 0, 16)))
    legs.append(part("L back feet", "L back shin", (13.4 + dx, 0.7, 8 + zh + 0.1), (3.0, 1.0, 2.0), (-2.1, -0.7, -1.0), (0, 7, 0)))
    legs.append(part("L back claws", "L back feet", (11.35 + dx, 0.3, 8 + zh + 0.2), (0.6, 0, 2.0), (-0.6, 0, -1.0), (0, 7, 8), faces=["up"]))
    for q in legs:
        P += [q, mirror(q)]
    # the shaggy fringe: ragged planes hung on the flanks, flared outward, nearly to the ground
    fr = []
    lo = 3.0 if kit else 3.5
    fr.append(part("L fringe front", "body", (6.4, 4.2, 8 + (w - 0.5) / 2 - 0.1), (6.5, lo, 0), (-3.1, -lo, 0), (-13, 0, 4), faces=["south"]))
    fr.append(part("L fringe back", "abdomen", (11.3 + dx / 2, 4.2, 8 + w / 2 - 0.1), (6.5 + dx, lo, 0), (-3.0 - dx / 2, -lo, 0), (-13, 0, -3), faces=["south"]))
    fr.append(part("L cape front", "body", (6.4, 6.0, 8 + (w - 0.5) / 2 - 0.05), (6.0, 2.5, 0), (-2.9, -2.5, 0), (-9, 0, 9), faces=["south"]))
    fr.append(part("L cape back", "abdomen", (11.6 + dx / 2, 6.1, 8 + w / 2 - 0.05), (6.0 + dx, 2.5, 0), (-3.0 - dx / 2, -2.5, 0), (-9, 0, -6), faces=["south"]))
    for q in fr:
        P += [q, mirror(q)]
    a(part("fringe chest", "body", (3.5, 3.6, 8), (0, 2.0, 5.0), (0, -2.0, -2.5), (0, 0, -14), faces=["west"]))
    a(part("fringe rump", "rump", (15.9 + dx, 3.9, 8), (0, 2.0, 5.5), (0, -2.0, -2.75), (0, 0, 14), faces=["east"]))
    return P


# ---------------------------------------------------------------- skin

COAT = [(55, 45, 37), (79, 66, 54), (104, 88, 73), (128, 111, 93), (152, 134, 114), (176, 159, 137), (201, 186, 164), (225, 213, 194)]      # grizzled back and flank
BUFF = [(112, 82, 54), (140, 106, 72), (168, 131, 92), (192, 157, 117), (212, 183, 145), (229, 208, 175), (240, 225, 199)]  # belly fringe, tail, rump
DARK = [(24, 18, 16), (34, 26, 22), (45, 35, 29), (58, 45, 37), (74, 58, 47)]                                                # face, legs
WHITE = [(196, 180, 156), (216, 203, 182), (231, 221, 203), (241, 234, 220)]
CLAW = [(150, 122, 82), (186, 160, 116), (212, 190, 148)]


def ragged(t, depth, rng, along="v"):
    """Alpha of a fur plane: whole at the root, tufts of uneven length (at most `depth` texels missing) at the free edge."""
    w, h = t["w"], t["h"]
    al = np.full((h, w), 255.0)
    cut, c = [], 0
    while len(cut) < w:
        c = rng.integers(0, depth + 1) if not cut else max(0, min(depth, cut[-1] + rng.choice([-2, -1, 1, 2, 2])))
        cut.append(c)
    for i in range(w):
        if cut[i]:
            al[h - cut[i]:, i] = 0
    return al


def painter(rig, kit, seed):
    H = np.linalg.inv(rig.matrices()["head"])
    hsz = rig.parts["head"]["size"]
    rump = rig.parts["rump"]["pivot"][0]

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        x, y, dz = P[..., 0], P[..., 1], np.abs(P[..., 2] - 8)
        side, top = f in ("north", "south"), f == "up"
        back = 1 if f == "south" else -1                      # texture columns run towards the tail on the south face
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s = strokes(w, h, rng, slant=0.5 * back if side else 0, length=(3, 6), horizontal=top or f == "down", mix=0.25)

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        base = n.replace("L ", "").replace("R ", "")
        trunk = base in ("body", "abdomen", "rump", "neck") or base.startswith(("fringe", "cape"))
        if trunk or base.startswith("tail"):
            # grizzled: dark over the spine, pale and buff low on the flank
            lvl = 0.50 - 0.10 * smooth(2.6, 0.6, dz) * (f == "up") - 0.10 * smooth(5.8, 7.4, y) * side + 0.20 * smooth(6.0, 3.0, y)
            if f == "down":
                lvl = lvl * 0 + 0.30
            coat = ramp(COAT, lvl + 0.23 * s)
            buff = ramp(BUFF, 0.48 - 0.12 * (f == "up") + 0.10 * smooth(4, 2, y) + 0.23 * s)
            lowbuff = smooth(4.4, 2.2, y) + smooth(rump, rump + 3.2, x) * 0.6
            put(True, coat)
            put(lowbuff + 0.30 * s > 0.55, buff)
            if base.startswith("tail"):
                put(True, ramp(BUFF, 0.40 + 0.32 * s))
                put(x + 0.5 * s > (17.6 if not kit else 14.9), ramp(BUFF, 0.22 + 0.3 * s))
            if base == "neck":
                put((y < 4.7) & (dz > 0.2), ramp(WHITE, 0.45 + 0.4 * s))
                if f in ("down", "west"):
                    put(True, ramp(BUFF, 0.55 + 0.3 * s))
                if f == "west":                                   # its upper edge stands a little over the crown: the stripe and the dark go on there
                    put(F[..., 1] > 0.5, ramp(DARK, 0.70 + 0.35 * s))
                    put((F[..., 1] > 0.5) & (dz < 0.5), ramp(WHITE, 0.80 + 0.2 * s))
            if top and base in ("neck", "body", "abdomen"):
                # the white stripe runs on from the crown to the shoulders and breaks up there
                end = 6.6 if not kit else 6.0
                put((dz < 0.5) & (x + 1.3 * s < end), ramp(WHITE, 0.75 + 0.3 * s))
                put((dz > 0.5) & (dz < 1.6) & (x + 1.2 * s < end - 1.0), ramp(DARK, 0.8 + 0.3 * s))
        if base.startswith(("fringe", "cape")):
            low = 1 - F[..., 1]
            pal = BUFF if base.startswith("fringe") else COAT
            lv = (0.50 + 0.30 * low) if pal is BUFF else (0.52 + 0.26 * low)
            put(True, ramp(pal, lv + 0.25 * s))
            if pal is BUFF:
                put(0.55 * low + 0.35 * s < 0.14, ramp(COAT, 0.60 + 0.24 * s))
            out[..., 3] = ragged(t, 3 if base.startswith("fringe") else 2, rng)
            if side and base.startswith("fringe"):               # shorter where a leg comes out under it
                lx = [rig.parts[k]["pivot"][0] for k in ("L front shin", "L back shin")]
                near = np.minimum(np.abs(x - lx[0]), np.abs(x - lx[1] - 0.3))
                out[..., 3] = np.where(((near < 1.5) | (x < 4.6)) & (y < 2.5 + 0.3 * s), 0, out[..., 3])
        if base.startswith("tail fur"):
            tip = F[..., 0]
            edge = np.abs(F[..., 2] - 0.5) if base == "tail fur" else np.abs(F[..., 1] - 0.5)
            r = rng.random((h, w))
            out[..., 3] = np.where((edge > 0.34) & (r < 0.45) | (tip > 0.85) & (r < 0.55) | (tip > 0.8) & (edge > 0.3), 0, 255)
        if any(k in base for k in ("leg", "shin", "feet")):
            put(True, ramp(DARK, 0.45 + 0.35 * s + 0.10 * (F[..., 0] < 0.3)))
            if "leg" in base:
                # the coat runs down on the shoulder and thigh, then the dark leg: a ragged edge along the strokes
                hi = y + 0.9 * s
                put(hi > 2.6, ramp(BUFF, 0.26 + 0.24 * s))
                put(hi > 3.3, ramp(COAT, 0.56 + 0.24 * s + 0.16 * (F[..., 0] < 0.2) - 0.18 * (F[..., 0] > 0.8)))
            if "feet" in base:
                put(True, ramp(DARK, 0.25 + 0.3 * s + 0.2 * top))
        if base.startswith("claw") or base == "back claws":
            put(True, ramp(CLAW, np.clip(1 - F[..., 0], 0, 1) * 0.7 + 0.25))
            if base == "back claws":
                out[..., 3] = np.where(np.arange(w)[None] % 1 == 0, 255, 255)
                out[..., 3] = np.where((np.arange(h)[:, None] % 2) == 0, 255, 0) if top else 255
        if base in ("head", "mouth", "jaw", "nose", "ear", "cheek"):
            q = P @ H[:3, :3].T + H[:3, 3]
            hx, hy = q[..., 0], q[..., 1]                       # from the skull's front, and from its underside
            put(True, ramp(DARK, 0.62 + 0.30 * s))              # dark brown face
            if base == "head":
                if side:
                    put((hx > 0.5) & (hy < 2.5) | (hy < 1.0), ramp(WHITE, 0.72 + 0.3 * s))                     # white cheek
                    put((hx > 1.5) & (hx < 2.5) & (hy > 0.5) & (hy < 2.5), ramp(DARK, 0.30 + 0.25 * s))        # the badge
                    put((hx > 3.0) & (hy < 2.0), ramp(BUFF, 0.75 + 0.3 * s))
                    put((hx < 0.5) & (hy > 1.5) & (hy < 2.0), (10, 8, 8))                                       # eye
                    put((hx < 0.5) & (hy > 2.0) & (hy < 2.5), (104, 84, 68))                                    # its lit brow
                if f == "west":
                    put((dz > 2.0) & (hy < 2.5), ramp(WHITE, 0.62 + 0.3 * s))
                    put((dz > 1.5) & (dz < 2.0) & (hy > 1.5) & (hy < 2.0), (10, 8, 8))
                    put((dz > 1.5) & (hy < 1.5), ramp(WHITE, 0.5 + 0.3 * s))
                    put(dz < 0.5, ramp(WHITE, 0.85 + 0.2 * s))
                if top:
                    put(True, ramp(DARK, 0.70 + 0.45 * s))
                    put(dz < 0.5, ramp(WHITE, 0.85 + 0.2 * s))
                if f == "down":
                    put(True, ramp(WHITE, 0.35 + 0.3 * s))
            if base == "mouth":
                put(True, ramp(DARK, 0.78 + 0.30 * s))
                if f == "west":
                    put(True, ramp(DARK, 0.95 + 0.2 * s))
                    put(F[..., 1] < 0.34, ramp(WHITE, 0.1 + 0.2 * s))
                if top:
                    put((dz < 0.3) & (hx > -1.5), ramp(WHITE, 0.62 + 0.2 * s))
                if side:
                    put(F[..., 1] < 0.34, ramp(WHITE, 0.3 + 0.3 * s))
            if base == "jaw":
                put(True, ramp(WHITE, 0.35 + 0.3 * s))
            if base == "nose":
                put(True, (26, 20, 20))
                if top:
                    put(True, (66, 52, 47))
            if base == "ear":
                # small, thick and low: dark brown, a pale rim one texel wide along the top's front edge
                put(True, ramp(DARK, 0.68 + 0.25 * s))
                if top:
                    put(F[..., 0] < 0.5, ramp(WHITE, 0.30 + 0.2 * s))
            if base == "cheek":
                put(True, ramp(WHITE, 0.6 + 0.4 * s))
                free = F[..., 2] if n[0] == "L" else 1 - F[..., 2]
                cut = np.array([0, 0.34, 0.67, 0.34, 0, 0.34])[np.arange(h) % 6][:, None]
                out[..., 3] = np.where(free > 1 - cut, 0, 255)
        return out
    return paint


def build(kit=False):
    rig = L.Rig(parts(kit))
    at = L.Atlas(rig)
    img = at.image(painter(rig, kit, 7 if not kit else 11))
    return rig, at, img


def main():
    for kit in (False, True):
        rig, at, img = build(kit)
        name = "baby" if kit else "adult"
        img.save(TEX.parent / "badger" / f"{name}.png") if TEX.exists() else (TEX.mkdir(parents=True), img.save(TEX / f"{name}.png"))
        try:
            from make_badger_anim import animations
            an = animations(rig, kit)
        except ImportError:
            an = []
        L.save(rig.shape(at, f"realworldassets:entity/animal/badger/{name}", an), SHAPES / f"{name}.json")
        c = np.concatenate(list(rig.corners().values()))
        print(name, "skin", img.size, "boxes", len(rig.order), "low", c[:, 1].min().round(2), "high", c[:, 1].max().round(2),
              "x", c[:, 0].min().round(2), c[:, 0].max().round(2), "z", (c[:, 2] - 8).max().round(2))


if __name__ == "__main__":
    main()
