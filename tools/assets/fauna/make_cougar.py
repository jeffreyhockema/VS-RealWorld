"""Makes the cougar / mountain lion (docs/GAMEPLAY.md "Wildlife"): a cat built from vanilla's wolf, as
realworldassets:cougar-{adult,baby}-{male,female}.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_cougar.py          (then tools/assets/merge_lang.py)
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_cougar.py scenario writes tools/clientrig/scenarios/fauna-cougar.yaml
    COUGAR_WC=<dir> writes the assets to <dir> instead (a scratch copy while a queued rig run needs the committed ones)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/cougar/adult.json, baby.json    the wolf shapes re-proportioned (tools/assets/fauna/cougar_shape.py): longer, lower
                                                         body, short round head, small round ears, heavy forelegs, a thick tail about
                                                         0.7 of the body; element names and hierarchy kept, so the wolf animations drive them
    textures/entity/animal/cougar/adult.png, baby.png    painted in 3D: every face gets its own net (2 px per voxel, no uv rotation)
                                                         and each texel is coloured from its rest-pose position (paint_adult,
                                                         paint_kitten): tawny back to cream belly, black muzzle band, brows and
                                                         tear lines, ear backs, tail tip; the kitten blotched and tail-ringed
    entities/animal/cougar-adult.json, cougar-baby.json  vanilla's wolf entities with the cougar's size, health, damage, drops, AI and spawn
    itemtypes/creature/creature-cougar.json              the creative spawner items
    lang/parts/fauna.json                                names
    patches/fauna-cougar-predator.json                   vanilla deer, goats, sheep, pigs (and hares) flee cougars as they flee wolves

Spawn: Real World worlds only (AssetPackSystem drops our domain's spawn conditions elsewhere).
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
from make_coyote_cougar_lib import *  # noqa: E402,F401,F403
import cougar_shape  # noqa: E402

CODE = "cougar"
D = DOMAIN
ADULT_SHAPE = f"{D}:entity/animal/cougar/adult"
BABY_SHAPE = f"{D}:entity/animal/cougar/baby"
TEX = f"{D}:entity/animal/cougar"



# cougar-r2: the adult skin painted in 3D (make_coyote_cougar_lib.paint) instead of the recoloured wolf skin. Tone ramp: 0 = the black
# of the tail tip and ear backs, 0.3 = the dorsal tawny, 0.6 = the flanks, 0.85 = the cream underside, 1 = the white muzzle and chin.
# Top faces render about as painted, side faces at about 0.65 of it in game (run 4885), so the back sits lower on the ramp.
RAMP = [(0.0, (34, 27, 23)), (0.1, (70, 52, 38)), (0.22, (122, 90, 60)), (0.34, (150, 113, 77)), (0.48, (174, 136, 94)),
        (0.62, (194, 158, 112)), (0.76, (214, 188, 148)), (0.88, (228, 210, 180)), (1.0, (240, 230, 212))]
# batch 2 (defect checklist 3): the whites warm off-whites, as vanilla's (were 230,216,192 and 242,237,226)


def dither_q(t, c, q=14):
    """Vanilla's stepped tones: the tone quantized to q levels with a 2x2 ordered dither on the face's own texel grid, so a
    gradient reads as flat steps with one checkered row between them, not a smooth blend (defect checklist 3)."""
    h, w = c["s"].shape
    iy, ix = np.mgrid[0:h, 0:w]
    b = np.array([[0.0, 0.5], [0.75, 0.25]])[iy % 2, ix % 2]
    return np.floor(np.asarray(t, float) * q + b) / q
IRIS = (158, 116, 56)          # batch 3: amber-brown (was a yellow 172,150,70)
NOSE_LEATHER = (128, 82, 78)   # batch 5, coordinator: dusty rose, darker (batch 3 150,98,88 read as a pink blob)
LEDGE_K = 0.74                 # an up-facing step: its side's colour times this (FAUNA-2026-12-14.md, defect checklist 10)


def _ref(shape):
    """Reference heights and the body's middle (model units) from the rest pose: ground, trunk top and bottom, body centre z."""
    bx = {n: pts for n, pts, _, _ in boxes(shape)}
    allp = [p for pts in bx.values() for p in pts]
    ch = bx["Chest"]
    return dict(ground=min(p[1] for p in allp), top=max(p[1] for p in ch), bottom=min(p[1] for p in ch),
                zc=sum(p[2] for p in ch) / len(ch))


