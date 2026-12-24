"""The cougar kitten, rebuilt 2026-12-21 (docs/reviews/graphics/cats-pronghorn-f3.md) on make_badger_lib's rig: its own proportions, not a
scaled adult (photos kitten-face, kitten-sitting, kitten-front-walking): a big round head with big round ears and a short muzzle, a short
round body, short thick legs on big paws, a thick tail; buff-grey with dark brown spots, a ringed tail, blue-grey eyes.

Element names are the wolf pup's (body, neck, head, mouth, nose, jaw, ears, Eye*, legs, feet, abdomen, tail, tail end), so the pup's
animations as cougar_shape.cougar_kitten keeps them drive it. Imported by make_cougar_body.py, which writes the files."""
import copy
import math

import numpy as np

import make_badger_lib as L
from make_badger_lib import mirror, part, ramp, smooth, strokes
from make_cougar_body import CREAM, DARK, NOSE, TAWNY, empty, grad, limb, patches
from make_badger_lib import rot
from make_rodents_f3 import mass     # the rolled-slab octagon (the whales', seals', rodents' and pronghorn's)

BUFF = [(96, 78, 60), (124, 102, 80), (150, 126, 100), (172, 148, 120), (192, 170, 142), (210, 192, 166), (226, 212, 190)]
SPOT = [(76, 57, 43), (90, 69, 52), (106, 84, 64)]


def _desat(cols, k):
    """The colours at k of their saturation, about their own luminance."""
    out = []
    for c in cols:
        c = np.asarray(c, float)
        lum = c @ np.array([0.299, 0.587, 0.114])
        out.append(tuple(int(round(v)) for v in lum + k * (c - lum)))
    return out


# f3-10 (run f3-9: a grey tabby house cat): the ground the adult's tan at 70 % of its saturation; BUFF (the f3-9 grey buff) stays for
# the lower legs, the paws and the belly's edge; the spots crisp and small, near black-brown
KTAN = _desat(TAWNY, 0.7)
KSPOT = [(34, 25, 20), (46, 34, 26), (60, 45, 34)]
EYE = [(92, 112, 128), (118, 138, 152)]
KNOSE = [(180, 138, 122), (194, 152, 134)]    # pink-tan, a step lighter than the adult's (f3-8: no red)


OCT_KIT = dict(top=0.55, bot=0.5, rt=40, rb=36)
TRUNK = ("body", "abdomen", "rump")
FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def barrel(name, parent, pivot, size, off, rz, oct):
    """A trunk box given as a part (joint, size, low corner from the joint, rz) built as make_rodents_f3.mass's octagon."""
    centre = np.array(pivot, float) + rot(0, 0, rz) @ (np.array(off, float) + np.array(size, float) / 2)
    return mass(name, parent, pivot, centre, size, rz, oct)


def facing(M, name, face):
    """(side, top, down) of a face by its world normal: the rolled slabs' faces are named by the box, not by where they look."""
    nrm = M[name][:3, :3] @ np.array(FACE_N[face], float)
    nrm /= np.linalg.norm(nrm)
    return abs(nrm[2]) > 0.7, nrm[1] > 0.7, nrm[1] < -0.7


