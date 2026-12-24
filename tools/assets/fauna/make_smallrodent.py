"""Makes the marmots and the pika (docs/CONTENT-WA-CA.md "P2 new mammals"; docs/GAMEPLAY.md "Wildlife") on one small-rodent rig.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_smallrodent.py          (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/rodent/{marmot,pika}-{adult,baby}.json   vanilla's raccoon (marmots) and raccoon kit (pika, marmot pups)
                                                         re-proportioned (smallrodent_shape.py); the raccoon's animations drive them,
                                                         with the hare's dig and longdig added (the entity's idle tasks are the hare's)
    textures/entity/animal/rodent/<kind>-<type>-{adult,baby}.png  skins painted on the model (fresh uv atlas, colour fields across the
                                                         box seams: hoary silver mantle into a dark rusty rear; yellow-bellied tawny
                                                         with a yellow chest; pika warm head into a grey-brown rump, pale-rimmed ears)
    entities/animal/{marmot,pika}-{adult,baby}.json      vanilla's hare-adult / hare-baby with the animal's size, health, drops, AI and spawn
    itemtypes/creature/creature-{marmot,pika}.json       the creative spawner items (own files, like the coyote's)
    lang/parts/fauna.json                                names (shared file: only these animals' keys are set)

Spawn: Real World worlds only (AssetPackSystem drops our domain's spawn conditions elsewhere). The heights are set in metres by
realworldassets/src/Wildlife.cs (Own table): the placeholders here only keep the entity files valid.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
from make_coyote_cougar_lib import *  # noqa: E402,F401,F403
import smallrodent_shape as SH  # noqa: E402
from foes import foes  # noqa: E402

D = DOMAIN
TYPES = {"marmot": ["hoary", "yellowbellied"], "pika": ["american"]}
NAMES = {"marmot": {"hoary": "Hoary marmot", "yellowbellied": "Yellow-bellied marmot"}, "pika": {"american": "American pika"}}
PREDATORS = ["player", "wolf-*", "fox-*", "hyena-*", "bear-*", "coyote-*", "cougar-*"]
SOUND_PITCH = {"marmot": (0.9, 0.2), "pika": (1.7, 0.2)}

# colour stops dark..light for the whole coat, and the regions painted over it
PAL = {
    ("marmot", "hoary"): dict(
        base=[(0, (60, 54, 48)), (0.4, (112, 106, 98)), (0.7, (150, 144, 134)), (1, (190, 184, 172))],
        # the grizzled silver mantle over the shoulders and the brownish rump of the real animal; the cap is dark grey-brown,
        # not black (a near-black head read as a hard block beside vanilla's soft hare)
        mantle=[(0, (110, 106, 100)), (0.4, (168, 164, 156)), (0.7, (204, 200, 192)), (1, (232, 228, 220))],
        rump=[(0, (64, 52, 42)), (0.4, (112, 94, 76)), (0.7, (146, 124, 100)), (1, (180, 158, 130))],
        grizzle=0.13,
        head=[(0, (28, 25, 23)), (0.5, (58, 52, 48)), (1, (98, 90, 84))],
        nose=[(0, (170, 166, 158)), (0.5, (226, 222, 214)), (1, (250, 248, 240))],
        legs=[(0, (22, 19, 18)), (0.5, (50, 42, 38)), (1, (86, 74, 66))],
        belly=[(0, (96, 90, 82)), (0.5, (150, 142, 128)), (1, (190, 180, 160))],
        tail=[(0, (44, 30, 22)), (0.5, (88, 62, 44)), (1, (130, 96, 70))]),
    ("marmot", "yellowbellied"): dict(
        base=[(0, (60, 42, 28)), (0.4, (116, 84, 54)), (0.7, (152, 114, 74)), (1, (190, 148, 100))],
        head=[(0, (40, 28, 20)), (0.5, (84, 60, 40)), (1, (122, 90, 60))],
        nose=[(0, (188, 176, 150)), (0.5, (236, 228, 206)), (1, (252, 248, 236))],
        legs=[(0, (50, 34, 22)), (0.5, (100, 72, 46)), (1, (150, 112, 74))],
        belly=[(0, (150, 100, 36)), (0.5, (206, 156, 60)), (1, (236, 192, 96))],
        grizzle=0.08,
        tail=[(0, (56, 38, 26)), (0.5, (110, 80, 54)), (1, (160, 120, 82))]),
    ("pika", "american"): dict(
        base=[(0, (60, 52, 44)), (0.4, (112, 98, 80)), (0.7, (146, 130, 106)), (1, (182, 166, 138))],
        head=[(0, (60, 52, 44)), (0.5, (116, 102, 84)), (1, (150, 134, 110))],
        nose=[(0, (140, 128, 108)), (0.5, (186, 172, 148)), (1, (214, 202, 178))],
        legs=[(0, (76, 66, 54)), (0.5, (124, 108, 88)), (1, (160, 144, 118))],
        belly=[(0, (118, 108, 90)), (0.5, (170, 158, 134)), (1, (206, 194, 168))],
        grizzle=0.09,
        tail=[(0, (76, 66, 54)), (0.5, (124, 108, 88)), (1, (160, 144, 118))]),
}


PPU = 2   # texels per voxel (vanilla's 64 px skins on 32-unit shapes)
PAINTED = {"marmot": ("adult", "baby"), "pika": ("adult", "baby")}   # shapes whose skins are painted on the model (fresh uv atlas); the rest are recoloured hare skins


def shape_of(kind, age, typ=None):
    """The shape for kind and age; the yellow-bellied adult has its own (a bigger head, an alert sit; the others share one)."""
    s = getattr(SH, f"{kind}_{typ}_{age}", getattr(SH, f"{kind}_{age}"))()
    if age in PAINTED.get(kind, ()):
        sys.path.insert(0, str(ASSETS))
        import smallrodent_paint as EP
        EP.relayout(s, PPU, texname="skin")
    return s


def _ext(shape):
    """{element name: (lo, hi)} of the rest pose, model units."""
    out = {}
    for n, pts, _, _ in boxes(shape):
        a = np.array(pts, float)
        lo, hi = a.min(0), a.max(0)
        if n in out:
            lo, hi = np.minimum(lo, out[n][0]), np.maximum(hi, out[n][1])
        out[n] = (lo, hi)
    return out


def _union(ext, names):
    los = [ext[n][0] for n in names if n in ext]
    his = [ext[n][1] for n in names if n in ext]
    return np.min(los, 0), np.max(his, 0)


# painted coats (sRGB), per type: the real animals' colour fields (reference/photos/graphics/smallrodents/photos/) in vanilla's
# muted value range; fields meet over a dithered blend a few voxels wide (round 1: hard box-shaped fields read as blocks)
COAT = {
    "hoary": dict(
        back=(120, 114, 104), mantle=(180, 175, 163), rear=(92, 80, 68), haunch=(116, 88, 64), belly=(146, 138, 124),
        cap=(74, 64, 57), muzzle=(200, 192, 176), band=(208, 204, 194), cheek=(160, 156, 146), feet=(50, 42, 37),
        tail=(100, 78, 60), tailtip=(56, 46, 40), ear=(72, 64, 58), nose=(44, 38, 36),
        light=0.17, dark=0.16, neckside=None),
    "yellowbellied": dict(
        back=(124, 104, 80), mantle=None, rear=(110, 90, 68), haunch=(150, 100, 60), belly=(196, 150, 70),
        cap=(78, 58, 44), muzzle=(198, 188, 166), band=(220, 214, 198), cheek=(150, 130, 104), feet=(80, 58, 42),
        tail=(116, 82, 56), tailtip=(70, 52, 40), ear=(92, 70, 52), nose=(48, 40, 36),
        light=0.15, dark=0.13, neckside=(194, 170, 120)),
}


def _mix(a, b, t):
    t = np.asarray(t, float)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def _eye1(ctx, fx, fy):
    """One texel: the texel nearest (fx, fy) on the face (the young eye)."""
    L, e = ctx["L"], ctx["el"]
    sx, sy = e["to"][0] - e["from"][0], e["to"][1] - e["from"][1]
    d = ((L[..., 0] - fx) * sx) ** 2 + ((L[..., 1] - fy) * sy) ** 2
    m = np.zeros(d.shape, bool)
    m[np.unravel_index(np.argmin(d), d.shape)] = True
    return m


def _eye(ctx, fx, fy, r=0.5, big=False):
    """An eye on a head side face at fx of the box's length from its front (the from-x end: our heads point -x) and fy of its
    height, in the box's own frame: a dark 2 x 2 texel core with one catch-light texel (upper front) and a one-texel rim round it
    for the painter to darken (the fauna checklist's "box heads": not a black hole, not a slit). Returns (core, rim, catch)."""
    L, e = ctx["L"], ctx["el"]
    sx, sy = e["to"][0] - e["from"][0], e["to"][1] - e["from"][1]
    dx, dy = (L[..., 0] - fx) * sx, (L[..., 1] - fy) * sy
    t = 1.0 / PPU                     # one texel in voxels
    cx = 1.5 * t if big else t        # big: three texels wide (the pika's large dark eye)
    core = (np.abs(dx) < cx) & (np.abs(dy) < t)
    rim = (np.abs(dx) < cx + t) & (np.abs(dy) < 2 * t) & ~core
    catch = core & (dx < 0) & (dy > 0)
    return core, rim, catch


LEDGE_K = 0.74   # the brief's ledge colour (074f80a7): the game lights a top face ~1.35x the side, so a ledge top painted at 0.74


def _ledge(ctx):
    """The up-face texels that are a ledge, not the top of the back: the whole top of a corner slab (breast, rump round), and on a
    capped box the strip outside its caps' footprint (child elements named "... cap", in the box's own frame). A ledge painted
    in the lit top colour reads as a lit rim round a lid (run 61930); painted at LEDGE_K it reads as the side running on up."""
    e, name, L = ctx["el"], ctx["name"], ctx["L"]
    if ctx["face"] != "up":
        return np.zeros(L.shape[:2], bool)
    if name in ("breast", "rump round", "crown"):   # (the crown: a texel taper, its top the head's top running on)
        return np.ones(L.shape[:2], bool)
    caps = [c for c in e.get("children", []) if c["name"].endswith(" cap") or c["name"] == "crown"]
    sx, sz = e["to"][0] - e["from"][0], e["to"][2] - e["from"][2]
    if not caps:
        if name in ("body", "abdomen"):
            # an uncapped trunk (the pika): the top's two outer rows along each side, and the row at the egg's front and back
            # ends, painted as side, so the edge reads rounded without a raised slab
            tz, tx = 2.0 / PPU / sz, 1.0 / PPU / sx
            m = (L[..., 2] < tz) | (L[..., 2] > 1 - tz)
            m |= (L[..., 0] < tx) if name == "body" else (L[..., 0] > 1 - tx)
            return m
        return np.zeros(L.shape[:2], bool)
    inside = np.zeros(L.shape[:2], bool)
    for c in caps:
        inside |= ((L[..., 0] >= c["from"][0] / sx) & (L[..., 0] <= c["to"][0] / sx) &
                   (L[..., 2] >= c["from"][2] / sz) & (L[..., 2] <= c["to"][2] / sz))
    return ~inside


TRUNK = ("body", "abdomen", "chest cap", "rump cap", "breast", "rump round")


def _volume(ctx, belly, top):
    """Paint the volume (methodology review 5): on the trunk's sides a value ramp from -12% at the belly to +8% at the back; its
    tops (caps, ledges and all) at LEDGE_K x 1.08, so in game (tops lit ~1.35x) they read as the side running on up, not as a
    lit plank, with a lighter midline three texels wide down the back; undersides darker. Returns the factor (h, w, 1)."""
    P, face = ctx["P"], ctx["face"]
    L, e, name = ctx["L"], ctx["el"], ctx["name"]
    sx, sz = max(e["to"][0] - e["from"][0], 1e-6), max(e["to"][2] - e["from"][2], 1e-6)
    tex = 1.0 / PPU
    if face == "up":
        k = np.full(P.shape[:2], LEDGE_K * 1.08)
        k[np.abs(P[..., 2] - SH.C) < 0.75] *= 1.06
        if name in ("body", "abdomen"):   # the top's outer texel each side a step down: the edge reads rounded (rule 5 rims)
            k[(L[..., 2] < tex / sz) | (L[..., 2] > 1 - tex / sz)] *= 0.92
    elif face == "down":
        k = np.full(P.shape[:2], 0.9)
    else:
        k = 0.88 + 0.20 * np.clip((P[..., 1] - belly) / max(top - belly, 1e-6), 0, 1)
        if face in ("north", "south"):   # 1-texel darker rims behind the shoulder and before the haunch (rule 5)
            if name == "body":
                k = np.where(L[..., 0] > 1 - tex / sx, k * 0.9, k)
            elif name == "abdomen":
                k = np.where(L[..., 0] < tex / sx, k * 0.9, k)
    return k[..., None]


def marmot_painter(typ, shape, baby=False):
    import smallrodent_paint as EP
    c = {k: (np.array(v, float) if isinstance(v, tuple) else v) for k, v in COAT[typ].items()}
    ext = _ext(shape)
    tlo, thi = _union(ext, ("body", "abdomen"))
    belly, top = tlo[1], thi[1]
    zc = (tlo[2] + thi[2]) / 2
    hlo, hhi = ext["head"]
    mlo, mhi = _union(ext, ("mouth", "nose"))
    front = mlo[0]
    eye_x = hlo[0] + (hhi[0] - hlo[0]) * 0.3
    eye_y = hlo[1] + (hhi[1] - hlo[1]) * (0.7 if baby else 0.78)
    hzc = (hlo[2] + hhi[2]) / 2
    tail_x = ext["tail"][0][0]
    seed0 = sum(map(ord, typ)) * 7 + (300 if baby else 0)

    def fn(ctx):
        P, n, name = ctx["P"], ctx["n"], ctx["name"]
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        h, w = P.shape[:2]
        x1, y1, _, _ = ctx["rect"]
        # a per-texel hash (repeatable) for dithered edges and the grizzle
        hs = EP.hash01(np.arange(w)[None, :].repeat(h, 0) + x1, np.arange(h)[:, None].repeat(w, 1) + y1, np.full((h, w), seed0))
        jit = (hs - 0.5) * 1.6       # voxels of edge jitter
        hh = (y - belly) / max(top - belly, 1e-6)
        under = 1.0 if n[1] < -0.6 else 0.0
        # ---- trunk, neck and legs: back colour, the hoary's silver mantle over neck and shoulders fading into the darker rear,
        # the rusty haunches low at the back, the paler belly
        col = np.broadcast_to(c["back"], P.shape).copy()
        u = (x - front) / max(tail_x - front, 1e-6)          # 0 at the nose, 1 at the tail root
        col = _mix(col, c["rear"], EP.smoothstep(0.6, 0.95, u + jit * 0.07))
        if c["mantle"] is not None:
            m = EP.smoothstep(0.78, 0.45, u + jit * 0.08) * EP.smoothstep(0.1, 0.45, hh + jit * 0.08)
            col = _mix(col, c["mantle"], m)
        col = _mix(col, c["haunch"], EP.smoothstep(0.62, 0.9, u + jit * 0.05) * EP.smoothstep(0.62, 0.3, hh + jit * 0.1))
        if c["neckside"] is not None:   # the yellow-bellied marmot's buff neck patches
            ns = EP.smoothstep(0.32, 0.2, np.abs(u - 0.27) + jit * 0.04) * EP.smoothstep(0.85, 0.5, hh + jit * 0.08) * (abs(n[2]) > 0.5)
            col = _mix(col, c["neckside"], ns)
        # the belly fades up into the flank over about three texels (the yellow-bellied's read as a hard hem, run 51159)
        bl = np.maximum(EP.smoothstep(0.42, 0.05, hh + jit * 0.08) if c["neckside"] is not None else
                        EP.smoothstep(0.32, 0.08, hh + jit * 0.08), under)
        col = _mix(col, c["belly"], bl * (0.9 if c["neckside"] is not None else 0.75))
        legs = ("leg" in name) or ("feet" in name)
        if legs:
            col = _mix(col, c["feet"], EP.smoothstep(belly + 1.2, belly - 1.2, y + jit))
        if name.startswith("tail"):
            tend = max(v[1][0] for k_, v in ext.items() if k_.startswith("tail"))
            tt = (x - tail_x) / max(tend - tail_x, 1e-6)
            col = _mix(c["tail"], c["tailtip"], EP.smoothstep(0.45, 0.95, tt + jit * 0.08))
        # ---- head: dark cap and face, pale muzzle and cheeks below the eye line, a pale band across the bridge before the eyes
        if name in ("head", "crown", "L cheek", "R cheek", "mouth", "nose", "jaw", "neck") or name.startswith(("L ear", "R ear")):
            cap = c["cap"] if not baby else _mix(c["cap"], np.array((118, 98, 80), float), 0.45)   # the pup's mask a soft dark brown
            if name == "neck":
                col = _mix(col, cap, EP.smoothstep(hhi[0] + 0.6, hlo[0] + 0.8, x + jit) * EP.smoothstep(eye_y - 1.5, eye_y + 0.5, y + jit))
            else:
                col = np.broadcast_to(cap, P.shape).copy()
                fwd = n[0] < -0.5          # the face's front
                if name.endswith("cheek"):   # the cheek pads in the face's side colour: no dark ledge round the head
                    col = np.broadcast_to(c["cheek"], P.shape).copy()
                elif name in ("head", "crown"):
                    side = abs(n[2]) > 0.5
                    # pale cheeks below and behind the eye on the sides
                    ch = EP.smoothstep(eye_y - 0.2, eye_y - 1.1, y + jit * 0.5) * side
                    col = _mix(col, c["cheek"], ch * 0.85)
                    if fwd and name == "head":   # the front: a pale bar between the eyes, the muzzle's root below it
                        bar = EP.smoothstep(0.75, 0.35, np.abs(y - (eye_y - 0.35)) + jit * 0.12) * EP.smoothstep(1.4, 0.8, np.abs(z - hzc) + jit * 0.1)
                        col = _mix(col, c["band"], bar * 0.9)
                        col = _mix(col, c["muzzle"], EP.smoothstep(eye_y - 1.0, eye_y - 1.6, y + jit * 0.4))
                elif name in ("mouth", "jaw"):
                    # pale on the lips and round the nose only: the muzzle's upper sides grizzled cheek colour, the pale
                    # coming in over a dithered row towards the mouth line and the nose (the checklist's "box heads")
                    col = np.broadcast_to(c["muzzle"], P.shape).copy()
                    if name == "mouth":   # a ragged edge: the threshold moves a texel or two with the hash
                        lo = mlo[1] + (mhi[1] - mlo[1]) * 0.5
                        up = EP.smoothstep(lo - 0.05, lo + 0.15, y + jit * 0.55) * (1.0 if n[0] > -0.5 else 0.7)
                        col = _mix(col, c["cheek"], up * 0.85)
                    if name == "mouth" and n[1] > 0.5:   # the bridge of the nose: a darker grizzle running down from the cap
                        col = _mix(col, cap, 0.45 * EP.smoothstep(mlo[0] + 0.3, mhi[0], x + jit * 0.3))
                elif name == "nose":
                    col = np.broadcast_to(c["nose"], P.shape).copy()
                elif name.startswith(("L ear", "R ear")):
                    col = np.broadcast_to(c["ear"], P.shape).copy()
        # ---- grizzle: light-tipped and dark guard hairs in short strands over the coat (not the face's pale fields)
        grain = EP.stepped_grain((h, w), seed0 + 13 * x1 + 7 * y1, amp=0.05, spread=5.0)
        g2 = EP.hash01(np.arange(w)[None, :].repeat(h, 0) + x1, np.arange(h)[:, None].repeat(w, 1) + y1, np.full((h, w), seed0 + 1))
        lite = (g2 > 1 - c["light"])
        dark = (g2 < c["dark"])
        k = np.where(lite, 1.1, np.where(dark, 0.87, 1.0))
        k = k * (0.95 + 0.1 * hs)    # a small per-texel wobble: vanilla's fur has few flat runs
        if name in ("mouth", "nose", "jaw") or name.endswith("feet"):
            k = 1 + (k - 1) * 0.35
        col = col * k[..., None] * grain[..., None]
        # light from above, painted lightly (vanilla bakes a little): tops a touch lighter, undersides darker
        if name in TRUNK:
            col = col * _volume(ctx, belly, top)
        else:
            col = col * (1.0 + 0.05 * n[1])
            col[_ledge(ctx)] *= LEDGE_K / 1.05
        # eyes: a dark core with a darker rim of coat (_eye)
        if name == "head" and abs(n[2]) > 0.6:   # placed in the head box's own frame (the head is tilted)
            if baby:   # review 5: a young eye is one dark-mid texel at 0.55 of the head ground, no black (it read as a hole)
                e = _eye1(ctx, 0.3, 0.7)
                col[e] = col[e] * 0.55
            else:
                e, rim, cl = _eye(ctx, 0.3, 0.78)
                col[rim] = col[rim] * 0.72
                col[e] = (24, 20, 19)
                col[cl] = (96, 90, 86)
        return np.clip(col, 0, 255)
    return fn


def shapes():
    """Since the fauna rework of 2026-12-21 the shapes and skins come from make_rodents_f3.py (docs/reviews/graphics/rodents-f3.md);
    the raccoon-based builders above (shape_of, textures_old) are kept for reference only."""
    import make_rodents_f3 as F3
    F3.write(["marmot-hoary", "marmot-yellowbellied", "marmot-pup", "pika", "pika-pup"])


def shapes_old():
    for kind in TYPES:
        for age in ("adult", "baby"):
            save_shape(shape_of(kind, age), WC / "shapes" / "entity" / "animal" / "rodent" / f"{kind}-{age}.json")
    save_shape(shape_of("marmot", "adult", "yellowbellied"), WC / "shapes" / "entity" / "animal" / "rodent" / "marmot-yellowbellied-adult.json")


PIKA = dict(head=(150, 118, 82), back=(124, 108, 88), rump=(112, 102, 90), belly=(184, 170, 142), feet=(178, 166, 146),
            ear=(88, 74, 62), rim=(206, 198, 182), muzzle=(160, 136, 104), nose=(52, 40, 36))
CUT = (255, 0, 255)   # a texel painted this colour ends up transparent (the pika ears' rounded corners)


def pika_painter(shape, baby=False):
    import smallrodent_paint as EP
    c = {k: np.array(v, float) for k, v in PIKA.items()}
    ext = _ext(shape)
    tlo, thi = _union(ext, ("body", "abdomen"))
    belly, top = tlo[1], thi[1]
    hlo, hhi = ext["head"]
    front = _union(ext, ("head", "mouth", "nose"))[0][0]
    back = thi[0]
    seed0 = 911 + (300 if baby else 0)

    def fn(ctx):
        P, n, name = ctx["P"], ctx["n"], ctx["name"]
        x, y = P[..., 0], P[..., 1]
        h, w = P.shape[:2]
        x1, y1, _, _ = ctx["rect"]
        hs = EP.hash01(np.arange(w)[None, :].repeat(h, 0) + x1, np.arange(h)[:, None].repeat(w, 1) + y1, np.full((h, w), seed0))
        jit = (hs - 0.5) * 1.2
        u = (x - front) / max(back - front, 1e-6)
        hh = (y - belly) / max(top - belly, 1e-6)
        # warm tawny head and shoulders running back into the greyer brown back and rump
        col = _mix(c["head"], c["back"], EP.smoothstep(0.25, 0.55, u + jit * 0.06))
        col = _mix(col, c["rump"], EP.smoothstep(0.6, 0.95, u + jit * 0.06))
        under = 1.0 if n[1] < -0.6 else 0.0
        col = _mix(col, c["belly"], np.maximum(EP.smoothstep(0.35, 0.1, hh + jit * 0.08), under) * 0.85)
        if "feet" in name or "leg" in name:
            col = _mix(col, c["feet"], 0.7)
        if name in ("mouth", "jaw"):
            col = _mix(c["muzzle"], c["belly"], 0.35 if n[1] < 0 else 0.0) * np.ones_like(P)
        if name == "nose":
            col = np.broadcast_to(c["nose"], P.shape).copy()
        if name.startswith(("L ear", "R ear")):   # the ear disc: dark inside, a one-texel pale rim round it on the disc faces only
            disc = ctx["face"] in ("north", "south")
            col = np.broadcast_to(c["ear"] * (1.0 if disc else 1.12), P.shape).copy()   # edges and top in the ear's fur
            if disc and name.endswith(" top"):          # the top plate is a texel high: the rim's arc
                col[:] = c["rim"]
            elif disc and not name.endswith(" foot") and w >= 3:
                s_ = ctx["s"]
                col[(s_ < 1.0 / w) | (s_ > 1 - 1.0 / w)] = c["rim"]
        grain = EP.stepped_grain((h, w), seed0 + 13 * x1 + 7 * y1, amp=0.05, spread=5.0)
        g2 = EP.hash01(np.arange(w)[None, :].repeat(h, 0) + x1, np.arange(h)[:, None].repeat(w, 1) + y1, np.full((h, w), seed0 + 1))
        k = np.where(g2 > 0.86, 1.08, np.where(g2 < 0.14, 0.9, 1.0)) * (0.95 + 0.1 * hs)
        cut = np.all(col == CUT, axis=-1)
        col = col * k[..., None] * grain[..., None]
        if name in TRUNK:
            col = col * _volume(ctx, belly, top)
        else:
            col = col * (1.0 + 0.05 * n[1])
            col[_ledge(ctx)] *= LEDGE_K / 1.05
        col[cut] = CUT
        # eyes: a 2 x 2 dark core with one catch-light texel, high on the side of the head, its one-texel socket only a touch
        # darker than the face (run 61930: the three-wide core in a 0.7 ring read as a goggle)
        if name == "head" and abs(n[2]) > 0.6:
            e, rim, cl = _eye(ctx, 0.34, 0.66)
            col[rim] = col[rim] * 0.88
            col[e] = (22, 19, 18)
            col[cl] = (92, 86, 82)
        return np.clip(col, 0, 255)
    return fn


def paint_skin(kind, typ, sh, baby):
    import smallrodent_paint as EP
    pw, ph = int(sh["textureWidth"] * PPU), int(sh["textureHeight"] * PPU)
    fn = marmot_painter(typ, sh, baby) if kind == "marmot" else pika_painter(sh, baby)
    img = EP.paint(sh, PPU, (pw, ph), fn)
    cut = np.all(np.abs(img[..., :3] - np.array(CUT)) < 0.5, axis=-1) & (img[..., 3] > 0)
    img[cut, :3] = PIKA["ear"]
    img = EP.bleed(img, 2)
    img[cut, 3] = 0
    return img


def textures():
    """The skins are written with the shapes (shapes(), make_rodents_f3.py)."""


def textures_old():
    sys.path.insert(0, str(ASSETS))
    from texlib import save
    out = WC / "textures" / "entity" / "animal" / "rodent"
    import smallrodent_paint as EP
    for kind, types in TYPES.items():
        for typ in types:
            pal = PAL[(kind, typ)]
            for age, src, px in (("adult", "entity/animal/mammal/hare/european-male1", 64), ("baby", "entity/animal/mammal/hare/european-baby", 32)):
                sh = shape_of(kind, age, typ)
                if age in PAINTED.get(kind, ()):
                    save(paint_skin(kind, typ, sh, age == "baby"), out / f"{kind}-{typ}-{age}.png")
                    continue
                m = lambda names, **kw: uv_mask(sh, names, px, children=False, **kw)
                capn = ("head", "L ear", "R ear") if "mantle" in pal else ("head", "neck", "L ear", "R ear")
                regions = []
                if "mantle" in pal:
                    regions += [(m(lambda n: n in ("neck", "body"), faces=("up", "north", "south", "east", "west")), pal["mantle"]),
                                (m(lambda n: n == "abdomen", faces=("up", "north", "south", "east", "west")), pal["rump"])]
                regions += [
                    (m(lambda n: n in ("abdomen", "body"), faces=("down",)), pal["belly"]),
                    (m(lambda n: n in capn), pal["head"]),
                    (m(lambda n: n in ("mouth", "jaw", "nose")), pal["nose"]),
                ]
                if "mantle" in pal:  # the hoary marmot's dark bridge from the cap down the top of the muzzle, above the white band
                    regions.append((m(lambda n: n == "mouth", faces=("up",)), pal["head"]))
                regions += [
                    (m(lambda n: "leg" in n or "feet" in n), pal["legs"]),
                    (m(lambda n: n == "tail"), pal["tail"]),
                ]
                img = recolour(src, sh, pal["base"], regions, 0.18, keep=("Eye", "eye"))
                if pal.get("grizzle") and age == "adult":  # (the 32 px baby skins are busy enough) light-tipped guard hairs: stepped light/dark texels over the coat (not the eyes)
                    rng = np.random.default_rng(len(kind + typ + age))
                    g = rng.random(img.shape[:2])
                    g = np.round((0.6 * g + 0.4 * np.roll(g, 1, axis=0) - 0.5) * 4) / 4
                    eye = uv_mask(sh, lambda n: "Eye" in n or "eye" in n, px, children=False)
                    on = (img[..., 3] > 0) & ~eye
                    img[on, :3] = np.clip(img[on, :3] * (1 + 2 * pal["grizzle"] * g[on, None]), 0, 255)
                save(img, out / f"{kind}-{typ}-{age}.png")


def spawn(kind, typ_rain):
    """Flat climate fields as the coyote's; heights are placeholders (Wildlife.Own sets them in metres)."""
    tries, chance, cap, grp, mate = {"marmot": (0.07, 0.0005, 4, (3, 2), "marmot"), "pika": (0.09, 0.0006, 4, (2, 1), "pika")}[kind]
    comp = [f"{D}:{kind}-{{type}}-adult-female", f"{D}:{kind}-{{type}}-baby-male", f"{D}:{kind}-{{type}}-baby-female"] if kind == "marmot" else \
           [f"{D}:{kind}-adult-female", f"{D}:{kind}-baby-male", f"{D}:{kind}-baby-female"]
    clim = {"minTemp": -30, "maxTemp": 30, "minRain": typ_rain[0], "maxRain": typ_rain[1], "maxForest": 0.35 if kind == "marmot" else 0.2,
            "minY": 1.3, "maxY": 99}
    block = ["game:air", "game:tallgrass-*", "game:snowlayer-1"]
    wg = {"TriesPerChunk": {"avg": tries, "var": 0}, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]},
          "insideBlockCodes": block, "companions": comp, **clim}
    rt = {"group": "neutral", "chance": chance, "maxQuantity": cap, "maxQuantityByGroup": {"code": f"{D}:{kind}-*", "maxQuantity": cap * 3},
          "MinDistanceToPlayer": 16, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]},
          "insideBlockCodes": block, "companions": comp, **clim}
    return {"worldgen": wg, "runtime": rt}