def paint_adult(sh):
    """Paints the adult skin from the shape (relayout already done by shapes()). Returns float RGBA."""
    r = _ref(sh)
    zc, top, bot = r["zc"], r["top"], r["bottom"]
    ppu = 2
    size = (sh["textureWidth"] * ppu, sh["textureHeight"] * ppu)
    TRUNK = ("Rear", "Midsection", "Chest", "L Shoulder", "R Shoulder", "L Haunch", "R Haunch")
    bx = {nm: pts for nm, pts, _, _ in boxes(sh)}
    xf, xb = min(p[0] for p in bx["Chest"]), max(p[0] for p in bx["Rear"])   # the trunk's front and back (the head is at -x)
    xs, xh = max(p[0] for p in bx["L Shoulder"]), min(p[0] for p in bx["L Haunch"])   # the shoulder's back, the thigh's front
    hlo, hhi = min(p[1] for p in bx["Head"]), max(p[1] for p in bx["Head"])
    hts = {}

    def _h(es):
        for e in es:
            hts[e["name"]] = e["to"][1] - e["from"][1]
            _h(e.get("children", []))
    _h(sh["elements"])

    def fn(c):
        P, n, name, f, L = c["P"], c["n"], c["name"], c["face"], c["L"]
        y, z = P[..., 1], P[..., 2]
        up, down = n[1] > 0.6, n[1] < -0.6
        side = not up and not down
        inward = abs(n[2]) > 0.5 and np.sign(n[2]) == -np.sign(np.mean(z) - zc)   # a leg face toward the body's middle
        frac = np.clip((y - bot) / (top - bot), 0, 1)                             # 0 at the chest's underside, 1 at the withers
        t = np.full(y.shape, 0.5)
        col = None
        lk = 1.0                                                                  # LEDGE_K on an up-facing step
        vol = 1.0                                                                 # the painted volume (batch 7), a value factor
        hfrac = np.clip((y - hlo) / (hhi - hlo), 0, 1)                            # 0 at the head's underside, 1 at its top
        if name in TRUNK or name == "Neck":
            # batch 7 (methodology review 5, "paint the volume"; coordinator, run 29941: one flat tan with a hard white belly
            # line): one tawny on the flank, its value +8 % at the top line to -12 % low on the flank; the belly's cream
            # faded in over 3 texels (frac 0.24 to 0.08 is 1.5 voxels on the chest), not a hem
            belly = smoothstep(0.24, 0.08, frac)
            fold = 0.0
            if f in ("north", "south") and name in ("Chest", "Midsection", "Rear"):
                # batch 8 (the tuck-up): the cream follows each box's own underside (the underline now rises from the deep
                # chest to the waist), faded over 3 texels, with a soft darker fold over it on the middle and the rear
                db = L[..., 1] * hts[name]                                        # voxels over the box's underside
                belly = smoothstep(1.5, 0.3, db)
                if name != "Chest":
                    fold = smoothstep(1.2, 1.8, db) * smoothstep(3.2, 1.8, db)
            flank = 0.42 * (1 - belly) + 0.76 * belly
            shade = (0.88 + 0.20 * smoothstep(0.25, 1.0, frac)) * (1 - belly) * (1 - 0.08 * fold) + belly
            if up and name in ("Chest", "Midsection", "Rear", "Neck"):
                # batch 5 (coordinator; runs 51080-52439: the cap strips read as a lit plank): one level top, the roundness
                # painted. A dorsal band about 15 % darker than the back, 2.6 wide at the withers narrowing to 1.6 at the
                # tail root, on a back a shade paler toward its edges (0.24 / 0.33: the gentle part of the ramp; at 0.22 the
                # dither's steps were dark, a checkered strap)
                u = np.clip((P[..., 0] - xf) / (xb - xf), 0, 1)
                hw = 1.3 - 0.5 * u
                dz = np.abs(z - zc)
                t = 0.33 + 0.05 * smoothstep(1.2, 2.2, dz)
                t = np.where(dz < hw, 0.24, t)
            elif up:                                                              # the shoulder and haunch tops: steps
                t, lk = flank, LEDGE_K
            elif f == "west" and name == "Rear":
                # the rear's 0.35 step over the middle: the back's colour; below it the face is inside the middle but for
                # its 0.03 edges each side (offline b5: a dotted dark seam down the flank), so the flank's colour there
                t = np.where(L[..., 1] > 1 - 0.5 / hts[name], 0.33, flank)
            elif down:
                t = np.full(y.shape, 0.88)
            else:
                t, vol = flank, shade
                if f in ("north", "south") and name in ("Chest", "Midsection", "Rear"):
                    # darker one-texel rims behind the shoulder blade and in front of the stifle
                    x = P[..., 0]
                    rim = ((np.abs(x - xs - 0.25) < 0.26) & (frac > 0.3) & (frac < 0.85)) | \
                          ((np.abs(x - xh + 0.25) < 0.26) & (frac > 0.15) & (frac < 0.7))
                    vol = np.where(rim, vol * 0.86, vol)
                if f == "west" and name in ("Chest", "Neck"):                     # the breast and throat: cream below, down the middle
                    lat = smoothstep(2.4, 1.3, np.abs(z - zc))                    # (batch 2: was the full width, a hard pale field)
                    t = np.maximum(t, (0.6 + 0.24 * smoothstep(0.75, 0.35, frac)) * lat + t * (1 - lat))
                if f in ("north", "south") and name in ("Chest", "Midsection", "Rear", "Neck"):
                    # batch 5: the top texel row of each side darker, the back's edge turning down
                    t = np.where(L[..., 1] > 1 - 0.5 / hts[name], 0.32, t)   # (batch 7: 0.32, under the lighter back)
            if name == "Neck" and down:
                t = np.full(y.shape, 0.94)
        elif name.endswith("ArmUp"):                                              # the upper arm under the chest: as the chest
            t = np.full(y.shape, 0.74)
        elif "Arm" in name or "Leg" in name or "Paw" in name:
            low = np.clip((y - r["ground"]) / 8.0, 0, 1)                           # 0 at the paw, 1 at the elbow
            t = np.full(y.shape, 0.50)
            vol = 0.88 + 0.12 * low                                               # batch 7: a shade darker toward the paws
            if inward or down:
                t = t + 0.14
            if f == "east" and "Arm" in name:                                     # the back of the foreleg: paler
                t = t + 0.08
            if "Paw" in name:
                t = np.full(y.shape, 0.66) if not down else np.full(y.shape, 0.08)
            if up and "Paw" not in name:
                t = np.full(y.shape, 0.4)
        elif name.startswith("Tail"):
            t = 0.36 if up else (0.62 if down else 0.44)
            t = np.full(y.shape, t)
            if name == "Tail4":
                t = np.full(y.shape, 0.06)
            elif name == "Tail3":
                t = np.where(L[..., 0] > 0.7, 0.12, t)                            # the black starts on the last third of Tail3
        elif name in ("Crown", "CheekRuff"):                                      # the head's wedge (batch 6)
            ly = L[..., 1]
            if name == "Crown":
                t = 0.32 + 0.06 * smoothstep(0.3, 1.2, np.abs(z - zc)) if up else np.full(y.shape, 0.38 if f != "east" else 0.34)
            elif down:
                t = np.full(y.shape, 0.88)
            else:
                # batch 7 (coordinator, run 29941: an ear-muff slab with a hard edge): the cheeks take the head side's own
                # colour by height in the model, so the one-texel step carries no colour edge of its own; its top that
                # colour at LEDGE_K (review 5: a step reads as a slope)
                t = 0.4 + 0.3 * smoothstep(0.55, 0.1, hfrac)
                if up:
                    lk = LEDGE_K
        elif name == "Head":
            if up:                                                                # batch 6: beside and in front of the crown, a step
                t, lk = 0.32 + 0.06 * smoothstep(0.3, 1.2, np.abs(z - zc)), LEDGE_K
            elif down:
                t = np.full(y.shape, 0.88)                                        # the off-white chin and throat
            elif f == "west":                                                     # the face: tawny, pale over the eyes, dark tear lines
                ly, lz = L[..., 1] * 4.0 / 4.5, L[..., 2]   # (batch 6: the skull box 4.0 high under its crown; the marks stay)
                t = 0.46 + 0.1 * (1 - ly)
                dz = np.abs(lz - 0.5)
                # batch 2 (defect checklist 2): a dark one-texel rim round each eye (top and outer side; the cheek box and the
                # nose bridge make the lower and inner edges), the pale brow over it
                # (batch 3: the eye smaller on a 5.0 face, y 2.6-3.4 and dz 0.15-0.34 of the face)
                t = np.where((ly > 0.81) & (ly < 0.91) & (dz > 0.1) & (dz < 0.44), 0.78, t)     # pale brows
                t = np.where((ly > 0.756) & (ly <= 0.81) & (dz > 0.12) & (dz < 0.44), 0.18, t)  # the rim over the eye
                t = np.where((ly > 0.5) & (ly <= 0.81) & (dz >= 0.34) & (dz < 0.44), 0.18, t)   # and outside it
            elif f == "east":
                t = np.full(y.shape, 0.34)
            else:                                                                 # the head's sides: cheeks paler below
                t = 0.4 + 0.3 * smoothstep(0.55, 0.1, hfrac)                     # (batch 7: by height, as the cheek ruff)
        elif name == "Cheekbase":                                                 # the cheeks under the eyes (batch 2)
            ly, lz = L[..., 1], L[..., 2]
            if up:
                t = np.full(y.shape, 0.8)                                         # the pale rim under the eyes
            elif down:
                t = np.full(y.shape, 0.9)
            elif f == "west":
                t = 0.5 + 0.22 * smoothstep(0.5, 0.1, ly)
                t = np.where(ly > 0.86, 0.78, t)
                t = np.where((np.abs(lz - 0.5) > 0.33) & (np.abs(lz - 0.5) < 0.4) & (ly < 0.86), 0.2, t)   # the tear lines
            else:
                t = 0.44 + 0.3 * smoothstep(0.55, 0.1, ly)
        elif name == "Nosebridge":
            t = np.full(y.shape, 0.4 if (up or f == "west") else 0.3)
        elif name == "Nose":                                                      # the muzzle: white with a tawny top
            ly = L[..., 1]
            if up:
                t = np.full(y.shape, 0.44)
            elif f == "west":   # batch 3: warm off-white only on the lips, the dark whisker-base patches either side
                lz = L[..., 2]
                t = np.where(ly > 0.55, 0.56, 0.86)
                t = np.where(((lz < 0.24) | (lz > 0.76)) & (ly > 0.2) & (ly < 0.62), 0.14, t)
                # batch 5 (coordinator): the philtrum, a dark line from under the nose leather down to the lip line; the
                # muzzle 3.4 wide is 7 texels, so the middle one
                t = np.where((np.abs(lz - 0.5) < 0.5 / 7) & (ly < 0.7), 0.2, t)
            elif f in ("north", "south"):
                lx = L[..., 0]
                t = np.where(ly > 0.78, 0.46, 0.86)
                t = np.where((ly > 0.5) & (ly <= 0.78), np.where(lx < 0.5, 0.1, 0.26), t)   # the dark band over the whisker pad, black in front
            else:
                t = np.full(y.shape, 0.86)
            t = np.where((ly < 0.12) & (f != "up") & (f != "down"), 0.2, t)      # the lip line
        elif "Jowl" in name:                                                      # whisker pads: white, the black spot behind on top
            ly, lx = L[..., 1], L[..., 0]
            t = np.where(ly > 0.5, 0.14, 0.86)                                    # batch 3: the dark whisker base over the pad
        elif name == "Snout":                                                     # the nose leather, 2 x 1 texels from the front
            col = np.broadcast_to(np.array(NOSE_LEATHER, float) * (0.8 if up else 1.0), y.shape + (3,)).copy()
        elif name == "Jaw":
            t = np.full(y.shape, 0.86)
        elif "Ear" in name:                                                       # ears: black backs and tips, pale inside
            # batch 3 (coordinator: side-on two black lumps): the back dark with a greyer middle, a dark rim on top, the
            # sides tawny below the rim, the inside paler, warm, not white
            ly, lz = L[..., 1], L[..., 2]
            if "Outer" in name:
                t = np.full(y.shape, 0.3 if f == "west" else 0.12)
            elif f == "east":
                t = np.where((lz > 0.3) & (lz < 0.7) & (ly > 0.2) & (ly < 0.65), 0.34, 0.12)
            elif up:
                t = np.full(y.shape, 0.14)
            elif f == "west":
                t = np.where((lz > 0.22) & (lz < 0.78) & (ly > 0.12) & (ly < 0.8), 0.7, 0.3)
            else:
                t = np.where(ly > 0.72, 0.16, 0.42)
        elif "Pupil" in name:
            col = np.broadcast_to(np.array((26, 22, 20), float), y.shape + (3,)).copy()
        elif name.endswith(" Eye") or name.endswith("EyeUpper"):
            col = np.broadcast_to(np.array(IRIS, float), y.shape + (3,)).copy()
        elif "sleepline" in name:
            col = np.broadcast_to(np.array((52, 40, 32), float), y.shape + (3,)).copy()
        elif "Fang" in name or "Teeth" in name:
            col = np.broadcast_to(np.array((232, 226, 208), float), y.shape + (3,)).copy()
        elif "MouthInner" in name:
            col = np.broadcast_to(np.array((112, 58, 56), float), y.shape + (3,)).copy()
        else:
            t = np.full(y.shape, 0.5)
        if col is None:
            # a mottle across boxes in two sizes (batch 2: was 0.05 at one size; flat beside the vanilla wolf's patchy coat)
            t = np.asarray(t, float) + 0.12 * (vnoise3(P, 3.0, 1) - 0.5) + 0.07 * (vnoise3(P, 1.2, 4) - 0.5)
            col = ramp(dither_q(t, c), RAMP)
            col = (col * texel_grain(c, 5, 0.11)[..., None] + texel_jitter(c, 5)) * (lk * np.broadcast_to(np.asarray(vol, float), y.shape))[..., None]
        if os.environ.get("COUGAR_DEBUG") and os.environ["COUGAR_DEBUG"] in name:   # (a quick look at where an element sits)
            col = np.broadcast_to(np.array((255, 0, 255), float), y.shape + (3,)).copy()
        return np.clip(col, 0, 255)
    return bleed(paint(sh, ppu, size, fn))



