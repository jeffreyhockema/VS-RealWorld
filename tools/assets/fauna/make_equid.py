"""Makes the feral horse and the feral burro of Real World Asset Pack (docs/GAMEPLAY.md, "Wildlife").

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_equid.py [--preview DIR] [--only shapes|textures|entities|items|lang]

Both are built from vanilla's elk, the one vanilla animal that is wild, tameable and rideable, so the taming and riding are
vanilla's own machinery (nothing in C#):

    wild foal (horse-<coat>-baby-*)  --fed 12 portions (grain, fruit mash, vegetables)-->  semitamedhorse-<coat>-<gender>-adult
    semitamed adult  --bridle (head) and saddle (back); ridden at the sprint gait on enough different days-->  tamedhorse-...
    tamed adult: the owner's; comes when called, rope-tieable, carries the vanilla tack (saddle, bridle, saddlebags, blanket,
    bedroll, lantern, weapons, pots), exactly like vanilla's tamed elk.

Everything is derived at generation time from vanilla's files (the elk's shapes, deer-adult, deer-baby, elk-tamed, elk-semitamed,
the creature item), so it keeps vanilla's behaviour, animations, speeds and sounds, with only the species' numbers changed:

    shapes/entity/equid/<kind>/{adult,baby}.json   elk's shape re-proportioned (make_equid_shape.py); same element names, so
                                                   every elk animation (and the rider's) drives it
    textures/entity/equid/<kind>/<coat>-{adult,baby}.png   elk's texture recoloured by luminance, hair and markings painted
    entities/equid/<kind>-{adult,baby}.json, semitamed<kind>.json, tamed<kind>.json
    itemtypes/creature/creature-equid.json         the creative spawner items, every coat and form (code creature, like vanilla's creature-mammal-hooved.json)
    patches/equid-prey.json                        wolves and bears hunt them (vanilla names its prey by wildcard in `game`)
    lang/parts/equids.json                         names (then tools/assets/merge_lang.py)

Real recordings of whinnies and brays come later; the sounds are the elk's and the deer's, `game:` prefixed.
"""
import argparse
import copy
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import make_equid_shape as S  # noqa: E402
import equid_paint as EP  # noqa: E402
import entityrender as er  # noqa: E402
from mods import CONTENT  # noqa: E402
from texlib import save  # noqa: E402
from vsjson import load  # noqa: E402

DOMAIN = "realworldassets"
VANILLA = Path(S.VANILLA)
ENT = VANILLA / "entities" / "animal" / "mammal" / "hooved"
TEXDIR = VANILLA / "textures" / "entity" / "animal" / "mammal" / "hooved" / "deer"

# ----------------------------------------------------------------------------- the species

HORSE_COATS = ["bay", "chestnut", "black", "grey", "dun", "palomino"]
BURRO_COATS = ["grey", "brown"]
COATS = {"horse": HORSE_COATS, "burro": BURRO_COATS}

SPECIES = {
    "horse": dict(
        weight=450, foal_weight=60, health=28, foal_health=9, carcass="game:carcass-large",
        meat=(18, 4), hide_large=2.0, hide_medium=0.0, fat=(2, 0.5), foal_meat=(4, 1), foal_hide_small=1.3,
        size=(0.92, 0.88), foal_size=0.92,     # batch 5: the foal on the rig at the adult's voxel scale (about 1.0 m)         # equids-r2: about 1.55 m at the withers (1.58 stallion, 1.51 mare)
        flee=0.09, flee_range=24, foal_flee=0.07,
        dmg=(10, 7), seat=-0.55, breaks=(20, 5),
        gaits=dict(walk=0.023, trot=0.04, canter=0.056, sprint=0.09, jump=0.085, walkback=0.011, swimforth=0.016),
        herd=(7, 3), maxgroup=14,
        # relative frequency of the coats among mustangs: bays, sorrels and duns
        weights=dict(bay=1.0, chestnut=0.7, dun=0.6, black=0.2, grey=0.2, palomino=0.1),
        climate=dict(minTemp=4, maxTemp=14, minRain=0.1, maxRain=0.45, minForest=0, maxForest=0.3, minShrubs=0, maxShrubs=1,
                     minForestOrShrubs=0, minY=0.9, maxY=2.7),
        bell="game:creature/animal/mammal/hooved/deer/elk-bugle*",
    ),
    "burro": dict(
        weight=200, foal_weight=30, health=16, foal_health=6, carcass="game:carcass-medium",
        meat=(11, 3), hide_large=1.0, hide_medium=1.0, fat=(1.5, 0.3), foal_meat=(2, 1), foal_hide_small=1.0,
        size=(0.7, 0.66), foal_size=0.7,
        flee=0.065, flee_range=20, foal_flee=0.05,
        dmg=(7, 5), seat=-0.2, breaks=(12, 4),
        gaits=dict(walk=0.0145, trot=0.029, canter=0.04, sprint=0.062, jump=0.06, walkback=0.008, swimforth=0.012),
        herd=(5, 3), maxgroup=10,
        weights=dict(grey=1.0, brown=0.5),
        climate=dict(minTemp=12, maxTemp=28, minRain=0.0, maxRain=0.25, minForest=0, maxForest=0.15, minShrubs=0, maxShrubs=1,
                     minForestOrShrubs=0, minY=0.85, maxY=2.4),
        bell="game:creature/hooved/generic/call*",
    ),
}
NAME = {"horse": "horse", "burro": "burro"}


# ----------------------------------------------------------------------------- colours

# Every coat is painted on the shape in 3D (equid_paint.py): colours and gradients follow the texel's place on the animal, so they
# run on across box edges (the elk's luminance map carried its dark neck, pale rump and dark box ends into every coat, and the
# body read as panels in game, run 43895). Per coat:
#   body        the coat colour (vanilla's earth band: value 40-200, moderate saturation)
#   points      lower legs (bay, dun, black), with `up` how far above the knee/hock they reach (1 = to the joint)
#   mane, tail  hair colours (tail defaults to the mane)
#   muzzle      the soft skin of the muzzle
#   pale        burro: muzzle, eye ring, belly and inner legs
#   stripe      dorsal stripe (dun, burro); cross: the burro's shoulder stripe; barring: faint leg bars (primitive marks)
#   dapple      dappled grey; face: star or blaze; socks: white lower legs ("L Fore", "R Hind" ...)
#   foal        the foal's coat when it differs (a grey is born dark and greys out with age)
WHITE = (222, 218, 206)
COAT = {
    "horse": {
        # (batch 7: the bay a step lighter and warmer, from (112, 66, 42): in run 19278 its side read near (81, 44, 24) on screen,
        # well under the destrier's (121, 65, 40) on the same plot, and the dark coat hid the painted volume)
        "bay": dict(body=(124, 71, 43), points=(38, 29, 25), up=0.6, mane=(32, 25, 22), muzzle=(46, 36, 32), hoof=(52, 44, 40), face="star"),
        "chestnut": dict(body=(132, 80, 50), mane=(98, 54, 32), muzzle=(80, 58, 46), hoof=(78, 64, 52), face="blaze", socks=["R Hind"]),
        "black": dict(body=(46, 39, 37), points=(28, 25, 24), up=0.6, sheen=0.40, mane=(22, 20, 20), muzzle=(40, 34, 31), hoof=(38, 34, 33)),   # black, a little warm; (60, 47, 40) read as dark brown in run 62048
        # run 47882: a pale mane and tail vanished on the grey coat; now a step darker than it, as on a dapple grey
        "grey": dict(body=(168, 166, 160), points=(112, 110, 106), up=0.6, dapple=True, mane=(116, 114, 110), tail=(108, 106, 102),
                     muzzle=(82, 78, 76), hoof=(72, 66, 60), foal=dict(body=(96, 86, 80), points=(66, 60, 58), mane=(74, 68, 64), tail=(74, 68, 64), dapple=False)),
        "dun": dict(body=(178, 146, 98), points=(46, 37, 30), up=0.6, mane=(42, 34, 28), stripe=(104, 80, 54), barring=0.16, muzzle=(58, 46, 40),
                    hoof=(56, 48, 42), head_k=0.9),
        "palomino": dict(body=(192, 156, 98), mane=(240, 232, 208), muzzle=(108, 92, 82), hoof=(98, 86, 74), face="star", socks=["L Fore"]),
    },
    "burro": {
        # burro-r2 (qa-burro): the grey a step warmer; the brown a dark Mojave brown, not the horse's red (saturation about 0.25);
        # the stripe and cross 15-25 % darker than the coat, not near-black straps
        "grey": dict(body=(120, 110, 98), pale=(206, 196, 178), mane=(48, 41, 37), tail=(110, 100, 89), tuft=(40, 34, 31), muzzle=(206, 196, 178),
                     hoof=(46, 41, 38), stripe=(94, 85, 75), cross=True, barring=0.08, ear_tip=(30, 26, 24), ear_in=(214, 204, 184)),
        "brown": dict(body=(80, 65, 55), pale=(184, 170, 152), mane=(36, 28, 24), tail=(76, 62, 52), tuft=(28, 22, 19), muzzle=(184, 170, 152),
                      hoof=(42, 36, 32), stripe=(62, 50, 42), cross=True, barring=0.07, ear_tip=(24, 19, 17), ear_in=(196, 182, 162)),
    },
}