def common(e, kind, age):
    e["code"] = kind
    e["tags"] = ["animal", "huntable", age, "habitat-land"]
    types = TYPES[kind]
    vg = [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    if kind == "marmot":
        vg.insert(0, {"code": "type", "states": types})
    e["variantgroups"] = vg
    grp = "creaturegroup-" + kind
    e["attributes"]["handbook"] = {"groupcode": grp, "trappableGroupCode": f"{grp}-{{age}}"}
    # no rope-leading of a wild marmot, nothing to follow
    for side in ("client", "server"):
        e[side]["behaviors"] = [b for b in e[side]["behaviors"] if b["code"] != "ropetieable"]
    ts = tasks(e)
    ts[:] = [t for t in ts if t["code"] != "followleadholder"]
    flee = next(t for t in ts if t["code"] == "fleeentity")
    flee["entityCodes"] = foes(kind, age, PREDATORS)
    flee["seekingRange"] = 18 if kind == "marmot" else 14
    for t in ts:
        if t["code"] == "idle" and "stopOnNearbyEntityCodes" in t:
            t["stopOnNearbyEntityCodes"] = foes(kind, age, PREDATORS)
        if t["code"] == "stayclosetoentity":
            t["entityCode"] = f"{kind}-{{type}}-adult-male" if kind == "marmot" else f"{kind}-adult-male"
    # a diurnal animal: asleep at night and under the midday rocks in summer, not the hare's dusk and dawn
    sl = next(t for t in ts if t["code"] == "idle" and t.get("animation") == "Sleep")
    sl["duringDayTimeFrames"] = [{"fromHour": 21, "toHour": 24}, {"fromHour": 0, "toHour": 5}]
    # id: the rig's sitting shot starts it (/entity cmd .. starttask sit; fauna-smallrodents.yaml)
    next(t for t in ts if t["code"] == "idle" and t.get("animation") == "Sit")["id"] = "sit"
    pitch = SOUND_PITCH[kind]
    e["sounds"] = {"hurt": "game:creature/hare-hurt", "death": "game:creature/hare-hurt",
                   "idle": {"path": "game:creature/hare-idle", "pitch": {"avg": pitch[0], "var": pitch[1]}}}
    e["idleSoundChance"] = 0.04
    return e


def adult(kind):
    e = common(wolf_free("hare-adult"), kind, "adult")
    big = kind == "marmot"
    e["weight"] = 4.5 if big else 0.16
    e["hitboxSize"] = {"x": 0.5, "y": 0.3} if big else {"x": 0.22, "y": 0.15}   # (the 0.78 m marmot, the 0.20 m pika)
    e["deadHitboxSize"] = {"x": 0.6, "y": 0.25} if big else {"x": 0.3, "y": 0.16}
    e["eyeHeight"] = 0.22 if big else 0.11
    a = e["attributes"]
    a["trappable"] = {"small": {"trapChance": 0.4 if big else 0.6, "trapDestroyChance": 0.01}}
    c = e["client"]
    c["shapeByType"] = {"*": {"base": f"{D}:entity/animal/rodent/{kind}-adult"}}
    if big:   # (first match wins) the yellow-bellied's own shape
        c["shapeByType"] = {"*-yellowbellied-*": {"base": f"{D}:entity/animal/rodent/marmot-yellowbellied-adult"}, **c["shapeByType"]}
    typ = "{type}" if big else "american"
    c["textures"] = {"skin": {"base": f"{D}:entity/animal/rodent/{kind}-{typ}-adult"}}
    if big:   # the dedicated marmot (1.40 blocks nose to tail tip at size 1): hoary 0.78 m, yellow-bellied 0.68 m
        c.pop("size", None)
        c["sizeByType"] = {"*-hoary-*": 0.56, "*": 0.49}
    else:   # the dedicated pika (0.675 at size 1): 0.20 m (real 0.16-0.22 m, no tail)
        c["size"] = 0.3
    hp = 5 if big else 1.5
    find_behavior(e, "server", "health").update({"currenthealth": hp, "maxhealth": hp})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-tiny" if not big else "game:carcass-small"
    find_behavior(e, "server", "harvestable")["drops"] = (
        [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 3, "var": 1}},
         {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 1, "var": 0}},
         {"type": "item", "code": "game:fat", "quantity": {"avg": 0.4, "var": 0}}] if big else
        [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 0.5, "var": 0.3}}])
    m = find_behavior(e, "server", "multiply")
    mid = "{type}-" if big else ""
    m["spawnEntityCodes"] = [{"code": f"{D}:{kind}-{mid}baby-male"}, {"code": f"{D}:{kind}-{mid}baby-female"}]
    m["requiresNearbyEntityCode"] = f"{D}:{kind}-{mid}adult-male"
    m["requiresNearbyEntityRange"] = 12
    m["spawnQuantityMin"], m["spawnQuantityMax"] = (2, 4) if big else (1, 3)
    m["pregnancyDays"] = 12 if big else 8
    m["multiplyCooldownDaysMin"], m["multiplyCooldownDaysMax"] = (18, 40) if big else (10, 25)
    m["growthCapEntityCodes"] = [f"{D}:{kind}-{mid}{k}" for k in ("adult-male", "adult-female", "baby-male", "baby-female")]
    m["growthCapQuantity"] = 8 if big else 10
    # spawn: only the males have conditions (the group's leader, with the females and young as companions)
    if kind == "marmot":
        e["server"]["spawnconditionsByType"] = {"*-hoary-adult-male": spawn(kind, (0.3, 0.95)), "*-yellowbellied-adult-male": spawn(kind, (0.0, 0.5)), "*": None}
    else:
        e["server"]["spawnconditionsByType"] = {"*-adult-male": spawn(kind, (0.0, 0.95)), "*": None}
    # the water's edge is no place for either
    return e