KIT_RAMP = [(0.0, (40, 31, 25)), (0.1, (72, 54, 40)), (0.25, (128, 100, 72)), (0.4, (160, 130, 96)), (0.55, (184, 156, 118)),
            (0.7, (204, 182, 148)), (0.85, (226, 214, 194)), (1.0, (240, 236, 228))]
KIT_IRIS = (96, 122, 138)     # cougar kittens' eyes are blue-grey


def _spots(P, cell, seed, rmin, rmax, keep=0.75):
    """1 inside a dark blotch, else 0: one blotch per lattice cell (cell = (x, y, z) sizes, model units) at a random place, a random
    radius rmin..rmax and a random stretch, `keep` of the cells used. In world space, so a blotch runs over a box edge."""
    cs = np.array(cell, float)
    q = P / cs
    i = np.floor(q).astype(np.int64)
    out = np.zeros(P.shape[:-1])
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                j = i + np.array([dx, dy, dz])
                ax, ay, az = j[..., 0] + seed * 131, j[..., 1], j[..., 2]
                c = (j + np.stack([hash01(ax, ay, az + 11), hash01(ax + 5, ay, az + 23), hash01(ax, ay + 7, az + 37)], -1)) * cs
                rad = rmin + (rmax - rmin) * hash01(ax + 3, ay + 3, az + 3)
                st = 0.7 + 0.6 * hash01(ax + 9, ay, az)
                d = (P - c) / np.stack([st, 1 / st, np.ones_like(st)], -1)
                on = (np.sqrt((d ** 2).sum(-1)) < rad) & (hash01(ax, ay + 13, az + 2) < keep)
                out = np.maximum(out, on)
    return out


