"""Paints the bobcat (Lynx rufus) skins for the optional "Fauna of the Stone Age: Felinae" mod: the bobcat reuses Felinae's Canada lynx
shape, so it needs a texture on that shape's uv layout.

    tools/.venv/Scripts/python.exe -P tools/assets/fauna/make_bobcat.py [path/to/lynxcanadensis-adult.json] [--preview DIR]

Writes in realworldassets/assets/felinae/textures/entity/animal/mammal/felinae/:
    lynxrufus-adult.png, lynxrufus-baby.png   same size as the lynx skins

Nothing of Felinae's pixels is used (it states no licence): the shape's uv rectangles say where every face sits, the lynx skin's alpha is
read only as a face mask (whiskers, cheek fuzz and ear tufts are cut-outs), and every colour is painted here, texel by texel, from the
texel's rest-pose position on the animal (equid_paint.paint), so spots, bars and the dorsal line run on across box edges.

The cat: tawny to grey-brown back (the Pacific forms are warmer and heavily marked), white underparts and inner legs with bold black spots,
black bars inside the forelegs, a white chin and throat, a ruff of black lines on the cheeks, black ear backs with a white spot, a short tail
barred on top with a black tip on top only and a white underside. The kitten is paler, fuzzier and more heavily spotted.
Deterministic (fixed seeds).
"""
import argparse
import json
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import equid_paint as ep  # noqa: E402

ROOT = HERE.parents[2]
# Felinae unpacked for comparison and testing only (reference/ is untracked; never copy its assets into ours)
DEFAULT_SHAPE = ROOT / "reference/mods/felinae/assets/felinae/shapes/entity/animal/mammal/felinae/lynxcanadensis-adult.json"
OUT = ROOT / "realworldassets" / "assets" / "felinae" / "textures" / "entity" / "animal" / "mammal" / "felinae"
PREVIEW = ROOT / "reference/photos/graphics/bobcat/preview"
ENTITYRENDER = ROOT / "tools" / "assets" / "entityrender.py"

# tone ramp: 0 = dorsal tawny-brown ... 1 = white underparts. Pacific coast form: warm, a little rufous
# r2 (bobcat-r2.md): a step darker and a little greyer (the game's daylight washed the r1 coat to pale tan beside Felinae's lynxes
# and the photos' rufous-brown), the whites cream, not paper (p98 245 -> about 225, the fox's 220)
# r2 batch 2 (run 46610): the batch 1 back read as a flat chocolate saddle; warmer, more rufous, a step lighter on top
# r2 batch 4 (coordinator on run 46027: dull next to the photos): in game the flank measured 102,71,45 where photo side-2's hip is
# 121,92,66, so the ramp goes about 6 % lighter and a touch more rufous
RAMP_ADULT = [(0.0, (130, 93, 62)), (0.22, (158, 114, 77)), (0.5, (182, 139, 96)), (0.75, (198, 168, 134)), (0.9, (216, 204, 184)),
              (1.0, (226, 220, 206))]
RAMP_BABY = [(0.0, (132, 100, 74)), (0.22, (158, 122, 90)), (0.5, (184, 150, 114)), (0.75, (208, 186, 154)), (0.9, (224, 214, 196)),
             (1.0, (232, 228, 218))]
DARK_BROWN = np.array([58, 40, 30.0])
BLACK = np.array([30, 24, 22.0])


def ramp(t, stops):
    xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][i] for s in stops]) for i in range(3)], -1)


def sstep(a, b, x):
    return ep.smoothstep(a, b, x)


def vnoise(P, scale, seed):
    """Smooth 3D value noise 0..1 on a lattice of `scale` model units."""
    q = P / scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ep.hash01(i[..., 0] + dx + seed * 7919, i[..., 1] + dy + seed * 104729, i[..., 2] + dz + seed * 1299709)
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + h * w
    return out