def baby(kind):
    e = common(wolf_free("hare-baby"), kind, "baby")
    big = kind == "marmot"
    e["weight"] = 0.6 if big else 0.03
    e["hitboxSize"] = {"x": 0.3, "y": 0.2} if big else {"x": 0.14, "y": 0.1}
    e["eyeHeight"] = 0.14 if big else 0.08
    a = e["attributes"]
    a["trappable"] = {"small": {"trapChance": 0.6, "trapDestroyChance": 0.0}}
    c = e["client"]
    c["shape"] = {"base": f"{D}:entity/animal/rodent/{kind}-baby"}
    c["texture"] = {"base": f"{D}:entity/animal/rodent/{kind}-{'{type}' if big else 'american'}-baby"}
    if big:   # pups at emergence (0.965 at size 1): about 0.38 m and 0.35 m with the tail
        c["sizeByType"] = {"*-hoary-*": 0.39, "*": 0.36}
    else:   # a half-grown pup (0.59 at size 1), 0.13 m
        c["size"] = 0.22
    hp = 2 if big else 0.8
    find_behavior(e, "server", "health").update({"currenthealth": hp, "maxhealth": hp})
    find_behavior(e, "server", "harvestable")["drops"] = [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 0.7 if big else 0.2, "var": 0.2}}]
    mid = "{type}-" if big else ""
    find_behavior(e, "server", "grow").update({"hoursToGrow": 480 if big else 288, "adultEntityCodes": [f"{D}:{kind}-{mid}adult-{{gender}}"]})
    e["server"].pop("spawnconditionsByType", None)
    e["server"].pop("spawnconditions", None)
    return e