def paint_kitten(sh):
    """The kitten skin painted in 3D: a pale buff-grey coat with rows of dark blotches over the back, flanks, head and legs (none
    on the belly and chin), a white muzzle and chin with dark whisker marks, black ear backs, blue-grey eyes, a ringed tail."""
    ppu = 2
    size = (sh["textureWidth"] * ppu, sh["textureHeight"] * ppu)
    bx = {n: pts for n, pts, _, _ in boxes(sh)}
    body = bx["body"] + bx["abdomen"]
    top, bot = max(p[1] for p in body), min(p[1] for p in body)
    zc = sum(p[2] for p in body) / len(body)

    def fn(c):
        P, n, name, f, L = c["P"], c["n"], c["name"], c["face"], c["L"]
        y = P[..., 1]
        up, down = n[1] > 0.6, n[1] < -0.6
        frac = np.clip((y - bot) / (top - bot), 0, 1)
        col = None
        spotted = True
        nospot = False
        lk = 1.0
        if name in ("body", "abdomen", "neck"):
            t = np.full(y.shape, 0.42) if up else (np.full(y.shape, 0.86) if down else 0.46 + 0.22 * (1 - frac))
            if f == "west" and name in ("body", "neck"):                        # the pale breast down the middle only (batch 2)
                lat = smoothstep(1.6, 0.7, np.abs(P[..., 2] - zc))
                t = np.maximum(t, 0.7 * lat + t * (1 - lat))
            spotted = not down
        elif "leg" in name or "feet" in name:
            inward = abs(n[2]) > 0.5 and np.sign(n[2]) == -np.sign(np.mean(P[..., 2]) - zc)
            t = np.full(y.shape, 0.66 if inward or down else 0.52)
            if "feet" in name and down:
                t, spotted = np.full(y.shape, 0.12), False
        elif name in ("tail", "tail end"):
            t = np.full(y.shape, 0.44 if not down else 0.6)
            k = L[..., 0] * (2.2 if name == "tail" else 3.2)
            t = np.where((k % 1.0) > 0.62, 0.14, t)                               # dark rings
            if name == "tail end":
                t = np.where(L[..., 0] > 0.82, 0.08, t)                          # the black tip
            spotted = False
        elif name == "headtop":                                                   # the head's cap (batch 4)
            t = np.full(y.shape, 0.42 if up else 0.5)
        elif name == "head":
            if up:
                t = np.full(y.shape, 0.42)
            elif down:
                t, spotted = np.full(y.shape, 0.94), False
            elif f == "west":
                ly, lz = L[..., 1], L[..., 2]
                t = 0.5 + 0.1 * (1 - ly)
                dz = np.abs(lz - 0.5)
                # batch 2: the eyes (ly 0.49-0.69, dz 0.1-0.31) get a dark one-texel rim, the pale brow over it
                ly = ly * 3.0 / 3.5   # (batch 4: the head box 3.0 high under its cap; the marks keep their heights)
                t = np.where((ly > 0.76) & (ly < 0.88) & (dz > 0.08) & (dz < 0.38), 0.86, t)    # pale brows
                t = np.where((ly > 0.686) & (ly <= 0.76) & (dz > 0.08) & (dz < 0.38), 0.24, t)  # the dark lid line over the eye
                t = np.where((ly > 0.486) & (ly <= 0.76) & (dz > 0.313) & (dz < 0.38), 0.24, t) # and its outer corner
                t = np.where((ly < 0.5) & (dz > 0.02) & (dz < 0.08), 0.18, t)                  # dark lines beside the bridge
                # batch 7 (coordinator: drop the kitten's cheek ruff box, paint it): the cheeks' pale outer corners
                t = np.maximum(t, 0.7 * smoothstep(0.3, 0.42, dz) * smoothstep(0.46, 0.3, ly))
            else:                                                                 # the cheeks pale and unspotted, faded up
                cheek = smoothstep(0.55, 0.15, L[..., 1])
                t = 0.46 + 0.32 * cheek
                nospot = cheek > 0.5
        elif name == "mouth":
            ly, lx = L[..., 1], L[..., 0]
            if up:
                t = np.full(y.shape, 0.5)
            elif f in ("north", "south"):
                t = np.where(ly > 0.75, 0.5, np.where((ly > 0.4) & (lx < 0.6), 0.12, 0.96))   # the black whisker mark
            else:
                t = np.where(ly > 0.7, 0.55, 0.96)
            spotted = False
        elif name == "nose":
            col = np.broadcast_to(np.array((170, 116, 110), float), y.shape + (3,)).copy()
        elif name == "jaw":
            t, spotted = np.full(y.shape, 0.97), False
        elif "ear" in name:
            # batch 5 (coordinator: the ears two dark blocks): the ear 2 x 2 texels; a dark rim only (the top and the edges,
            # the rim's top texel on the back), a pale tan inside showing from the front, the back the coat's buff-grey
            ly = L[..., 1]
            if up:
                t = np.full(y.shape, 0.12)
            elif f == "west":                                                     # (offline b5: 0.56 / 0.64 read as the coat)
                t = np.where(ly > 0.5, 0.64, 0.76)
            elif f == "east":
                t = np.where(ly > 0.5, 0.14, 0.42)
            else:
                t = np.where(ly > 0.5, 0.14, 0.44)
            spotted = False
        elif name.startswith("Eye"):
            lz = L[..., 2]
            pup = (np.abs(lz - 0.5) < 0.22) & ((L[..., 1] < 0.6) if name.endswith("low") else (L[..., 1] < 0.45))
            col = np.where(pup[..., None], np.array((30, 28, 30), float), np.array(KIT_IRIS, float))
        else:
            t = np.full(y.shape, 0.5)
        if col is None:
            t = np.asarray(t, float) + 0.07 * (vnoise3(P, 2.0, 2) - 0.5)
            if spotted:   # batch 2: smaller, softer spots (were black-brown squares, stylecheck loc above vanilla's band)
                sp = _spots(P, (1.0, 0.8, 0.8), 3, 0.22, 0.34, keep=0.8)
                t = np.where((sp > 0) & ~np.asarray(nospot), np.maximum(t - 0.2, 0.2), t)
            col = (ramp(dither_q(t, c), KIT_RAMP) * texel_grain(c, 9, 0.1)[..., None] + texel_jitter(c, 9)) * lk
        if os.environ.get("COUGAR_DEBUG") and os.environ["COUGAR_DEBUG"] in name:
            col = np.broadcast_to(np.array((255, 0, 255), float), y.shape + (3,)).copy()
        return np.clip(col, 0, 255)
    return bleed(paint(sh, ppu, size, fn))


def textures():
    """The skins, painted in 3D from the shapes shapes() wrote (cougar-r2; until then the wolf's skins recoloured by luminance)."""
    sys.path.insert(0, str(ASSETS))
    from texlib import save
    out = WC / "textures" / "entity" / "animal" / "cougar"
    save(paint_adult(load_shape(WC / "shapes/entity/animal/cougar/adult.json")), out / "adult.png")
    save(paint_kitten(load_shape(WC / "shapes/entity/animal/cougar/baby.json")), out / "baby.png")


