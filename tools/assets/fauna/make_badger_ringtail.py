"""Ringtail (Bassariscus astutus): shapes and skins, adult and kit. Built with make_badger_lib.py as the badger is; measures in
docs/reviews/graphics/badger-f2.md (skeleton plate ringtail-62: nose to tail root 460 px, back 235 px high; tail as long as head and body).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_badger_ringtail.py

Model units; client size 0.6 (53 texels a block). Faces -x, left is +z, ground y = 0.
"""
import numpy as np

import make_badger_lib as L
from make_badger_lib import WC, mirror, part, ramp, smooth, strokes

SHAPES = WC / "shapes/entity/animal/ringtail"
TEX = WC / "textures/entity/animal/ringtail"
SEG = 3.5          # length of a tail piece
DROP = 0.4         # the kit stands this much lower, on legs of its own
TAIL = ((-30, 1.75), (-16, 2.25), (3, 2.5), (20, 2.0))      # angle and thickness of each piece


def parts(kit=False):
    P = []
    a = P.append
    dx = -1.6 if kit else 0.0
    seg = 2.5 if kit else SEG
    a(part("body", None, (6.4, 4.9, 8), (4.5, 3.5, 3.38), (-2.4, -1.75, -1.69), (0, 0, 9)))
    a(part("abdomen", "body", (8.0, 5.1, 8), (5.5 + dx, 4.0, 4.0), (-0.6, -2.1, -2.0), (0, 0, -8)))
    a(part("neck", "body", (4.9, 5.6, 8), (2.5, 2.5, 2.5), (-2.2, -1.45, -1.25), (0, 0, -14)))
    a(part("head", "neck", (3.4, 6.3, 8), (3.0, 3.0, 3.5), (-2.2, -1.5, -1.75), (0, 0, 7)))
    a(part("mouth", "head", (1.3, 5.7, 8), (1.5, 1.0, 1.5), (-1.2, -0.6, -0.75), (0, 0, 17)))
    a(part("nose", "mouth", (0.15, 5.65, 8), (0.5, 0.5, 0.5), (-0.35 if not kit else -0.2, -0.2, -0.25), (0, 0, 10)))
    a(part("jaw", "mouth", (1.6, 5.0, 8), (1.5, 0.5, 1.0), (-1.2, -0.35, -0.5), (0, 0, 10)))
    ear = part("L ear", "head", (3.3, 7.4, 9.3), (0.5, 2.0, 2.0), (-0.25, -0.2, -0.85), (30, 26, 4))
    P += [ear, mirror(ear)]
    ch = part("L cheek", "head", (2.9, 6.2, 9.7), (0, 2.0, 1.0), (0, -1.3, 0), (0, 48, 7), faces=["west"])
    P += [ch, mirror(ch)]
    # tail: four pieces with a flat fringe up-down and one side to side, in one long curve
    x, y, parent = 12.5 + dx, 6.0, "abdomen"
    for i, (ang, t) in enumerate(TAIL):
        t = t * (0.8 if kit else 1.0)
        t = round(t * 2) / 2 - 0.08 * (i % 2)                 # neighbours never share a plane: they would flicker
        o = 0.03 + 0.07 * i
        n = "tail" if i == 0 else f"tail {i + 1}"
        a(part(n, parent, (x, y, 8), (seg, t, t), (-0.15 if i else -0.4, -t / 2, -t / 2), (0, 0, ang)))
        f = round(t * 2) / 2 + 1.0
        a(part(f"tail fur {i + 1}a", n, (x, y, 8), (seg, 0, f), (-0.1, o, -f / 2), (0, 0, ang), faces=["up"]))
        a(part(f"tail fur {i + 1}b", n, (x, y, 8), (seg, f, 0), (-0.1, -f / 2, o), (0, 0, ang), faces=["north"]))
        x, y, parent = x + (seg - 0.3) * np.cos(np.radians(ang)), y + (seg - 0.3) * np.sin(np.radians(ang)), n
    legs = [
        part("L front leg", "body", (5.0, 4.9, 9.25), (2.0, 3.0, 1.5), (-1.0, -2.5, -0.5), (-4, 0, 15)),
        part("L front shin", "L front leg", (5.55, 2.7, 9.6), (1.0, 2.5, 1.0), (-0.5, -2.4, -0.5), (-2, 0, -14)),
        part("L front feet", "L front shin", (5.1, 0.65, 9.65), (2.0, 0.5, 1.5), (-1.5, -0.65, -0.75), (0, 6, 0)),
        part("L back leg", "abdomen", (11.0 + dx, 5.3, 9.35), (3.0, 3.5, 1.5), (-1.7, -2.9, -0.5), (-3, 0, -14)),
        part("L back shin", "L back leg", (10.9 + dx, 2.7, 9.6), (1.0, 2.5, 1.0), (-0.4, -2.45, -0.5), (0, 0, 24)),
        part("L back feet", "L back shin", (11.7 + dx, 0.75, 9.65), (2.5, 0.5, 1.5), (-1.9, -0.75, -0.75), (0, 6, 0)),
    ]
    if kit:                                                       # shorter, and more bent at elbow and hock
        for q in P:
            q["pivot"][1] -= DROP
        legs = [
            part("L front leg", "body", (5.0, 4.5, 9.25), (2.0, 2.5, 1.5), (-1.0, -2.1, -0.5), (-4, 0, 22)),
            part("L front shin", "L front leg", (5.75, 2.5, 9.6), (1.0, 2.5, 1.0), (-0.5, -2.3, -0.5), (-2, 0, -20)),
            part("L front feet", "L front shin", (5.1, 0.65, 9.65), (2.0, 0.5, 1.5), (-1.5, -0.65, -0.75), (0, 6, 0)),
            part("L back leg", "abdomen", (11.0 + dx, 4.9, 9.35), (3.0, 3.0, 1.5), (-1.7, -2.4, -0.5), (-3, 0, -24)),
            part("L back shin", "L back leg", (10.7 + dx, 2.6, 9.6), (1.0, 3.0, 1.0), (-0.4, -2.65, -0.5), (0, 0, 31)),
            part("L back feet", "L back shin", (11.8 + dx, 0.75, 9.65), (2.5, 0.5, 1.5), (-1.9, -0.75, -0.75), (0, 6, 0)),
        ]
    for q in legs:
        P += [q, mirror(q)]
    fl = part("L fringe", "abdomen", (9.4 + dx / 2, 4.2, 9.95), (5.0 + dx, 1.5, 0), (-2.5 - dx / 2, -1.5, 0), (-8, 0, 0), faces=["south"])
    P += [fl, mirror(fl)]
    return P