HAIR = ("Mane", "Forelock", "Tail")        # name prefixes: the crest strips, drape strands and tufts, the dock, hair and strands
MUZZLE = ("Nose", "Snout", "MouthUp", "Jaw", "Jaw2")


# the dedicated rig's visible boxes standing in for the elk's names (make_equid_rig.ROLE: the elk's names there are the
# faceless tack frames)
ROLE = {"BodyRear": "Rear", "Barrel": "Midsection", "BodyChest": "Chest", "Skull": "Head"}


def extents(shape):
    """World-space (min, max) corners of every element in the rest pose, faceless ones too (the hidden slabs are landmarks).
    On the dedicated rig the visible boxes take their roles' names (Chest, Head ...) over the tack frames'."""
    from make_equid_preview import boxes
    ext = {n: (c.min(0), c.max(0)) for n, c, e in boxes(shape)}
    for vis, role in ROLE.items():
        if vis in ext:
            ext[role] = ext[vis]
    return ext


def _union(ext, names):
    got = [ext[n] for n in names if n in ext]
    return np.min([g[0] for g in got], 0), np.max([g[1] for g in got], 0)


def _mix(a, b, t):
    t = np.asarray(t, float)[..., None]
    return a * (1 - t) + np.asarray(b, float) * t


def coat_painter(kind, coat, shape, foal=False):
    """The per-face paint function for equid_paint.paint (see COAT)."""
    cd = dict(COAT[kind][coat])
    if foal and "foal" in cd:
        cd.update(cd["foal"])
    ext = extents(shape)
    # the rig's landmarks (batch 7: the crest and throat lines for the neck's ramp, the shoulder's and the haunch's back
    # edges for their rims, the withers, the face line for the muzzle), moved to the shape's (8, 0, 8) origin
    import make_equid_rig as RIG
    land = RIG.horse_body(RIG.Rig(), RIG.SPECIES[kind + ("-foal" if foal else "")])
    SH = np.array([8.0, 0.0])

    def wp(q):
        return np.array(q[:2], float) + SH
    c0, pl = wp(land["crest"][0]), wp(land["head"]["poll"])
    t0, t1 = wp(land["throat"][0]), wp(land["throat"][1])
    tip2 = wp(land["head"]["tip"])
    fax = (pl - tip2) / np.linalg.norm(pl - tip2)             # the face line, muzzle to poll
    hs_ = RIG.SPECIES[kind + ("-foal" if foal else "")]["hs"]
    face_deg = RIG.SPECIES[kind + ("-foal" if foal else "")]["face"]
    fl_len, fl_w = (3.6 if kind == "horse" else 2.2) * hs_ * (0.8 if foal else 1.0), 0.95 * hs_
    wx_, wy_ = wp(land["withers"])
    sh_a, sh_b = wp(land["shoulder"][0]), wp(land["shoulder"][1])
    hp_a, hp_b = wp(land["haunch"][0]), wp(land["haunch"][1])

    def line_d(P2, a, b):
        """signed distance from the line a->b, positive on the line's right (for a top-to-bottom line: behind it, +x)"""
        u = (b - a) / np.linalg.norm(b - a)
        return (P2[..., 0] - a[0]) * (-u[1]) + (P2[..., 1] - a[1]) * u[0]

    def neck_h(P2):
        """0 on the throat line, 1 on the crest (the chord from the withers to the poll)"""
        dt = line_d(P2, t0, t1)
        dt = dt * np.sign(line_d(c0[None], t0, t1)[0])
        dc = line_d(P2, c0, pl)
        dc = dc * np.sign(line_d(t0[None], c0, pl)[0])
        return np.clip(dt / np.maximum(dt + dc, 0.5), 0, 1)

    def trunk_k(hh):
        # batch 7 (FAUNA review 5, the destrier beside our stallion in run 19278): one value ramp over the trunk's depth,
        # +8 % at the topline to -12 % at the belly, so the colour and not the box edges carries the form
        hh = np.clip(hh, 0, 1)
        return (0.88 + 0.20 * hh ** 0.85) if not foal else (0.90 + 0.15 * hh ** 0.85)
    tlo, thi = _union(ext, ("Chest", "Midsection", "Rear"))
    belly, top = tlo[1], thi[1]
    zc = (tlo[2] + thi[2]) / 2
    knee = ext["L ArmLow"][1][1]
    hock = ext["L LegLow"][1][1]
    sh_lo, sh_hi = _union(ext, ("L Shoulder", "R Shoulder"))
    withers_x = (sh_lo[0] + sh_hi[0]) / 2 + 0.6
    ch_lo, ch_hi = ext["Chest"]
    head_lo, head_hi = ext["Head"]
    hzc = (head_lo[2] + head_hi[2]) / 2
    mz_lo, mz_hi = _union(ext, MUZZLE)
    tip_x = mz_lo[0]
    ears = {s: _union(ext, [n for n in ext if n.startswith(s + " Ear")]) for s in ("L", "R")}
    mus = []                                        # muscle highlights: (centre, radius)
    for n, r in (("L Shoulder", 4.0), ("R Shoulder", 4.0), ("L Haunch", 4.6), ("R Haunch", 4.6)):
        lo, hi = ext[n]
        c = (lo + hi) / 2; c[1] = lo[1] + (hi[1] - lo[1]) * 0.62
        mus.append((c, r))
    body = np.array(cd["body"], float)
    if foal:                                        # a foal's fuzzy coat: lighter, softer
        body = body * 0.9 + 22
    pts_col = cd.get("points")
    mane_col = np.array(cd.get("mane"), float)
    tail_col = np.array(cd.get("tail", cd["mane"]), float)
    if foal:
        mane_col = mane_col * 0.85 + body * 0.15 + 8
        tail_col = tail_col * 0.8 + body * 0.2 + 8
    seed0 = sum(map(ord, kind + coat)) % 997 + (500 if foal else 0)

    def legset(name):
        if any(k in name for k in ("Arm", "Front")): return "Fore"
        if any(k in name for k in ("LegUp", "LegLow", "Hind")): return "Hind"
        return None

    def fn(ctx):
        P, L, n, name, e = ctx["P"], ctx["L"], ctx["n"], ctx["name"], ctx["el"]
        name = ROLE.get(name, name)
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        h, w = P.shape[:2]
        x1, y1, x2, y2 = ctx["rect"]
        grain = EP.stepped_grain((h, w), seed0 + 13 * x1 + 7 * y1, amp=(0.05 if body.mean() > 60 else 0.06) if not foal else 0.07, spread=5.0 if not foal else 9.0)
        side = "L" if name.startswith("L ") else ("R" if name.startswith("R ") else None)
        # ---- hair
        if name.startswith(HAIR) and not (kind == "burro" and name in ("Tail", "Tail2")):
            col = tail_col if name.startswith("Tail") else mane_col
            if kind == "burro" and name == "Tail3":
                # batch 8: the switch painted, the cord's colour darkening into the tuft over the last segment's lower part
                col = _mix(tail_col * 0.92, np.array(cd.get("tuft", cd["mane"]), float), EP.smoothstep(0.8, 0.3, L[..., 1]))
            size = [e["to"][i] - e["from"][i] for i in range(3)]
            if name.startswith("Mane"):
                sid = np.floor(L[..., 1] * size[1] * PPU_HAIR) * 31 + np.floor(L[..., 2] * size[2] * 1.0)
            else:
                sid = np.floor(L[..., 0] * size[0] * PPU_HAIR) * 31 + np.floor(L[..., 2] * size[2] * PPU_HAIR) * 7
            v = 0.88 + 0.22 * EP.hash01(sid.astype(int) + seed0, np.full_like(sid, len(name)).astype(int))
            fine = EP.hash01(np.arange(w)[None, :].repeat(h, 0) + x1, np.arange(h)[:, None].repeat(w, 1) + y1, np.full((h, w), seed0))
            v = v + 0.08 * (fine - 0.5)
            if name.startswith("Tail") and not (kind == "burro" and name == "Tail3"):
                v = v * (0.92 + 0.14 * (1 - L[..., 1]) if name != "Tail" else 0.9)    # ends a little lighter than the roots
            if name == "Tail" and kind == "horse":     # batch 8: the dock darker toward its root on the croup
                v = v * (1 - 0.18 * EP.smoothstep(y.max() - 2.4, y.max() - 0.2, y))
            if n[1] < -0.5: v = v * 0.8
            if n[1] > 0.6 and col.mean() > 150: v = v * 0.9       # a flaxen crest's lit top read as a white bar (62048); 0.8 hid it (9333)
            if kind == "burro" and name.startswith("Mane"):     # the upright brush: body colour at the roots, dark tips
                col = _mix(body, col, EP.smoothstep(0.15, 0.75, L[..., 1]))
            elif col.ndim == 1:
                col = np.broadcast_to(col, (h, w, 3))
            if foal:
                v = 0.9 + (v - 0.9) * 0.6
                # a dark foal's soft hair still needs texel steps (black foal: stylecheck flat 0.49 with a plain multiply)
                return np.clip(col * v[..., None] + (v - 0.9)[..., None] * np.maximum(70 - col, 0), 0, 255)
            return np.clip(col * v[..., None], 0, 255)
        # ---- hooves
        if "Hoof" in name:
            hc = np.array(cd["hoof"], float)
            leg = (side or "") + " " + ("Fore" if "Front" in name else "Hind")
            if leg in cd.get("socks", []):
                hc = np.array((150, 132, 112), float)
            k = 0.82 + 0.3 * L[..., 1]
            return np.clip(hc * (k * grain)[..., None], 0, 255)
        # ---- eyes
        if "Eye" in name or "pupil" in name:
            # batch 8 (run 52255: a grey eye on a grey head all but vanished): a dark-mid iris under a darker lid line a
            # texel deep, the same on every coat; the foals' eye is one dark-mid texel (rule 4)
            out = np.broadcast_to(np.array((58, 42, 32), float), (h, w, 3)).copy()
            if abs(n[2]) > 0.6 and h > 1 and not foal:
                out[np.argmax(L[:, 0, 1])] = (16, 12, 10)
            return out
        col = np.broadcast_to(body, (h, w, 3)).copy()
        k = np.ones((h, w))
        torso = name in ("Chest", "Midsection", "Rear", "Hump", "Hump2", "Belly", "Belly2", "Croup", "Croup2", "Loin", "Breast", "Brisket") or "Shoulder" in name or "Haunch" in name or "ArmUp" in name
        neck = name in ("Neck", "NeckMid", "Neck2", "Throat")
        ls = legset(name) if not torso else None
        hh = (y - belly) / max(1e-6, top - belly)
        P2 = P[..., :2]
        # ---- form shading: countershaded trunk (vanilla's baked light: darker belly, full colour on the back)
        if kind == "burro" and ls:                  # burro-r2: the coat colour down to the knee and hock, then darker to the hoof
            j = knee if ls == "Fore" else hock      # (batch 7: over 4 voxels, 8 texels, not 3)
            k *= 0.88 - 0.30 * EP.smoothstep(j + 2.0, j - 2.0, y)
            if n[1] < -0.6: k *= 0.86
        elif ls:                                    # batch 5: legs a step under the body, not the trunk's ramp continued
            # (batch 7: the forearm and the gaskin go on in the belly's value and darken down the leg; the points do the rest)
            k *= 0.84 + 0.10 * EP.smoothstep(belly - 6.0, belly, y)
            if n[1] < -0.6 and not foal: k *= 0.86
            if n[1] > 0.6 and "LegUp Taper" in name: k *= 0.74     # batch 6: the thigh's top under the flank
        elif torso or (kind == "burro" and name in ("Tail", "Tail2")):
            k *= trunk_k(hh)
            if n[1] < -0.6 and not foal: k *= 0.86
            if n[1] > 0.6 and torso:                    # top faces take the full noon sun in game: paint them down a little
                if "ArmUp" in name:
                    k *= 0.74                           # batch 6: the forearm's top, as the thigh's
                elif "Shoulder" in name or "Haunch" in name or name == "Rear":
                    k *= 0.62                           # the slab and upper-arm tops (and the Rear's, under the croup) show only as
                else:                                   # thin strips beside the box above: at the side faces' value, or darker
                    k *= 0.88
                    # batch 8 (run 52255: the burro's trunk one box with a hard top edge): the back darkens toward its
                    # edges, so the top and the sides meet at closer values and the back reads round
                    if name in ("Chest", "Midsection", "Rear", "Croup"):
                        hw_ = (thi[2] - tlo[2]) / 2
                        k *= 1 - 0.08 * EP.smoothstep(hw_ - 1.6, hw_, np.abs(z - zc))
        if neck:
            # batch 7: one ramp over the whole neck in world space, throat line to crest, so the three crest boxes and the
            # throat read as one mass (run 19278: the throat box, unshaded, drew a seam down the neck)
            k *= 0.88 + 0.18 * neck_h(P2) ** 0.85
            if n[1] < -0.6: k *= 0.9
        if name in ("Head", "Cheek") or "Brow" in name:
            k *= cd.get("head_k", 1.0) * (0.92 + 0.08 * L[..., 1])
            if "Brow" in name and n[1] > 0.5: k *= 1.08   # the brow ridge catches the light over the eye
        # batch 8 (run 52288: the forelock box and the ears stacked as a block crown): the forelock painted, from the poll
        # between the ears down the forehead, strand by strand, its ends ragged and the lock narrowing as it falls
        if name == "Head":
            Fr = math.radians(face_deg)
            upn, bkn = (-math.sin(Fr), math.cos(Fr)), (math.cos(Fr), math.sin(Fr))
            on_top, on_back = n[0] * upn[0] + n[1] * upn[1] > 0.6, n[0] * bkn[0] + n[1] * bkn[1] > 0.6
            if on_top or on_back:
                P2h = P[..., :2]
                a = ((pl - P2h) * fax).sum(-1) if on_top else -np.hypot(P2h[..., 0] - pl[0], P2h[..., 1] - pl[1])
                strand = np.floor((z - hzc) * PPU_HAIR).astype(int)
                end = fl_len * (0.8 + 0.3 * EP.hash01(strand + seed0, np.full_like(strand, 17), np.full_like(strand, 2)))
                half = fl_w * (1 - 0.35 * np.clip(a / fl_len, 0, 1))
                on = (a < end) & (a > -1.4) & (np.abs(z - hzc) < half)
                hv = 0.86 + 0.2 * EP.hash01(strand + seed0, np.full_like(strand, 23), np.full_like(strand, 4))
                col = np.where(on[..., None], mane_col * hv[..., None] / np.maximum(k[..., None], 0.3), col)
        if name in MUZZLE:
            k *= cd.get("head_k", 1.0) * 0.96
            if n[1] < -0.5: k *= 0.88
        # muscle highlights on the outward faces
        if torso or neck:
            outward = n[2] * np.sign(z - zc + 1e-6)
            mk = np.zeros((h, w))
            for c, r in mus:
                d2 = ((P - c) ** 2).sum(-1) / (r * r)
                mk = np.maximum(mk, np.exp(-d2 * 1.6))
            k *= 1 + cd.get("sheen", 0.07) * mk * np.clip(outward + max(n[1], 0), 0, 1)
        # batch 5: the shoulder painted on the one chest mass: the point of the shoulder a lit knob
        if name == "Chest" and abs(n[2]) > 0.6 and kind == "horse":
            px_, py_ = ch_lo[0] + 0.7, belly + (top - belly) * 0.55
            k *= 1 + 0.07 * np.exp(-((x - px_) ** 2 + (y - py_) ** 2) / 1.4)
        side_face = abs(n[2]) > 0.6
        # batch 7 (FAUNA review 5): darker rims a texel wide on the back edges of the shoulder (withers to elbow) and of the
        # haunch (the stifle line, and the buttock's rear outline), a lit texel band in front of the shoulder's
        if side_face and name in ("Chest", "Midsection", "Belly"):
            sd = line_d(P2, sh_a, sh_b)
            span = EP.smoothstep(sh_a[1] + 0.3, sh_a[1] - 0.8, y) * EP.smoothstep(sh_b[1] - 0.6, sh_b[1] + 0.6, y)
            # (batch 8, run 52288: the texel-wide rims read as the edges of armour plates: now soft, over about 4 texels)
            dark = 0.08 * EP.smoothstep(-0.6, 0.2, sd) * np.exp(-np.clip(sd, 0, None) / 1.2)
            lit = 0.025 * EP.smoothstep(-2.6, -1.2, sd) * EP.smoothstep(0.0, -0.8, sd)
            k *= 1 - span * (dark - lit)
        if side_face and name in ("Rear", "Croup", "Midsection", "Belly"):
            sd = line_d(P2, hp_a, hp_b)
            span = EP.smoothstep(hp_a[1] + 0.3, hp_a[1] - 0.8, y) * EP.smoothstep(hp_b[1] - 0.6, hp_b[1] + 0.6, y)
            dark = 0.06 * EP.smoothstep(0.6, -0.2, sd) * np.exp(-np.clip(-sd, 0, None) / 1.2)
            lit = 0.02 * EP.smoothstep(0.0, 0.6, sd) * EP.smoothstep(2.0, 1.0, sd)
            k *= 1 - span * (dark - lit)
        if side_face and name in ("Rear", "Croup"):
            size = [e["to"][i] - e["from"][i] for i in range(3)]
            k *= 1 - 0.09 * np.exp(-((1 - L[..., 0]) * size[0]) / 0.9)       # the buttock's rear outline (batch 8: soft)
        # the withers: a soft light where the crest runs out onto the back (batch 7: the withers box read as a bump)
        if name in ("Chest", "Midsection"):
            k *= 1 + 0.05 * np.exp(-((x - wx_) ** 2 / 8.0 + (y - wy_) ** 2 / 2.0))
        # the chest front (batch 7: a flat slab in the three-quarter view): darker to its sides and toward the forelegs
        if name == "Chest" and n[0] < -0.6:
            k *= 1 - 0.14 * EP.smoothstep(1.0, (ch_hi[2] - ch_lo[2]) / 2, np.abs(z - zc)) - 0.08 * EP.smoothstep(0.45, 0.0, hh)
        # the mane falls down the off (right) side of the neck: painted, ragged at its lower edge strand by strand
        if neck and name != "Throat" and P[..., 2].mean() < zc - 0.3 and n[2] < -0.6 and kind == "horse":
            size = [e["to"][i] - e["from"][i] for i in range(3)]
            strand = np.floor(L[..., 0] * size[0] * PPU_HAIR).astype(int)
            fall = 2.0 + 0.9 * EP.hash01(strand + seed0, np.full_like(strand, 3), np.full_like(strand, 5))
            on = (1 - L[..., 1]) * size[1] < fall
            hv = 0.9 + 0.2 * EP.hash01(strand + seed0, np.full_like(strand, 9), np.full_like(strand, 1))
            mc = (mane_col * hv[..., None]) if not foal else (mane_col * hv[..., None])
            col = np.where(on[..., None], mc / np.maximum(k[..., None], 0.3), col)
        # legs: inner faces and the backs darker
        if ls:
            inner = -n[2] * np.sign(z - zc + 1e-6)
            k *= np.where(inner > 0.5, 0.84, 1.0)
            if n[0] > 0.6: k *= 0.93
        # ---- dapples (world-space cells: light centres, a darker net between)
        if cd.get("dapple") and (torso or neck or (ls and np.mean(y) > knee)):
            cs = 2.3
            g = P / cs
            gi = np.floor(g).astype(int)
            dmin = np.full((h, w), 9.0)
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    for oz in (-1, 0, 1):
                        cx, cy, cz = gi[..., 0] + ox, gi[..., 1] + oy, gi[..., 2] + oz
                        jx = EP.hash01(cx, cy, cz); jy = EP.hash01(cy + 7, cz, cx); jz = EP.hash01(cz + 3, cx, cy)
                        d = np.sqrt((g[..., 0] - cx - jx) ** 2 + (g[..., 1] - cy - jy) ** 2 + (g[..., 2] - cz - jz) ** 2)
                        dmin = np.minimum(dmin, d)
            fade = EP.smoothstep(0.05, 0.45, hh) if not neck else 0.7
            k *= 1 + (0.09 * EP.smoothstep(0.42, 0.18, dmin) - 0.07 * EP.smoothstep(0.42, 0.62, dmin)) * fade
        # ---- points: lower legs (and the ear rims) in the dark colour
        if ls and pts_col is not None:
            j = knee if ls == "Fore" else hock
            up = cd.get("up", 1.0)
            # (batch 7, the destrier comparison: a hard sock line at the knee; the dark now fades up the leg over about six
            # texels, from just under the knee and hock to the lower forearm and gaskin)
            t = EP.smoothstep(j + 1.0 + 3.2 * up, j - 0.2, y) if up > 0 else 0
            if foal: t = t * 0.55
            col = _mix(col, pts_col, t)
        elif ls and kind == "horse":                # no points (chestnut, palomino): the legs still darken toward the hoof
            j = knee if ls == "Fore" else hock
            k *= 1 - 0.10 * EP.smoothstep(j + 3.0, j - 1.0, y)
        # dorsal stripe and the burro's shoulder cross
        if cd.get("stripe") is not None and (torso or name == "Tail") and n[1] > 0.15:   # not on the neck (burro-r2: harness cues)
            t = EP.smoothstep(0.55, 0.3, np.abs(z - zc)) * (0.95 if not foal else 0.6)    # one texel wide (burro-r2, equids-r2)
            col = _mix(col, cd["stripe"], t)
        if cd.get("cross") and (torso and "Haunch" not in name) and name != "Rear" and abs(n[1]) < 0.9 or (cd.get("cross") and name in ("Chest", "Midsection") and n[1] >= 0.9):
            # burro-r2: a narrow bar that ends about half way down the barrel, fading out
            t = EP.smoothstep(0.6, 0.35, np.abs(x - withers_x - (top - y) * 0.12)) * EP.smoothstep(0.5, 0.8, hh) * (0.85 if not foal else 0.55)
            col = _mix(col, cd["stripe"], t)
        if cd.get("barring") and ls:
            bar = (np.floor(y * 2.0) % 3 == 0) & (y < (knee if ls == "Fore" else hock) + 1)
            k *= np.where(bar, 1 - cd["barring"], 1.0)
        # ---- burro pale parts: belly, inner legs, muzzle, eye ring
        if cd.get("pale") is not None:
            pale = np.array(cd["pale"], float)
            if torso and name not in ("Chest", "Midsection", "Belly", "Belly2"):
                # batch 5 (the rig): the haunch and the forearm tops pale underneath only (else they read as white shorts)
                col = _mix(col, pale, np.where(n[1] < -0.6, 0.9, 0.0))
            elif torso:
                # (batch 7, run 19278: the band read as a blanket hem, a hard horizontal edge: now a soft fade over the lower
                # 40 % of the barrel that never reaches full pale on the side; full pale only underneath)
                t = EP.smoothstep(0.40, 0.0, hh) ** 1.4 * 0.8
                if n[1] < -0.6: t = np.ones_like(t)
                else:                                   # run 15093: the band ended in a hard line (the value lift below switched
                    q = np.floor(P * 2).astype(int)     # on at t 0.5); a per-texel dither, strongest mid-transition, 1-2 px deep
                    t = np.clip(t + (EP.hash01(q[..., 0] + 11, q[..., 1], q[..., 2]) - 0.5) * 0.35 * (4 * t * (1 - t)), 0, 1)
                lift = 1.0 / trunk_k(hh) * 0.95         # undoes the belly shade under the pale
                col = _mix(col, pale, t * 0.9); k = k * (1 + (lift - 1) * t)
            if ls:
                inner = -n[2] * np.sign(z - zc + 1e-6)
                col = _mix(col, pale, np.where(inner > 0.5, 0.7, 0.0) + np.where((inner <= 0.5) & (y < belly), 0.25, 0.0))
            if name == "Head" and abs(n[2]) > 0.6:      # the pale eye ring
                ey = ext["R Eye"]; ec = (ey[0] + ey[1]) / 2
                d = np.sqrt((x - ec[0]) ** 2 + (y - ec[1]) ** 2)
                col = _mix(col, pale, EP.smoothstep(1.4, 0.8, d) * 0.6)
        # ---- muzzle: soft dark skin on the horse, pale on the burro, darkest at the nostrils
        if name in MUZZLE or name in ("Head", "Cheek"):
            # batch 7: along the face line from the muzzle's tip (the head hangs at 50-ish degrees, so a gradient in x ran
            # across the face), a soft ramp over about 4 voxels instead of the muzzle boxes' edges
            dax = ((P2 - tip2) * fax).sum(-1) / hs_ * 0.88
            if kind == "horse":
                m = EP.smoothstep(4.6, 0.8, dax) * 0.85
            else:                                   # the burro's pale mealy muzzle, its edge soft
                m = EP.smoothstep(5.6, 3.4, dax) * 0.92
            col = _mix(col, cd["muzzle"], m)
            if kind == "burro":
                col = _mix(col, (52, 44, 40), EP.smoothstep(1.0, 0.1, dax) * 0.6)
            k *= 1 - 0.12 * EP.smoothstep(2.4, 0.2, dax)      # darkest at the nostrils and the lips
        # ---- ears: dark tips and rims (bay, dun, burro); the inside darker
        if "Ear" in name and side:
            lo, hi = ears[side]
            tip = EP.smoothstep(lo[1] + (hi[1] - lo[1]) * 0.55, hi[1], y)
            dark = cd.get("ear_tip", pts_col)
            if dark is not None:
                col = _mix(col, dark, tip * 0.85)
            if cd.get("ear_in") is not None and n[0] < -0.3:       # burro-r2: a pale cream inner face with a dark rim
                rim = np.maximum(EP.smoothstep(0.3, 0.12, L[..., 2]), EP.smoothstep(0.7, 0.88, L[..., 2]))
                col = _mix(col, cd["ear_in"], (1 - rim) * (1 - tip) * 0.85)
                col = _mix(col, cd["ear_tip"], rim * 0.7)
            elif n[0] < -0.3: k *= 0.8
        # ---- white face marks and socks
        face = cd.get("face")
        if face and (name == "Head" or name in ("MouthUp", "Nose", "Snout")):
            fwd = -n[0] + 0.6 * n[1]
            on = fwd > 0.45
            if face == "star" and name == "Head":
                cy = head_lo[1] + (head_hi[1] - head_lo[1]) * 0.62
                d = np.sqrt(((y - cy) / 1.1) ** 2 + ((z - hzc) / 0.8) ** 2)
                t = EP.smoothstep(1.0, 0.7, d) * on
                col = _mix(col, WHITE, t); k = np.where(t > 0.5, 1.0, k)
            if face == "blaze":
                t = EP.smoothstep(0.75, 0.45, np.abs(z - hzc)) * on
                if name == "Head":
                    t = t * EP.smoothstep(head_lo[1] + 1.0, head_lo[1] + 2.5, y)
                col = _mix(col, WHITE, t); k = np.where(t > 0.5, 1.0, k)
        if ls and side and (side + " " + ls) in cd.get("socks", []):
            j = knee if ls == "Fore" else hock
            t = EP.smoothstep(j - 2.6, j - 3.6, y)
            col = _mix(col, WHITE, t); k = np.where(t > 0.5, np.maximum(k, 0.92), k)
        if foal:                                    # a foal's fuzz: pale belly, inner legs and muzzle
            k = 1 + (k - 1) * 0.85
            if kind == "burro" and (torso or neck):    # burro-r2: a shaggy coat, the grain in soft waves
                k = k * (1 + 0.05 * np.sin(y * 1.7 + x * 0.6 + z * 0.9))
            light = np.minimum(255, body * 1.18 + 34)
            if torso or neck:
                col = _mix(col, light, (EP.smoothstep(0.6, 0.2, hh) * 0.8 + (0.2 if n[1] < -0.6 else 0)) if not neck else (1 - L[..., 0]) * 0.35)
            if ls:
                inner = -n[2] * np.sign(z - zc + 1e-6)
                col = _mix(col, light, np.where(inner > 0.5, 0.45, 0.15))
            if name in MUZZLE and kind == "horse":
                col = _mix(col, light, 0.25)
        # the grain is added in proportion to a floor value, so dark coats get visible texel steps too (a pure multiply left the
        # black coat a flat fill: stylecheck flat 0.79)
        base = col * k[..., None]
        # (foals a higher floor: the black foal's soft fuzz was stylecheck flat 0.49, over vanilla's 0.48)
        return np.clip(base + (grain - 1)[..., None] * np.maximum(base, 96 if foal else 78), 0, 255)
    return fn