def shapes():
    s = cougar_shape.cougar_adult()
    relayout(s, ppu=2, width=160)     # cougar-r2: every face its own net at 2 texels a voxel, no uv rotation (painted in 3D)
    s["textures"] = {"skin": f"{D}:entity/animal/cougar/adult"}
    save_shape(s, WC / "shapes/entity/animal/cougar/adult.json")
    b = cougar_shape.cougar_kitten()
    relayout(b, ppu=2, width=64)
    b["textures"] = {"skin": f"{D}:entity/animal/cougar/baby"}
    save_shape(b, WC / "shapes/entity/animal/cougar/baby.json")


# Targets match on the entity code's path only (AiTaskBaseTargetable.IsTargetEntity), so our domain's codes need no prefix.
# Only codes that exist in realworldassets/assets/realworldassets/entities/animal when this runs (scenariocheck or a grep).
PREY = ["deer-*", "pronghorn-*", "gazelle-*", "sheep-*", "goat-*", "pig-*"]
SMALL = ["hare-*", "cottontail-*", "snowshoehare-*", "groundsquirrel-*", "beaver-*", "mountainbeaver-*", "marmot-*", "pika-*",
         "chicken-*", "raccoon-*", "fox-*", "douglassquirrel-*", "porcupine-*", "badger-baby-*", "ringtail-*"]
DMG = 12   # vanilla's wolf 8 x 1.5


def adult():
    e = wolf_entity("adult")
    e["code"] = CODE
    e["tags"] = ["animal", "huntable", "adult", "predator", "ferocious", "habitat-land"]
    e["weight"] = 120
    e["variantgroups"] = [{"code": "age", "states": ["adult"]}, {"code": "gender", "states": ["male", "female"]}]
    # canids run 9148: at size 1 the cougar stood over a metre at the shoulder, taller than the vanilla wolf; a real one stands
    # 0.65-0.75 m, wolf-sized but longer and lower: size 0.8 / 0.72 puts the shoulder near 0.84 / 0.76 blocks (the wolf's 1.05)
    e["hitboxSize"] = {"x": 1.0, "y": 0.8}
    e["deadHitboxSize"] = {"x": 0.95, "y": 0.45}
    e["eyeHeight"] = 0.72
    a = e["attributes"]
    a["handbook"] = {"groupcode": "creaturegroup-cougar", "trappableGroupCode": "creaturegroup-cougar-{age}"}
    c = e["client"]
    c["shape"] = {"base": ADULT_SHAPE}
    c["sizeByType"] = {"*-male": 0.8, "*": 0.72}
    c["texture"] = {"base": f"{TEX}/adult"}
    hp = {"*-male": 24, "*": 20}
    find_behavior(e, "server", "health").update({"currenthealthByType": hp, "maxhealthByType": hp})
    find_behavior(e, "server", "deaddecay").update({"hoursToDecay": 120, "decayedBlock": "game:carcass-medium"})
    find_behavior(e, "server", "harvestable")["drops"] = [
        {"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": 9, "var": 2}},
        {"type": "item", "code": "game:hide-raw-medium", "quantity": {"avg": 2, "var": 0}},
        {"type": "item", "code": "game:fat", "quantity": {"avg": 1.5, "var": 0}}]
    # solitary: no pairing and no breeding (a female with kittens is placed by the spawner)
    e["server"]["behaviors"] = [b for b in e["server"]["behaviors"] if b["code"] != "multiply"]
    find_behavior(e, "server", "emotionstates")["states"] = [
        {"code": "fleeondamage", "duration": 60, "chance": 0.75, "slot": 2, "priority": 5, "accumType": "max", "whenHealthRelBelow": 0.25},
        {"code": "saturated", "duration": 2400, "chance": 1, "slot": 0, "priority": 1, "accumType": "sum"},
        {"code": "aggressiveondamage", "duration": 45, "chance": 1, "slot": 2, "priority": 2, "accumType": "noaccum"},
        {"code": "alarmherdondamage", "chance": 1, "slot": 1, "priority": 1, "accumType": "max"}]
    ts = tasks(e)
    snd = "game:creature/hyena/attack"
    t = task(e, "meleeattack", 2.1)
    t.update({"entityCodes": PREY + ["player"], "damage": DMG, "sound": snd})
    t = task(e, "meleeattack", 2, "Attack-High")
    t.update({"damage": DMG, "sound": snd})
    t = task(e, "meleeattack", 2, "Attack-Low")
    t.update({"entityCodes": SMALL, "damage": DMG, "sound": snd})
    # ambush: it walks up to prey and leaps; it only goes for a player who comes within 6 blocks, and slinks away from one further off
    t = task(e, "seekentity", 1.51)
    t.update({"seekingRange": 6, "sound": "game:creature/bear/growl*", "movespeed": 0.05, "leapChance": 0.05})
    t.pop("belowTempSeekingRange", None)
    t.pop("belowTempThreshold", None)
    t = task(e, "seekentity", 1.5)
    t.update({"entityCodes": PREY + SMALL, "seekingRange": 22, "movespeed": 0.045, "sound": "game:creature/bear/growl*", "leapChance": 0.06})
    t.pop("belowTempSeekingRange", None)
    t.pop("belowTempThreshold", None)
    # batch 7: the stalk. Prey seen within 22 blocks is crept up on, low, in the stalk animation (cougar_shape._stalk); within
    # 7 the rush (a copy of the old seek, priority over the stalk, so it takes over) closes in at a run and leaps
    rush = dict(t, priority=1.505, seekingRange=7, animation="Run", animationSpeed=2)
    t.update({"movespeed": 0.006, "animation": "stalk", "animationSpeed": 1.2, "leapChance": 0.0, "sound": None})
    t.pop("sound")
    ts.insert(ts.index(t), rush)
    task(e, "seekentity", 1.49).update({"sound": "game:creature/bear/growl*"})
    flee = {"code": "fleeentity", "entityCodes": ["player", "wolf-*", "bear-*"], "priority": 1.48, "movespeed": 0.05, "seekingRange": 16,
            "animation": "Run", "animationSpeed": 2, "whenNotInEmotionState": "aggressiveondamage"}
    ts.insert(ts.index(task(e, "fleeentity")) + 1, flee)
    ts.remove(task(e, "stayclosetoentity"))       # solitary
    ts.remove(task(e, "idle", animation="Howl"))  # cats do not howl
    ts.remove(task(e, "idle", animation="Sit"))   # nor sit upright like a dog
    task(e, "idle", animation="Sleep").update({"duringDayTimeFrames": [{"fromHour": 8, "toHour": 18}, {"fromHour": 1, "toHour": 3}]})
    task(e, "wander").update({"movespeed": 0.008, "id": "wander"})   # id: the rig's walking shot starts it (/entity cmd .. starttask wander)
    # --- spawn: forest, chaparral and canyon country; much rarer than the wolf (worldgen 0.07 a chunk, runtime 0.0002)
    def cond(world, kittens):
        c = ({"TriesPerChunk": {"avg": 0.006 if not kittens else 0.0025, "var": 0}} if world else
             {"group": "hostile", "chance": 0.00004 if not kittens else 0.00002, "maxQuantity": 2, "MinDistanceToPlayer": 40,
              "maxLightLevel": 7, "lightLevelType": "onlyBlockLight"})
        c.update({"tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": 1, "var": 0},
                  "insideBlockCodes": ["game:air", "game:tallgrass-*"], "minTemp": -2, "maxTemp": 24, "minRain": 0.1, "minForestOrShrubs": 0.3})
        if kittens:
            c["companions"] = [f"{D}:{CODE}-baby-male", f"{D}:{CODE}-baby-female"]
        return c
    e["server"]["spawnconditionsByType"] = {"*-male": {"worldgen": cond(True, False), "runtime": cond(False, False)},
                                            "*-female": {"worldgen": cond(True, True), "runtime": cond(False, True)}}
    e["sounds"] = {"hurt": "game:creature/hyena/hurt", "death": "game:creature/hyena/death",
                   "idle": {"path": "game:creature/hyena/growl", "pitch": {"avg": 0.85, "var": 0.1}}}
    return e