GREY = [(50, 43, 38), (72, 62, 54), (96, 84, 72), (120, 105, 89), (144, 127, 107), (168, 150, 128)]          # back, crown
BUFF = [(104, 84, 63), (131, 108, 83), (156, 132, 104), (179, 155, 126), (201, 179, 150), (220, 202, 176)]    # flanks, legs
WHITE = [(188, 172, 150), (208, 195, 175), (226, 216, 199), (239, 232, 219)]
BLACK = [(20, 17, 17), (30, 26, 25), (42, 36, 34), (56, 48, 44)]


def painter(rig, kit, seed):
    M = rig.matrices()
    H = np.linalg.inv(M["head"])
    seg = 2.5 if kit else SEG
    EYE = (62, 50, 46) if kit else (17, 13, 13)

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        y, dz = P[..., 1] + (DROP if kit else 0), np.abs(P[..., 2] - 8)
        side, top = f in ("north", "south"), f == "up"
        back = 1 if f == "south" else -1
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s = strokes(w, h, rng, slant=0.7 * back if side else 0, length=(2, 5), horizontal=top or f == "down", mix=0.3, kind="raccoon")

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])
        base = n.replace("L ", "").replace("R ", "")
        # coat: grey-brown back with black-tipped hair, warm buff flanks, whitish belly
        put(True, ramp(BUFF, 0.50 + 0.20 * s + 0.14 * smooth(5.0, 3.2, y)))
        put(y + 0.9 * s > 5.3, ramp(GREY, 0.74 + 0.21 * s))
        put(y + 0.6 * s > 6.1, ramp(GREY, 0.52 + 0.21 * s))
        if top and base in ("body", "abdomen", "neck"):
            put(True, ramp(GREY, 0.60 - 0.22 * smooth(1.4, 0.3, dz) + 0.21 * s))
        if f == "down":
            put(True, ramp(WHITE, 0.35 + 0.3 * s))
        if base in ("body", "abdomen"):
            put(side & (y + 0.5 * s < 3.6), ramp(WHITE, 0.30 + 0.3 * s))
        if base == "neck":
            put(y + 0.4 * s < 4.9, ramp(WHITE, 0.35 + 0.3 * s))
        if base == "body" and f == "west":
            put(y + 0.4 * s < 4.6, ramp(WHITE, 0.40 + 0.3 * s))
        if base == "fringe":
            put(True, ramp(WHITE, 0.25 + 0.35 * s))
            put(F[..., 1] > 0.6, ramp(BUFF, 0.75 + 0.3 * s))
            cut = np.array([0, 1, 2, 1, 0, 2, 1])[np.arange(w) % 7]
            out[..., 3] = np.where(np.arange(h)[:, None] >= h - cut[None], 0, 255)
        if base in ("front leg", "back leg"):
            put(True, ramp(BUFF, 0.50 + 0.22 * s + 0.22 * (F[..., 0] < 0.2) - 0.24 * (F[..., 0] > 0.8)))
            put((y + 1.0 * s > 5.4) & (F[..., 0] > 0.2), ramp(GREY, 0.74 + 0.21 * s))
            put(F[..., 1] + 0.10 * s > 0.93, ramp(GREY, 0.75 + 0.3 * s))
        if "shin" in base:
            put(True, ramp(BUFF, 0.50 + 0.22 * s + 0.16 * (F[..., 0] < 0.5) - 0.12 * (F[..., 0] > 0.5)))
            put(F[..., 1] < 0.25, ramp(BUFF, 0.85))
        if "feet" in base:
            put(True, ramp(WHITE, 0.45 + 0.3 * s))
            if f in ("west",):
                put(np.arange(w)[None] % 2 == 1, (150, 132, 112))
            if f == "down":
                put(True, (120, 98, 86))
        if base.startswith("tail"):
            i = int(base.split()[2][0]) - 1 if "fur" in base else (0 if base == "tail" else int(base.split()[1]) - 1)
            along = i * seg + F[..., 0] * seg
            total = 4 * seg                                                       # a white and a black ring every 4 texels
            tx = np.floor(along * 2).astype(int) % 4
            white = (tx == 0) | (tx == 1)
            put(True, ramp(BLACK, 0.45 + 0.4 * s))
            put(white, ramp(WHITE, 0.72 + 0.35 * s))
            put(along > total - 1.6, ramp(BLACK, 0.35 + 0.4 * s))
            if f == "down":                                                         # the rings are broken below, as in life
                put(~white & (dz < 0.4), ramp(BLACK, 1.0))
            if "fur" in base:
                e = np.abs((F[..., 2] if f == "up" else F[..., 1]) - 0.5)
                edge = e > e.max() - 0.02
                keep = rng.random((h, w)) > 0.28
                out[..., 3] = np.where(edge & ~keep, 0, 255)
                if i == 3:
                    out[..., 3] = np.where((F[..., 0] > 0.86) & (e > 0.3), 0, out[..., 3])
                if i == 0:
                    out[..., 3] = np.where(along < 1.0, 0, out[..., 3])
            put(along < 0.7, ramp(GREY, 0.6 + 0.3 * s))
        if base in ("head", "mouth", "jaw", "nose", "ear", "cheek"):
            q = P @ H[:3, :3].T + H[:3, 3]
            hx, hy = q[..., 0], q[..., 1]
            put(True, ramp(GREY, 0.66 + 0.21 * s))
            if base == "head":
                eye_y = (hy > 1.0) & (hy < 2.0)
                if side:
                    put((hx < 2.0) & (hy < 2.5) & (hy > 0.5), ramp(WHITE, 0.85 + 0.2 * s))        # the pale ring round the eye
                    put((hy < 1.0), ramp(WHITE, 0.55 + 0.3 * s))                                   # cheek
                    put((hx < 0.5) & eye_y, EYE)
                    if not kit:                                                                    # large eye, lit brown at the back below
                        put((hx > 0.5) & (hx < 1.0) & eye_y, EYE)
                        put((hx > 0.5) & (hx < 1.0) & (hy > 1.0) & (hy < 1.5), (84, 64, 52))
                    put((hx > 2.0) & (hy > 0.5) & (hy < 2.0), ramp(GREY, 0.85 + 0.2 * s))
                if f == "west":
                    put((dz > 0.4) & (hy < 2.5), ramp(WHITE, 0.85 + 0.2 * s))
                    put((dz > 1.25) & eye_y, EYE)
                    put((dz < 0.3) & (hy < 3), ramp(GREY, 0.55 + 0.2 * s))
                    put(hy > 2.5, ramp(GREY, 0.55 + 0.2 * s))
                if kit and (side or f == "west"):                                                  # the adult's eye in a round spectacle, not a white mask
                    c = hx if side else 1.75 - dz                                                  # from the skull's corner
                    n_in = 1.5 if side else 1.0
                    put((c < 2.0) & (hy > 0.5) & (hy < 2.5), ramp(BUFF, 0.62 + 0.2 * s))
                    ring = (c < n_in) & (hy > 0.5) & (hy < 2.5)
                    corner = (c > n_in - 0.5) & ((hy < 1.0) | (hy > 2.0))
                    put(ring & ~corner, ramp(WHITE, 0.62 + 0.2 * s))
                    put((c < (1.0 if side else 0.5)) & eye_y, EYE)
                    if side:
                        put((hx > 0.5) & (hx < 1.0) & (hy > 1.0) & (hy < 1.5), (84, 64, 52))
                    else:
                        put((dz < 0.3) & (hy < 2.5), ramp(GREY, 0.60 + 0.2 * s))
                if f == "down":
                    put(True, ramp(WHITE, 0.5 + 0.3 * s))
            if base == "mouth":
                put(True, ramp(WHITE, 0.80 + 0.2 * s))
                if top:
                    put(True, ramp(GREY, 0.70 + 0.2 * s))
                    put(dz > 0.4, ramp(GREY, 0.35 + 0.2 * s))
                if side:
                    put((F[..., 1] > 0.5) & (F[..., 0] > 0.3), ramp(GREY, 0.30 + 0.2 * s))           # dark whisker patch
            if base == "jaw":
                put(True, ramp(WHITE, 0.6 + 0.3 * s))
            if base == "nose":
                put(True, (112, 66, 62))
                if top:
                    put(True, (140, 88, 82))
                if kit:
                    put(True, (118, 94, 84) if top else (92, 70, 62))
            if base == "ear":
                put(True, ramp(GREY, 0.70 + 0.2 * s))
                if f == "west":
                    put(True, ramp(WHITE, 0.55 + 0.2 * s))
                    put((np.abs(F[..., 2] - 0.5) < 0.26) & (F[..., 1] < 0.75), (190, 146, 130))
                    put((np.abs(F[..., 2] - 0.5) < 0.26) & (F[..., 1] < 0.26), (132, 98, 86))
                if f in ("west", "east"):                                                         # rounded: the top corners cut
                    out[..., 3] = np.where((F[..., 1] > 0.75) & (np.abs(F[..., 2] - 0.5) > 0.26), 0, 255)
                if top:
                    put(True, ramp(WHITE, 0.6))
                    out[..., 3] = np.where(np.abs(F[..., 2] - 0.5) > 0.26, 0, 255)
                if side:
                    put(True, ramp(WHITE, 0.35))
                    out[..., 3] = np.where(F[..., 1] > 0.75, 0, 255)
            if base == "cheek":
                put(True, ramp(WHITE, 0.6 + 0.4 * s))
                free = F[..., 2] if n[0] == "L" else 1 - F[..., 2]
                cut = np.array([0.5, 0, 0.5, 0])[np.arange(h) % 4][:, None]
                out[..., 3] = np.where(free > 1 - cut, 0, 255)
        return out
    return paint


def build(kit=False):
    rig = L.Rig(parts(kit))
    at = L.Atlas(rig)
    return rig, at, at.image(painter(rig, kit, 21 if not kit else 23))


def main():
    from make_badger_anim import ringtail_animations
    TEX.mkdir(parents=True, exist_ok=True)
    for kit in (False, True):
        rig, at, img = build(kit)
        name = "baby" if kit else "adult"
        img.save(TEX / f"{name}.png")
        L.save(rig.shape(at, f"realworldassets:entity/animal/ringtail/{name}", ringtail_animations(rig, kit)), SHAPES / f"{name}.json")
        c = np.concatenate(list(rig.corners().values()))
        print(name, "skin", img.size, "boxes", len(rig.order), "low", c[:, 1].min().round(2), "high", c[:, 1].max().round(2),
              "x", c[:, 0].min().round(2), c[:, 0].max().round(2))


if __name__ == "__main__":
    main()