def kitten_parts():
    P = []
    a = P.append
    # trunk: the chest the root (the pup's 'body'), the abdomen behind it a little lower at the back, a round rump
    # f3-9 (run f3-8: a hard-edged crate from the side): each trunk box an octagon in section, its long edges under roof and bilge
    # rolls (rolled slabs a sin(angle) + 0.25 thick), cut deeper than the adult's for a round kitten; the chest's top front rolled too
    # (the shoulder into the neck), the rump's top rear (the round seat). Joints, sizes and names as before.
    P += barrel("body", None, (6.6, 5.4, 8), (4.8, 4.5, 4.6), (-2.8, -2.5, -2.3), 4, {**OCT_KIT, "free_front": 1, "front": 1})
    P += barrel("abdomen", "body", (8.0, 5.6, 8), (4.4, 4.2, 4.4), (0.0, -2.3, -2.2), -4, {**OCT_KIT, "back": 1, "re": 30})
    # the rump longer and lower than f3-8's (1.8 x 3.6, its top a block above the back's end): a seat sloping down from the back, its
    # top rear rolled steeply
    P += barrel("rump", "abdomen", (12.0, 5.5, 8), (2.6, 3.3, 4.0), (-1.0, -2.0, -2.0), -14, {**OCT_KIT, "free_back": 1, "back": 1, "re": 50})
    # neck short and thick, the head big and round, a short broad muzzle, the nose pad on its front
    a(part("neck", "body", (4.6, 6.4, 8), (2.8, 3.2, 3.6), (-2.2, -1.4, -1.8), (0, 0, -18)))
    a(part("head", "neck", (3.0, 7.8, 8), (3.6, 3.5, 4.6), (-3.2, -1.7, -2.3), (0, 0, 3)))
    a(part("mouth", "head", (0.1, 7.0, 8), (0.9, 1.4, 2.6), (-0.9, -0.8, -1.3), (0, 0, 10)))
    a(part("nose", "mouth", (-0.8, 7.4, 8), (0.25, 0.5, 1.0), (-0.12, -0.5, -0.5), (0, 0, 10)))
    # f3-5: the nose an inverted triangle, 2 texels over a 1-texel point
    a(part("nose tip", "nose", (-0.8, 7.4, 8), (0.25, 0.5, 0.5), (-0.12, -1.0, -0.25), (0, 0, 10)))
    a(part("jaw", "mouth", (0.3, 6.3, 8), (0.9, 0.5, 1.8), (-0.9, -0.35, -0.9), (0, 0, 6)))
    ear = part("L ear", "head", (1.9, 9.4, 8 + 1.45), (0.5, 1.5, 2.0), (-0.25, -0.1, -1.0), (14, 14, -6))
    P += [ear, mirror(ear)]
    # eyes: the open eye on a plane just in front of the face (EyeXhigh), which `sleep` pushes 0.1 back into the head, where the face
    # shows a closed lid; EyeXlow an empty joint
    for s, sz in (("L", 1), ("R", -1)):
        ez = 8 + sz * 1.15
        a(empty(f"Eye{s}low", "head", (-0.15, 8.4, ez)))
        a(part(f"Eye{s}high", f"Eye{s}low", (-0.29, 8.4, ez), (0, 1.0, 1.0), (0, -0.5, -0.5), (0, 0, 3), faces=["west"]))
    # legs: short and thick, big paws
    zf, zh = 1.4, 1.5
    legs = [
        limb("L front leg", "body", (5.6, 5.2), (5.8, 2.6), 2.2, 1.9, 8 + zf, et=0.8, eb=0.3),
        limb("L front feet", "L front leg", (5.8, 2.8), (5.6, 0.9), 1.8, 1.8, 8 + zf, et=0.3, eb=0.2),
        part("L front paw", "L front feet", (6.4, 1.1, 8 + zf), (2.6, 1.1, 2.1), (-2.4, -1.1, -1.05)),
        limb("L back leg", "abdomen", (11.4, 5.8), (10.7, 2.8), 2.6, 1.7, 8 + zh + 0.25, et=0.6, eb=0.3),
        limb("L back feet", "L back leg", (11.0, 3.0), (11.6, 0.9), 1.7, 1.7, 8 + zh, et=0.3, eb=0.2),
        part("L back paw", "L back feet", (12.3, 1.1, 8 + zh), (2.6, 1.1, 1.9), (-2.4, -1.1, -0.95)),
    ]
    for q in legs:
        P += [q, mirror(q)]
    # tail: thick, hanging, the end curling up
    a(part("tail", "rump", (13.0, 6.2, 8), (3.6, 1.6, 1.6), (-0.3, -0.8, -0.8), (0, 0, -58)))
    tx, ty = 13.0 + 3.2 * math.cos(math.radians(-58)), 6.2 + 3.2 * math.sin(math.radians(-58))
    a(part("tail end", "tail", (tx, ty, 8), (3.2, 1.5, 1.5), (-0.2, -0.75, -0.75), (0, 0, -12)))
    return P