PPU_HAIR = 2


def paint_skin(kind, coat, shape, foal=False):
    pw, ph = int(round(shape["textureWidth"] * S.PPU)), int(round(shape["textureHeight"] * S.PPU))
    img = EP.paint(shape, S.PPU, (pw, ph), coat_painter(kind, coat, shape, foal))
    return EP.bleed(img, 2)


# ----------------------------------------------------------------------------- json helpers

def jwrite(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False); f.write("\n")


def deep_merge(a, b):
    """Vanilla's inheritFrom: objects merge key by key, anything else (arrays too) is replaced."""
    out = copy.deepcopy(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict): out[k] = deep_merge(out[k], v)
        else: out[k] = copy.deepcopy(v)
    return out


def rename_key(k, kind):
    if k.startswith("deer-elk-"):
        r = "%s-*-%s" % (kind, k[len("deer-elk-"):])
        return r.replace("-*-*", "-*")
    return k


def resolve(obj, kind):
    """Picks the elk's value out of every `...ByType` object (the other deer, goats and so on are dropped) and renames keys
    like deer-elk-adult-male to horse-*-adult-male; keys on gender or age (*-male, *-adult) stay as they are."""
    if isinstance(obj, list): return [resolve(x, kind) for x in obj]
    if not isinstance(obj, dict): return obj
    out = {}
    for k, v in obj.items():
        if k.endswith("ByType") and isinstance(v, dict):
            keep = {}
            for kk, vv in v.items():
                if kk.startswith("deer-") and not kk.startswith("deer-elk-"): continue
                if kk.startswith("tameddeer-") or kk.startswith("semitameddeer-"): continue
                keep[rename_key(kk, kind)] = resolve(vv, kind)
            # the elk's own entries first, so they win over a trailing "*"
            if keep: out[k] = keep
        else:
            out[k] = resolve(v, kind)
    return out


