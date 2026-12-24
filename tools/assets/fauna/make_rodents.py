"""California ground squirrel, American beaver and mountain beaver (docs/reviews/graphics/rodents-r1.md; FAUNA-2026-12-14.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_rodents.py            all outputs, then run tools/assets/merge_lang.py
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_rodents.py --preview  shapes and skins only, plus offline renders in
                                                                                the scratch folder (no entity, item or lang files)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/rodent/{groundsquirrel,beaver,mountainbeaver}-{adult,baby}.json   make_rodents_shape.py, uv relaid
    textures/entity/animal/rodent/{groundsquirrel,beaver,mountainbeaver}-{adult,baby}.png  painted in 3D on the shape (below)
    entities/animal/{groundsquirrel,beaver,mountainbeaver}-{adult,baby}.json   from vanilla's hare (ground squirrel) and raccoon
                                                                                (beavers): behaviours, AI, drops, sounds, spawn
    itemtypes/creature/creature-{groundsquirrel,beaver,mountainbeaver}.json   creative spawner items
    lang/parts/rodents.json                                                    names

Real sizes (1 block = 1 m): ground squirrel 45 cm with the tail (head and body 26), 0.5 kg; beaver head and body 85 cm plus a
30 cm paddle, 20 kg; mountain beaver 35 cm, a stub of tail, 1 kg. The spawn heights in the entity files are placeholders: the
Own table in realworldassets/src/Wildlife.cs (the coordinator's) sets them in real metres; rows proposed in rodents-r1.md.
"""
import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from make_coyote_cougar_lib import (WC, DOMAIN, boxes, vanilla_entity, game_paths, find_behavior, tasks, dump,  # noqa: E402
                                     write_creature_item)
import make_rodents_lib as L  # noqa: E402
import make_rodents_shape as SH  # noqa: E402

D = DOMAIN
KINDS = ("groundsquirrel", "beaver", "mountainbeaver")
PPU = 2               # texels per voxel, vanilla's hare and raccoon
# client size (model voxels to blocks); adults, then young
SIZE = SH.SIZE
SCRATCH = Path(tempfile.gettempdir()) / "rw-preview" / "make_rodents"


# ---------------------------------------------------------------- painting

def _extent(shape, names):
    pts = np.array([p for n, ps, _, _ in boxes(shape) if n in names for p in ps])
    return pts.min(axis=0), pts.max(axis=0)


def _texel_xy(ctx):
    """Integer texel column/row of each texel inside its face (u along the face, v up), and the face's size in texels."""
    x1, y1, x2, y2 = ctx["rect"]
    w, h = x2 - x1, y2 - y1
    u = np.floor(ctx["s"] * w).astype(int)
    v = np.floor(ctx["t"] * h).astype(int)
    return u, v, w, h


def _eye(ctx, col, at_x, at_y, ring=None, ring_col=None, w=2, h=2):
    """A dark eye on the side faces of the head: at_x, at_y = position (0..1) along the head from the front, up from the chin.
    2 x 2 texels, with an optional 1-texel ring around it."""
    if ctx["face"] not in ("north", "south"):
        return None
    Lx, Ly = ctx["L"][..., 0], ctx["L"][..., 1]
    e = ctx["el"]
    lx, ly = (e["to"][0] - e["from"][0]) * PPU, (e["to"][1] - e["from"][1]) * PPU
    tx, ty = np.floor(Lx * lx), np.floor(Ly * ly)
    cx, cy = np.floor(at_x * lx), np.floor(at_y * ly)
    eye = (tx >= cx) & (tx <= cx + w - 1) & (ty >= cy) & (ty <= cy + h - 1)
    out = {"eye": eye}
    if ring:   # the pale eye-ring: a texel row above and below and one behind, not a frame all round
        rr = (((ty == cy - 1) | (ty == cy + h)) & (tx >= cx) & (tx <= cx + w - 1)) | ((tx == cx + w) & (ty >= cy) & (ty <= cy + h - 1))
        out["ring"] = rr
    return out


def _small_eye(ctx, at_x, at_y, w=1, h=1):
    """Masks of a small eye (w x h texels) on the head's side faces and of its rim (the texels touching it, not the corners):
    vanilla's 1-2 texel eyes with a dark rim, not a 2 x 2 black hole."""
    if ctx["face"] not in ("north", "south"):
        return None
    e = ctx["el"]
    lx, ly = (e["to"][0] - e["from"][0]) * PPU, (e["to"][1] - e["from"][1]) * PPU
    tx, ty = np.floor(ctx["L"][..., 0] * lx), np.floor(ctx["L"][..., 1] * ly)
    cx, cy = np.floor(at_x * lx), np.floor(at_y * ly)
    inx, iny = (tx >= cx) & (tx <= cx + w - 1), (ty >= cy) & (ty <= cy + h - 1)
    eye = inx & iny
    rim = iny & ((tx == cx - 1) | (tx == cx + w))                      # the corners of the eye: an almond, not a cross
    ring = inx & ((ty == cy - 1) | (ty == cy + h))                        # the rows above and below (pale ring, if any)
    return {"eye": eye, "rim": rim, "ring": ring, "tx": tx, "ty": ty, "cx": cx, "cy": cy}


def _fur(ctx, base, seed, grain=0.09, blot=0.10):
    """Vanilla's soft fur: low-frequency blotches plus stepped per-texel noise in short strands along the body."""
    P = ctx["P"]
    tn = L.texel_noise(P, PPU, seed)
    tn2 = L.texel_noise(P + np.array([0.5, 0, 0]), PPU, seed + 1)     # the texel behind: strands along x
    g = np.round(((0.6 * tn + 0.4 * tn2) - 0.5) * 4) / 4                # -0.5 .. 0.5 in quarter steps
    b = L.vnoise(P, 2.2, seed) - 0.5
    k = 1 + grain * 2 * g + blot * 2 * b
    return np.asarray(base, float) * k[..., None]