def _spots(P, cell, seed, rmin, rmax, keep=0.8):
    """1 where a dark spot falls: one jittered centre a lattice cell (cell units), radius rmin..rmax, `keep` of the cells."""
    from make_coyote_cougar_lib import hash01
    q = P / cell
    i = np.floor(q).astype(np.int64)
    out = np.zeros(P.shape[:-1], bool)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz])
                h = [hash01(c[..., 0] + seed, c[..., 1] + 3 * k, c[..., 2] + 7 * k) for k in range(5)]
                ctr = (c + np.stack([0.2 + 0.6 * h[0], 0.2 + 0.6 * h[1], 0.2 + 0.6 * h[2]], -1)) * cell
                r = rmin + (rmax - rmin) * h[3]
                out |= (np.linalg.norm(P - ctr, axis=-1) < r) & (h[4] < keep)
    return out


def _spotd(P, cell, seed, rmin, rmax, keep=0.8):
    """Distance to the nearest spot centre over its radius (< 1 inside a spot): the same lattice as _spots, for soft round edges."""
    from make_coyote_cougar_lib import hash01
    q = P / cell
    i = np.floor(q).astype(np.int64)
    out = np.full(P.shape[:-1], 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz])
                h = [hash01(c[..., 0] + seed, c[..., 1] + 3 * k, c[..., 2] + 7 * k) for k in range(5)]
                ctr = (c + np.stack([0.2 + 0.6 * h[0], 0.2 + 0.6 * h[1], 0.2 + 0.6 * h[2]], -1)) * cell
                r = rmin + (rmax - rmin) * h[3]
                d = np.linalg.norm(P - ctr, axis=-1) / r
                out = np.where(h[4] < keep, np.minimum(out, d), out)
    return out