def fix_strings(obj, kind):
    """The codes of the neighbours (mother, stallion, grown form, tamed form) in our domain; `game:` on vanilla sound paths."""
    if isinstance(obj, list): return [fix_strings(x, kind) for x in obj]
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(v, str) and (k in ("sound", "eatSound", "hurt", "death") or k.endswith("SoundByType")) and ":" not in v and "/" in v:
                v = "game:" + v
            out[k] = fix_strings(v, kind)
            if k.endswith("ByType") and k.lower().endswith("soundbytype") and isinstance(v, dict):
                out[k] = {kk: ("game:" + vv if isinstance(vv, str) and ":" not in vv and "/" in vv else vv) for kk, vv in v.items()}
        return out
    if isinstance(obj, str):
        s = obj
        s = s.replace("semitameddeer-", "%s:semitamed%s-" % (DOMAIN, kind)).replace("tameddeer-", "%s:tamed%s-" % (DOMAIN, kind))
        s = s.replace("deer-{type}-", "%s:%s-{type}-" % (DOMAIN, kind))
        s = s.replace("%s:%s:" % (DOMAIN, DOMAIN), DOMAIN + ":")
        return s
    return obj


def prune_baby(obj):
    """Tamed elk are adults only: the keys written for the calf (*-baby) can never match."""
    if isinstance(obj, list): return [prune_baby(x) for x in obj]
    if not isinstance(obj, dict): return obj
    out = {}
    for k, v in obj.items():
        if k.endswith("ByType") and isinstance(v, dict):
            v = {kk: vv for kk, vv in v.items() if "-baby" not in kk}
            if not v: continue
        out[k] = prune_baby(v)
    return out


