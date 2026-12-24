"""Makes the forest mustelids (docs/reviews/graphics/FAUNA-2026-12-14.md, mustelids-r1.md): fisher, Pacific marten, wolverine.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_mustelids.py      (then tools/assets/merge_lang.py)

    fisher     Pekania pennanti: dark chocolate to near black, grizzled pale head and shoulders; the southern Sierra, the
               Klamath-Siskiyou, reintroduced in the Olympics and Cascades; mature conifer forest
    marten     Martes caurina (with the coastal Humboldt marten): rich brown, an orange-buff throat bib, pale-edged ears;
               subalpine conifer forest, and the north coast's old forest
    wolverine  Gulo gulo: rare; dark brown, pale buff side stripes from shoulder to rump, a pale forehead band, a dark face;
               the North Cascades, a few in the Sierra Nevada; alpine and subalpine

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/mustelid/<species>-{adult,baby}.json    the mustelid rig (make_mustelids_shape.py): the fox's element
                                         names and animations on our own boxes, fresh unrotated uv at 2 texels a voxel
    textures/entity/animal/mustelid/<species>-{adult,baby}.png   painted texel by texel from where the texel sits on the animal
                                         (rest pose): countershading across the torso boxes, soft mottle and grizzle, the marks
    entities/animal/<species>-{adult,baby}.json   vanilla's fox-adult / fox-baby (AI, behaviours, sounds) with our sizes,
                                         health, prey, vanilla drops and spawn rows (placeholder heights: Wildlife.Own sets metres)
    itemtypes/creature/creature-mustelid.json     creative spawner items
    lang/parts/mustelids.json

Real sizes (1 block = 1 m) nose to tail tip: fisher male 1.03 m (female x0.85), marten male 0.58 (female x0.88), wolverine male
1.08 (female x0.9). Kits at about 0.55 of the adult (sizes in SIZE).
"""
import copy
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from make_mustelids_lib import (DOMAIN, WC, VANILLA, load_shape, vanilla_entity, dump, game_paths, find_behavior, tasks,  # noqa: E402
                                write_creature_item, update_lang, save_shape, texels, young, PPV)
import make_mustelids_shape as SH  # noqa: E402
import make_mustelids_f3 as F3  # noqa: E402
from texlib import save  # noqa: E402

D = DOMAIN
SPECIES = ["fisher", "marten", "wolverine"]
SHAPE_DIR = WC / "shapes" / "entity" / "animal" / "mustelid"
TEX_DIR = WC / "textures" / "entity" / "animal" / "mustelid"
REF = f"{D}:entity/animal/mustelid"
NAMES = {"fisher": "Fisher", "marten": "Pacific marten", "wolverine": "Wolverine"}
KIT = {"fisher": "Fisher kit", "marten": "Pacific marten kit", "wolverine": "Wolverine kit"}
# client size by sex (the shapes are the male at size 1) and the kit's
SIZE = {"fisher": {"male": 1.0, "female": 0.85, "baby": 0.55}, "marten": {"male": 1.0, "female": 0.88, "baby": 0.6},
        "wolverine": {"male": 1.0, "female": 0.9, "baby": 0.55}}

# ---------------------------------------------------------------- palettes
# Hue and pattern from the photos (reference/photos/graphics/mustelids/photos/), value and saturation in vanilla's mammal bands
# (fox red-male: mid 150 90 45; raccoon 120 105 95; wolf 115 105 95; the darkest vanilla fur about 35 30 26: no crushed black).
PAL = {
    "fisher": dict(
        back=(54, 42, 33), side=(60, 47, 37), belly=(46, 37, 30),          # near black-brown trunk (batch 6: darker overall)
        rear=(42, 34, 28), leg=(38, 31, 26), paw=(34, 28, 24), tail=(40, 32, 27), tail_tip=(32, 26, 22),
        # the frosted head, neck and shoulders: a grey-brown base under sparse one-texel frost tips (batch 6: the dense frost read
        # as a big-cell near-white checker)
        head=(82, 70, 57), grizzle=(150, 136, 112), grizzle_amt=0.2,
        muzzle=(80, 66, 54), nose=(30, 25, 22), ear=(62, 50, 40), ear_rim=(118, 104, 84), ear_in=(42, 34, 28),
        bib=(160, 140, 108), bib_amt=0.0, chest_patch=(168, 150, 118),
        mottle=0.14, grain=0.07),
    "marten": dict(
        back=(136, 84, 44), side=(148, 94, 50), belly=(118, 76, 42),        # rich rufous brown (the fox's saturation band)
        rear=(124, 78, 42), leg=(64, 44, 30), paw=(52, 37, 27), tail=(80, 52, 33), tail_tip=(56, 38, 27),
        head=(146, 116, 84), grizzle=(172, 146, 112), grizzle_amt=0.12,      # a warm grey-brown head, a step paler than the coat
        muzzle=(108, 80, 56), nose=(36, 28, 24), ear=(96, 66, 42), ear_rim=(214, 196, 158), ear_in=(70, 50, 36),
        bib=(220, 170, 104), bib_amt=1.0, chest_patch=None,                  # cream-orange (batch 6: the saturated one read yellow)
        mottle=0.06, grain=0.045, quant=6),                                  # a tiny atlas: fewer, plainer texels
    "wolverine": dict(
        back=(66, 46, 33), side=(62, 45, 33), belly=(44, 34, 27),
        rear=(58, 41, 30), leg=(38, 31, 26), paw=(34, 28, 24), tail=(54, 40, 30), tail_tip=(36, 29, 24),
        head=(70, 54, 40), grizzle=(150, 132, 104), grizzle_amt=0.04,
        muzzle=(44, 35, 29), nose=(28, 23, 21), ear=(54, 42, 33), ear_rim=(104, 90, 72), ear_in=(36, 29, 24),
        stripe=(160, 120, 80), brow=(158, 140, 112), throat=(190, 168, 120),
        bib=None, bib_amt=0.0, chest_patch=None,
        mottle=0.13, grain=0.07),
}