def wolf_free(name):
    """Vanilla's hare entity with sound paths in the game domain and without its spawn rows."""
    e = game_paths(vanilla_entity(name))
    e["server"].pop("spawnconditionsByType", None)
    return e


def items():
    for kind, types in TYPES.items():
        states = []
        shape_by, tex_by = {}, {}
        for typ in types:
            for age in ("adult", "baby"):
                for g in ("male", "female"):
                    code = f"{kind}-{typ}-{age}-{g}" if kind == "marmot" else f"{kind}-{age}-{g}"
                    states.append(code)
                    shape_by[f"creature-{code}"] = {"base": f"{D}:entity/animal/rodent/{kind}-{age}"}
                    tex_by[f"creature-{code}"] = f"{D}:entity/animal/rodent/{kind}-{typ}-{age}"
        size = 2.1 if kind == "marmot" else 4.4
        gui = {f"creature-{kind}-*": {"rotate": True, "translation": {"x": 1, "y": 0, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                      "origin": {"x": 0.5, "y": 0.2, "z": 0.5}, "scale": size}}
        hand = {f"creature-{kind}-*": {"translation": {"x": -1.3, "y": -0.8, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156}, "scale": 0.8 if kind == "marmot" else 1.6}}
        # write_creature_item takes a texture per pattern, so one entry per code (the shapes and textures differ by type and age)
        write_creature_item(kind, states, shape_by, tex_by, gui, hand)


def lang():
    k = {}
    for kind, types in TYPES.items():
        for typ in types:
            nm = NAMES[kind][typ]
            for age, an in (("adult", nm), ("baby", nm + " pup" if kind == "marmot" else "American pika pup")):
                for g in ("male", "female"):
                    code = f"{kind}-{typ}-{age}-{g}" if kind == "marmot" else f"{kind}-{age}-{g}"
                    k[f"item-creature-{code}"] = f"{an} ({g})"
                    k[f"item-dead-creature-{code}"] = f"Dead {an[0].lower() + an[1:]} ({g})"
                    k[f"deathmsg-{code.replace('-', '')}-1"] = "Player {0} was bitten by " + ("a marmot." if kind == "marmot" else "a pika.")
        k[f"itemdesc-creature-{kind}-*"] = ("A fat, whistling ground squirrel of high meadows and rock slides. Sleeps the winter away." if kind == "marmot" else
                                                 "A tiny, round-eared relative of the rabbit that cuts hay for the winter and stacks it among the boulders.")
        gname = "Marmot" if kind == "marmot" else "Pika"
        for key, val in ((f"creaturegroup-{kind}", gname), (f"creaturegroup-{kind}-adult", "Adult " + gname.lower()), (f"creaturegroup-{kind}-baby", gname + " pup")):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{kind}-*"] = "a " + gname.lower()
    update_lang(k)


SCEN_HEAD = """# West Coast fauna: the marmots (hoary, yellow-bellied) and the American pika, adults and pups, beside the vanilla hare for scale
# (generated: tools/assets/fauna/make_smallrodent.py --scenario; review docs/reviews/graphics/smallrodents-r2.md).
# The shot template's plate pattern (_fauna-shot-template.yaml) on open plots on the beach south of Waldport (default Real World
# world): per subject a plot levelled from one /rw tp over its centre (granite under a sand top, cleared above). Per camera
# pose, from that same centre reference: every entity within 60 killed and the air over the centre WorldEdit-deleted (the dead
# with it), a 3x3 one-block pit dug at the camera spot and the camera put in it by a relative /tp (the eye about 0.7 over the
# floor, so these small animals are seen nearly level, not from above), a fixed look, the plate (empty), the animal spawned at
# the centre with the camera 25 up and its AI removed 0.1 s later in one cmdseq step (the sitting pose instead starts its "sit"
# idle task), the camera brought back the plate's way, the shot. Day (11:00) for side, three-quarter front, front and sitting; dusk (19:15; 19:40 left the pika lost in the dark) side and three-quarter.
# After the run: tools/clientrig/shotcheck.py and gradesheet.py (docs/reviews/graphics/WORKFLOW.md).
# Queue: tools/clientrig/queue.sh add tools/clientrig/scenarios/fauna-smallrodents.yaml <out dir> "<session>"
- bot: closeguis
- bot: cmd /gm creative
- bot: hud off
- bot: vd 64
- bot: cmd /time setmonth jul
- bot: cmd /time set 11:00
- bot: cmd /time stop
- bot: cmd /weather acp 0
- expect_no_startup_issues:
  known: vanilla logs "RebuildLandClaimPartitions, but RegionSize is 0" at every client start, in every scenario
- expect_no_log: Exception
- expect_no_log: Missing mapping for texture
- expect_no_log: could not be read
- expect_no_log: Could not find shape
- expect_no_log: No texture
- expect_no_log: not found (defined in Shape
# the floor blocks WorldEdit fills from: granite in hotbar slot 0, sand in slot 1 (blocks: /giveitem refuses them)
- cmd: /giveblock game:rock-granite 1
- cmd: /giveblock game:sand-sandstone 1
- cmd: /rw tp 44.3702 -124.0925 3.5
- bot: ready 64
- sleep: 2000"""

EYE = 0.95   # (run 16434 framed every subject low: the eye sits higher than 0.75) the camera's eye over the floor in its pit (the floor top is ~-3 from the centre reference, the pit bottom ~-4; the camera's feet go to ~-3.8, 0.2 over the pit bottom, and the animal spawns 1.1 over the feet, 0.3 over the floor)


STOP_TASKS = ("wander", "fleeentity", "stayclosetoentity", "seekfoodandeat", "getoutofwater")
STOP_ANIMS = ("walk", "run", "sniff", "dig", "longdig")
DROP_WAIT = 600   # after a camera drop (Rig notes, run 24794: empty frames were animals that had moved, not render dropouts)
SPAWN_DY = -24.4   # from the 25 hover (22 over the plot's 3.5 reference) down to 0.3 over the floor (the floor top ~-3 from the reference)


def _poses(d, mid, which, front_d=None, sit_mid=None):
    """(suffix, dx east, dz south, heading, pitch, task) for a subject at the plot centre (it spawns facing south: the side camera
    is due east looking west, the three-quarter one south-east looking north-west, the front one due south looking north)."""
    import math
    p = lambda dd, m: round(-math.degrees(math.atan2(EYE - m, dd)), 1)
    a = round(d / math.sqrt(2), 2)
    all_ = {"side": ("side", d, 0, 270, p(d, mid), None), "34front": ("34front", a, a, 315, p(d, mid), None),
            "front": ("front", 0, front_d or d, 0, p(front_d or d, mid), None),
            "sit": ("sit", d, 0, 270, p(d, sit_mid or mid), "sit")}
    return [all_[w] for w in which]


def _plots(subjects, lat0=44.3698, lon=-124.0925, step=14, flat=6, purge=2, dusk=False):
    import math
    LAT = 1 / 111000.0
    dlon = 1 / (111320.0 * math.cos(math.radians(lat0)))
    L = []
    for i, (name, code, fov, poses) in enumerate(subjects):
        if not poses:
            continue
        lat = lat0 - i * step * LAT
        g = flat
        centre = [f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5", "- sleep: 1000"]
        L.append(f"# plot {i + 1}{' (dusk)' if dusk else ''}: {name} ({code})")
        if not dusk:
            L += centre + ["- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-6 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
                           "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
                           f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~6 ~{g}", "- bot: cmd /we delete", "- bot: cmd /we clear"]
            if i == 0:   # a throwaway warm-up animal: the first one spawned in a run often never shows (FAUNA brief, Rig notes)
                L += ["# warm-up spawn (killed by the first pose's kill)", f"- bot: cmd /entity spawnat {code} 1 ~0 ~-2.5 ~0 0",
                      "- sleep: 2000"]
        L.append(f"- bot: fov {fov}")
        for suffix, dx, dz, heading, pitch, task in poses:
            shot = f"{name}-{'dusk-' if dusk else ''}{suffix}"
            fx, fz = round(dx), round(dz)
            # the brief's freeze (methodology review 4/5): stop every task that walks, then take the AI off (or start the sit), then
            # stop the walking animations, all in one 40 ms cmdseq with the camera 25 up
            sel = f"/entity cmd e[type={code},range=40,alive=true]"
            freeze = " || ".join([f"{sel} stoptask {s_}" for s_ in STOP_TASKS] + [f"{sel} {f'starttask {task}' if task else 'rmbh taskai'}"]
                                 + [f"{sel} stopanim {a_}" for a_ in STOP_ANIMS]
                                 # then put the frozen animal back on the spot (it may have stepped off before the freeze took:
                                 # run 51159 lost 4 of 20); the camera stays fixed (`look`) so the plate still lines up
                                 + [f"/tp e[type={code},range=40,alive=true] ~ ~{SPAWN_DY:g} ~"])
            L += ["- bot: cmd /time set 11:00", "- bot: cmd /time stop",   # every pose (the brief: a reconnect undoes /time stop)
                  "- bot: cmd /entity cmd e[range=60] kill", "- sleep: 600", *centre,
                  f"- bot: cmd /we select ~{-purge} ~-3 ~{-purge} ~{purge} ~0 ~{purge}", "- bot: cmd /we delete",
                  f"- bot: cmd /we select ~{fx - 1} ~-4 ~{fz - 1} ~{fx + 1} ~-4 ~{fz + 1}", "- bot: cmd /we delete",
                  "- bot: cmd /we clear", "- sleep: 300",
                  f"- bot: cmd /tp ~{dx:g} ~-3.8 ~{dz:g}", f"- sleep: {DROP_WAIT}",
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 500",
                  f"- shot: {shot}-plate",
                  # the brief's freeze for shy animals (4ae77a47): spawn and take the AI off with the camera 25 up over the centre
                  # (/rw tp's 25 puts it 22 blocks over its 3.5), then bring the camera back the same way as for the plate
                  f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 25", "- sleep: 300",
                  f"- bot: cmdseq 40 /entity spawnat {code} 1 ~0 ~{SPAWN_DY:g} ~0 0 || {freeze}",
                  f"- sleep: {4000 if suffix == poses[0][0] else 1200}",   # a plot's first spawn of a new shape shows late (run 61930)
                  *centre, f"- bot: cmd /tp ~{dx:g} ~-3.8 ~{dz:g}", f"- sleep: {DROP_WAIT}",
                  f"- bot: look {heading:g} {pitch:g}", f"- sleep: {900 if task else 700}",
                  f"- shot: {shot}"]
    return L


DUSK = False


def scenario():
    """tools/clientrig/scenarios/fauna-smallrodents.yaml: the plate pattern, day then dusk."""
    R = f"{D}:"
    ADULT = ("side", "34front", "front", "sit")
    S = [("rodents-01-hare-yardstick", "game:hare-european-adult-male", 26, _poses(3.0, 0.22, ("side", "34front"))),
         ("rodents-02-marmot-hoary", f"{R}marmot-hoary-adult-male", 26, _poses(3.2, 0.28, ADULT, front_d=2.8, sit_mid=0.4)),
         ("rodents-03-marmot-hoary-pup", f"{R}marmot-hoary-baby-female", 17, _poses(2.6, 0.15, ("side", "34front"))),
         ("rodents-04-marmot-yellowbellied", f"{R}marmot-yellowbellied-adult-male", 23, _poses(3.2, 0.28, ADULT, front_d=2.8, sit_mid=0.4)),
         ("rodents-05-marmot-yellowbellied-pup", f"{R}marmot-yellowbellied-baby-male", 17, _poses(2.6, 0.15, ("side", "34front"))),
         ("rodents-06-pika", f"{R}pika-adult-male", 14, _poses(2.4, 0.1, ("side", "34front", "sit")) + _poses(2.4, 0.1, ("front",))),
         ("rodents-07-pika-pup", f"{R}pika-baby-male", 11, _poses(2.4, 0.07, ("side", "34front")))]
    dusk = [(n, c, f, [p for p in ps if p[0] in ("side", "34front") and (not n.endswith("pup") or p[0] == "side")])
            for n, c, f, ps in S]
    dusk[0] = (dusk[0][0], dusk[0][1], dusk[0][2], [p for p in dusk[0][3] if p[0] == "side"])
    L = [SCEN_HEAD] + _plots(S)
    if DUSK:   # off since run 33845: the dusk shots came out too dark to grade (kept for value checks)
        L += ["- bot: cmd /time set 19:15", "- sleep: 1500"] + _plots(dusk, dusk=True)
    out = HERE.parents[1] / "clientrig" / "scenarios" / "fauna-smallrodents.yaml"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", out, sum(1 for x in L if x.startswith("- shot:")), "shots")


G = "game:entity/animal/mammal/"
SHEET = [  # name, our shape, our skin, photo (reference/photos/graphics/smallrodents/photos/), window (blocks), px per block, age
    ("marmot-hoary", "marmot-adult", "marmot-hoary-adult", "hoarymarmot-side-1.jpg", "1.5x0.8", 320, "adult"),
    ("marmot-yellowbellied", "marmot-yellowbellied-adult", "marmot-yellowbellied-adult", "ybmarmot-side-1.jpg", "1.5x0.8", 320, "adult"),
    ("pika", "pika-adult", "pika-american-adult", "pika-three-1.jpg", "0.9x0.5", 520, "adult"),
    ("marmot-hoary-pup", "marmot-baby", "marmot-hoary-baby", "hoarymarmot-juv-1.jpg", "1.0x0.55", 440, "baby"),
    ("marmot-yellowbellied-pup", "marmot-baby", "marmot-yellowbellied-baby", "ybmarmot-juv-1.jpg", "1.0x0.55", 440, "baby"),
    ("pika-pup", "pika-baby", "pika-american-baby", "pika-three-3.jpg", "0.9x0.5", 520, "baby"),
]
# the entities' client sizes (adult() and baby() above); round 1 had 1.25 for every marmot and 0.42 for every pika
SIZES = {"marmot-hoary": 0.56, "marmot-yellowbellied": 0.49, "pika": 0.3, "marmot-hoary-pup": 0.39, "marmot-yellowbellied-pup": 0.36,
         "pika-pup": 0.22}
VAN = {"adult": [("hare", G + "hare/european-male", G + "hare/european-male1"), ("raccoon", G + "raccoon/common-male", G + "raccoon/common-male1")],
       "baby": [("hare-baby", G + "hare/baby", G + "hare/european-baby")]}


def sheet(sub, views=("side", "three", "front"), wc=None):
    """Offline sheets, one per animal: rows side, three-quarter, front; columns ours idle | ours sitting | the vanilla hare (and
    raccoon) at the same pixels per block and window | a photo. reference/photos/graphics/smallrodents/r2/<sub>/ (untracked)."""
    import subprocess
    from PIL import Image, ImageDraw
    repo = HERE.parents[2]
    base = repo / "reference" / "photos" / "graphics" / "smallrodents" / "r2" / sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    er = str(ASSETS / "entityrender.py")
    py = sys.executable

    def render(shape, tex, size, win, ppb, view, out, anim=None):
        cmd = [py, er, "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win, "--views", view, "--ppb", str(ppb), "--out", str(out)]
        if anim:
            cmd += ["--anim", anim[0], "--frame", str(anim[1])]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print("FAILED", shape, r.stderr.strip().splitlines()[-1:])
        return Image.open(out).convert("RGB")
    made = []
    for name, shape, skin, photo, win, ppb, age in SHEET:
        kind = shape.split("-")[0]
        size = SIZES[name]
        sid, tid = f"{D}:entity/animal/rodent/{shape}", f"{D}:entity/animal/rodent/{skin}"
        if wc:   # renders of generator output written outside the repository (make_smallrodent.py --sheet <sub> --wc <dir>)
            sid, tid = str(Path(wc) / "shapes/entity/animal/rodent" / f"{shape}.json"), str(Path(wc) / "textures/entity/animal/rodent" / f"{skin}.png")
        cols = [("ours idle", lambda v, o: render(sid, tid, size, win, ppb, v, o, ("idle", 0))),
                ("ours sitting", lambda v, o: render(sid, tid, size, win, ppb, v, o, ("sit", 15)))]
        for vn, vs, vt in VAN[age]:
            cols.append((f"vanilla {vn}", lambda v, o, vs=vs, vt=vt: render(vs, vt, 1.0, win, ppb, v, o)))
        grid = [[f(v, rd / f"{name}-{i}-{v}.png") for i, (_, f) in enumerate(cols)] for v in views]
        cw, ch = grid[0][0].size
        ph = Image.open(repo / "reference/photos/graphics/smallrodents/photos" / photo).convert("RGB")
        H = ch * len(views)
        ph = ph.resize((round(ph.width * H / ph.height / 2), H // 2))
        out = Image.new("RGB", (cw * len(cols) + ph.width, H + 24), (30, 32, 36))
        d = ImageDraw.Draw(out)
        for j, (lab, _) in enumerate(cols):
            d.text((j * cw + 6, 5), lab, fill=(255, 232, 140))
            for i in range(len(views)):
                out.paste(grid[i][j], (j * cw, 24 + i * ch))
        d.text((len(cols) * cw + 6, 5), "photo: " + photo, fill=(190, 240, 170))
        out.paste(ph, (len(cols) * cw, 24))
        d.text((6, H + 8), "", fill=(255, 255, 255))
        p = base / f"{name}.png"
        out.save(p)
        made.append(p)
        print("wrote", p)
    ims = [Image.open(m) for m in made]
    W = max(i.width for i in ims)
    sc = 1600 / W
    ims = [i.resize((round(i.width * sc), round(i.height * sc))) for i in ims]
    c = Image.new("RGB", (1600, sum(i.height for i in ims)), (30, 32, 36))
    y = 0
    for i in ims:
        c.paste(i, (0, y))
        y += i.height
    c.save(base / "_contact.png")


if __name__ == "__main__" and "--scenario" in sys.argv:
    scenario()
    sys.exit(0)

if __name__ == "__main__" and "--sheet" in sys.argv:
    sheet(sys.argv[sys.argv.index("--sheet") + 1], wc=sys.argv[sys.argv.index("--wc") + 1] if "--wc" in sys.argv else None)
    sys.exit(0)

if __name__ == "__main__":
    shapes()
    textures()
    for kind in TYPES:
        dump(adult(kind), WC / "entities/animal" / f"{kind}-adult.json")
        dump(baby(kind), WC / "entities/animal" / f"{kind}-baby.json")
    items()
    lang()
    print("marmot and pika done; run tools/assets/merge_lang.py")