def spots(P, cs, seed, rmin, rmax, dens, aniso=(1, 1, 1), soft=0.5):
    """Coverage 0..1 of jittered round (or stretched) spots on a lattice of cs units, in 3D so they cross box edges."""
    q = P / cs
    base = np.floor(q).astype(np.int64)
    cov = np.zeros(P.shape[:-1])
    an = np.array(aniso, float)
    s = seed * 7919
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz])
                present = ep.hash01(c[..., 0] + s, c[..., 1], c[..., 2]) < dens
                jx = ep.hash01(c[..., 0], c[..., 1] + s, c[..., 2] + 11)
                jy = ep.hash01(c[..., 0] + 5, c[..., 1], c[..., 2] + s)
                jz = ep.hash01(c[..., 0] + 17, c[..., 1] + s, c[..., 2] + 3)
                rr = rmin + (rmax - rmin) * ep.hash01(c[..., 0] + 3, c[..., 1] + 9, c[..., 2] + s)
                ctr = (c + np.stack([0.15 + 0.7 * jx, 0.15 + 0.7 * jy, 0.15 + 0.7 * jz], -1)) * cs
                d = np.sqrt((((P - ctr) * an) ** 2).sum(-1))
                cov = np.maximum(cov, present * sstep(rr, rr * soft, d))
    return cov


def mixc(a, b, w):
    return a * (1 - w[..., None]) + b * w[..., None]