def strip_behaviors(beh, drop=("antlergrowth",)):
    return [b for b in beh if b.get("code") not in drop]


def drops(kind, baby, tamed=False):
    sp = SPECIES[kind]
    if baby:
        meat, small = sp["foal_meat"], sp["foal_hide_small"]
        return [
            {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": meat[0], "var": meat[1]}},
            {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": small, "var": 0}},
        ]
    d = [
        {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": sp["meat"][0], "var": sp["meat"][1]}},
        {"type": "item", "code": "game:hide-raw-large", "quantity": {"avg": sp["hide_large"], "var": 0}},
    ]
    if sp["hide_medium"]:
        d.append({"type": "item", "code": "game:hide-raw-medium", "quantity": {"avg": sp["hide_medium"], "var": 0}})
    d.append({"type": "item", "code": "game:fat", "quantity": {"avg": sp["fat"][0], "var": sp["fat"][1]}})
    return d


_ADULT = {}


def adult_shape(kind):
    """The adult shape on the dedicated rig (make_equid_rig.py: the horse from round 2, the burro from batch 5). Built once
    per run."""
    if kind not in _ADULT:
        import make_equid_rig as RIG
        _ADULT[kind] = RIG.adult(kind)
    return copy.deepcopy(_ADULT[kind])


def baby_shape(kind):
    """The foal on the rig (batch 5: the elk calf's long thin legs and deer head read as a fawn)."""
    import make_equid_rig as RIG
    return RIG.baby(kind)


def stats(kind):
    """Back and head heights of the adult shape, in blocks at entity size 1."""
    from make_equid_preview import boxes
    sh = adult_shape(kind)
    b = {n: c for n, c, e in boxes(sh)}
    for vis, role in ROLE.items():
        if vis in b:
            b[role] = b[vis]
    back = max(b[n][:, 1].max() for n in ("Chest", "Midsection", "Loin", "Hump2") if n in b)   # the top caps (item 10) are the back
    head = max(b["Head"][:, 1].max(), b["L Ear"][:, 1].max())
    eye = max(b["R Eye"][:, 1].max(), b["L Eye"][:, 1].max())
    width = max(np.ptp(b["Chest"][:, 2]), np.ptp(b["Rear"][:, 2]))
    return dict(back=back / 16, head=head / 16, eye=eye / 16, width=width / 16, length=(b["Rear"][:, 0].max() - b["Nose"][:, 0].min()) / 16)


def lower_step(o):
    """Vanilla's elk climbs 3 blocks (stepHeight 3.1251); a horse or burro steps up one block, not up a ruin's wall."""
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k == "stepHeight" and isinstance(v, (int, float)): o[k] = 1.1251
            elif k == "stepHeightByType" and isinstance(v, dict): o[k] = {kk: (1.1251 if isinstance(vv, (int, float)) else vv) for kk, vv in v.items()}
            else: lower_step(v)
    elif isinstance(o, list):
        for v in o: lower_step(v)
    return o


def build_wild(kind, baby):
    sp = SPECIES[kind]
    src = load(str(ENT / ("deer-baby.json" if baby else "deer-adult.json")))
    ent = fix_strings(resolve(src, kind), kind)
    st = stats(kind)
    size_m, size_f = sp["size"]
    ent["code"] = kind
    coats = COATS[kind]
    age = "baby" if baby else "adult"
    ent["variantgroups"] = [{"code": "type", "states": coats}, {"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    for k in ("weightByType", "hitBoxSizeByType", "deadhitBoxSizeByType", "eyeHeightByType", "weight", "hitboxSize", "deadHitboxSize", "eyeHeight"):
        ent.pop(k, None)
    hbx = round(0.55 + 0.45 * size_f * (st["length"] / 2.2), 2) if not baby else None
    if baby:
        ent["weight"] = sp["foal_weight"]
        ent["hitboxSize"] = {"x": 0.8 if kind == "horse" else 0.6, "y": 1.05 if kind == "horse" else 0.7}
        ent["deadHitboxSize"] = {"x": ent["hitboxSize"]["x"], "y": 0.3}
        ent["eyeHeight"] = 0.85 if kind == "horse" else 0.58
    else:
        ent["weight"] = sp["weight"]
        ent["hitboxSize"] = {"x": 1.2 if kind == "horse" else 0.8, "y": round(st["back"] * size_f + 0.1, 2)}
        ent["deadHitboxSize"] = {"x": ent["hitboxSize"]["x"], "y": 0.5 if kind == "horse" else 0.4}
        ent["eyeHeight"] = round(st["eye"] * size_f, 2)
    ent["tags"] = ["animal", "huntable", "habitat-land"] + ([] if baby else ["adult"])
    att = ent["attributes"]
    att.pop("trappableByType", None); att.pop("trappable", None)
    att.pop("harshWinterSpawnRate", None) if False else None
    att["handbook"] = {"groupcode": "creaturegroup-%s" % kind}
    # client
    cl = ent["client"]
    cl["shape"] = {"base": "%s:entity/equid/%s/%s" % (DOMAIN, kind, age)}
    cl.pop("shapeByType", None)
    cl.pop("textureByType", None); cl.pop("texture", None)
    cl["texture"] = {"base": "%s:entity/equid/%s/{type}-%s" % (DOMAIN, kind, age)}
    if baby:
        cl["size"] = sp["foal_size"]
    else:
        cl.pop("size", None)
        cl["sizeByType"] = {"*-adult-male": size_m, "*-adult-female": size_f}
    cl["behaviors"] = strip_behaviors(cl["behaviors"])
    # server
    sv = ent["server"]
    sv["behaviors"] = strip_behaviors(sv["behaviors"])
    for b in sv["behaviors"]:
        c = b.get("code")
        if c == "health":
            hp = sp["foal_health"] if baby else sp["health"]
            for k in ("currenthealthByType", "maxhealthByType"): b.pop(k, None)
            b["currenthealth"] = hp; b["maxhealth"] = hp
        elif c == "deaddecay":
            b.pop("decayedBlockByType", None); b.pop("decayedBlock", None)
            b["hoursToDecay"] = 96
            b["decayedBlock"] = "game:carcass-small" if baby else sp["carcass"]
        elif c == "harvestable":
            b["drops"] = drops(kind, baby)
        elif c == "grow":
            hours = b.get("hoursToGrow", 672)
            b["fedAdultEntityCodesByType"] = {"*-male": ["%s:semitamed%s-{type}-male-adult" % (DOMAIN, kind)], "*-female": ["%s:semitamed%s-{type}-female-adult" % (DOMAIN, kind)]}
            b["adultEntityCodesByType"] = {"*-male": ["%s:%s-{type}-adult-male" % (DOMAIN, kind)], "*-female": ["%s:%s-{type}-adult-female" % (DOMAIN, kind)]}
        elif c == "taskai":
            tune_tasks(b["aitasks"], kind, baby, tamed=False)
    if not baby:
        for k in ("spawnconditions", "spawnconditionsByType"):
            sv.pop(k, None)
        sv["spawnconditions"] = spawn(kind)
        sv["spawnconditionsByType"] = {"*": {"climate": dict(sp["climate"])}}
    ent.pop("soundsByType", None)
    if baby:
        ent["sounds"] = {k: v for k, v in ent.get("sounds", {}).items() if k in ("hurt", "death")}
    else:
        ent["sounds"] = {"hurt": "game:creature/animal/mammal/hooved/deer/elk-hurt*", "death": "game:creature/animal/mammal/hooved/deer/elk-death*"}
    return lower_step(ent)


def spawn(kind):
    sp = SPECIES[kind]
    companions = ["%s:%s-{type}-adult-female" % (DOMAIN, kind), "%s:%s-{type}-baby-male" % (DOMAIN, kind), "%s:%s-{type}-baby-female" % (DOMAIN, kind)]
    w = sp["weights"]
    wg = 0.0032 if kind == "horse" else 0.0028
    rt = 0.0006 if kind == "horse" else 0.0005
    tot = sum(w.values())
    tries = {"%s-%s-adult-male" % (kind, c): round(wg * w[c] / tot, 6) for c in COATS[kind]}
    tries["*"] = {"avg": 0, "var": 0}
    chance = {"%s-%s-adult-male" % (kind, c): round(rt * w[c] / tot, 7) for c in COATS[kind]}
    chance["*"] = 0
    herd = {"avg": sp["herd"][0], "var": sp["herd"][1]}
    blocks = ["game:air", "game:tallgrass-*", "game:snowlayer-1", "game:flower-*"]
    return {
        "worldgen": {
            "triesPerChunkByType": {k: ({"avg": v, "var": 0} if not isinstance(v, dict) else v) for k, v in tries.items()},
            "tryOnlySurface": True, "groupSize": herd, "insideBlockCodes": blocks, "companions": companions,
        },
        "runtime": {
            "group": "neutral", "MinDistanceToPlayer": 30, "tryOnlySurface": True, "chanceByType": chance, "minLightLevel": 10,
            "groupSize": herd, "maxQuantity": 2, "maxQuantityByGroup": {"code": "realworldassets:%s-*" % kind, "maxQuantity": sp["maxgroup"]},
            "insideBlockCodes": blocks, "companions": companions,
        },
    }


def tune_tasks(tasks, kind, baby, tamed):
    sp = SPECIES[kind]
    for t in tasks:
        c = t.get("code")
        if c == "fleeentity":
            t.pop("movespeedByType", None)
            t["movespeed"] = sp["foal_flee"] if baby else sp["flee"]
            if not tamed:
                t["seekingRange"] = sp["flee_range"]
        elif c == "meleeattack":
            t.pop("damageByType", None)
            t["damageByType"] = ({"*-male-*": sp["dmg"][0], "*-female-*": sp["dmg"][1]} if tamed else {"*-male": sp["dmg"][0], "*-female": sp["dmg"][1]})
        elif c == "idle" and t.get("animation") == "Sleep":
            # horses doze on their feet and lie down only briefly: short, rare, at night and the heat of noon
            t["minduration"], t["maxduration"] = 20000, 60000
            t["mincooldown"], t["maxcooldown"] = 240000, 900000
            t["duringDayTimeFrames"] = [{"fromHour": 22, "toHour": 24}, {"fromHour": 0, "toHour": 4}]
        elif c == "idle" and t.get("animation") == "Roar":
            t.pop("soundByType", None); t["sound"] = sp["bell"]
            t.pop("mindurationByType", None); t.pop("maxdurationByType", None)
            t["minduration"] = 2800; t["maxduration"] = 2950
            t.pop("soundRangeByType", None); t["soundRange"] = 100 if kind == "horse" else 70
        if kind == "burro":
            for k in ("movespeed",):
                if c in ("wander", "seekfoodandeat") and isinstance(t.get(k), (int, float)): t[k] = round(t[k] * 0.9, 5)


def build_tamed(kind, semi):
    sp = SPECIES[kind]
    st = stats(kind)
    size_m, size_f = sp["size"]
    tamed = load(str(ENT / "elk-tamed.json"))
    ent = tamed
    if semi:
        s = load(str(ENT / "elk-semitamed.json"))
        s.pop("inheritFrom", None)
        ent = deep_merge(tamed, s)
        ent["code"] = "semitameddeer"
    ent = fix_strings(resolve(ent, kind), kind)
    ent = prune_baby(ent)
    ent["code"] = ("semitamed%s" if semi else "tamed%s") % kind
    ent["variantgroups"] = [{"code": "type", "states": COATS[kind]}, {"code": "gender", "states": ["male", "female"]}, {"code": "age", "states": ["adult"]}]
    ent["tags"] = ["animal", "huntable", "habitat-land", "semitamed" if semi else "tamed"]
    ent["weight"] = sp["weight"]
    for k in ("hitBoxSizeByType", "deadhitBoxSizeByType", "eyeHeightByType"):
        ent.pop(k, None)
    ent["hitboxSize"] = {"x": 1.2 if kind == "horse" else 0.8, "y": round(st["back"] * size_f + 0.1, 2)}
    ent["deadHitboxSize"] = {"x": ent["hitboxSize"]["x"], "y": 0.5 if kind == "horse" else 0.4}
    ent["eyeHeight"] = round(st["eye"] * size_f, 2)
    ent["attributes"]["handbook"] = {"groupcode": "creaturegroup-%s" % kind}
    ent["handbook"] = {"exclude": True}
    cl = ent["client"]
    cl.pop("shapeByType", None); cl.pop("texturesByType", None)
    cl["shape"] = {"base": "%s:entity/equid/%s/adult" % (DOMAIN, kind)}
    cl["textures"] = {"skin": {"base": "%s:entity/equid/%s/{type}-adult" % (DOMAIN, kind)}}
    cl["sizeByType"] = {"*-male-adult": size_m, "*-female-adult": size_f}
    cl["behaviors"] = strip_behaviors(cl["behaviors"])
    sv = ent["server"]
    sv["behaviors"] = strip_behaviors(sv["behaviors"])
    bc = ent["behaviorConfigs"]
    bc.pop("antlergrowth", None)
    # the numbers
    hp = sp["health"]
    bc["health"] = {"currenthealth": hp, "maxhealth": hp}
    bc["deaddecay"] = {"hoursToDecay": 96, "decayedBlock": sp["carcass"]}
    bc["harvestable"] = {"drops": drops(kind, False)}
    for g in bc["gait"]["gaits"]:
        if g["code"] in sp["gaits"]: g["movespeed"] = sp["gaits"][g["code"]]
    rd = bc["rideable"]
    rd["seats"][0]["riderOffset"] = {"x": 0, "y": sp["seat"], "z": 0}
    if kind == "horse":
        # the horse under saddle walks and canters too (user-approved 2026-12-15; equids-r2.md "Ride test"): vanilla's elk
        # order is idle -> trot -> sprint. With bridle2 (Press) each forward tap steps walk -> trot -> canter -> sprint; with
        # bridle1 (Hold) holding forward walks and the sprint key still jumps to the sprint. The burro keeps the elk's order.
        rd["rideableGaitOrder"]["Land"] = ["walkback", "idle", "walk", "trot", "canter", "sprint"]
        rd["controls"]["walk"] = copy.deepcopy(rd["controls"]["trot"])        # the rider's rideelk-walk
        rd["controls"]["canter"] = copy.deepcopy(rd["controls"]["sprint"])    # the rider's rideelk-run
    if semi:
        rd["saddleBreaksRequired"] = {"avg": sp["breaks"][0], "var": sp["breaks"][1]}
        rd["tamedEntityCode"] = "%s:tamed%s-{type}-{gender}-{age}" % (DOMAIN, kind)
    tune_tasks(bc["taskai"]["aitasks"], kind, False, tamed=True) if "taskai" in bc else None
    ent["server"]["attributes"] = ent.get("server", {}).get("attributes", {})
    ent.pop("soundsByType", None)
    ent["sounds"] = {"hurt": "game:creature/animal/mammal/hooved/deer/elk-hurt*", "death": "game:creature/animal/mammal/hooved/deer/elk-death*"}
    return lower_step(ent)


# ----------------------------------------------------------------------------- items, lang, patches

def forms(kind):
    """Every entity code, with its creature-item code and its English name."""
    out = []
    G = {"horse": {"male": "stallion", "female": "mare"}, "burro": {"male": "jack", "female": "jenny"}}[kind]
    B = {"horse": {"male": "colt", "female": "filly"}, "burro": {"male": "jack foal", "female": "jenny foal"}}[kind]
    for c in COATS[kind]:
        cn = c.capitalize() if kind == "horse" else c.capitalize()
        for g in ("male", "female"):
            if kind == "horse":
                out.append(("%s-%s-adult-%s" % (kind, c, g), "%s mustang (%s)" % (cn, G[g]), "Dead %s mustang (%s)" % (c, G[g])))
                out.append(("%s-%s-baby-%s" % (kind, c, g), "%s mustang foal (%s)" % (cn, B[g]), "Dead %s mustang foal (%s)" % (c, B[g])))
                out.append(("semitamed%s-%s-%s-adult" % (kind, c, g), "Partially tamed %s horse (%s)" % (c, G[g]), "Dead partially tamed %s horse (%s)" % (c, G[g])))
                out.append(("tamed%s-%s-%s-adult" % (kind, c, g), "Tamed %s horse (%s)" % (c, G[g]), "Dead tamed %s horse (%s)" % (c, G[g])))
            else:
                out.append(("%s-%s-adult-%s" % (kind, c, g), "%s feral burro (%s)" % (cn, G[g]), "Dead %s feral burro (%s)" % (c, G[g])))
                out.append(("%s-%s-baby-%s" % (kind, c, g), "%s feral burro foal (%s)" % (cn, B[g]), "Dead %s feral burro foal (%s)" % (c, B[g])))
                out.append(("semitamed%s-%s-%s-adult" % (kind, c, g), "Partially tamed %s burro (%s)" % (c, G[g]), "Dead partially tamed %s burro (%s)" % (c, G[g])))
                out.append(("tamed%s-%s-%s-adult" % (kind, c, g), "Tamed %s burro (%s)" % (c, G[g]), "Dead tamed %s burro (%s)" % (c, G[g])))
    return out


def creature_item():
    van = load(str(VANILLA / "itemtypes" / "creature" / "creature-mammal-hooved.json"))
    states, shapes, textures = [], {}, {}
    for kind in ("horse", "burro"):
        for code, _, _ in forms(kind):
            states.append(code)
            baby = "-baby-" in code
            shapes["creature-" + code] = {"base": "%s:entity/equid/%s/%s" % (DOMAIN, kind, "baby" if baby else "adult")}
            coat = code.split("-")[1]
            textures["creature-" + code] = {("hide" if baby else "skin"): {"base": "%s:entity/equid/%s/%s-%s" % (DOMAIN, kind, coat, "baby" if baby else "adult")}}
    gui_adult = copy.deepcopy(van["guiTransformByType"]["creature-deer-elk-*"])
    gui_baby = copy.deepcopy(van["guiTransformByType"]["creature-deer-*-baby-male"])
    tp = copy.deepcopy(van["tpHandTransformByType"]["creature-deer-*"])
    ground = copy.deepcopy(van["groundTransformByType"]["creature-deer-*"])
    burro_gui = copy.deepcopy(gui_adult); burro_gui["scale"] = round(gui_adult["scale"] * 1.55, 2)
    burro_baby = copy.deepcopy(gui_baby); burro_baby["scale"] = round(gui_baby["scale"] * 1.4, 2)
    gui = {"creature-burro-*-baby-*": burro_baby, "creature-burro-*": burro_gui, "creature-semitamedburro-*": burro_gui, "creature-tamedburro-*": burro_gui,
           "creature-horse-*-baby-*": gui_baby, "creature-*": gui_adult}
    tpt = {"creature-*": tp}
    item = {
        "code": "creature", "class": "ItemCreature", "maxstacksize": 64,
        "variantgroups": [{"code": "type", "states": states}],
        "shapeByType": shapes, "texturesByType": textures,
        "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
        "materialDensity": 600,
        "heldTpIdleAnimationByType": {"*-baby-male": "holdbothhands", "*-baby-female": "holdbothhands", "*": "holdunderarm"},
        "guiTransformByType": gui, "tpHandTransformByType": tpt, "groundTransformByType": {"creature-*": ground},
    }
    return item


def prey_patch():
    """Vanilla's wolves and bears name their prey by wildcard in `game`; add ours (JSON patches into the vanilla files)."""
    out = []
    for fname in ("wolf-adult", "bear-adult"):
        data = load(str(VANILLA / "entities" / "animal" / "mammal" / (fname + ".json")))

        def scan(o, path):
            if isinstance(o, list):
                if "deer-*" in o and all(isinstance(x, str) for x in o):
                    for add in ("horse-*", "burro-*"):  # AI tasks match the code's path, without a domain
                        out.append({"file": "game:entities/animal/mammal/%s.json" % fname, "op": "add", "path": path + "/-", "value": add, "side": "Server"})
                for i, x in enumerate(o): scan(x, "%s/%d" % (path, i))
            elif isinstance(o, dict):
                for k, v in o.items(): scan(v, "%s/%s" % (path, k))
        scan(data, "")
    return out


def lang():
    d = {"creaturegroup-horse": "Horse", "game:creaturegroup-horse": "Horse", "creaturegroup-burro": "Burro", "game:creaturegroup-burro": "Burro",
         "deathmsg-horse-*": "Player {0} was kicked to death by a feral horse.", "deathmsg-burro-*": "Player {0} was kicked to death by a feral burro.",
         "deathmsg-semitamedhorse-*": "Player {0} was kicked to death by a horse.", "deathmsg-tamedhorse-*": "Player {0} was kicked to death by a horse.",
         "deathmsg-semitamedburro-*": "Player {0} was kicked to death by a burro.", "deathmsg-tamedburro-*": "Player {0} was kicked to death by a burro."}
    for kind in ("horse", "burro"):
        for code, name, dead in forms(kind):
            d["item-creature-" + code] = name
            d["item-dead-creature-" + code] = dead
    return d


# ----------------------------------------------------------------------------- main

def write_shapes():
    for kind in ("horse", "burro"):
        jwrite(CONTENT / "shapes" / "entity" / "equid" / kind / "adult.json", adult_shape(kind))
        jwrite(CONTENT / "shapes" / "entity" / "equid" / kind / "baby.json", baby_shape(kind))


def write_textures():
    for kind in ("horse", "burro"):
        sa, sb = adult_shape(kind), baby_shape(kind)
        for coat in COATS[kind]:
            save(paint_skin(kind, coat, sa), CONTENT / "textures" / "entity" / "equid" / kind / ("%s-adult.png" % coat))
            save(paint_skin(kind, coat, sb, foal=True), CONTENT / "textures" / "entity" / "equid" / kind / ("%s-baby.png" % coat))


def write_entities():
    for kind in ("horse", "burro"):
        d = CONTENT / "entities" / "equid"
        jwrite(d / ("%s-adult.json" % kind), build_wild(kind, False))
        jwrite(d / ("%s-baby.json" % kind), build_wild(kind, True))
        jwrite(d / ("semitamed%s.json" % kind), build_tamed(kind, True))
        jwrite(d / ("tamed%s.json" % kind), build_tamed(kind, False))


def write_items():
    jwrite(CONTENT / "itemtypes" / "creature" / "creature-equid.json", creature_item())
    old = CONTENT / "patches" / "equid-creature.json"
    if old.exists(): old.unlink()
    jwrite(CONTENT / "patches" / "equid-prey.json", prey_patch())


def write_lang():
    jwrite(CONTENT / "lang" / "parts" / "equids.json", lang())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["shapes", "textures", "entities", "items", "lang"])
    a = ap.parse_args()
    steps = {"shapes": write_shapes, "textures": write_textures, "entities": write_entities, "items": write_items, "lang": write_lang}
    for k, f in steps.items():
        if a.only in (None, k):
            f(); print("wrote", k)


if __name__ == "__main__":
    main()