def baby():
    e = wolf_entity("baby")
    e["code"] = CODE
    e["tags"] = ["animal", "huntable", "baby", "predator", "habitat-land"]
    e["weight"] = 3
    e["variantgroups"] = [{"code": "age", "states": ["baby"]}, {"code": "gender", "states": ["male", "female"]}]
    e["hitboxSize"] = {"x": 0.8, "y": 0.45}
    e["deadHitboxSize"] = {"x": 0.7, "y": 0.35}
    e["eyeHeight"] = 0.38
    a = e["attributes"]
    a["handbook"] = {"groupcode": "creaturegroup-cougar", "trappableGroupCode": "creaturegroup-cougar-{age}"}
    c = e["client"]
    c["shape"] = {"base": BABY_SHAPE}
    c["texture"] = {"base": f"{TEX}/baby"}
    c["size"] = 0.85
    find_behavior(e, "server", "health").update({"currenthealth": 6, "maxhealth": 6})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-small"
    find_behavior(e, "server", "harvestable")["drops"] = [
        {"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": 2, "var": 1}},
        {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 1, "var": 0}}]
    find_behavior(e, "server", "grow").update({"hoursToGrow": 480, "adultEntityCodes": [f"{D}:{CODE}-adult-{{gender}}"]})
    task(e, "stayclosetoentity")["entityCode"] = f"{CODE}-adult-female"
    ts = tasks(e)
    ts.remove(task(e, "idle", animation="Howl"))
    task(e, "fleeentity")["sound"] = "game:creature/raccoon/pup-idle"
    task(e, "wander")["id"] = "wander"
    e["sounds"] = {"hurt": "game:creature/raccoon/pup-hurt", "death": "game:creature/raccoon/pup-death",
                   "idle": {"path": "game:creature/raccoon/pup-idle", "pitch": {"avg": 1, "var": 0.2}}}
    return e