class Bobcat:
    def __init__(self, shape, kitten):
        self.kitten = kitten
        self.ramp = RAMP_BABY if kitten else RAMP_ADULT
        probe = {}

        def pf(c):
            P = c["P"].reshape(-1, 3)
            a = probe.setdefault(c["name"], [P.min(0), P.max(0)])
            a[0] = np.minimum(a[0], P.min(0)); a[1] = np.maximum(a[1], P.max(0))
            return np.zeros(c["P"].shape)
        self.size = (int(round(shape["textureWidth"] * 2)), int(round(shape["textureHeight"] * 2)))
        ep.paint(shape, 2, self.size, pf)
        b = probe["Body"]
        self.zmid = (b[0][2] + b[1][2]) / 2
        self.ybot, self.ytop = b[0][1], b[1][1]
        self.ear_z, self.ear_y = {}, {}
        for side, nm in (("R", "Right Ear"), ("L", "Left Ear")):
            if nm in probe:
                self.ear_z[side] = (probe[nm][0][2] + probe[nm][1][2]) / 2
                self.ear_y[side] = probe[nm][1][1]

    def flat(self, P, rgb):
        return np.broadcast_to(np.array(rgb, float), P.shape).copy()

    def face(self, c):
        P, L, n, name, face, rect = c["P"], c["L"], c["n"], c["name"], c["face"], c["rect"]
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        adz = np.abs(z - self.zmid)
        sgn = np.sign(self.zmid - z)
        inner = np.clip(n[2] * sgn, 0, 1)
        front = float(-n[0])
        k = self.kitten
        sd = zlib.crc32((name + face).encode()) & 0xFFFF
        h, w = rect[3] - rect[1], rect[2] - rect[0]
        low = vnoise(P, 2.2, 1)
        mid = vnoise(P, 0.9, 2)
        kw = lambda *keys: any(s in name for s in keys)  # noqa: E731
        torso = name in ("Body", "Abdomen", "Hip", "Neck", "Neck Upper", "Right Shoulder", "Left Shoulder")
        head = name in ("Head", "Forehead", "Nose Bridge", "Upper mouth", "Right jaw", "Left jaw", "Lower Jaw", "Chin")
        limb = kw("Leg", "Arm", "Foot", "Hand", "Toes", "Toe ", "Finger", "Thumb")
        hh = np.clip((y - self.ybot) / (self.ytop - self.ybot), 0, 1.2)

        # ---- eyes, nose, mouth, teeth: small parts painted flat
        if "pupil" in name:
            return self.flat(P, (14, 12, 10))
        if name in ("R Eye", "L Eye"):
            return self.flat(P, (186, 172, 58) if front > 0.3 else (130, 108, 52))
        if "Eyelid" in name:
            return self.flat(P, (96, 70, 50)) * (0.9 + 0.2 * mid[..., None])
        if name == "Nose":
            return self.flat(P, (156, 100, 92)) * (0.92 + 0.16 * mid[..., None])
        if name == "Nose lower":
            return self.flat(P, (98, 62, 56))
        if "Mouth inner" in name:
            return self.flat(P, (120, 62, 62))
        if "teeth" in name or "fang" in name:
            return self.flat(P, (234, 228, 208))
        if "Whiskers" in name:
            return self.flat(P, (228, 222, 210))
        if "Tuft" in name:
            return self.flat(P, (34, 26, 24))

        # ---- ears: black on the back with a white spot, tan fur inside
        if "Ear" in name:
            side = "R" if name.startswith(("Right", "R ")) else "L"
            col = self.flat(P, (168, 128, 92))
            if n[0] > 0.5:       # the back of the ear
                col = self.flat(P, (34, 27, 25))
                d = np.sqrt((z - self.ear_z.get(side, z)) ** 2 + ((y - (self.ear_y.get(side, 16.0) - 0.45)) * 0.85) ** 2)
                col = mixc(col, self.flat(P, (206, 198, 184)), sstep(0.78, 0.5, d) * 0.92)
            elif n[0] < -0.5:    # the inside: pinkish tan with pale fur
                col = self.flat(P, (188, 146, 118))
                col = mixc(col, self.flat(P, (232, 220, 204)), sstep(0.45, 0.8, mid) * 0.5)
            return col * (0.94 + 0.12 * mid[..., None])

        # ---- tail: local coordinates (L): x along the tail, tip at x = 1; top = up face
        if name.startswith("Tail"):
            if face == "up":
                topness = np.ones(L.shape[:-1])
            elif face == "down":
                topness = np.zeros(L.shape[:-1])
            else:
                topness = np.clip(L[..., 1], 0, 1)
            t = 0.08 + 0.32 * topness ** 0.8
            t = t + (1 - t) * sstep(0.62, 0.3, topness) * 0.95
            t = np.clip(t + 0.07 * (low - 0.5), 0, 1)
            col = ramp(t, self.ramp)
            lx = L[..., 0]
            if name == "Tail 3":
                bar = np.zeros(lx.shape)
                for cpos in (0.12, 0.36):
                    bar = np.maximum(bar, sstep(0.1, 0.03, np.abs(lx - cpos)))
                bar = bar * sstep(0.25, 0.55, topness) * (0.8 + 0.2 * mid)
                col = mixc(col, DARK_BROWN + 0 * P, bar * 0.85)
                tip = sstep(0.58, 0.68, lx) * sstep(0.3, 0.62, topness)
                col = mixc(col, BLACK + 0 * P, tip)
            elif name == "Tail 2":
                col = mixc(col, DARK_BROWN + 0 * P, sstep(0.55, 0.9, topness) * 0.5 * (lx > 0.5))
            return self.finish(col, sd, h, w, mid, 0.06)

        # ---- body tone: 0 dorsal ... 1 white
        if limb:
            lowness = sstep(8.5, 2.0, y)
            hcl = np.clip(hh, 0, 1)
            t = 0.1 + 0.32 * (1 - hcl) + 0.14 * lowness   # r2: the outer lower legs buff, not cream
            t = np.maximum(t, inner * (0.62 + 0.3 * lowness))
            if kw("Toe", "Finger", "Thumb"):
                t = np.maximum(t, 0.62)
            if n[1] < -0.5:
                t = np.maximum(t, 0.7)
            rufous = (1 - inner) * sstep(0.6, 0.3, t)    # photos: the outer legs and haunches carry the most rufous
        else:
            rufous = np.zeros(y.shape)
            lowness = np.zeros(y.shape)
            belly = sstep(0.4, 0.1, hh)
            # checklist 3 (FAUNA-2026-12-14.md): no hard pale band; the belly edge steps over one dithered texel row
            tx = np.floor(P * 2).astype(np.int64)
            dith = ep.hash01(tx[..., 0] + 31, tx[..., 1] * 3 + 7, tx[..., 2] + 101)
            edge = np.clip(4 * belly * (1 - belly), 0, 1)
            belly = np.where(edge > 0.35, np.where(dith < belly, np.maximum(belly, 0.75), np.minimum(belly, 0.3)), belly)
            t = 0.08 + 0.46 * (1 - np.clip(hh, 0, 1)) ** 1.25
            t = t + (1 - t) * belly
            if n[1] < -0.5:
                t = np.ones_like(t)
            if name in ("Neck", "Neck Upper", "Right Shoulder", "Left Shoulder"):      # chest and throat run up the front
                t = t + (1 - t) * sstep(0.2, 0.7, front) * sstep(0.9, 0.35, hh) * 0.9
            if name.endswith("Shoulder"):
                t = np.maximum(t, inner * 0.9)
        if head:       # muzzle, chin, throat and cheeks: white to cream; the crown tawny
            t = 0.06 + 0.42 * (1 - sstep(13.2, 15.6, y)) + 0.22 * sstep(0.2, 0.9, adz / 2.2)
            if name in ("Upper mouth", "Right jaw", "Left jaw"):
                t = np.maximum(t, 0.78)
            if name in ("Lower Jaw", "Chin") or n[1] < -0.5:
                t = np.ones_like(t) * 0.97
            if name == "Nose Bridge":
                t = np.maximum(t, 0.4)
        t = np.clip(t + 0.1 * (low - 0.5) + 0.05 * (mid - 0.5), 0, 1)
        if k:
            t = np.clip(t * 0.9 + 0.1, 0, 1)
        col = ramp(t, self.ramp)
        col = col * (1 + rufous[..., None] * np.array([0.05, -0.01, -0.07]))
        pale = sstep(0.68, 0.9, t)

        # ---- spots on the tawny parts (dark brown), bold black spots on the white
        if torso or limb:
            MID_BROWN = np.array([88, 62, 44.0])
            # r2: the photos' coat is small dense spots and short streaks, boldest on the lower flanks and the legs, fading on
            # the back (r1: sparse blotches of 2-3 texels)
            if limb and not kw("Foot", "Toes", "Toe ", "Finger", "Thumb", "Hand"):
                tan_s = spots(P, 1.05, 3, 0.36, 0.52, 0.7, aniso=(0.7, 1.3, 0.7), soft=0.55)
                big = np.zeros(y.shape)
            else:
                tan_s = spots(P, 0.95, 3, 0.34, 0.5, 0.72 if not k else 0.85, aniso=(0.6, 1.1, 0.9), soft=0.55)
                big = spots(P, 2.2, 4, 0.42, 0.6, 0.16 if not k else 0.3, aniso=(0.6, 1.0, 0.9), soft=0.6)
            flank = 0.72 + 0.28 * sstep(0.95, 0.55, np.clip(hh, 0, 1)) if not limb else 1.0
            tan_s = tan_s * (1 - pale) * (0.85 + 0.15 * mid) * (0.8 if n[1] > 0.5 else 1.0) * flank
            col = mixc(col, MID_BROWN + 0 * P, tan_s * 0.9)
            col = mixc(col, DARK_BROWN + 0 * P, big * (1 - pale) * 0.8 * flank)
            wht = spots(P, 1.1 if not k else 1.1, 8, 0.3, 0.48, 0.6 if not k else 0.7, aniso=(0.8, 1.0, 0.9), soft=0.6) * pale
            if limb:
                wht = wht * (0.5 + 0.5 * (1 - lowness))
            col = mixc(col, BLACK + 0 * P, wht * 0.95)
            if name in ("Body", "Abdomen", "Hip") and n[1] < -0.5:     # the belly: sparser, bolder
                col = mixc(col, BLACK + 0 * P, spots(P, 1.6, 12, 0.45, 0.75, 0.55, soft=0.6) * 0.9)
        # ---- spine
        if name in ("Body", "Abdomen", "Hip", "Neck", "Neck Upper", "Tail 1") and n[1] > 0.2:
            # checklist 7: not a strap: one texel wide, about 20 % darker than the coat, broken and fading
            dl = sstep(0.5, 0.2, adz + 0.2 * (mid - 0.5)) * (0.45 + 0.55 * sstep(0.25, 0.7, vnoise(P, 1.1, 5)))
            col = col * (1 - 0.22 * dl[..., None])
        # ---- bars inside the forelegs (black), short bars on the outer hind legs
        if "Arm" in name or ("Leg" in name and "Upper" not in name):
            per = 1.7
            ph = (y / per) % 1.0
            cell = np.floor(y / per).astype(int)
            wd = 0.32 + 0.12 * ep.hash01(cell, cell * 0 + 5, cell * 0 + 9)
            band = sstep(wd + 0.06, wd - 0.04, np.abs(ph - 0.5)) * (0.75 + 0.25 * mid)
            if "Arm" in name:
                band = band * inner * sstep(9.6, 8.4, y) * sstep(2.4, 3.4, y) * ("Lower" in name)
                col = mixc(col, BLACK + 0 * P, band * 0.9)
            else:
                band = band * inner * 0.7 * sstep(9.8, 7.5, y) * sstep(2.0, 4.0, y)
                col = mixc(col, DARK_BROWN + 0 * P, band * 0.8)
        # ---- the dark patch down the back of the hind foot (photos side-1, side-2: dark brown to black above the heel)
        if name in ("Right Foot", "Left Foot") and n[0] > 0.5:
            col = mixc(col, DARK_BROWN + 0 * P, sstep(1.6, 3.2, y) * (0.4 + 0.25 * mid))  # a dusky heel patch, not a sock
        # ---- head markings
        if head or name.endswith("Cheek Fuzz"):
            if name in ("Head", "Forehead", "Nose Bridge") and n[1] > 0.3:     # forehead stripes along the crown
                dash = sstep(0.3, 0.6, vnoise(P, 0.9, 6))
                st = np.maximum(sstep(0.36, 0.2, np.abs(adz - 0.95)), sstep(0.3, 0.15, np.abs(adz - 1.9)) * 0.8) * dash
                col = mixc(col, DARK_BROWN + 0 * P, st * 0.65)
            if name == "Head" and abs(n[2]) > 0.5:                    # cheek lines: two dark diagonals back from the eye
                for off in (0.0, 1.3):
                    ln = np.abs((y + (x + 4.0) * 0.55) - (12.6 + off))
                    col = mixc(col, BLACK + 0 * P, sstep(0.34, 0.14, ln) * 0.7 * np.clip(vnoise(P, 1.3, 7 + int(off * 3)) * 2 + 0.3, 0, 1))
            if name.endswith("Cheek Fuzz"):
                col = ramp(np.full(y.shape, 0.86) + 0.06 * (mid - 0.5), self.ramp)
                for fy in (0.32, 0.6):
                    col = mixc(col, BLACK + 0 * P, sstep(0.09, 0.03, np.abs(L[..., 1] - fy - 0.04 * (L[..., 2] - 0.5))) * 0.85)
                col = mixc(col, DARK_BROWN + 0 * P, sstep(0.82, 0.96, L[..., 2]) * 0.6)
            if name in ("Upper mouth", "Right jaw", "Left jaw") and abs(n[2]) > 0.5:     # whisker-pad spots
                sp = spots(P, 1.1, 9, 0.38, 0.5, 0.55, soft=0.6) * sstep(13.7, 13.3, y) * sstep(12.7, 13.0, y)
                col = mixc(col, BLACK + 0 * P, sp * 0.85)
            if name == "Nose Bridge":
                col = mixc(col, self.flat(P, (196, 150, 130)), sstep(-7.0, -7.3, x) * 0.5)
        return self.finish(col, sd, h, w, mid, 0.05 if not k else 0.075)

    def finish(self, col, sd, h, w, mid, amp):
        g = ep.stepped_grain((h, w), sd, amp=amp, strand=2, spread=5.0)
        col = col * g[..., None] * (0.95 + 0.1 * mid[..., None])
        return np.clip(col, 0, 255)