def _height(ctx, lo, hi):
    """0 at the belly line, 1 at the back line (world y between lo and hi), up faces 1, down faces 0. The up face of a capped
    lower box (the ledge beside the cap) takes the colour of the side at its height, not the lit back colour (checklist 10)."""
    if ctx["face"] == "up" and ctx["name"] in LEDGE:
        return np.clip((ctx["P"][..., 1] - lo) / max(hi - lo, 1e-6), 0, 1)
    if ctx["face"] == "up":
        return np.ones(ctx["P"].shape[:2])
    if ctx["face"] == "down":
        return np.zeros(ctx["P"].shape[:2])
    return np.clip((ctx["P"][..., 1] - lo) / max(hi - lo, 1e-6), 0, 1)


TORSO = ("body", "abdomen", "neck", "back cap", "rump cap")
# up-facing steps beside a cap or on the flank (the lower torso boxes' ledges, the leg tops, the cheeks): the side's colour times
# LEDGE_K, since the game lights a top face about 1.35x a side (the brief's checklist 10)
LEDGE = ("body", "abdomen", "L back leg", "R back leg", "L front leg", "R front leg", "cheek", "head", "crown")
LEDGE_K = 0.74


def paint_groundsquirrel(shape, baby=False):
    lo, hi = _extent(shape, TORSO)
    y0, y1 = lo[1], hi[1]
    nlo, nhi = _extent(shape, ("neck",))
    blo, bhi = _extent(shape, ("body",))
    x_nape = (nlo[0] + nhi[0]) / 2
    x_sh = blo[0] + 0.6 * (bhi[0] - blo[0])                   # the shawl's rear edge, over the back of the shoulders
    # run 43920: the dappled back read as noise. Now a grey-brown ground with fine pale flecks, densest on the back and thinning
    # down the flanks, no dark specks, and the pale mantle stripe down each side behind the head
    C = dict(back=(106, 92, 76), flank=(132, 118, 98), belly=(178, 160, 130), fleck=(198, 186, 162), dark=(70, 56, 44),
             mantle=(204, 198, 184), wedge=(88, 72, 58), head=(124, 108, 90), cheek=(150, 136, 116), ring=(214, 206, 186),
             eye=(22, 18, 16), nose=(122, 98, 88), muzzle=(144, 126, 104), feet=(184, 166, 138), ear=(104, 88, 72),
             tail=(110, 96, 80), tailedge=(200, 192, 176))
    if baby:   # the young are greyer and smoother, the mantle fainter
        C.update(back=(122, 108, 92), flank=(140, 126, 108), mantle=(186, 182, 170))

    def fn(ctx):
        n, f, P = ctx["name"], ctx["face"], ctx["P"]
        sh = P.shape[:2]
        side = np.abs(P[..., 2] - 8.0)
        tn = L.texel_noise(P, PPU, 3)
        if n in TORSO:
            h = _height(ctx, y0, y1)
            col = L.mix(C["belly"], L.mix(C["flank"], C["back"], L.smoothstep(0.55, 0.95, h)), L.smoothstep(0.15, 0.42, h))
            x = P[..., 0]
            # fine pale flecks, single texels: about a quarter of the texels on the back, thinning to none low on the flanks
            dens = 0.24 * L.smoothstep(0.5, 0.95, h)
            fl = tn > 1 - dens
            col[fl] = L.mix(col[fl], C["fleck"], 0.55 if not baby else 0.35)
            # the mantle: a pale stripe down each side from behind the head over the shoulder, sloping a little down toward the
            # rear and fading at both ends; the top between the two stripes stays the darker brown of the back
            u = (x - x_nape) / max(x_sh + 1.0 - x_nape, 1e-6)
            hc = 0.82 - 0.18 * np.clip(u, 0, 1)
            band = (1 - L.smoothstep(0.06, 0.13, np.abs(h - hc))) * L.smoothstep(-0.25, 0.05, u) * (1 - L.smoothstep(0.8, 1.05, u))
            if f in ("up", "down"):
                band = band * 0
            col = L.mix(col, C["mantle"], (band * (0.7 if not baby else 0.45))[..., None] * np.ones(3))
            top = (h > 0.9) & (u > -0.1) & (u < 0.9)
            col[top] = L.mix(col[top], C["wedge"], 0.25)
            return _fur(ctx, col, 11, grain=0.05, blot=0.05)
        if n in ("head", "crown", "cheek", "mouth", "jaw", "nose"):
            col = np.empty(sh + (3,))
            col[:] = C["head"] if n in ("head", "crown") else C["muzzle"]
            if n == "cheek":
                col[:] = L.mix(C["head"], C["cheek"], 0.6)
            if n == "head":
                hl = L.smoothstep(0.55, 0.0, ctx["L"][..., 1])           # pale cheeks and throat low on the head
                if f in ("north", "south", "down"):
                    col = L.mix(col, C["cheek"], hl[..., None] * np.ones(3) * 0.8)
                ey = _small_eye(ctx, 0.36, 0.56, w=1, h=2)
                if ey and not baby:   # the pale eye ring (the young have no ring: one dark-mid texel, see below)
                    ring = ey["ring"] | ey["rim"]   # a one-texel pale ring all round the eye
                    col[ring] = L.mix(col[ring], C["ring"], 0.55)
            if n == "jaw":
                col[:] = C["cheek"]
            if n == "nose" and f == "west":
                col[:] = C["nose"]
            out = _fur(ctx, col, 13, grain=0.05, blot=0.04)
            if n == "head" and ctx["face"] in ("north", "south"):
                if baby:   # young eyes (methodology review 5): one dark-mid texel, about 0.55 of the head's ground, no black
                    ey = _small_eye(ctx, 0.36, 0.6)
                    out[ey["eye"]] = np.asarray(C["head"], float) * 0.55
                else:
                    ey = _small_eye(ctx, 0.36, 0.56, w=1, h=2)
                    out[ey["eye"]] = C["eye"]
                    cl = ey["eye"] & (ey["ty"] == ey["cy"] + 1)   # the upper texel a touch lighter: a catch-light
                    out[cl] = (58, 50, 44)
            return out
        if "ear" in n:
            col = np.empty(sh + (3,))
            col[:] = C["ear"]
            return _fur(ctx, col, 17, grain=0.05, blot=0.0)
        if "feet" in n or "leg" in n:
            if "back leg" in n:   # the haunch carries the flank's mottled coat
                h = _height(ctx, y0, y1)
                col = L.mix(C["belly"], C["flank"], L.smoothstep(-0.1, 0.3, h))
                fl = tn > 0.82
                col[fl] = L.mix(col[fl], C["fleck"], 0.38)
                return _fur(ctx, col, 19, grain=0.05, blot=0.05)
            col = np.empty(sh + (3,))
            col[:] = C["feet"] if "feet" in n else L.mix(C["feet"], C["flank"], 0.75)   # the coat down to the paw
            return _fur(ctx, col, 23, grain=0.05, blot=0.0)
        if n.startswith("tail"):
            # grizzled: a grey-brown core, each hair ringed dark and light, the brush edged with white-tipped hairs
            Lc = ctx["L"]
            if f in ("up", "down"):
                edge = np.minimum(Lc[..., 2], 1 - Lc[..., 2])
            else:
                edge = np.minimum(Lc[..., 1], 1 - Lc[..., 1])
            col = np.empty(sh + (3,))
            col[:] = C["tail"]
            rim = L.smoothstep(0.2, 0.05, edge)
            col = L.mix(col, C["tailedge"], rim[..., None] * np.ones(3) * 0.5)
            # grizzled, not ringed: scattered dark hair texels in the core, pale ones toward the rim
            dk = (tn < 0.26) & (rim < 0.5)
            col[dk] = L.mix(col[dk], C["dark"], 0.3)
            lt = (tn > 0.8) & (rim < 0.5)
            col[lt] = L.mix(col[lt], C["tailedge"], 0.35)
            if n == "tail end" and f == "east":
                col[:] = L.mix(C["tail"], C["tailedge"], 0.5)
            return _fur(ctx, col, 29, grain=0.08, blot=0.05)
        col = np.empty(sh + (3,))
        col[:] = C["flank"]
        return _fur(ctx, col, 31)
    return fn