def kitten_painter(rig, seed=11):
    MK = rig.matrices()
    HI = np.linalg.inv(MK["head"])
    hs = rig.parts["head"]["size"]

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L ").replace("EyeR", "EyeL"))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        X, Y, dz = P[..., 0], P[..., 1], np.abs(P[..., 2] - 8)
        side, top, down = f in ("north", "south"), f == "up", f == "down"
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s0 = strokes(w, h, rng, slant=0, length=(2, 4), horizontal=side or top or down, mix=0.3)
        s = 0.5 * s0 + 0.5 * patches(P, 3.0, seed)

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        def blend(wt, col):
            wt = np.broadcast_to(np.asarray(wt, float), (h, w))[..., None]
            out[..., :3] = out[..., :3] * (1 - wt) + np.broadcast_to(col, (h, w, 3)) * wt

        base = n.replace("L ", "").replace("R ", "")
        if base.split(" ")[0] in TRUNK and base not in TRUNK:
            side, top, down = facing(MK, n, f)
            base = base.split(" ")[0]           # f3-9: the rolls and the top and under boxes wear their mass's coat
        lvl = 0.64 - 0.16 * smooth(6.0, 9.5, Y) + (-0.08 if top else 0)
        put(True, grad(KTAN, lvl + 0.12 * s))
        # sparse fine ticking: single texels a shade darker
        put(rng.random((h, w)) < 0.06, grad(KTAN, lvl - 0.2))
        Pm = P.copy()
        Pm[..., 2] = np.abs(P[..., 2] - 8)     # the same spots on both sides
        trunk = base in ("body", "abdomen", "rump", "neck")
        if trunk or base in ("front leg", "back leg", "front feet", "back feet"):
            # the lower legs greyer, the belly a greyish cream
            blend(0.6 * smooth(3.4, 1.4, Y), grad(BUFF, 0.6 + 0.12 * s))
            put((Y + 0.6 * s < 3.6) | down, grad(CREAM, 0.5 + 0.15 * s))
            blend(0.35 * ((Y + 0.6 * s < 3.6) | down), grad(BUFF, 0.78 + 0.08 * s))
            # f3-10: small crisp dark spots (f3-9's were big soft blotches), 1-2 texels, in rough rows along the flanks and back: a
            # lattice 1.5 long by 1.1 high, one spot a cell, jittered, three in four kept
            Ps = Pm / np.array([1.5, 1.1, 1.5])
            sd = _spotd(Ps, 1.0, seed, 0.22, 0.32, 0.75)
            # not on the faces looking forward or back (the chest front, the rear, the rolls' narrow ends): there a spot drew a
            # black blot across the few texels of a narrow end
            spot = (sd < 1.0) & (Y > 3.2) & (abs(t["N"][0]) < 0.7)
            if base in ("front leg", "back leg", "front feet", "back feet"):
                spot = (sd < 0.8) & (Y > 2.0) & (abs(t["N"][0]) < 0.7)      # fewer and smaller down the legs
            put(spot, ramp(KSPOT, 0.3 + 0.5 * s))
            if top and trunk:
                put(dz + 0.4 * s < 0.6, grad(KTAN, 0.3 + 0.1 * s))
            inner = (f == "north" and n.startswith("L ")) or (f == "south" and n.startswith("R "))
            if base == "back leg" and side and not inner:
                # the haunch's edges only: a lit front column and a shaded trailing one (the coat runs across it)
                c = out[..., :3]
                c[F[..., 0] < 1.0 / w] *= 1.06
                c[F[..., 0] > 1 - 1.0 / w] *= 0.92
                out[..., :3] = np.clip(c, 0, 255)
        if base in ("front paw", "back paw"):
            put(True, grad(BUFF, 0.72 + 0.1 * s))
            if f == "west":
                put((np.arange(w)[None, :] % 2 == 1) & (F[..., 1] < 0.7), grad(BUFF, 0.45))
            if down:
                put(True, SPOT[0])
        if base.startswith("tail"):
            # rings: dark bands across, the end dark
            along = np.linalg.norm(P[..., :2] - rig.parts["tail"]["pivot"][:2], axis=-1)
            put(((along + 0.3 * s) % 1.5) < 0.55, ramp(KSPOT, 0.4 + 0.5 * s))
            if base == "tail end":
                put(F[..., 0] + 0.1 * s > 0.62, ramp(KSPOT, 0.2 + 0.4 * s))
        if base in ("head", "mouth", "jaw", "nose", "nose tip", "ear"):
            q = P @ HI[:3, :3].T + HI[:3, 3]
            hx, hy, hz = q[..., 0], q[..., 1], q[..., 2] - hs[2] / 2
            az = np.abs(hz)
            put(True, grad(KTAN, 0.6 + 0.1 * s - 0.08 * (hy > 2.6)))
            if base == "head":
                # forehead: two thin lines (1 texel, f3-10; f3-9's alternate columns made a dark block) and small spots; one thin
                # dark streak back over each cheek
                if top or f == "west":
                    blend(0.75 * ((az > 0.3) & (az < 0.8) & (hy > 2.8) & (hx < 1.4)), ramp(SPOT, 0.3 + 0.4 * s))
                    put(_spots(np.abs(q), 0.9, seed + 6, 0.18, 0.26, 0.5) & (az > 0.9) & (hy > 2.8), ramp(KSPOT, 0.5))
                if f == "west":
                    put((az > 0.55) & (az < 1.75) & (hy > 1.3) & (hy < 1.8), grad(CREAM, 0.7))                # pale under the eye
                    put((az > 0.55) & (az < 1.75) & (hy > 1.8) & (hy < 2.3), grad(KTAN, 0.35 + 0.05 * s))       # the closed lid line (sleep)
                    blend(0.8 * ((az > 0.2) & (az < 0.55) & (hy > 1.3) & (hy < 1.8)), ramp(SPOT, 0.3))       # tear line, 1 texel
                    put((az > 1.9), grad(CREAM, 0.6 + 0.2 * s))
                if side:
                    put((hy < 1.5) & (hx < 2.0), grad(CREAM, 0.6 + 0.2 * s))
                    put((hy > 1.1) & (hy < 1.6) & (hx > 0.8) & (hx < 2.4), ramp(KSPOT, 0.6 + 0.3 * s))         # the cheek streak, 1 texel
                    put(_spots(np.abs(q), 0.9, seed + 4, 0.18, 0.26, 0.5) & (hy > 2.0), ramp(KSPOT, 0.5))
                if down:
                    put(True, grad(CREAM, 0.7 + 0.15 * s))
            if base in ("mouth", "jaw"):
                put(True, grad(CREAM, 0.75 + 0.2 * s))
                if base == "jaw" and top:
                    put(True, grad(DARK, 0.5))                  # f3-8: the seam under the lip dark, as the adult's
                if base == "mouth":
                    # f3-8, as the adult's, softer: white upper lip, the bridge buff above the nose, a soft dark whisker-base patch
                    # each side, a thin dark lip line, no red
                    tan = grad(KTAN, 0.62 + 0.1 * s)
                    put(True, grad(CREAM, 0.80 + 0.12 * s))
                    blk = ramp(SPOT, 0.0)
                    if top:
                        put(True, tan)
                        put(az < 0.5, grad(KTAN, 0.54 + 0.1 * s))
                    if f == "west":
                        put((az < 0.5) & (F[..., 1] > 0.66), grad(KTAN, 0.56 + 0.1 * s))
                        blend(0.4 * ((az > 1.05) & (F[..., 1] > 0.66)), tan)
                        blend(0.7 * ((az > 0.55) & (az < 1.05) & (F[..., 1] > 0.33) & (F[..., 1] < 0.66)), blk)
                        blend(0.25 * ((az > 1.05) & (F[..., 1] > 0.33) & (F[..., 1] < 0.66)), blk)
                        blend(0.35 * ((az < 0.55) & (F[..., 1] < 0.33)), grad(DARK, 0.5))     # the lip line, faint (a kitten's is small)
                    if side:
                        put(F[..., 1] > 0.66, tan)
                        blend(0.65 * ((F[..., 1] > 0.33) & (F[..., 1] < 0.66) & (F[..., 0] < 0.5)), blk)
            if base in ("nose", "nose tip"):
                put(True, ramp(KNOSE, 0.5 + 0.5 * s))
                if f != "west":
                    put(True, grad(DARK, 0.5))
            if base == "ear":
                put(True, ramp(KSPOT, 0.4 + 0.4 * s))           # dark backs
                if f == "west":
                    put(True, grad(CREAM, 0.45 + 0.2 * s))
                    put((F[..., 2] < 0.15) | (F[..., 2] > 0.85) | (F[..., 1] > 0.85), grad(BUFF, 0.3))
        if base.startswith("Eye") and base.endswith("high"):
            # 2 x 2 texels: blue-grey, one dark texel (the pupil), as vanilla's young
            out[..., :3] = EYE[1]
            ii = 0 if n.startswith("EyeL") else w - 1
            out[0, ii, :3] = (40, 44, 52)
            out[1, :, :3] = EYE[0]
        return out
    return paint


def build_kitten():
    import cougar_shape
    old = cougar_shape.cougar_kitten()
    rig = L.Rig(kitten_parts())
    at = L.Atlas(rig)
    img = at.image(kitten_painter(rig))
    return rig, at, img, copy.deepcopy(old["animations"])