def swap_rotations(shape):
    """The game turns a face's uv by 90/270 the other way round from entityrender/equid_paint (run 20261214-215109-4710: the belly white
    landed on the top edge of the flanks; the lynx skin's own dark-back/light-belly columns agree). Swapping 90 and 270 makes paint()
    and the preview follow the game."""
    for e in ep.walk(shape["elements"]):
        for fc in (e.get("faces") or {}).values():
            if fc.get("rotation") in (90, 270):
                fc["rotation"] = 360 - fc["rotation"]
    return shape


def make(shape_path, out_png, kitten, lynx_png):
    shape = swap_rotations(json.load(open(shape_path)))
    b = Bobcat(shape, kitten)
    img = ep.paint(shape, 2, b.size, b.face)
    img = ep.bleed(img, 2)
    mask = np.array(Image.open(lynx_png).convert("RGBA"))[..., 3]
    assert mask.shape == img.shape[:2], (mask.shape, img.shape)
    painted = np.zeros(img.shape[:2], bool)
    for e in ep.walk(shape["elements"]):
        for f, fc in (e.get("faces") or {}).items():
            if ep.enabled(fc):
                u1, v1, u2, v2 = fc["uv"]
                painted[int(round(min(v1, v2) * 2)):int(round(max(v1, v2) * 2)), int(round(min(u1, u2) * 2)):int(round(max(u1, u2) * 2))] = True
    img[..., 3] = np.where(painted & (mask >= 128), 255, 0)
    out = np.clip(np.round(img), 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(out_png)


def render(shape_path, tex, out, views="side,three,front"):
    cmd = [sys.executable, "-P", str(ENTITYRENDER), "--shape", str(shape_path), "--tex", str(tex), "--views", views, "--out", str(out),
           "--ppb", "300", "--win", "2.4x1.7", "--flip"]
    subprocess.run(cmd, check=True)


SCENARIO = ROOT / "tools" / "clientrig" / "scenarios" / "fauna-bobcat.yaml"
FEL = "felinae:felinae-"


# the real eye height over an open_plots floor with cam_drop 2.5 (new-mustelids, commit 481b527e: the 2.6 fauna_pens assumes put
# every subject about 0.31 blocks high in frame)
EYE = 2.29


def _poses(d, mid, which=("side", "34front"), eye=EYE):
    """open_plots poses round an animal spawned facing south: side (camera east looking west), 34front (south-east looking
    north-west), front (south looking north), rear (north looking south); pitched at the animal's middle `mid` over the floor."""
    import math
    p = round(-math.degrees(math.atan2(eye - mid, d)), 1)
    a = round(d / math.sqrt(2), 2)
    allp = {"side": (d, 0, 270), "34front": (a, a, 315), "front": (0, d, 0), "rear": (0, -d, 180)}
    return [(w, *allp[w], p) for w in which]


def _lineup(lat, lon, name, codes, gap, d, mid, fov, eye=EYE):
    """All `codes` on one plot in a row running north-south (each facing south, nose to tail), seen broadside from the east: the
    plate pattern with one plate and one spawn-and-freeze step for the row."""
    import math
    sys.path.insert(0, str(HERE))
    import fauna_pens as fp
    dlon = fp.lon_per_block(lat)
    p = round(-math.degrees(math.atan2(eye - mid, d)), 1)
    n = len(codes)
    seq = []
    for i, c in enumerate(codes):
        z = (i - (n - 1) / 2) * gap
        seq += [f"/entity spawnat {c} 1 ~{-d:g} ~0.3 ~{z:g} 0", f"/entity cmd e[type={c},range=20,alive=true] rmbh taskai"]
    g = 10
    return [f"# lineup plot: {name}",
            f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5", "- sleep: 1000",
            "- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-6 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
            "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
            f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~6 ~{g}", "- bot: cmd /we delete", "- bot: cmd /we clear",
            f"- bot: fov {fov}", "- bot: cmd /entity cmd e[range=60] kill", "- sleep: 600",
            f"- bot: cmd /rw tp {lat:.6f} {lon + d * dlon:.6f} 3.5", "- sleep: 1000",
            f"- bot: cmd /we select ~{-d - 6:g} ~-3 ~-6 ~{-d + 6:g} ~0 ~6", "- bot: cmd /we delete", "- bot: cmd /we clear", "- sleep: 300",
            "- bot: cmd /tp ~ ~-2.5 ~", "- sleep: 600", f"- bot: look 270 {p:g}", "- sleep: 500",
            f"- shot: {name}-plate", f"- bot: cmdseq 120 {' || '.join(seq)}", "- sleep: 900", f"- shot: {name}"]


def scenario():
    """fauna-bobcat.yaml: our bobcat (Felinae lynxrufus) beside Felinae's own Canada and Eurasian lynx (the module's painting is the
    style bar for this shape) and vanilla's red fox for scale, on open plots (fauna_pens.open_plots, the shot template's plate
    pattern) on the beach south of Waldport; day (11:00) and dusk (19:10; run 46610's 20:00 was night)."""
    sys.path.insert(0, str(HERE))
    import fauna_pens as fp
    B = f"{FEL}adult-male-lynxrufus"
    # run 46610: every adult's side pose at one distance and fov (5.2 blocks, fov 32), so the side shots compare sizes directly
    # (the lineup did not hold: the lynxes went for the fox in the 0.1 s before their AI came off); the first plot (44.3706) sat
    # in a hollow and lost the male's shots, so the plots start two further south
    S = 5.2
    # run 61272: four shots just under shotcheck's 3 % at fov 32 (a cat lying down is small), the kitten walks out of the three-quarter
    # frame: fov 28 for the adults (sizes still compare: one distance, one fov), the kitten's three-quarter from further off
    day = [("bobcat-01-male", B, 28, _poses(S, 0.38, ("side",)) + _poses(4.6, 0.35, ("34front", "front", "rear"))),
           ("bobcat-02-female", f"{FEL}adult-female-lynxrufus", 28, _poses(S, 0.35, ("side",)) + _poses(4.4, 0.33, ("34front",))),
           ("bobcat-03-kitten", f"{FEL}baby-female-lynxrufus", 26, _poses(3.4, 0.2, ("side",)) + _poses(4.2, 0.2, ("34front",))),
           ("bobcat-04-canadalynx", f"{FEL}adult-male-lynxcanadensis", 28, _poses(S, 0.38, ("side",)) + _poses(4.8, 0.38, ("34front", "front"))),
           ("bobcat-05-eurasianlynx", f"{FEL}adult-male-lynxlynx", 28, _poses(S, 0.42, ("side",))),
           ("bobcat-06-fox", "game:fox-red-adult-male", 28, _poses(S, 0.3, ("side",)))]
    dusk = [("bobcat-11-dusk-male", B, 28, _poses(S, 0.38, ("side",)) + _poses(4.6, 0.35, ("34front",))),
            ("bobcat-12-dusk-canadalynx", f"{FEL}adult-male-lynxcanadensis", 28, _poses(S, 0.38, ("side",)))]
    row = [B, f"{FEL}adult-male-lynxcanadensis", f"{FEL}adult-male-lynxlynx"]
    lat0, lon, step = 44.3706 - 48 * fp.LAT_PER_BLOCK, -124.0925, 24
    kw = dict(cam_drop=2.5, freeze_ms=100, settle_ms=900, purge=4, freeze_seq=True)   # (run 46027: a lynx and the kitten walked off in 0.15 s)
    L = ["# Our bobcat (Felinae lynxrufus: patches/felinae-bobcat.json, skin by tools/assets/fauna/make_bobcat.py) beside Felinae's own",
         "# Canada lynx and Eurasian lynx and vanilla's red fox, side, three-quarter, front and rear, day and dusk (docs/reviews/graphics/",
         "# bobcat-r2.md). Generated by: tools/.venv/Scripts/python.exe -P tools/assets/fauna/make_bobcat.py --scenario",
         "# The shot template's plate pattern on open plots (fauna_pens.open_plots). Needs Felinae in the Mods dir:",
         "#   tools/clientrig/queue.sh add tools/clientrig/scenarios/fauna-bobcat.yaml <out dir> \"<session>\" \"\" \"\" \"REALWORLD_RIG_MODS=<mods dir>\"",
         "- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 64", "- bot: cmd /time setmonth jul",
         "- bot: cmd /time set 11:00", "- bot: cmd /time stop", "- bot: cmd /weather acp 0",
         "- expect_no_startup_issues:",
         "  known: vanilla logs \"RebuildLandClaimPartitions, but RegionSize is 0\" at every client start, in every scenario",
         "- expect_no_log: felinae-bobcat.json", "- expect_no_log: Exception", "- expect_no_log: Missing mapping for texture",
         "- expect_no_log: could not be read", "- expect_no_log: Could not find shape",
         "- cmd: /giveblock game:rock-granite 1", "- cmd: /giveblock game:sand-sandstone 1",
         # a hover start (Rig notes: a /rw tp at 3 or lower runs ClearArrival, which can dig the first plot too deep)
         f"- cmd: /rw tp {lat0:.6f} {lon} 3.5", "- bot: ready 64", "- sleep: 2000",
         # a throwaway first spawn (new-mustelids 481b527e, our run 46610: a run's first subject often spawns, loses its AI and is
         # gone); the first plot's kill takes it
         f"- bot: cmd /entity spawnat {B} 1 ~3 ~1 ~3 0", "- sleep: 2500"]
    # run 46027: the first plot of a run is still a pit with the subject lost at the frame's foot (both runs, at either latitude):
    # a levelling-only first plot (no poses, no shots) takes whatever goes wrong there
    day = [("bobcat-00-warmup", B, 32, [])] + day
    L += fp.open_plots(lat0, lon, step, day, **kw)
    i = len(day)
    L += _lineup(lat0 - i * step * fp.LAT_PER_BLOCK, lon, "bobcat-07-lineup", row, 2.4, 9.0, 0.4, 40)
    L += ["# dusk", "- bot: cmd /time set 19:10", "- sleep: 1500"]
    lat_d = lat0 - (i + 1) * step * fp.LAT_PER_BLOCK
    L += fp.open_plots(lat_d, lon, step, dusk, **kw)
    L += _lineup(lat_d - len(dusk) * step * fp.LAT_PER_BLOCK, lon, "bobcat-17-dusk-lineup", row, 2.4, 9.0, 0.4, 40)
    SCENARIO.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", SCENARIO, len(L), "lines")


def check(shape_path):
    """stylecheck's entity numbers (tools/assets/stylecheck.py; it does not see the felinae domain) for our bobcat skins and
    Felinae's own lynx skins on the same shape, against vanilla's mammal bands, with the vd (0 = vanilla)."""
    sys.path.insert(0, str(HERE.parent))
    import stylecheck as sc
    keys = sc.STATS + ["dens"]

    def st(f, shape):
        s = sc.stats(f)
        d = sc.shape_density(str(shape)) * Image.open(f).width / json.load(open(shape))["textureWidth"]
        s["dens"] = d
        s["loc"] = s["loc"] * 16.0 / d
        return s

    def vst_of(f):
        s = sc.stats(f)
        d = sc.entity_density(f)
        if not s or not d:
            return None
        s["dens"] = d
        s["loc"] = s["loc"] * 16.0 / d
        return s
    vst = [s for s in (vst_of(f) for f in sc.NEW_KINDS["entity"][0]()) if s]
    bands = {k: sc.band([s[k] for s in vst]) for k in keys}
    med = {k: float(np.median([s[k] for s in vst])) for k in keys}
    spread = {k: float((np.percentile([s[k] for s in vst], 90) - np.percentile([s[k] for s in vst], 10)) / 2) for k in keys}
    print("vanilla mammal bands (%d): " % len(vst) + "  ".join(f"{k} {bands[k][0]:.2f}..{bands[k][1]:.2f}" for k in keys))
    sp = Path(shape_path)
    lynx_dir = sp.parents[5] / "textures" / "entity" / "animal" / "mammal" / "felinae"
    rows = []
    for age in ("adult", "baby"):
        shp = sp.with_name(sp.name.replace("adult", age))
        files = [(f"ours lynxrufus-{age}", OUT / f"lynxrufus-{age}.png")] + \
                [(f"felinae {t}-{age}", lynx_dir / f"{t}-{age}.png") for t in ("lynxcanadensis", "lynxlynx", "lynxpardinus")]
        for nm, f in files:
            s = st(str(f), shp)
            off = [k for k in keys if not bands[k][0] <= s[k] <= bands[k][1]]
            vd = sc.vd_score(s, bands, med, keys, spread)
            rows.append((nm, s, off, vd))
            print(f"  {nm:30s} " + "  ".join(f"{k} {s[k]:.2f}" for k in keys) + f"  vd {vd:5.1f}  off {off or '-'}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="print stylecheck numbers for ours and Felinae's lynx skins and stop")
    ap.add_argument("shape", nargs="?", default=str(DEFAULT_SHAPE))
    ap.add_argument("--preview", default=str(PREVIEW))
    ap.add_argument("--scenario", action="store_true", help="write tools/clientrig/scenarios/fauna-bobcat.yaml and stop")
    ap.add_argument("--out", help="paint the skins here, not into the tree (offline work while a run of ours is queued: rig builds "
                                  "copy the working tree)")
    ap.add_argument("--skins", help="--check: the folder holding our skins (default: the tree)")
    a = ap.parse_args()
    global OUT
    if a.out or a.skins:
        OUT = Path(a.out or a.skins)
    if a.scenario:
        return scenario()
    if a.check:
        return check(a.shape)
    sp = Path(a.shape)
    lynx_dir = sp.parents[5] / "textures" / "entity" / "animal" / "mammal" / "felinae"
    OUT.mkdir(parents=True, exist_ok=True)
    prev = Path(a.preview)
    prev.mkdir(parents=True, exist_ok=True)
    for age in ("adult", "baby"):
        shp = sp.with_name(sp.name.replace("adult", age))
        png = OUT / f"lynxrufus-{age}.png"
        make(shp, png, age == "baby", lynx_dir / f"lynxcanadensis-{age}.png")
        gshape = prev / f"shape-{age}.json"
        gshape.write_text(json.dumps(swap_rotations(json.load(open(shp)))))
        im = Image.open(png)
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(prev / f"tex-{age}-4x.png")
        try:
            render(gshape, png, prev / f"render-{age}.png")
        except Exception as ex:  # preview only
            print("render failed", ex)
        print("wrote", png)


if __name__ == "__main__":
    main()