# In game a top face shows about 1.35x as light as the sunlit side under it (measured on run 13769's marten: ledge top R 112 over
# side R 98 in the crop, from texels 116 over 142; July 11:00 plate light). A cap ledge painted at 1/1.35 of the side reads as side.
LEDGE_K = 0.74

TORSO = ("body", "abdomen", "neck", "back ridge", "rump ridge")


def _mix(a, b, t):
    t = np.clip(t, 0, 1)
    if np.ndim(t):
        t = t[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def _ss(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def _profile(tx):
    """Top and bottom of the torso along x (rest pose), smoothed: the countershading is measured against it, so the value bands
    run across the box seams."""
    xs, ys = [], []
    for f in tx:
        if f["name"] in TORSO:
            xs.append(f["P"][..., 0].ravel())
            ys.append(f["P"][..., 1].ravel())
    xs, ys = np.concatenate(xs), np.concatenate(ys)
    bins = np.arange(np.floor(xs.min()) - 1, np.ceil(xs.max()) + 2, 0.5)
    top = np.full(len(bins), np.nan)
    bot = np.full(len(bins), np.nan)
    idx = np.clip(np.digitize(xs, bins) - 1, 0, len(bins) - 1)
    for i in range(len(bins)):
        m = idx == i
        if m.any():
            top[i], bot[i] = ys[m].max(), ys[m].min()
    ok = ~np.isnan(top)
    top = np.interp(bins, bins[ok], top[ok])
    bot = np.interp(bins, bins[ok], bot[ok])
    k = np.ones(5) / 5
    top = np.convolve(np.pad(top, 2, mode="edge"), k, "valid")
    bot = np.convolve(np.pad(bot, 2, mode="edge"), k, "valid")
    return lambda x: (np.interp(x, bins, top), np.interp(x, bins, bot)), (xs.min(), xs.max())


def _hash(ix, iy, iz, seed):
    h = (np.asarray(ix, np.int64) * 73856093) ^ (np.asarray(iy, np.int64) * 19349663) ^ (np.asarray(iz, np.int64) * 83492791) ^ seed
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def _vnoise(P, cell, seed):
    """Smooth 3D value noise (0..1) at world positions P (..., 3), cell size in voxels: vanilla's soft fur blotches."""
    g = P / cell
    i = np.floor(g).astype(np.int64)
    f = g - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def paint(shape, species, age, seed):
    pal = PAL[species]
    W, H = shape["textureWidth"] * PPV, shape["textureHeight"] * PPV
    img = np.zeros((H, W, 4))
    rng = np.random.default_rng(seed)
    tx = texels(shape)
    prof, (x_lo, x_hi) = _profile(tx)
    baby = age == "baby"
    heads = []
    caps = any(f["name"] == "back ridge" for f in tx)
    hy_lo = min(float(f["P"][..., 1].min()) for f in tx if f["name"] == "jaw")              # under the jaw
    hy_hi = max(float(f["P"][..., 1].max()) for f in tx if f["name"] == "crown")            # the crown's top
    sh_x = max(float(f["P"][..., 0].max()) for f in tx if f["name"] == "L front leg")      # the shoulder's back edge
    hq_x = min(float(f["P"][..., 0].min()) for f in tx if f["name"] == "L back leg")       # the haunch's front edge
    for f in tx:
        P, fr, N, name, face = f["P"], f["fr"], f["N"], f["name"], f["face"]
        hh, ww = P.shape[:2]
        x = P[..., 0]
        top, bot = prof(x)
        hgt = np.clip((P[..., 1] - bot) / np.maximum(top - bot, 1e-3), 0, 1)        # 0 belly .. 1 back
        along = np.clip((x - x_lo) / (x_hi - x_lo), 0, 1)                             # 0 neck front .. 1 rump
        up, down = N[1] > 0.6, N[1] < -0.6
        ledge = up and name in ("body", "abdomen") and caps      # the lower trunk boxes' top ledges beside the caps
        # (batch 7, methodology review 5) every top face of the wedge head at LEDGE_K: the crown, the brow shelf in front of it and
        # the cheeks' tops read as one surface in the side's colour, not a lit lid on a box
        head_top = up and name in ("head", "crown", "cheek")
        if ledge:
            # (batch 6: the flank read as a proud plank) the side's own colour at the ledge's height, so the coat runs on over the
            # seam (it was the side's mid colour, hgt 0.5, a pale line under the darker cap)
            hgt = hgt - 0.04
        grizzle = 0.0
        # ---- the coat by region
        if name in TORSO:
            col = _mix(pal["belly"], pal["side"], _ss(0.05, 0.45, hgt))
            col = _mix(col, pal["back"], _ss(0.55, 0.95, hgt))
            col = _mix(col, pal["rear"], _ss(0.55, 1.0, along) * 0.8)
            # head-and-shoulder grizzle fading back along the trunk (strong on the fisher, faint on the others)
            front = 1 - (_ss(0.08, 0.4, along) if species == "fisher" else _ss(0.15, 0.55, along))
            col = _mix(col, pal["head"], front * (0.9 if species == "fisher" else 0.25) * _ss(0.2, 0.7, hgt))
            grizzle = pal["grizzle_amt"] * front * (0.85 if species == "fisher" else 0.55)
            if down:
                col = _mix(col, pal["belly"], 0.7)
            # (batch 7, methodology review 5: paint the volume) the value +8 % on the topline to -12 % at the belly, and a texel
            # of darker rim behind the shoulder and in front of the haunch on the sides
            hv = np.clip((P[..., 1] - bot) / np.maximum(top - bot, 1e-3), 0, 1)
            col = col * (0.88 + 0.20 * hv)[..., None]
            if face in ("north", "south"):
                rim = (np.abs(x - (sh_x + 0.25)) < 0.25) | (np.abs(x - (hq_x - 0.25)) < 0.25)
                rim &= (hv > 0.12) & (hv < 0.8)
                col[rim] = col[rim] * 0.85
            if species == "fisher" and pal.get("chest_patch") is not None and (down or face == "west") and name in ("body", "neck"):
                # the fisher's irregular cream chest blaze: a few blotches between the forelegs
                n = _vnoise(P, 0.7, seed + 5)
                m = (n > 0.62) & (along < 0.25)
                col[m] = _mix(col[m], pal["chest_patch"], 0.75)
            if pal.get("bib") is not None and pal["bib_amt"] > 0:
                # the marten's orange-buff throat bib: under the throat and down the chest front; on the neck's sides only its low
                # edge shows, ragged
                n = _vnoise(P, 0.5, seed + 9)
                t = np.zeros((hh, ww))
                if name == "neck":
                    # (batch 7: the bib vanished) up the lower half of the neck's sides, so it shows at 3/4
                    t = _ss(0.95 + 0.2 * (n - 0.5), 0.62, hgt)
                if name == "body" and face in ("north", "south"):
                    t = _ss(0.66 + 0.1 * (n - 0.5), 0.36, hgt) * _ss(0.34, 0.14, along)
                if down:
                    t = _ss(0.36 + 0.1 * (n - 0.5), 0.2, along) if name != "neck" else np.ones((hh, ww))
                if face == "west" and name in ("body", "neck"):
                    # the throat and chest front: the whole width (3-4 texels), from the belly nearly to the top
                    t = _ss(0.0, 0.12, hgt) * _ss(0.92, 0.75, hgt) * (0.85 + 0.15 * (n > 0.45))
                # (batch 7, review 5: soft fades between colour zones, not hems) the edge soft and a little ragged
                nf = _vnoise(P, 0.35, seed + 13)
                t = np.clip(t * (1.15 + 0.5 * (nf - 0.5)), 0, 1)
                col = _mix(col, pal["bib"], t * pal["bib_amt"])
            if species == "wolverine":
                # the broad pale buff band from the shoulder along each flank, sweeping up over the hips to meet across the
                # rump above the tail root (warm chestnut-buff, soft edged, a little ragged)
                n = _vnoise(P, 0.9, seed + 3)
                c = 0.5 + _ss(0.62, 1.0, along) * 0.42 + 0.08 * (n - 0.5)
                band = _ss(0.2, 0.08, np.abs(hgt - c)) * _ss(0.2, 0.42, along)
                if up:
                    across = 1 - np.abs(P[..., 2] - SH.ZC) / 2.0
                    band = _ss(0.8, 0.92, along) * np.clip(across * 1.5, 0, 1)
                col = _mix(col, pal["stripe"], band * 0.9)
                # a darker saddle on the back between the stripes
                col = _mix(col, np.asarray(pal["back"]) * 0.86, _ss(0.75, 1.0, hgt) * _ss(0.25, 0.5, along) * (1 - band))
                if name == "neck" and (down or face in ("north", "south")):
                    # the pale throat patch some wolverines carry
                    m = (_vnoise(P, 0.6, seed + 11) > 0.6) & (hgt < 0.3)
                    col[m] = _mix(col[m], pal["throat"], 0.7)
        elif name in ("head", "crown", "cheek"):        # the wedge head: crown and cheeks in the head's coat
            col = _mix(pal["head"], pal["muzzle"], _ss(0.55, 0.1, fr[..., 0]) * 0.5 if name == "head" else 0.0)
            col = np.broadcast_to(col, (hh, ww, 3)).copy()
            grizzle = pal["grizzle_amt"] * (1.15 if species == "fisher" else 1.0)
            if down:
                col = _mix(col, pal["muzzle"], 0.4)
            if species == "marten" and down and name in ("head", "cheek"):
                col = _mix(col, pal["bib"], 0.7)
            if species == "wolverine":
                # a dark mask over the face, the pale brow band across the forehead from ear to ear
                col = _mix(col, pal["muzzle"], 0.55)
                # the pale brow band, paint only (run 13769: on a crown box it read as a visor): across the top of the head's
                # front half and down its sides between the eye and the ear, ragged, its edges one dithered row
                # (run 31625: a wide band read as a bandage.) One texel row: across the top a little behind the eyes, and the
                # top row of each side from there back toward the ear, its colour going over into the side band's toward the
                # back; nothing on the face front (the muzzle)
                # (batch 7: on the crown it read as a pale lid) a soft pale band on the forehead's front (the head box's front face
                # above the muzzle) and along the top of its sides from the eye back, fading out toward the ear; never on a top face
                band = np.zeros(fr.shape[:2])
                if name == "head" and face == "west":
                    band = _ss(0.58, 0.75, fr[..., 1]) * 0.55
                elif name == "head" and face in ("north", "south"):
                    band = _ss(0.55, 0.8, fr[..., 1]) * _ss(0.75, 0.3, fr[..., 0]) * 0.5
                bc = np.asarray(pal["brow"], float)
                col = col * (1 - band[..., None]) + bc * band[..., None]
            if name == "head" and face in ("north", "south"):
                # (batch 8: no cheek box) the cheek painted: a lighter zone behind and below the eye, fading into the darker
                # crown above and the neck behind
                ck = _ss(0.3, 0.5, fr[..., 0]) * _ss(1.0, 0.75, fr[..., 0]) * _ss(0.62, 0.3, fr[..., 1])
                col = _mix(col, np.asarray(pal["head"], float) * 1.18, ck * 0.8)
                if species == "wolverine":
                    # the dark eye mask round the eye, fading up into the brow band and back toward the ear
                    mk = _ss(0.7, 0.35, fr[..., 0]) * _ss(0.15, 0.4, fr[..., 1]) * _ss(0.85, 0.6, fr[..., 1])
                    col = col * (1 - 0.22 * mk)[..., None]
            if species == "wolverine" and name == "head" and face == "west":
                col = col * (1 - 0.18 * _ss(0.2, 0.4, fr[..., 1]) * _ss(0.7, 0.55, fr[..., 1]))[..., None]
            if name == "head" and face in ("north", "south"):
                heads.append(f)
        elif name in ("mouth", "jaw"):
            col = np.broadcast_to(np.asarray(pal["muzzle"], float), (hh, ww, 3)).copy()
            if up:
                col = _mix(col, pal["head"], 0.35 if species != "wolverine" else 0.1)
            if species == "marten" and name == "jaw":
                # (batch 6: the bib-coloured jaw read as a yellow strip under the face) the chin a dark lip line
                col = col * 0.8
            elif name == "jaw" or down:
                c = pal["head"] if species == "fisher" else pal["muzzle"]
                col = _mix(col, c, 0.6)
            if name == "mouth":
                # (batch 8) the front edge a step darker, so the muzzle tapers into the face rather than plugging into it
                iy, ix = np.indices((hh, ww))
                if face in ("north", "south", "up", "down"):
                    edge = fr[..., 0] < (0.5 / max(float(P[..., 0].max() - P[..., 0].min()) + 0.5, 0.5))
                    col[edge] = col[edge] * 0.84
                elif face == "west":
                    rim = (iy == 0) | (ix == 0) | (ix == ww - 1)
                    col[rim] = col[rim] * 0.9
            grizzle = pal["grizzle_amt"] * 0.4
        elif name == "nose":
            col = np.broadcast_to(np.asarray(pal["muzzle"], float), (hh, ww, 3)).copy()
            if face == "west" or up:
                col = np.broadcast_to(np.asarray(pal["nose"], float), (hh, ww, 3)).copy()
        elif "ear" in name:
            # (run 31625: tall pale ears read as pegs and rabbit slabs.) The ear's back and inner side in its own dark colour, the
            # opening (front face) darker; only the edge reads pale: the top and the outer side (a rim texel), cream on the
            # marten, a slightly paler brown on the fisher and wolverine.
            col = np.broadcast_to(np.asarray(pal["ear"], float), (hh, ww, 3)).copy()
            # (batch 8: the whole ear pale read as a pale cube) the pale only as a one-texel rim on the top and the outer edge:
            # the up face, the top row of the front and back (the outer texel of it on a face two texels wide), the outer column
            # where the face is three or more wide; the inner top corner a step darker, rounding the lobe
            rimc = _mix(pal["ear"], pal["ear_rim"], 0.85 if species == "marten" else 0.6)
            az = np.abs(P[..., 2] - SH.ZC)
            top_row = P[..., 1] >= P[..., 1].max() - 0.26
            outer_col = az >= az.max() - 0.26
            if face == "west":
                col = np.broadcast_to(np.asarray(pal["ear_in"], float), (hh, ww, 3)).copy()
            if up:
                col = np.broadcast_to(rimc, (hh, ww, 3)).copy()
            elif face in ("west", "east"):
                m = top_row & (outer_col if ww <= 2 else True)
                if ww >= 3 and hh >= 3:
                    m = m | outer_col
                col[m] = rimc
                if ww >= 2 and hh >= 2:
                    corner = top_row & (az <= az.min() + 0.26)
                    col[corner] = col[corner] * 0.8
            elif face in ("north", "south"):        # the thin outer and inner sides: the ear's colour, the top texel the rim
                if N[2] * (1 if name.startswith("L") else -1) > 0.6:
                    col[top_row] = rimc
        elif "tail" in name:
            seg = {"tail": 0.0, "tail end": 0.5, "tail tip": 1.0}[name]
            col = _mix(pal["tail"], pal["tail_tip"], seg * 0.6 + 0.4 * seg * fr[..., 0])
            if name == "tail":
                col = _mix(pal["rear"], col, _ss(0.0, 0.6, fr[..., 0]))
            col = np.broadcast_to(col, (hh, ww, 3)).copy()
            if species == "wolverine" and name == "tail":
                col = _mix(col, pal["stripe"], _ss(0.4, 0.0, fr[..., 0]) * (0.5 if up else 0.0))
        elif "leg" in name or "feet" in name or "paw" in name:
            front = "front" in name
            # the upper leg in the trunk's lower colour, darkening to the paws
            yy = P[..., 1]
            rel = yy / np.maximum(bot, 0.5)                                     # 0 ground .. 1 the belly
            coat = pal["side"] if not front else _mix(pal["side"], pal["head"], 0.5 if species == "fisher" else 0.0)
            col = _mix(pal["leg"], coat, _ss(0.35, 1.0, rel) * 0.85)
            if "paw" in name:
                col = np.broadcast_to(np.asarray(pal["paw"], float), (hh, ww, 3)).copy()
                if face == "west" and species == "wolverine":
                    # (batch 6) the toes' fur over a dark claw row along the front face's bottom
                    col = np.broadcast_to(np.asarray(pal["leg"], float) * 1.3, (hh, ww, 3)).copy()
                    col[hh - 1, :] = (22, 19, 17)
            col = np.broadcast_to(col, (hh, ww, 3)).copy()
            if species == "marten" and "leg" in name and front:
                pass
        else:
            col = np.broadcast_to(np.asarray(pal["side"], float), (hh, ww, 3)).copy()
        col = np.broadcast_to(np.asarray(col, float), (hh, ww, 3)).copy()
        if name in ("head", "crown", "mouth", "jaw", "nose"):
            # (batch 8, methodology review 5: paint the volume on the head too) +8 % at the crown to -12 % under the jaw
            hv = np.clip((P[..., 1] - hy_lo) / max(hy_hi - hy_lo, 1e-3), 0, 1)
            col = col * (0.88 + 0.20 * hv)[..., None]
        # ---- light: vanilla's baked form shading (tops full, sides a step down, undersides darker), and a soft mottle
        k = np.ones((hh, ww))
        if ledge or head_top:
            k *= LEDGE_K
        elif up:
            k *= 1.06
        elif down:
            k *= 0.8
        elif face in ("west", "east"):
            k *= 0.96
        mot = _vnoise(P, 2.2, seed) - 0.5
        mot2 = _vnoise(P, 0.75, seed + 1) - 0.5
        mt = pal["mottle"] * (0.4 if species == "fisher" and name in ("head", "crown", "cheek", "neck", "mouth") else 1.0)   # a smooth frosted base
        k *= 1 + mt * (1.2 * mot + 0.8 * mot2)
        # per-texel grain, a little stepped (hand-pixelled, as vanilla's fox)
        g = rng.random((hh, ww))
        g = np.round((g - 0.5) * 4) / 4
        k *= 1 + 2 * pal["grain"] * g
        col = col * k[..., None]
        # grizzle: light guard-hair tips, single texels (the fisher's frosted head and shoulders)
        if np.any(np.asarray(grizzle) > 0):
            # (run 13769: random texels at about 45 % clumped into pale blocks read as stone or mould). Random candidates, then
            # in raster order any texel whose left, upper or upper-diagonal neighbour is already lit is dropped: single texels
            # that never touch, without a grid's stripes; the chance thins them from the head back.
            t = rng.random((hh, ww))
            cand = t < np.clip(np.asarray(grizzle) * 0.9, 0, 0.6) * np.ones((hh, ww))
            gm = np.zeros((hh, ww), bool)
            for yy in range(hh):
                for xx in range(ww):
                    if cand[yy, xx] and not (
                            (xx > 0 and gm[yy, xx - 1]) or (yy > 0 and gm[yy - 1, xx]) or
                            (yy > 0 and xx > 0 and gm[yy - 1, xx - 1]) or (yy > 0 and xx + 1 < ww and gm[yy - 1, xx + 1])):
                        gm[yy, xx] = True
            gc = np.asarray(pal["grizzle"], float) * (0.9 + 0.15 * rng.random((hh, ww)))[..., None]
            fm = 0.5 if species == "fisher" else 0.65                    # (batch 6) the fisher's frost tips a step darker
            col = np.where(gm[..., None], col * (1 - fm) + gc * fm, col)
        if baby:  # kits: softer, a little paler and plainer
            col = col * 0.92 + np.asarray(pal["side"], float) * 0.12
        if pal.get("quant"):
            col = np.round(col / pal["quant"]) * pal["quant"]
        img[f["y0"]:f["y0"] + hh, f["x0"]:f["x0"] + ww, :3] = col
        img[f["y0"]:f["y0"] + hh, f["x0"]:f["x0"] + ww, 3] = 255
    # ---- the eyes: on each side of the head, a third back from the face, two thirds up; dark with a dull catch-light
    for f in heads:
        fr = f["fr"]
        d = (fr[..., 0] - 0.2) ** 2 + (fr[..., 1] - 0.62) ** 2
        j, i = np.unravel_index(np.argmin(d), d.shape)
        y, x = f["y0"] + j, f["x0"] + i
        # one dark texel in a darker rim (defect checklist 2: not a black hole), the rim a quarter darker than the fur round it
        if baby:   # (batch 8, methodology review 5: a black square on a small head reads as a hole) one dark-mid texel
            img[y, x, :3] = np.asarray(pal["head"], float) * 0.55
            continue
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if species != "marten" else ():   # the marten's head is 3 texels high
            yy, xx = y + dy, x + dx
            if f["y0"] <= yy < f["y0"] + fr.shape[0] and f["x0"] <= xx < f["x0"] + fr.shape[1]:
                img[yy, xx, :3] = img[yy, xx, :3] * 0.75
        img[y, x, :3] = (46, 30, 22) if species == "marten" else (26, 20, 17)
    return img


def bleed(img, passes=2):
    """Grows every painted rectangle into the transparent gutter by `passes` pixels (no light or dark seams from mip bleed)."""
    a = img.copy()
    for _ in range(passes):
        op = a[..., 3] > 0
        acc = np.zeros(a.shape[:2] + (3,))
        cnt = np.zeros(a.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(a, dy, 0), dx, 1)
            so = np.roll(np.roll(op, dy, 0), dx, 1)
            acc += sh[..., :3] * so[..., None]
            cnt += so
        fill = (~op) & (cnt > 0)
        a[fill, :3] = acc[fill] / cnt[fill][:, None]
        a[fill, 3] = 255
    return a


# ---------------------------------------------------------------- entities

SMALL_PREY = ["chicken-baby", "chicken-hen", "chicken-rooster", *young("hare", "cottontail"), "pika-*", "groundsquirrel-*",
              "douglassquirrel-*", "flyingsquirrel-*", "squirrel-*", "chipmunk-*", "fieldmus*"]
PREY = {
    # fishers take hares, rabbits, squirrels, grouse; porcupines are their famous prey (its strike, 2.5 every 2.5-4 s,
    # lands twice at most before the fisher's bites of 3 have used up its 9 health: the fisher has 6)
    "fisher": ["chicken-*", "hare-*", "cottontail-*", "snowshoehare-*", "groundsquirrel-*", "pika-*",
               *young("marmot"), "douglassquirrel-*", "flyingsquirrel-*", "porcupine-*", "squirrel-*", "chipmunk-*", "fieldmus*"],
    # martens: voles, squirrels, pikas, birds' young
    "marten": SMALL_PREY,
    # wolverines: marmots, hares, ground squirrels, carrion
    "wolverine": ["chicken-*", "hare-*", "cottontail-*", "snowshoehare-*", "groundsquirrel-*", "pika-*",
                  "marmot-*", "douglassquirrel-*", "porcupine-baby-*", "squirrel-*", "chipmunk-*"],
}
FLEE = {
    "fisher": ["player", "wolf-*", "bear-*", "hyena-*", "cougar-*", "caninae-*", "felinae-*"],
    "marten": ["player", "wolf-*", "bear-*", "hyena-*", "fox-*", "cougar-*", "fisher-*", "wolverine-*", "caninae-*",
               "felinae-*"],
    "wolverine": ["bear-*", "wolf-*"],
}
STATS = {  # health, adult weight kg, melee damage, hitbox (x, y), eye height, drops: meat avg, fat
    "fisher": dict(hp=6, kg=4.5, dmg=3, hit=(0.6, 0.35), eye=0.28, meat=1.5, fat=0.2, hide="game:hide-raw-small"),
    "marten": dict(hp=3, kg=1.0, dmg=2, hit=(0.4, 0.25), eye=0.18, meat=0.5, fat=0.1, hide="game:hide-raw-small"),
    "wolverine": dict(hp=14, kg=14, dmg=6, hit=(0.85, 0.5), eye=0.38, meat=4, fat=0.5, hide="game:hide-raw-medium"),
}
SOUNDS = {  # vanilla reuse: the raccoon's chatter and snarl, the fox's hurt; pitched by size
    "fisher": dict(hurt="game:creature/fox/hurt", death="game:creature/fox/die", idle="game:creature/raccoon/idle",
                   growl="game:creature/raccoon/aggro", attack="game:creature/fox/attack", pitch=(0.9, 0.15)),
    "marten": dict(hurt="game:creature/fox/hurt", death="game:creature/fox/die", idle="game:creature/raccoon/idle",
                   growl="game:creature/raccoon/aggro", attack="game:creature/fox/attack", pitch=(1.25, 0.15)),
    "wolverine": dict(hurt="game:creature/raccoon/hurt", death="game:creature/raccoon/death", idle="game:creature/raccoon/aggro",
                      growl="game:creature/wolf/growl", attack="game:creature/wolf/attack", pitch=(0.7, 0.1)),
}


def base_entity(name):
    """Vanilla's fox entity, sound paths in the game domain, without its spawn rows or its rope-leading and petting."""
    e = game_paths(vanilla_entity(name))
    e["server"].pop("spawnconditionsByType", None)
    for side in ("client", "server"):
        e[side]["behaviors"] = [b for b in e[side]["behaviors"] if b["code"] not in ("ropetieable", "pettable")]
    ts = tasks(e)
    ts[:] = [t for t in ts if t["code"] != "followleadholder"]
    return e


def _sounds(e, sp):
    s = SOUNDS[sp]
    e["sounds"] = {"hurt": s["hurt"], "death": s["death"], "idle": {"path": s["idle"], "pitch": {"avg": s["pitch"][0], "var": s["pitch"][1]}}}
    e["idleSoundChance"] = 0.004 if sp == "wolverine" else 0.01
    for t in tasks(e):
        if "sound" in t:
            t["sound"] = s["attack"] if t["code"] == "meleeattack" else s["growl"]
        if t.get("animation") == "yip":       # the fox's bark: a quiet chatter, rarely
            t["sound"] = s["idle"]
            t["soundRange"] = 24


def _common(e, sp, age):
    e["code"] = sp
    e["tags"] = ["animal", "huntable", age, "habitat-land"] + (["predator"] if age == "adult" else [])
    e["variantgroups"] = [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    grp = "creaturegroup-" + sp
    e["attributes"]["handbook"] = {"groupcode": grp, "trappableGroupCode": f"{grp}-{{age}}"}
    e["attributes"]["creatureDiet"] = {"weightedFoodTags": [{"weight": 0.9, "code": "meat"}, {"weight": 1, "code": "egg"}]}
    c = e["client"]
    c.pop("shape", None)
    c.pop("texture", None)
    c["shape"] = {"base": f"{REF}/{sp}-{age}"}
    c["textures"] = {"skin": {"base": f"{REF}/{sp}-{age}"}}
    sz = {k: round(v * F3.RENDER[sp], 3) for k, v in SIZE[sp].items()}      # the f3 shapes are drawn 1/RENDER of life
    c["sizeByType"] = {"*-female": sz["female"], "*": sz["male"]} if age == "adult" else {"*": sz["baby"]}
    # the eat animation the fox's tasks ask for (vanilla's fox shape has none: the raccoon's, renamed onto the fox's names)
    if not any(a["code"] == "eat" for a in c["animations"]):
        c["animations"].append({"code": "eat", "animation": "eat", "easeInSpeed": 4, "easeOutSpeed": 4, "blendMode": "Average"})
    for t in tasks(e):
        if t["code"] == "fleeentity":
            t["entityCodes"] = FLEE[sp]
        if t["code"] == "idle" and "stopOnNearbyEntityCodes" in t:
            t["stopOnNearbyEntityCodes"] = ["player"] + [x for x in FLEE[sp] if x != "player"][:3]
        if t["code"] == "stayclosetoentity":
            t["entityCode"] = f"{sp}-adult-{'male' if age == 'adult' else 'female'}"
    _sounds(e, sp)
    return e


def _prey(e, sp):
    for t in tasks(e):
        if t["code"] in ("meleeattack", "seekentity") and t.get("entityCodes") and "player" not in t["entityCodes"]:
            t["entityCodes"] = PREY[sp]
            if t["code"] == "meleeattack":
                t["damage"] = STATS[sp]["dmg"]


def _wolverine_tasks(e):
    """Defensive-aggressive, a predator at small scale: it attacks a player who comes close (a few blocks) or hurts it, holds its
    ground against everything but bears and wolves, hunts marmots and hares when hungry."""
    ts = tasks(e)
    st = STATS["wolverine"]
    for t in ts:
        if t["code"] == "meleeattack" and "player" in t.get("entityCodes", []):
            t.update({"damage": st["dmg"], "damageTier": 1})
            t.pop("whenInEmotionState", None)       # bites whoever is in reach, not only after being hurt
        if t["code"] == "seekentity" and "player" in t.get("entityCodes", []):
            t.update({"seekingRange": 20, "movespeed": 0.04, "animationSpeed": 1.6})
        if t["code"] == "fleeentity":
            t.update({"priority": 2.6, "seekingRange": 10, "whenInEmotionState": "fleeondamage"})
    # close in on a player who comes within 6 blocks, even unhurt (the fox's seek above stays for when it is angry)
    i = next(i for i, t in enumerate(ts) if t["code"] == "seekentity" and "player" in t.get("entityCodes", []))
    ts.insert(i + 1, {"code": "seekentity", "entityCodes": ["player"], "priority": 2.4, "movespeed": 0.035, "seekingRange": 6,
                      "maxFollowTime": 8, "animation": "Run", "animationSpeed": 1.5, "sound": SOUNDS["wolverine"]["growl"],
                      "whenNotInEmotionState": "fleeondamage"})
    em = find_behavior(e, "server", "emotionstates")
    for s in em["states"]:
        if s["code"] == "aggressiveondamage":
            s.update({"chance": 1.0, "duration": 30})
        if s["code"] == "fleeondamage":
            s.update({"chance": 0.15})


def spawn(sp):
    """Flat climate fields (as the marmot's); heights are placeholders: Wildlife.Own sets real metres (mustelids-r1.md)."""
    clim = {
        "fisher": {"minTemp": -4, "maxTemp": 14, "minRain": 0.35, "maxRain": 1.0, "minForest": 0.55, "maxForest": 1.0},
        "marten": {"minTemp": -10, "maxTemp": 12, "minRain": 0.35, "maxRain": 1.0, "minForest": 0.5, "maxForest": 1.0},
        "wolverine": {"minTemp": -20, "maxTemp": 6, "minRain": 0.25, "maxRain": 1.0, "maxForest": 0.7},
    }[sp] | {"minY": 1.05, "maxY": 99}
    tries, chance, grp = {"fisher": (0.012, 0.00012, (1, 0)), "marten": (0.02, 0.0002, (1, 0)), "wolverine": (0.003, 0.00003, (1, 0))}[sp]
    comp = [f"{D}:{sp}-adult-female", f"{D}:{sp}-baby-male", f"{D}:{sp}-baby-female"]
    block = ["game:air", "game:tallgrass-*", "game:snowlayer-1"]
    wg = {"TriesPerChunk": {"avg": tries, "var": 0}, "tryOnlySurface": True,
          "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]}, "insideBlockCodes": block, "companions": comp, **clim}
    rt = {"group": "hostile" if sp == "wolverine" else "neutral", "chance": chance, "maxQuantity": 1 if sp == "wolverine" else 2,
          "maxQuantityByGroup": {"code": f"{D}:{sp}-*", "maxQuantity": 2 if sp == "wolverine" else 4}, "MinDistanceToPlayer": 24,
          "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": 1, "var": 0}, "insideBlockCodes": block,
          "companions": comp, **clim}
    return {"worldgen": wg, "runtime": rt}


def adult(sp):
    e = _common(base_entity("fox-adult"), sp, "adult")
    st = STATS[sp]
    e["weight"] = st["kg"]
    e["hitboxSizeByType"] = {"*-female": {"x": round(st["hit"][0] * SIZE[sp]["female"], 2), "y": round(st["hit"][1] * SIZE[sp]["female"], 2)},
                             "*": {"x": st["hit"][0], "y": st["hit"][1]}}
    e.pop("hitboxSize", None)
    e["deadHitboxSize"] = {"x": st["hit"][0], "y": round(st["hit"][1] * 0.6, 2)}
    e["eyeHeight"] = st["eye"]
    e["attributes"]["trappable"] = ({"small": {"trapChance": 0.5, "trapDestroyChance": 0.1}} if sp == "marten" else
                                    {"small": {"trapChance": 0.0, "trapDestroyChance": 0.5}, "large": {"trapChance": 0.6, "trapDestroyChance": 0.05}})
    find_behavior(e, "server", "health").update({"currenthealth": st["hp"], "maxhealth": st["hp"]})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-small" if sp != "marten" else "game:carcass-tiny"
    find_behavior(e, "server", "harvestable")["drops"] = [
        {"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": st["meat"], "var": round(st["meat"] * 0.4, 2)}},
        {"type": "item", "code": st["hide"], "quantity": {"avg": 1, "var": 0}},
        {"type": "item", "code": "game:fat", "quantity": {"avg": st["fat"], "var": 0}}]
    m = find_behavior(e, "server", "multiply")
    m["spawnEntityCodes"] = [{"code": f"{D}:{sp}-baby-male"}, {"code": f"{D}:{sp}-baby-female"}]
    m["requiresNearbyEntityCode"] = f"{D}:{sp}-adult-male"
    m["requiresNearbyEntityRange"] = 16
    m["spawnQuantityMin"], m["spawnQuantityMax"] = 1, 3
    m["pregnancyDays"] = 10
    m["multiplyCooldownDaysMin"], m["multiplyCooldownDaysMax"] = 30, 60
    m["growthCapEntityCodes"] = [f"{D}:{sp}-{k}" for k in ("adult-male", "adult-female", "baby-male", "baby-female")]
    m["growthCapQuantity"] = 4
    _prey(e, sp)
    if sp == "wolverine":
        _wolverine_tasks(e)
    else:
        # the fisher and marten: flee players, fight back only when cornered and hurt (the fox's 0.6 chance)
        for t in tasks(e):
            if t["code"] == "fleeentity":
                t["seekingRange"] = 16 if sp == "fisher" else 14
                t["movespeed"] = 0.045 if sp == "fisher" else 0.05
    e["server"]["spawnconditionsByType"] = {"*-adult-male": spawn(sp), "*": None}
    return e


def baby(sp):
    e = _common(base_entity("fox-baby"), sp, "baby")
    st = STATS[sp]
    e["weight"] = round(st["kg"] * 0.25, 2)
    e["hitboxSize"] = {"x": round(st["hit"][0] * 0.6, 2), "y": round(st["hit"][1] * 0.65, 2)}
    e["deadHitboxSize"] = {"x": round(st["hit"][0] * 0.6, 2), "y": round(st["hit"][1] * 0.4, 2)}
    e["eyeHeight"] = round(st["eye"] * 0.6, 2)
    find_behavior(e, "server", "health").update({"currenthealth": max(2, st["hp"] // 3), "maxhealth": max(2, st["hp"] // 3)})
    find_behavior(e, "server", "harvestable")["drops"] = [{"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": round(st["meat"] * 0.3, 2), "var": 0.2}}]
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-tiny"
    find_behavior(e, "server", "grow").update({"hoursToGrow": 480 if sp != "wolverine" else 720, "adultEntityCodes": [f"{D}:{sp}-adult-{{gender}}"]})
    _prey(e, sp)
    for t in tasks(e):
        if t["code"] == "seekentity":
            t["entityCodes"] = [c for c in SMALL_PREY]
        if t["code"] == "meleeattack":
            t["entityCodes"] = [c for c in t["entityCodes"] if not c.startswith("porcupine")]     # not for a kit
        if t["code"] == "fleeentity":
            t["entityCodes"] = ["player"] + [x for x in FLEE[sp] if x != "player"]
    # the kit keeps close to its mother
    tasks(e).insert(1, {"code": "stayclosetoentity", "priority": 1.45, "entityCode": f"{sp}-adult-female", "movespeed": 0.03,
                        "animationSpeed": 2, "maxDistance": 4, "searchRange": 20, "animation": "Run"})
    e["server"].pop("spawnconditions", None)
    return e


# ---------------------------------------------------------------- items and lang

def items():
    states, shape_by, tex_by, gui, hand = [], {}, {}, {}, {}
    for sp in SPECIES:
        for age in ("adult", "baby"):
            for g in ("male", "female"):
                code = f"{sp}-{age}-{g}"
                states.append(code)
                shape_by[f"creature-{code}"] = {"base": f"{REF}/{sp}-{age}"}
                tex_by[f"creature-{code}"] = f"{REF}/{sp}-{age}"
        sc = {"fisher": 2.2, "marten": 3.4, "wolverine": 1.9}[sp]
        gui[f"creature-{sp}-*"] = {"rotate": True, "translation": {"x": 1, "y": 0, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                   "origin": {"x": 0.5, "y": 0.2, "z": 0.5}, "scale": round(sc * F3.RENDER[sp], 3)}
        hand[f"creature-{sp}-*"] = {"translation": {"x": -1.3, "y": -0.8, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156},
                                    "scale": round(0.8 * F3.RENDER[sp], 3)}
    write_creature_item("mustelid", states, shape_by, tex_by, gui, hand)


def lang():
    k = {}
    for sp in SPECIES:
        for age in ("adult", "baby"):
            an = NAMES[sp] if age == "adult" else KIT[sp]
            for g in ("male", "female"):
                code = f"{sp}-{age}-{g}"
                k[f"item-creature-{code}"] = f"{an} ({g})"
                k[f"item-dead-creature-{code}"] = f"Dead {an[0].lower() + an[1:]} ({g})"
                k[f"deathmsg-{code.replace('-', '')}-1"] = "Player {0} was mauled by a wolverine." if sp == "wolverine" else \
                    "Player {0} was bitten by a " + NAMES[sp].lower() + "."
        k[f"itemdesc-creature-{sp}-*"] = {
            "fisher": "A dark, long-bodied hunter of the old conifer forests. It climbs as well as a marten and fears little.",
            "marten": "A lithe tree-weasel of the high conifer forest, quick as a squirrel and after them.",
            "wolverine": "A rare, powerful scavenger of the high country. Keep your distance: it will stand its ground.",
        }[sp]
        for key, val in ((f"creaturegroup-{sp}", NAMES[sp]), (f"creaturegroup-{sp}-adult", "Adult " + NAMES[sp].lower()),
                         (f"creaturegroup-{sp}-baby", KIT[sp])):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{sp}-*"] = ("a " if sp != "fisher" else "a ") + NAMES[sp].lower()
    update_lang(k, part="mustelids")


# the AI tasks that move the animal: each carries an id, so the rig can `/entity cmd ... stoptask <id>` (stopping a walk already
# started) before `rmbh taskai` (fauna brief, Rig notes: empty frames are animals that walked off; new-skunk-opossum's pattern)
MOVING = ("wander", "fleeentity", "seekentity", "stayclosetoentity", "seekfoodandeat", "getoutofwater", "meleeattack")


def _task_ids(e):
    for t in tasks(e):
        if t["code"] in MOVING:
            t["id"] = t["code"]
    return e


def _keep_biorealm(e, path):
    """The coordinator's biorealm list (written into the entity by another tool) is carried over, first in the attributes."""
    import json
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8")).get("attributes", {})
        if "biorealm" in old:
            e["attributes"] = {"biorealm": old["biorealm"], **{k: v for k, v in e["attributes"].items() if k != "biorealm"}}
    return e


def main():
    for sp in SPECIES:
        for age in ("adult", "baby"):
            # the 2026-12-21 rework (weasels-f3.md): shapes, skins and animations from make_mustelids_f3.py; the round-1 rig
            # (make_mustelids_shape.py and paint() here) is kept for reference only
            rig, sh, img = F3.build(sp, age)
            F3.L.save(sh, SHAPE_DIR / f"{sp}-{age}.json")
            img.save(TEX_DIR / f"{sp}-{age}.png")
        for age, e in (("adult", adult(sp)), ("baby", baby(sp))):
            dump(_keep_biorealm(_task_ids(e), WC / "entities" / "animal" / f"{sp}-{age}.json"), WC / "entities" / "animal" / f"{sp}-{age}.json")
    items()
    lang()
    print("fisher, marten, wolverine done; run tools/assets/merge_lang.py")


if __name__ == "__main__":
    main()