def paint_beaver(shape, baby=False):
    lo, hi = _extent(shape, TORSO)
    y0, y1 = lo[1], hi[1]
    C = dict(back=(76, 50, 34), flank=(108, 72, 46), belly=(112, 88, 68), head=(92, 62, 42), muzzle=(80, 56, 40), cheek=(104, 72, 48),
             eye=(18, 14, 12), nose=(46, 36, 32), teeth=(206, 120, 40), teethdk=(150, 80, 28), ear=(60, 42, 30), feet=(84, 62, 46),
             web=(66, 50, 40), tail=(56, 54, 54), scale=(76, 74, 72), base=(84, 58, 40))
    if baby:   # kits: a softer, slightly lighter brown
        C.update(back=(86, 60, 42), flank=(112, 80, 54), head=(100, 70, 48))

    def fn(ctx):
        n, f, P = ctx["name"], ctx["face"], ctx["P"]
        sh = P.shape[:2]
        tn = L.texel_noise(P, PPU, 5)
        if n in TORSO or n in ("L back leg", "R back leg") or n == "tail":
            h = _height(ctx, y0, y1)
            col = L.mix(C["belly"], L.mix(C["flank"], C["back"], L.smoothstep(0.5, 0.95, h)), L.smoothstep(0.1, 0.4, h))
            if n == "tail":
                col = L.mix(col, C["base"], 0.5)
            # glossy guard hairs: a few light texels in short strands high on the flanks and back
            gl = (tn > 0.9) & (h > 0.45)
            col[gl] = col[gl] * 1.14
            return _fur(ctx, col, 7, grain=0.08, blot=0.07)
        if n in ("head", "crown", "cheek", "mouth", "jaw", "nose", "teeth"):
            col = np.empty(sh + (3,))
            col[:] = {"head": C["head"], "crown": C["head"], "cheek": C["cheek"], "mouth": C["muzzle"], "jaw": C["cheek"],
                      "nose": C["muzzle"], "teeth": C["teeth"]}[n]
            if n == "head" and f in ("north", "south", "down"):
                col = L.mix(col, C["cheek"], (L.smoothstep(0.6, 0.1, ctx["L"][..., 1]))[..., None] * np.ones(3) * 0.7)
            if n == "nose" and f in ("west", "up"):
                col[:] = C["nose"]
            if n == "mouth" and f in ("west", "up"):   # the nose leather: a 2-texel dark pad at the top of the muzzle's front
                u, v, w_, h_ = _texel_xy(ctx)
                mid = (u >= w_ // 2 - 1) & (u <= w_ // 2) if f == "west" else None
                if f == "west":
                    col[mid & (v == h_ - 1)] = C["nose"]
            if n == "teeth":
                u, v, w_, h_ = _texel_xy(ctx)
                if f in ("west", "east"):
                    col[(u == w_ // 2) & (w_ > 1)] = C["teethdk"]   # the gap between the two incisors
                return col * (1 + 0.04 * (tn[..., None] - 0.5))
            out = _fur(ctx, col, 9, grain=0.06, blot=0.04)
            if n == "head":
                ey = _small_eye(ctx, 0.34, 0.62)
                if ey and baby:   # young eyes (methodology review 5): one dark-mid texel, about 0.55 of the head's ground
                    out[ey["eye"]] = np.asarray(C["head"], float) * 0.55
                elif ey:
                    out[ey["rim"]] = L.mix(out[ey["rim"]], C["eye"], 0.4)
                    out[ey["eye"]] = C["eye"]
            return out
        if "ear" in n:
            col = np.empty(sh + (3,))
            col[:] = C["ear"]
            return _fur(ctx, col, 15, grain=0.04, blot=0.0)
        if "feet" in n or "leg" in n:
            col = np.empty(sh + (3,))
            col[:] = C["feet"] if "feet" in n else L.mix(C["feet"], C["flank"], 0.85)   # the coat down to the wrist
            if "front leg" in n and f not in ("up",):   # the dark hand at the foot of the foreleg
                col[ctx["L"][..., 1] < 0.22] = C["feet"]
            if "back feet" in n and f in ("up", "down"):
                # the webbed hind foot: dark webbing between five toe ridges along the foot
                u, v, w_, h_ = _texel_xy(ctx)
                web = (u % 2 == 1) if f == "up" else np.zeros(sh, bool)
                col[web] = C["web"]
            return _fur(ctx, col, 21, grain=0.05, blot=0.0)
        if n == "tail end":
            # the scaly paddle: dark grey-black, a diamond lattice of paler scale edges over the top and underside
            col = np.empty(sh + (3,))
            col[:] = C["tail"]
            q = np.floor(P * PPU + 0.5).astype(int)
            if f in ("up", "down"):
                lat = ((q[..., 0] + q[..., 2]) % 3 == 0) | ((q[..., 0] - q[..., 2]) % 3 == 0)
                col[lat] = C["scale"]
            else:
                col[(q[..., 0] % 2) == 0] = L.mix(C["tail"], C["scale"], 0.5)
            return col * (1 + 0.06 * (tn[..., None] - 0.5))
        col = np.empty(sh + (3,))
        col[:] = C["flank"]
        return _fur(ctx, col, 25)
    return fn


def paint_mountainbeaver(shape, baby=False):
    lo, hi = _extent(shape, TORSO)
    y0, y1 = lo[1], hi[1]
    # one value step lighter than round 1's (it was the darkest thing in the run and its form disappeared)
    C = dict(back=(96, 76, 58), flank=(122, 96, 72), belly=(140, 124, 106), tip=(166, 144, 116), rufous=(136, 96, 64),
             head=(108, 86, 66), muzzle=(110, 90, 72), eye=(20, 16, 14), spot=(214, 204, 186), nose=(136, 108, 100),
             ear=(78, 62, 52), earin=(150, 120, 110), feet=(140, 116, 102), claw=(186, 172, 150), tail=(84, 66, 50))
    if baby:
        C.update(back=(106, 86, 68), flank=(128, 104, 82))

    def fn(ctx):
        n, f, P = ctx["name"], ctx["face"], ctx["P"]
        sh = P.shape[:2]
        tn = L.texel_noise(P, PPU, 41)
        if n in TORSO or n in ("L back leg", "R back leg", "tail"):
            h = _height(ctx, y0, y1)
            col = L.mix(C["belly"], L.mix(C["flank"], C["back"], L.smoothstep(0.55, 0.95, h)), L.smoothstep(0.12, 0.45, h))
            # a warm, rufous cast on the flanks; light-tipped guard hairs grizzle the back
            ru = L.vnoise(P, 3.0, 2)
            col = L.mix(col, C["rufous"], (0.35 * L.smoothstep(0.45, 0.75, ru) * (h > 0.3))[..., None] * np.ones(3))
            gz = (tn > 0.82) & (h > 0.4)
            col[gz] = L.mix(col[gz], C["tip"], 0.3)
            return _fur(ctx, col, 43, grain=0.09, blot=0.06)
        if n in ("head", "crown", "cheek", "mouth", "jaw", "nose"):
            col = np.empty(sh + (3,))
            col[:] = {"head": C["head"], "crown": C["head"], "cheek": C["muzzle"], "mouth": C["muzzle"], "jaw": C["muzzle"],
                      "nose": C["muzzle"]}[n]
            if n == "nose" and f in ("west", "up"):
                col[:] = C["nose"]
            out = _fur(ctx, col, 47, grain=0.07, blot=0.04)
            if n == "head" and f in ("north", "south"):
                ey = _small_eye(ctx, 0.32, 0.6)
                if baby:   # young eyes (methodology review 5): one dark-mid texel, about 0.55 of the head's ground, no black
                    out[ey["eye"]] = np.asarray(C["head"], float) * 0.55
                else:
                    out[ey["rim"]] = L.mix(out[ey["rim"]], C["eye"], 0.4)
                    out[ey["eye"]] = C["eye"]
                # the white spot under the ear: one bright texel, its neighbours stepped down (not a hard bar)
                tx, ty = ey["tx"], ey["ty"]
                lx = (ctx["el"]["to"][0] - ctx["el"]["from"][0]) * PPU
                ly = (ctx["el"]["to"][1] - ctx["el"]["from"][1]) * PPU
                cx, cy = np.floor(0.74 * lx), np.floor(0.64 * ly)
                core = (tx == cx) & (ty == cy)
                halo = (((tx == cx + 1) & (ty == cy)) | ((tx == cx) & (ty == cy - 1)))
                out[halo] = L.mix(out[halo], C["spot"], 0.45)
                out[core] = C["spot"]
            return out
        if "ear" in n:
            col = np.empty(sh + (3,))
            col[:] = C["ear"]
            if f in ("west",):
                col[:] = C["earin"]
            return _fur(ctx, col, 53, grain=0.04, blot=0.0)
        if "feet" in n or "leg" in n:
            col = np.empty(sh + (3,))
            col[:] = C["feet"] if "feet" in n else L.mix(C["feet"], C["flank"], 0.92)   # the coat down to the wrist
            if n in ("L front feet", "R front feet") and f in ("west", "up"):
                # long pale digging claws at the front of the forefeet
                Lc = ctx["L"]
                cl = (Lc[..., 0] < 0.3) & ((np.floor(Lc[..., 2] * 4) % 2) == 0) if f == "up" else (np.floor(Lc[..., 2] * 4) % 2 == 0) & (Lc[..., 1] < 0.6)
                col[cl] = C["claw"]
            return _fur(ctx, col, 59, grain=0.04, blot=0.0)
        col = np.empty(sh + (3,))
        col[:] = C["flank"]
        return _fur(ctx, col, 61)
    return fn


PAINT = {"groundsquirrel": paint_groundsquirrel, "beaver": paint_beaver, "mountainbeaver": paint_mountainbeaver}


def shape_and_skin(kind, age):
    s = SH.build(kind, age)
    pw, ph = L.relayout(s, PPU)
    fn0 = PAINT[kind](s, baby=(age == "baby"))
    # paint the volume (methodology review 5): a vertical value gradient on the trunk, about +8 % on the topline to -12 % at
    # the belly, and a one-texel darker rim on the flank just behind the shoulder and just in front of the haunch
    tlo, thi = _extent(s, TORSO)
    x_sh = _extent(s, ("L front leg",))[1][0]
    x_hn = _extent(s, ("L back leg",))[0][0]

    def fn(ctx):
        out = np.asarray(fn0(ctx), float)
        n, f = ctx["name"], ctx["face"]
        if n in TORSO:
            h = _height(ctx, tlo[1], thi[1])
            out = out * (0.88 + 0.20 * h)[..., None]
            if n in ("body", "abdomen") and f in ("north", "south"):
                x = ctx["P"][..., 0]
                rim = ((np.abs(x - (x_sh + 0.25)) < 0.25) | (np.abs(x - (x_hn - 0.25)) < 0.25)) & (h > 0.2) & (h < 0.8)
                out[rim] = out[rim] * 0.86
        if f == "up" and n in LEDGE:
            out = out * LEDGE_K
        return out
    img = L.paint(s, PPU, (pw, ph), fn)
    # a fine jitter of a few levels on every texel: vanilla's skins have hardly two neighbours alike (stylecheck flat, ncol)
    rng = np.random.default_rng(sum(map(ord, kind + age)))
    op = img[..., 3] > 0
    img[op, :3] = np.clip(img[op, :3] + rng.uniform(-4.5, 4.5, (op.sum(), 1)) + rng.uniform(-1.5, 1.5, (op.sum(), 3)), 0, 255)
    img = L.bleed(img)
    s["textures"] = {"skin": f"{D}:entity/animal/rodent/{kind}-{age}"}
    return s, img


def write_shapes_and_skins():
    """Since the fauna rework of 2026-12-21 the shapes and skins come from make_rodents_f3.py (docs/reviews/graphics/rodents-f3.md);
    shape_and_skin above is kept for reference only (write_shapes_and_skins_old)."""
    import make_rodents_f3 as F3
    names = {("groundsquirrel", "adult"): "groundsquirrel", ("groundsquirrel", "baby"): "groundsquirrel-pup", ("beaver", "adult"): "beaver",
             ("beaver", "baby"): "beaver-kit", ("mountainbeaver", "adult"): "mountainbeaver", ("mountainbeaver", "baby"): "mountainbeaver-kit"}
    F3.write(list(names.values()))
    R = WC / "shapes" / "entity" / "animal" / "rodent"
    T = WC / "textures" / "entity" / "animal" / "rodent"
    return {k: (R / f"{k[0]}-{k[1]}.json", T / f"{k[0]}-{k[1]}.png") for k in names}


def write_shapes_and_skins_old():
    out = {}
    for kind in KINDS:
        for age in ("adult", "baby"):
            s, img = shape_and_skin(kind, age)
            sp = WC / "shapes" / "entity" / "animal" / "rodent" / f"{kind}-{age}.json"
            tp = WC / "textures" / "entity" / "animal" / "rodent" / f"{kind}-{age}.png"
            L.save_shape(s, sp)
            L.save_png(img, tp)
            out[(kind, age)] = (sp, tp)
    return out


# ---------------------------------------------------------------- preview

def preview(paths, anims=("", "walk", "alert", "swim", "sit")):
    import entityrender as er
    from PIL import Image, ImageDraw
    SCRATCH.mkdir(parents=True, exist_ok=True)
    G = Path(r"G:\Games\Vintagestory\assets\survival")
    van = {"groundsquirrel": (G / "shapes/entity/animal/mammal/hare/european-male.json", G / "textures/entity/animal/mammal/hare/european-male1.png", 1.0),
           "beaver": (G / "shapes/entity/animal/mammal/raccoon/common-male.json", G / "textures/entity/animal/mammal/raccoon/common-male1.png", 1.0),
           "mountainbeaver": (G / "shapes/entity/animal/mammal/raccoon/common-male.json", G / "textures/entity/animal/mammal/raccoon/common-male1.png", 1.0)}
    win = {"groundsquirrel": (0.8, 0.45), "beaver": (1.5, 0.75), "mountainbeaver": (0.8, 0.45)}
    for kind in KINDS:
        rows = []
        for age in ("adult", "baby"):
            sp, tp = paths[(kind, age)]
            size = SIZE[kind][0 if age == "adult" else 1]
            for an in anims:
                if an and an not in [a["code"] for a in L.json.loads(sp.read_text())["animations"]]:
                    continue
                if age == "baby" and an:
                    continue
                im = er.build(str(sp), str(tp), ["side", "three", "front"], an or None, 8 if an else 0, 400, win[kind], size, False, "grey")
                ImageDraw.Draw(im).text((6, 4), f"{kind}-{age} {an or 'rest'}", fill=(255, 255, 255, 255))
                rows.append(im)
        vs, vt, vsize = van[kind]
        im = er.build(str(vs), str(vt), ["side", "three", "front"], None, 0, 400, win[kind], vsize, False, "grey")
        ImageDraw.Draw(im).text((6, 4), f"vanilla {vs.stem} (same px/block)", fill=(255, 255, 255, 255))
        rows.append(im)
        W = max(r.width for r in rows)
        sheet = Image.new("RGBA", (W, sum(r.height for r in rows)), (60, 60, 60, 255))
        y = 0
        for r in rows:
            sheet.alpha_composite(r, (0, y))
            y += r.height
        sheet.save(SCRATCH / f"{kind}.png")
        # the skin itself at 6x
        t = Image.open(paths[(kind, "adult")][1])
        t.resize((t.width * 6, t.height * 6), Image.NEAREST).save(SCRATCH / f"{kind}-skin.png")
        print("preview", SCRATCH / f"{kind}.png")


# ---------------------------------------------------------------- review sheet

REPO = HERE.parents[2]
G = "game:entity/animal/mammal/"
HARE = (G + "hare/european-male", G + "hare/european-male1", 1.0)
HAREBABY = (G + "hare/baby", G + "hare/european-baby", 1.0)
RACCOON = (G + "raccoon/common-male", G + "raccoon/common-male1", 1.0)
RACCOONBABY = (G + "raccoon/common-baby", G + "raccoon/common-baby1", 0.9)
PHOTOS = "reference/photos/graphics/rodents/photos/"
# name, kind, age, [vanilla], photo, window (blocks), animation
SHEET = [
    ("groundsquirrel", "groundsquirrel", "adult", [HARE], "groundsquirrel.jpg", "0.8x0.45", None),
    ("groundsquirrel-alert", "groundsquirrel", "adult", [HARE], "groundsquirrel-2.jpg", "0.8x0.45", "alert"),
    ("groundsquirrel-pup", "groundsquirrel", "baby", [HAREBABY], "groundsquirrel.jpg", "0.8x0.45", None),
    ("beaver", "beaver", "adult", [RACCOON], "beaver.jpg", "1.6x0.8", None),
    ("beaver-swim", "beaver", "adult", [RACCOON], "beaver-2.jpg", "1.6x0.8", "swim"),
    ("beaver-kit", "beaver", "baby", [RACCOONBABY], "beaver.jpg", "1.6x0.8", None),
    ("mountainbeaver", "mountainbeaver", "adult", [RACCOON], "mountainbeaver.jpg", "1.2x0.6", None),
    ("mountainbeaver-kit", "mountainbeaver", "baby", [RACCOONBABY], "mountainbeaver.jpg", "1.2x0.6", None),
]


def sheet(rnd=1, sub="", ppb=360):
    import json
    import subprocess
    base = REPO / "reference" / "photos" / "graphics" / "rodents" / f"r{rnd}" / sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    er_py = str(HERE.parent / "entityrender.py")

    def render(shape, tex, size, win, out, anim=None):
        cmd = [py, er_py, "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win, "--views", "side,three", "--ppb", str(ppb), "--out", str(out)]
        if anim:
            cmd += ["--anim", anim, "--frame", "8"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print("FAILED", shape, r.stderr[-300:])
    spec = {"family": f"rodents/r{rnd}/{sub}".rstrip("/"), "round": None, "panel": 560,
            "labels": ["ours", "nearest vanilla (same px/block)", "reference photo"], "assets": []}
    for name, kind, age, vans, photo, win, an in SHEET:
        size = SIZE[kind][0 if age == "adult" else 1]
        ours = rd / f"{name}-ours.png"
        ref = f"{D}:entity/animal/rodent/{kind}-{age}"
        render(ref, ref, size, win, ours, an)
        close = rd / f"{name}-close.png"       # the same, filling the window, for detail (an extra panel)
        cmd = [py, er_py, "--shape", ref, "--tex", ref, "--scale", str(size), "--win", "1.0x0.6", "--views", "side,three", "--fit",
               "--ppb", "400", "--out", str(close)] + (["--anim", an, "--frame", "8"] if an else [])
        subprocess.run(cmd, capture_output=True)
        vs = []
        for vshape, vskin, vsize in vans:
            vp = rd / f"{name}-vs-{Path(vshape).name}.png"
            render(vshape, vskin, vsize, win, vp)
            vs.append(str(vp))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTOS + photo, "extra": [str(close)],
                               "note": f"{kind} {age}, size {size}, {an or 'rest pose'}"})
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([py, str(HERE.parent / "sheet.py"), "spec", str(sp)], check=False)
    print("sheets in", base)


# ---------------------------------------------------------------- rig scenario

SCEN_HEAD = """# Fauna push 2026-12-14, new rodents: California ground squirrel, American beaver, mountain beaver (adults and young) beside
# the vanilla hare and raccoon for scale (generated: tools/assets/fauna/make_rodents.py --scenario; review
# docs/reviews/graphics/rodents-r1.md). The shot template's plate pattern (_fauna-shot-template.yaml) on open plots on the
# beach south of Waldport (default Real World world), with the small-rodent pit camera (adapted from make_smallrodent.py):
# per subject a plot levelled from one /rw tp over its centre (granite under a sand top, cleared above). Per camera pose,
# from that same centre: every entity within 60 removed (/entity remove: no corpses) and the air over the centre
# WorldEdit-deleted, a 3x3 one-block pit dug at the camera spot and the camera put in it (the eye about 0.92 over the floor:
# small animals seen nearly level), a fixed look, the plate (empty). Then the shy-animal freeze (new-lagomorphs' tested way):
# the camera to the same centre and 25 up, the animal spawned at the centre and its AI removed 60 ms later in one cmdseq step,
# the camera back down the same way, the shot. The "alert" and "sit" poses instead spawn with the camera in its pit and start
# that idle task. Day 11:00, clear sky.
# After the run: tools/clientrig/shotcheck.py and gradesheet.py (docs/reviews/graphics/WORKFLOW.md).
# Queue: tools/clientrig/queue.sh add tools/clientrig/scenarios/fauna-rodents.yaml <out dir> "<session>"
- bot: closeguis
- bot: cmd /gm creative
- bot: hud off
- bot: vd 64
- bot: cmd /time setmonth jul
- bot: cmd /time set 11:00
- bot: cmd /time stop
- bot: cmd /weather acp 0
- bot: cmd /weather set clearsky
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
- sleep: 2000
# a throwaway first spawn (the first subject of a run often never shows: new-mustelids, commit 481b527e); the first plot's
# remove clears it
- bot: cmdseq 150 /entity spawnat game:hare-european-adult-male 1 ~2 ~1 ~0 0 || /entity cmd e[type=game:hare-european-adult-male,range=20,alive=true] rmbh taskai
- sleep: 1500"""
EYE = 0.92   # measured in run 2 (subjects sat about 0.17 low with 0.75); the camera's eye over the floor in its pit (floor top ~-3 from the centre reference, pit bottom ~-4; the camera's feet go to ~-3.8 and the animal spawns 1.1 over them, 0.3 over the floor)


def _poses(d, mid, which, task_mid=None):
    """(suffix, dx east, dz south, heading, pitch, task) for a subject at the plot centre (it spawns facing south: the side camera
    due east looking west, the three-quarter one south-east looking north-west, the front one due south looking north)."""
    import math
    p = lambda dd, m: round(-math.degrees(math.atan2(EYE - m, dd)), 1)
    a = round(d / math.sqrt(2), 2)
    all_ = {"side": ("side", d, 0, 270, p(d, mid), None), "34front": ("34front", a, a, 315, p(d, mid), None),
            "front": ("front", 0, d, 0, p(d, mid), None),
            "alert": ("alert", d, 0, 270, p(d, task_mid or mid), "alert"), "sit": ("sit", d, 0, 270, p(d, task_mid or mid), "sit")}
    return [all_[w] for w in which]


MOVING = ("wander", "fleeentity", "seekentity", "stayclosetoentity", "seekfoodandeat", "getoutofwater", "meleeattack")


def _freeze(code, at):
    """The brief's freeze (b27ff506, settled by run 24794): spawned, then in 40 ms cmdseq steps every moving task stopped, the AI
    removed and the walk, run and swim animations stopped, so it cannot walk off before the shot."""
    sel = f"/entity cmd e[type={code},range=40,alive=true]"
    steps = [f"/entity spawnat {code} 1 {at} 0"] + [f"{sel} stoptask {t}" for t in MOVING] + [f"{sel} rmbh taskai"] + \
        [f"{sel} stopanim {a}" for a in ("walk", "run", "swim")]
    return "- bot: cmdseq 40 " + " || ".join(steps)


def _plots(subjects, lat0=44.3698, lon=-124.0925, step=14, flat=6, purge=2, dusk=False):
    LAT = 1 / 111000.0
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
        for suffix, dx, dz, heading, pitch, task, *pfov in poses:
            L.append(f"- bot: fov {pfov[0] if pfov else fov}")
            shot = f"{name}-{'dusk-' if dusk else ''}{suffix}"
            fx, fz = round(dx), round(dz)
            # the 3 s post-drop wait is withdrawn (b27ff506: empty frames were animals walking off); about 0.6 s, then the locate
            cam = [f"- bot: cmd /tp ~{dx:g} ~-3.8 ~{dz:g}", "- sleep: 700", f"- bot: look {heading:g} {pitch:g}", "- sleep: 600"]
            L += ["- bot: cmd /entity remove e[range=60]", "- sleep: 600", *centre,
                  f"- bot: cmd /we select ~{-purge} ~-3 ~{-purge} ~{purge} ~0 ~{purge}", "- bot: cmd /we delete",
                  f"- bot: cmd /we select ~{fx - 1} ~-4 ~{fz - 1} ~{fx + 1} ~-4 ~{fz + 1}", "- bot: cmd /we delete",
                  "- bot: cmd /we clear", "- sleep: 300", *cam, f"- shot: {shot}-plate"]
            if task:   # an idle pose: the task needs the AI, so the animal spawns with the camera in its pit
                L += [f"- bot: cmdseq 60 /entity spawnat {code} 1 ~{-dx:g} ~1.1 ~{-dz:g} 0 || /entity cmd e[type={code},range=20,alive=true] starttask {task}",
                      "- sleep: 1400"]
            else:      # the freeze: spawned and stilled with the camera 25 up, out of flee range
                L += [*centre, "- bot: cmd /tp ~ ~25 ~", "- sleep: 300", _freeze(code, "~0 ~-27.7 ~0"),
                      "- sleep: 1200", *centre, *cam]
            # where it stands when shot: the log says whether it moved even if the frame misses it
            L += [f"- shot: {shot}", f"- bot: cmd /entity locateg e[type={code},range=40]"]
    return L


def _pool_plot(i, name, subjects, lat0=44.3698, lon=-124.0925, step=14, flat=6, d=5.5):
    """The float test (the otters' run 52257 pattern) in a still-water pool: levelled plot, a 7 x 7 pool two blocks deep dug
    and filled, the water surface flush with the sand. Per subject (code, fov, suffix): every entity removed, the animal spawned
    in the water and frozen at once (it cannot swim away; run 4's beaver swam out onto the sand), the camera aimed on it by
    orbit after 3 s, shots then and 3 s later, its position logged each time: pass = at the surface in both, eyes and back
    clear, same height (realworldassets.floatatsurface lifts it; the Idle + Swim controls play swimidle)."""
    import math
    LAT = 1 / 111000.0
    lat = lat0 - i * step * LAT
    g = flat
    centre = [f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5", "- sleep: 1000"]
    L = [f"# plot {i + 1}: {name} ({', '.join(c for c, _, _ in subjects)}) in a pool"] + centre + [
        "- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-7 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
        "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
        f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~6 ~{g}", "- bot: cmd /we delete",
        "- bot: cmd /we select ~-3 ~-5 ~-3 ~3 ~-4 ~3", "- bot: cmd /we delete", "- bot: cmd /we clear"]
    L += [f"- bot: cmd /setblock game:water-still-7 ~{x} ~{y} ~{z}" for y in (-5, -4) for x in range(-3, 4) for z in range(-3, 4)]
    L += ["- sleep: 1500"]
    for code, fov, suffix in subjects:
        # run 43920: the camera placed relative to the centre's /rw tp ended under the water (over the dug pool the tp lands
        # lower than over the sand). Now the beaver is spawned in the water from the centre's hover and frozen, and after the
        # 3 s settle ShotBot's orbit puts the camera d blocks off its broadside and 0.6 over its feet (about 2 over the water,
        # pitched down about 20 degrees) and aims at it; the 7 s shot keeps that camera, so any sinking shows as a drop. Its
        # position is logged after each shot; the plates are taken after it is removed, from the same camera.
        short = code.split(":")[1]
        L += [f"- bot: fov {fov}", "- bot: cmd /entity remove e[range=60]", "- sleep: 600", *centre,
              _freeze(code, "~0 ~-3.5 ~0"), "- sleep: 3000", f"- bot: cmd /entity locateg e[type={code},range=40]",
              f"- bot: orbit {short} {d:g} 90 0.6", "- sleep: 1500",
              f"- shot: {name}{suffix}-3s-side", f"- bot: cmd /entity locateg e[type={code},range=40]",
              "- sleep: 3000", f"- shot: {name}{suffix}-7s-side", f"- bot: cmd /entity locateg e[type={code},range=40]",
              f"- bot: cmd /entity remove e[type={code},range=40]", "- sleep: 700",
              f"- shot: {name}{suffix}-3s-side-plate", f"- shot: {name}{suffix}-7s-side-plate"]
    return L


def scenario(out=None):
    R = f"{D}:"
    S = [("rodents-01-hare-yardstick", "game:hare-european-adult-male", 26, _poses(3.0, 0.22, ("side",))),
         ("rodents-02-groundsquirrel", f"{R}groundsquirrel-adult-male", 16, _poses(2.6, 0.1, ("side", "34front", "front", "alert"), task_mid=0.15)),
         ("rodents-03-groundsquirrel-pup", f"{R}groundsquirrel-baby-female", 12, _poses(2.4, 0.06, ("side", "34front"))),
         ("rodents-04-raccoon-yardstick", "game:raccoon-common-adult-male", 30, _poses(3.4, 0.25, ("side",))),
         ("rodents-05-beaver", f"{R}beaver-adult-male", 30, _poses(3.4, 0.22, ("side", "34front", "front", "sit"), task_mid=0.35)),
         ("rodents-06-beaver-kit", f"{R}beaver-baby-female", 20, _poses(2.8, 0.14, ("side",)) + [_poses(3.2, 0.14, ("34front",))[0] + (22,)]),
         ("rodents-07-mountainbeaver", f"{R}mountainbeaver-adult-male", 16, _poses(2.6, 0.12, ("side", "34front", "front"))),
         ("rodents-08-mountainbeaver-kit", f"{R}mountainbeaver-baby-female", 12, _poses(2.4, 0.08, ("side", "34front")))]
    # no dusk views any more (batch 10): scenariocheck estimated 25 min with them, over the 24-min guideline; the day views and
    # the yardsticks are what gets graded
    L = ([SCEN_HEAD] + _plots(S) + _pool_plot(len(S), "rodents-09-beaver-float", [(f"{R}beaver-adult-male", 20, ""), (f"{R}beaver-baby-female", 13, "-kit")]))
    out = Path(out) if out else HERE.parents[1] / "clientrig" / "scenarios" / "fauna-rodents.yaml"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", out, sum(1 for x in L if x.startswith("- shot:")), "shots")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--sheet", action="store_true", help="only the review sheets (ours | vanilla | photo) from the files on disk")
    ap.add_argument("--scenario", action="store_true", help="only tools/clientrig/scenarios/fauna-rodents.yaml")
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--sub", default="")
    a = ap.parse_args()
    if a.sheet:
        sheet(a.round, a.sub)
        return
    if a.scenario:
        scenario()
        return
    paths = write_shapes_and_skins()
    if a.preview:
        preview(paths)
        return
    import make_rodents_entity as ENT
    ENT.write_all()


if __name__ == "__main__":
    main()