def item():
    states = [f"{CODE}-{a}-{g}" for a in ("adult", "baby") for g in ("male", "female")]
    gui = {f"creature-{CODE}-adult-*": {"rotate": True, "translation": {"x": 1, "y": 1, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                        "origin": {"x": 0.55, "y": 0.5, "z": 0.5}, "scale": 0.95},
           f"creature-{CODE}-baby-*": {"rotate": True, "translation": {"x": 3, "y": 0, "z": 0}, "rotation": {"x": -12, "y": -48, "z": -180},
                                       "origin": {"x": 0.5, "y": 0.3, "z": 0.5}, "scale": 2.18}}
    hand = {f"creature-{CODE}-adult-*": {"translation": {"x": -1, "y": -0.6, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156}, "scale": 0.4}}
    write_creature_item("cougar", states,
                        {f"creature-{CODE}-adult-*": {"base": ADULT_SHAPE}, f"creature-{CODE}-baby-*": {"base": BABY_SHAPE}},
                        {f"creature-{CODE}-adult-*": f"{TEX}/adult", f"creature-{CODE}-baby-*": f"{TEX}/baby"}, gui, hand)


def lang():
    k = {}
    for a, an in (("adult", "Cougar"), ("baby", "Cougar kitten")):
        for g in ("male", "female"):
            k[f"item-creature-{CODE}-{a}-{g}"] = f"{an} ({g})"
            k[f"item-dead-creature-{CODE}-{a}-{g}"] = f"Dead {an[0].lower() + an[1:]} ({g})"
    for g in ("male", "female"):
        for i, m in enumerate(("Player {0} was ambushed by a mountain lion.", "Player {0} never saw the cougar.",
                               "Player {0} met the ghost of the canyon.", "Player {0} was pounced on from behind."), 1):
            k[f"deathmsg-{CODE}adult{g}-{i}"] = m
    k["itemdesc-creature-cougar-baby-*"] = "A spotted cougar kitten. Its mother is not far away."
    for key, val in (("creaturegroup-cougar", "Cougar"), ("creaturegroup-cougar-adult", "Adult cougar"), ("creaturegroup-cougar-baby", "Cougar kitten")):
        k[key] = val
        k["game:" + key] = val
    k["prefixandcreature-cougar-adult-*"] = "a cougar"
    update_lang(k)


def patches():
    files = [("deer-adult", "animal/mammal/hooved/deer-adult"), ("deer-baby", "animal/mammal/hooved/deer-baby"),
             ("goat-adult", "animal/mammal/hooved/goat-adult"), ("goat-baby", "animal/mammal/hooved/goat-baby"),
             ("sheep-adult", "animal/mammal/hooved/sheep-adult"), ("sheep-baby", "animal/mammal/hooved/sheep-baby"),
             ("pig-adult", "animal/mammal/hooved/pig-adult"), ("pig-baby", "animal/mammal/hooved/pig-baby"),
             ("elk-tamed", "animal/mammal/hooved/elk-tamed"), ("hare-adult", "animal/mammal/hare-adult"), ("hare-baby", "animal/mammal/hare-baby")]
    want = {n: {"cougar-*": ["wolf-*", "bear-*"]} for n, _ in files}
    p = predator_patches(files, want)
    dump(p, WC / "patches" / "fauna-cougar-predator.json")
    return len(p)


FREEZE_TASKS = ("wander", "fleeentity", "seekentity", "stayclosetoentity", "getoutofwater", "seekfoodandeat")
FREEZE_ANIMS = ("walk", "trot", "canter", "run", "stalk")
SPAWN_DY = -24.4   # from the camera 25 up over a plot's centre to just over its floor (qa-smallrodents; FAUNA review 6)
CHECK_S = (5, 15, 30)   # the stalk check's frames, seconds after the spawn


def scenario():
    """tools/clientrig/scenarios/fauna-cougar.yaml (cougar-r2): the shot template's plate pattern on open plots
    (fauna_pens.open_plots, the mammals-open ground south of Waldport, camera 3.5 up then 2.5 down). Day (11:00): the vanilla
    wolf for scale, the cougar male side / three-quarter front / front / rear, the female side and three-quarter, the
    kitten side and three-quarter; dusk (18:45): the wolf and the male side by side, and the male three-quarter. The animal
    spawns facing south (spawnat sets yaw 0): side = camera east looking west, 34front = south-east, front = south looking north,
    rear = north looking south. Dusk also: the stalk check, two cougars with their AI on and an elk 15 blocks off, shot and
    located every 5 s for 60 s. Ours are frozen elsewhere with stoptask, rmbh taskai and stopanim in 40 ms steps."""
    import math
    import fauna_pens as fp
    R = f"{D}:"

    EYE = 2.29   # the eye over the plot floor after cam_drop (new-mustelids, commit 481b527e: 2.6 put every subject 0.31 high)

    def pitch(d, mid):
        return round(-math.degrees(math.atan2(EYE - mid, d)), 1)

    def poses(d, mid, which):
        p, a = pitch(d, mid), round(d / math.sqrt(2), 2)
        allp = {"side": (d, 0, 270), "34front": (a, a, 315), "front": (0, d, 0), "rear": (0, -d, 180), "walk": (d, 0, 270)}
        return [(w, *allp[w], p) for w in which]
    S = [("cougar-01-wolf-yardstick", "game:wolf-eurasian-adult-male", 30, poses(5.5, 0.5, ("side", "34front"))),
         ("cougar-02-male", f"{R}cougar-adult-male", 32, poses(5.5, 0.45, ("side", "34front", "front", "rear"))),
         ("cougar-04-female", f"{R}cougar-adult-female", 32, poses(5.0, 0.42, ("side", "34front"))),
         ("cougar-05-kitten", f"{R}cougar-baby-male", 28, poses(3.2, 0.25, ("side", "34front")))]
    lat0, lon, step = 44.3706, -124.0925, 24
    kw = dict(cam_drop=2.5, freeze_ms=150, settle_ms=900, purge=4, freeze_seq=True)
    L = ["# Cougar, quality pass round 2 (docs/reviews/graphics/cougar-r2.md). Generated by tools/assets/fauna/make_cougar.py scenario;",
         "# do not edit by hand. The shot template's plate pattern (_fauna-shot-template.yaml) on open plots (fauna_pens.open_plots).",
         "# After the run: tools/clientrig/shotcheck.py and gradesheet.py (docs/reviews/graphics/WORKFLOW.md). Default world.",
         "- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 64", "- bot: cmd /time setmonth jul",
         "- bot: cmd /time set 11:00", "- bot: cmd /time stop", "- bot: cmd /weather acp 0",
         "- expect_no_startup_issues:",
         '  known: vanilla logs "RebuildLandClaimPartitions, but RegionSize is 0" at every client start, in every scenario',
         "- expect_no_log: Exception", "- expect_no_log: Missing mapping for texture", "- expect_no_log: could not be read",
         "- expect_no_log: Could not find shape", "- expect_no_log: No texture",
         "- cmd: /giveblock game:rock-granite 1", "- cmd: /giveblock game:sand-sandstone 1",
         f"- cmd: /rw tp {lat0} {lon} 2", "- bot: ready 64", "- sleep: 2000",
         # run 30750: the first plot's wolf never showed (the plot was levelled once, right after the first tp): level it once
         # before, as a warm-up, and wait
         "# warm-up: plot 1 levelled once before its own pass"]
    L += [x.replace("# plot 1:", "# warm-up:") for x in fp.open_plots(lat0, lon, step, [("warm-up", "-", 30, [])])] + ["- sleep: 3000"]
    # and one throwaway animal by the start point (new-mustelids: the first subject spawned in a run often never shows);
    # 14 south-east, behind every camera (they all look west to north), frozen; the first pose's kill (range 60) takes it
    tw = "game:wolf-eurasian-adult-male"
    L += [f"- bot: cmdseq 150 /entity spawnat {tw} 1 ~14 ~1 ~14 0 || /entity cmd e[type={tw},range=30,alive=true] rmbh taskai",
          "- sleep: 1500"]

    def plot(i, subj):
        return fp.open_plots(lat0 - i * step * fp.LAT_PER_BLOCK, lon, step, [subj], **kw)
    for i, subj in enumerate(S):
        L += plot(i, subj)
    # dusk (18:45, outside the cougar's 8-18 sleep hours), each on a fresh plot so no body from a day pose lies in frame
    # (run 30750: the lineup's male, walking north before the AI removal, lay at the edge of the next shot)
    wolf, male = "game:wolf-eurasian-adult-male", f"{R}cougar-adult-male"
    i_line = len(S)
    lat_m = lat0 - i_line * step * fp.LAT_PER_BLOCK
    dlon = fp.lon_per_block(lat_m)
    d = 10.0
    L += ["# dusk", "- bot: cmd /time set 18:45", "- sleep: 1500"]
    L += [x.replace("# plot 1:", "# dusk lineup plot:") for x in
          fp.open_plots(lat_m, lon, step, [("cougar-06-dusk-lineup", "-", 38, [])])]
    # lineup: camera due east 10 looking west (north = right); the wolf 2.6 south, the male 0.6 north (its tail runs north)
    L += ["- bot: cmd /entity cmd e[range=60] kill", "- sleep: 600",
          f"- bot: cmd /rw tp {lat_m:.6f} {lon + d * dlon:.6f} 3.5", "- sleep: 1000",
          f"- bot: cmd /we select ~{-d - 5:g} ~-3 ~-5 ~{-d + 5:g} ~0 ~5", "- bot: cmd /we delete", "- bot: cmd /we clear", "- sleep: 300",
          "- bot: cmd /tp ~ ~-2.5 ~", "- sleep: 600", f"- bot: look 270 {pitch(d, 0.5):g}", "- sleep: 500",
          "- shot: cougar-06-dusk-lineup-plate",
          # (run 4591: the male, spawned after the wolf, fled from it before his AI was removed: he goes first now)
          f"- bot: cmdseq 150 /entity spawnat {male} 1 ~{-d:g} ~0.3 ~-0.6 0 || /entity cmd e[type={male},range=20,alive=true] rmbh taskai",
          "- sleep: 300",
          f"- bot: cmdseq 150 /entity spawnat {wolf} 1 ~{-d:g} ~0.3 ~2.6 0 || /entity cmd e[type={wolf},range=20,alive=true] rmbh taskai",
          "- sleep: 900", "- shot: cougar-06-dusk-lineup"]
    # (cougar-07, the male three-quarter at dusk: dropped in batch 8, coordinator: run time)
    # (batches 1-6 shot the male walking with his AI on; runs 4591-29941 caught him side-on in one shot of three at best, he
    # walks out of frame. Batch 7, coordinator: dropped; the offline strips stand.)
    # the stalk and the AI check (batch 7; coordinator: a rig-only idle task in the shipped entity, above fleeing, could
    # freeze wild cougars if its gating failed, so none ships). Two cougars with their AI on and no commands, an elk cow
    # (prey, frozen) 15 blocks north of them, the camera 31 east (no player within 30; they flee players within 16) through
    # a long lens. Every 5 s for 60 s: their positions (locateg, into chat.txt) and a shot. They must wander, stalk the elk
    # (crouched, cougar_shape._stalk) and rush it within 7; the shots are the in-game stalk evidence.
    elk, fem = "game:deer-elk-adult-female", f"{R}cougar-adult-female"
    lat_c = lat0 - (i_line + 1) * step * fp.LAT_PER_BLOCK
    dlon_c = fp.lon_per_block(lat_c)
    cd = 31.0
    L += [x.replace("# plot 1:", "# stalk check plot:") for x in
          fp.open_plots(lat_c, lon, 70, [("cougar-09-dusk-stalkcheck", "-", 30, [])], flat=34)]
    L += ["- bot: cmd /entity cmd e[range=80] kill", "- sleep: 600",
          f"- bot: cmd /rw tp {lat_c - 7 * fp.LAT_PER_BLOCK:.6f} {lon + cd * dlon_c:.6f} 3.5", "- sleep: 1000",
          "- bot: cmd /tp ~ ~-2.5 ~", "- sleep: 600", f"- bot: look 270 {pitch(cd, 0.5):g}", "- sleep: 500",
          *[f"- shot: cougar-09-dusk-stalkcheck-{k:02d}s-plate" for k in CHECK_S],
          f"- bot: cmdseq 40 /entity spawnat {elk} 1 ~{-cd:g} ~0.3 ~-8 0 || /entity cmd e[type={elk},range=60,alive=true] rmbh taskai",
          f"- bot: cmd /entity spawnat {male} 1 ~{-cd:g} ~0.3 ~7 0", f"- bot: cmd /entity spawnat {fem} 1 ~{-cd - 2:g} ~0.3 ~8 0"]
    # (batch 8, coordinator: run 60231 timed out in this check at 60 s; it passed by 15 s, so 30 s, frames at 5, 15 and 30)
    prev = 0
    for k in CHECK_S:
        L += [f"- sleep: {(k - prev) * 1000 - 400}", f"- bot: mark stalkcheck-{k:02d}s",
              f"- bot: cmd /entity locateg e[type={male},range=80]", f"- bot: cmd /entity locateg e[type={fem},range=80]",
              f"- shot: cougar-09-dusk-stalkcheck-{k:02d}s"]
        prev = k
    L += ["- expect_no_log: Exception"]

    # batch 8 (coordinator, run 60231: the female's side and three-quarter off frame; FAUNA review 6, the standard): the far
    # freeze. Per pose, after the plate: the camera 25 up over the plot's centre (beyond the 16-block flee range), the
    # animal spawned under it and frozen in one 40 ms cmdseq, then teleported back onto the mark (`/tp e[..] ~ ~-24.4 ~` from
    # the camera, qa-smallrodents), the camera back on its pose. The lineup (two animals) keeps its own pattern.
    centre, pose_tp, first = None, None, True
    out = []
    for j, x in enumerate(L):
        if x is None:
            continue
        if x.startswith("# "):
            centre = None
        if x.startswith("- bot: cmd /rw tp ") and x.endswith(" 3.5"):
            if centre is None:
                centre = x.split()[5:7]
            pose_tp = x
        if x.startswith("# plot"):
            first = True
        if (x.startswith("- bot: cmdseq 150 /entity spawnat ") and L[j - 1].endswith("-plate") and j + 2 < len(L)
                and L[j + 1].startswith("- sleep:") and L[j + 2].startswith("- shot:")):
            code = x.split()[6]
            sel = f"/entity cmd e[type={code},range=40,alive=true]"
            freeze = ([f"{sel} stoptask {t}" for t in FREEZE_TASKS] + [f"{sel} rmbh taskai"] + [f"{sel} stopanim {m}" for m in FREEZE_ANIMS]
                      if code.startswith(R) else [f"{sel} rmbh taskai"])
            look = next(y for y in reversed(L[:j]) if y.startswith("- bot: look "))
            out += [f"- bot: cmd /rw tp {centre[0]} {centre[1]} 25", "- sleep: 300",
                    f"- bot: cmdseq 40 /entity spawnat {code} 1 ~0 ~{SPAWN_DY:g} ~0 0 || " + " || ".join(freeze)
                    + f" || /tp e[type={code},range=40,alive=true] ~ ~{SPAWN_DY:g} ~",
                    f"- sleep: {2500 if first else 1200}",   # a plot's first spawn of a shape shows late (qa-smallrodents)
                    pose_tp, "- sleep: 1000", "- bot: cmd /tp ~ ~-2.5 ~", "- sleep: 600", look, "- sleep: 700"]
            L[j + 1] = None   # the old settle wait
            first = False
            continue
        out.append(x)
    L = out

    # batch 7 (FAUNA rig notes, settled by run 24794: empty frames are animals that walked off before the AI removal took
    # hold): ours frozen with stoptask on every moving task, then `rmbh taskai`, then stopanim on the moving animations, in
    # 40 ms cmdseq steps (the vanilla wolf: the AI removal only). The 3 s wait after the camera drop is withdrawn.
    for j, x in enumerate(L):
        if x.startswith(f"- bot: cmdseq 150 /entity spawnat {R}cougar-") and x.endswith("rmbh taskai"):
            spawn, freeze = x.split(" || ")
            sel = freeze[:-len(" rmbh taskai")]
            L[j] = ("- bot: cmdseq 40 " + spawn[len("- bot: cmdseq 150 "):] + "".join(f" || {sel} stoptask {t}" for t in FREEZE_TASKS)
                    + f" || {sel} rmbh taskai" + "".join(f" || {sel} stopanim {m}" for m in FREEZE_ANIMS))
    out = HERE.parents[1] / "clientrig" / "scenarios" / "fauna-cougar.yaml"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__" and sys.argv[1:] == ["scenario"]:
    print(scenario())
    sys.exit(0)


if __name__ == "__main__":
    shapes()
    textures()
    dump(adult(), WC / "entities/animal/cougar-adult.json")
    dump(baby(), WC / "entities/animal/cougar-baby.json")
    item()
    lang()
    print("patches:", patches())
    print("cougar done; run tools/assets/merge_lang.py")
