"""Skins of the squamates, painted in model space (make_squamates.py).

Every texel of a face is mapped back to its rest-pose point (make_squamates_lib.Model.texels); a box's surface is unrolled
around its long axis into d (0 = the middle of the back, 0.5 = the middle of the flank, 1 = the middle of the belly), and x
runs head (0) to tail. The patterns are functions of (x, d), so a blotch or band runs on across the boxes' seams and joints.

Style (docs/reviews/graphics/WORKFLOW.md, vanilla first): earthy palettes inside vanilla's entity bands (stylecheck.py entity),
species marks as a few bold shapes at the skin's texel size (no photo detail), stepped light/dark grain like vanilla's hand
painted skins, a faint dark fleck, and every texel its own colour (vanilla's ncol). Colour family and pattern from the photos in
reference/photos/graphics/squamates/photos/ (untracked).

    snake_skin(model, kind)      northernpacific, southernpacific, greatbasin, mojave, sidewinder
    fencelizard_skin(model, sex) male (blue belly and throat patches), female
    hornedlizard_skin(model, kind)  coast, desert
"""
import numpy as np

Z = 8.0


LEDGE_K = 0.74   # a ledge top's value against its side (the game lights tops about 1.35x; FAUNA-2026-12-14.md)


def C(*rgb):
    return np.array(rgb, float)


def unroll(L, b, f):
    """(x, d, side) of a face's texels from the box's own (unrotated) coordinates."""
    x0, x1, y0, y1, z0, z1 = b.meta.get("ref") or b.box     # a bevel strip unrolls on its body section's box
    zc, hw = (z0 + z1) / 2, max((z1 - z0) / 2, 1e-6)
    h = max(y1 - y0, 1e-6)
    x, y, z = L[:, 0], L[:, 1], L[:, 2]
    if f == "up":
        d = 0.25 * np.abs(z - zc) / hw
    elif f == "down":
        d = 1 - 0.25 * np.abs(z - zc) / hw
    else:
        d = 0.25 + 0.5 * (y1 - y) / h
    side = np.sign(z - Z)
    return x, np.clip(d, 0, 1), side


def mix(a, b, t):
    t = np.asarray(t, float)[..., None] if np.ndim(t) else t
    return a * (1 - t) + b * t


def gidx(b, f, L):
    """The face's texel grid (round 4, one density per model: patterns are placed on whole texels, not on model-space
    thresholds): (ix along x, iz along z, iy rows from the top, nx, nz, ny) of each texel; a face has one of the three counts 1."""
    u1, v1, u2, v2 = b.uv[f]
    w, h = u2 - u1, v2 - v1
    x0, x1, y0, y1, z0, z1 = b.box
    if f in ("up", "down"):
        nx, nz, ny = w, h, 1
    elif f in ("north", "south"):
        nx, ny, nz = w, h, 1
    else:
        nz, ny, nx = w, h, 1
    def ix(v, a, c, n):
        return np.clip(((v - a) / max(c - a, 1e-9) * n).astype(int), 0, n - 1)
    return (ix(L[:, 0], x0, x1, nx), ix(L[:, 2], z0, z1, nz), ix(y1 - L[:, 1], 0, y1 - y0, ny), nx, nz, ny)


def ledge_mask(model, a, L):
    """The up-face texels of box a that are an exposed step (FAUNA checklist 10): beside the wall of a taller box of the same
    part standing on a's top, and in a strip at most about one texel wide to a's own edge (the cap ledges the game's top light
    turns into lines; a full-width lower top is not a ledge)."""
    e = 1.0 / model.dens
    x0, x1, y0, y1, z0, z1 = a.box
    u1, v1, u2, v2 = a.uv["up"]
    sx, sz = (x1 - x0) / (u2 - u1), (z1 - z0) / (v2 - v1)
    x, z = L[:, 0], L[:, 2]
    lx0, lx1, lz0, lz1 = x - sx / 2, x + sx / 2, z - sz / 2, z + sz / 2
    out = np.zeros(len(x), bool)
    for c in model.boxes:
        if c is a or any(c.rot) or c.meta.get("part") != a.meta.get("part"):
            continue
        cx0, cx1, cy0, cy1, cz0, cz1 = c.box
        if cy1 < y1 + 0.2 * e or cy0 > y1 + 0.5 * e:
            continue
        covered = (lx0 >= cx0 - 1e-6) & (lx1 <= cx1 + 1e-6) & (lz0 >= cz0 - 1e-6) & (lz1 <= cz1 + 1e-6)
        gx = np.maximum(0, np.maximum(cx0 - lx1, lx0 - cx1))
        gz = np.maximum(0, np.maximum(cz0 - lz1, lz0 - cz1))
        near = (np.maximum(gx, gz) <= 0.25 * e) & ~covered
        # the strip from c's wall to a's edge: narrow (a ring round a cap), not a whole lower top
        strip_x = np.where(x < cx0, x - x0, np.where(x > cx1, x1 - x, np.inf))
        strip_z = np.where(z < cz0, z - z0, np.where(z > cz1, z1 - z, np.inf))
        narrow = np.minimum(strip_x, strip_z) <= 1.2 * e
        out |= near & narrow
    return out


class Canvas:
    def __init__(self, model, seed):
        self.m = model
        self.img = np.zeros((model.H, model.W, 4), float)
        self.rng = np.random.default_rng(seed)

    def paint(self, fn, ledge_parts=()):
        """fn(b, f, x, d, side, L) -> rgb per texel. Up-face ledge texels of boxes in ledge_parts are painted in the colour of
        the side just under them at LEDGE_K, so they read as that side in game."""
        for rows, cols, P, L, n, b, f in self.m.texels():
            x, d, side = unroll(L, b, f)
            rgb = fn(b, f, x, d, side, L)
            if f == "up" and b.meta.get("part") in ledge_parts and not any(b.rot):
                led = ledge_mask(self.m, b, L)
                if led.any():
                    Ls = L.copy()
                    Ls[:, 1] = b.box[3] - 0.25 / self.m.dens
                    ds = np.full(len(x), 0.25 + 0.5 * (0.25 / self.m.dens) / max(b.box[3] - b.box[2], 1e-6))
                    sc = fn(b, "north", x, ds, side, Ls)
                    rgb = np.array(rgb, float)
                    rgb[led] = sc[led] * LEDGE_K
            self.img[rows, cols, :3] = rgb
            self.img[rows, cols, 3] = 255

    def finish(self, grain=0.07, fleck=0.05, fleck_k=0.72, jitter=0.0):
        """Vanilla's hand-painted texture: stepped light/dark grain in short strands, a few dark flecks, a colour jitter."""
        a = self.img
        on = a[..., 3] > 0
        g = self.rng.random(a.shape[:2])
        g = np.round((0.6 * g + 0.4 * np.roll(g, 1, axis=1) - 0.5) * 4) / 4   # -0.5..0.5 in quarter steps
        a[on, :3] *= (1 + 2 * grain * g[on])[:, None]
        fl = (self.rng.random(a.shape[:2]) < fleck) & on
        a[fl, :3] *= fleck_k
        if jitter:
            a[on, :3] += self.rng.uniform(-jitter, jitter, (on.sum(), 3))
        # vanilla's skins repeat their colours (ncol 0.1-0.3, stylecheck entity): snap to a 3-level step
        a[..., :3] = np.clip(np.round(a[..., :3] / 3) * 3, 0, 255)
        return a


# ------------------------------------------------------------------------------------------------ rattlesnake

SNAKES = {
    # ground, blotch, blotch centre, rim, lateral, belly, tail rings (dark, light), the blotch's half length and half width,
    # pitch along the body, rim width, the dark tail tip share; colours from the photos, pulled into vanilla's earthy range
    "northernpacific": dict(ground=C(128, 124, 92), blotch=C(66, 51, 40), centre=C(72, 56, 43), rim=C(176, 164, 134),
                            lateral=C(86, 72, 57), belly=C(192, 180, 146), ring_dark=C(50, 41, 33), ring_light=C(158, 146, 118),
                            hl=0.25, hw=0.22, pitch=0.84, rim_w=0.28, tip=0.0),
    "southernpacific": dict(ground=C(116, 106, 78), blotch=C(58, 43, 32), centre=C(92, 74, 55), rim=C(166, 150, 120),
                            lateral=C(70, 56, 43), belly=C(186, 172, 138), ring_dark=C(40, 34, 30), ring_light=C(132, 116, 92),
                            hl=0.27, hw=0.23, pitch=0.84, rim_w=0.24, tip=0.55),
    "greatbasin": dict(ground=C(174, 156, 122), blotch=C(112, 88, 62), centre=C(118, 93, 66), rim=C(204, 190, 158),
                       lateral=C(134, 112, 84), belly=C(212, 202, 172), ring_dark=C(104, 82, 58), ring_light=C(196, 182, 150),
                       hl=0.18, hw=0.3, pitch=0.76, rim_w=0.3, tip=0.0),
    "mojave": dict(ground=C(160, 150, 112), blotch=C(96, 82, 56), centre=C(104, 88, 60), rim=C(212, 204, 172),
                   lateral=C(124, 110, 80), belly=C(206, 198, 166), ring_dark=C(44, 40, 36), ring_light=C(214, 210, 192),
                   hl=0.27, hw=0.21, pitch=0.86, rim_w=0.4, tip=0.0, rings="mojave"),
    "sidewinder": dict(ground=C(196, 178, 144), blotch=C(158, 132, 100), centre=C(160, 134, 102), rim=C(214, 200, 170),
                       lateral=C(172, 150, 116), belly=C(220, 210, 186), ring_dark=C(120, 98, 74), ring_light=C(206, 190, 160),
                       hl=0.16, hw=0.17, pitch=0.66, rim_w=0.15, tip=0.25),
}
IRIS = C(176, 148, 96)    # the pale gold-brown iris round the 1-texel pupil (unused since round 6)
EYE_FX = 0.3              # the snake's eye: this far back along the head box's side, in texel columns


def snake_skin(model, kind, seed=3):
    """Round 2 (coordinator, 2026-12-15): ONE blotch centred on each body segment's top with a 1-texel pale edge, so the coil
    reads as a chain of blotches along one tube; lateral spots between them; tail rings; on the head a pale lip line, the dark
    postocular stripe from the eye to the jaw corner and a 1x1 dark eye with an iris rim inside it; the rattle pale grey-brown
    segments, each with a dark rear line."""
    p = SNAKES[kind]
    cv = Canvas(model, seed + len(kind))
    length = model.meta["length"]
    centres = np.array(model.meta["blotch_x"])
    tail_x = model.meta["tail_x"]
    edge = 1.0 / model.dens                      # one texel: one density across the model (round 4, checklist 11)
    pitch = float(np.median(np.diff(centres)))
    # the blotch on the grid: a saddle on the adults (5 texels per segment), one texel where a segment is under 4.6 texels
    # (the sidewinder at 6, the neonates at 4); see body() below
    big = pitch * model.dens >= 4.6
    cshift = 0.0 if big else 0.5 * edge          # the box middles sit on a texel boundary: a 1-texel core sits half a texel off
    core_l = 1.05 * edge if big else 0.55 * edge
    lat_w = pitch * 0.2 if big else 0.6 * edge

    def body(b, f, x, d, side, L):
        part = b.meta.get("part")
        ix, iz, iy, nx, nz, ny = gidx(b, f, L)
        if part == "tongue":
            out = np.tile(C(48, 30, 30), (len(x), 1))
            out[ix == 0] = C(30, 22, 22)
            return out
        if part == "rattle":
            # keratin: one pale grey-brown, each segment's joint (its rear texel) a dark line, the tip a shade paler; a 1-texel
            # segment (the neonate's button) alternates a shade instead
            k = int(b.name[-1])
            base = mix(C(168, 158, 136), C(186, 176, 154), 0.25 * (k - 1))
            out = np.tile(base, (len(x), 1))
            if nx >= 2:
                out[ix == nx - 1] = C(104, 94, 78)
            elif k % 2 == 0:
                out[:] = base * 0.86
            if f == "down":
                out[:] = base * 0.9
            return out
        if part in ("head", "jaw", "horn"):
            return head(b, f, x, d, side, L)
        # ground, a little darker down the flanks
        out = mix(p["ground"], p["ground"] * 0.9, np.clip((d - 0.3) / 0.4, 0, 1))
        body_zone = x < tail_x
        k = np.abs(x[:, None] - centres[None, :]).argmin(1)
        dx = np.abs(x - centres[k] - cshift)
        top = f == "up"
        side_f = f in ("north", "south")
        # round 4 (the coordinator's read of run 35455: full-width cores read as a kingsnake's bands): a saddle, 4 texels long
        # on the backbone, 2 beside it and none at the top's outer edge, a 1-texel paler outline round it on the top only, the
        # flanks ground under it so ground shows between the blotches from the side; on segments under 4.6 texels one dark
        # texel on the top's middle rows
        t = np.clip(d / 0.25, 0, 1)                      # 0 on the backbone, 1 at the top's outer edge
        if big:
            half = edge * (2.05 - 2.0 * t)
            core = body_zone & top & (dx < half)
            # round 5: the paler outline on the blotch's rear (tail-side) edge only (the full outline read as a mosaic)
            rear = (x - centres[k] - cshift) > 0
            rim = body_zone & top & ~core & rear & (dx < half + edge) & (t < 0.85)
        else:
            core = body_zone & top & (dx < core_l) & (t < 0.7)
            rim = np.zeros(len(x), bool)
        out[rim] = mix(p["ground"], p["rim"], 0.4)       # a thin outline, a step paler than ground (0.4: 0.6 read as a checker)
        out[core] = mix(p["blotch"], p["centre"], 0.25) * 0.9      # round 5: a step darker, a clean chain of saddles
        lat = body_zone & side_f & (np.abs(np.abs(x - centres[k]) - pitch / 2) < lat_w) & (d > 0.5) & (d < 0.72)
        out[lat] = p["lateral"]
        # the tail: whole-texel rings from tail_x (1 dark, 1 light; the Mojave 1 dark, 2 wide pale), the Southern Pacific's
        # dark tail tip
        tail = ~body_zone
        if tail.any():
            per = 3 if p.get("rings") == "mojave" else 2
            dark = (ix % per) == 0
            ring = np.where(dark[:, None], p["ring_dark"], p["ring_light"])
            out[tail] = ring[tail]
            if p["tip"]:
                tip = tail & (x > tail_x + (1 - p["tip"]) * (length - tail_x) * 0.6)
                out[tip] = mix(p["ring_dark"], C(36, 32, 30), 0.6)
        belly = d > 0.8
        out[belly] = mix(p["belly"], p["belly"] * 0.86, np.clip((0.9 - d[belly]) / 0.1, 0, 1))
        edge_b = (d > 0.72) & (d <= 0.8)
        out[edge_b] = mix(out[edge_b], p["belly"] * 0.8, 0.5)
        # the boxes' end faces (slivers on the outside of each turn) keep the colour of the side they continue (run 24683)
        return out

    def head(b, f, x, d, side, L):
        part = b.meta.get("part")
        ix, iz, iy, nx, nz, ny = gidx(b, f, L)
        top = mix(p["ground"], p["blotch"], 0.3)
        lip = mix(p["belly"], p["rim"], 0.4)
        if part == "jaw":
            return np.tile(p["belly"] * 0.96, (len(x), 1))
        if part == "horn":
            return np.tile(p["ground"] * 1.06, (len(x), 1))
        o = np.tile(p["ground"], (len(x), 1))
        dark = p["blotch"] * 0.85 if kind not in ("greatbasin", "sidewinder") else mix(p["blotch"], p["ring_dark"], 0.5)
        if b.name == "head":
            eye_ix = int(EYE_FX * nx)
        if f == "up":
            o[:] = top
            if b.name == "head":
                # the triangle from above: the top's front outer texels in the side's colour at LEDGE_K, so the lit top narrows
                # toward the snout; the pair of dark nape marks on the rear row's outer texels start the blotch chain
                outer = (iz == 0) | (iz == nz - 1)
                o[outer & (ix <= max(eye_ix, 0))] = p["ground"] * LEDGE_K
                o[(ix == nx - 1) & outer] = p["blotch"]
            return o
        if f == "down":
            o[:] = p["belly"] * 0.94
            return o
        if f in ("north", "south"):
            if b.name == "head":
                # round 6: the eye on the top row one texel behind the snout; behind it the dark postocular stripe stepping down
                # to the jaw corner (a diagonal stair, one texel thick) with a pale texel over its lower step; the pale lip line
                # along the bottom row in front of the stripe; the crown colour on the top row in front of the eye
                o[iy == 0] = top
                if ny >= 2:
                    o[iy == ny - 1] = lip
                span = max(nx - 1 - eye_ix, 1)
                sr = np.round((ix - eye_ix) / span * (ny - 1)).astype(int)
                behind = ix > eye_ix
                if ny == 1:   # a 1-row side (the sidewinder, the neonates): the stripe only at the jaw corner, the rest lip-pale
                    o[:] = mix(p["ground"], lip, 0.4)
                    behind = ix == nx - 1 if nx - 1 > eye_ix + 0 and nx >= 3 else np.zeros(len(x), bool)
                o[behind & (iy == sr)] = dark
                o[behind & (iy == sr - 1)] = mix(p["ground"], p["rim"], 0.7)
            else:
                if ny >= 2:
                    o[iy == ny - 1] = lip
                else:
                    o[:] = mix(p["ground"], lip, 0.5)
            return o
        # the front faces (the snout's tip, the head's step behind the snout)
        o[:] = p["ground"] * 0.94 if b.name == "snout" else top
        if ny >= 2:
            o[iy == ny - 1] = lip
        return o

    cv.paint(body, ledge_parts=("head",))
    img = cv.finish(grain=0.035, fleck=0.025)     # round 5: about half the ground noise (0.03 put flat at the band edge)
    # the eye: one texel on the head's top row, one texel behind the snout (dark on the adults, dark-mid on the young: review 5)
    nx = model.by["head"].uv["north"][2] - model.by["head"].uv["north"][0]
    fx = (int(EYE_FX * nx) + 0.5) / nx
    col = np.round(p["ground"] * 0.55 / 3) * 3 if model.meta.get("young") else (40, 32, 26)
    _eyes(model, img, "head", fx, 0.8, col, None)
    return img


# ------------------------------------------------------------------------------------------------ fence lizard

FENCE = dict(ground=C(122, 107, 86), dark=C(52, 42, 34), pale=C(152, 144, 124), belly=C(176, 172, 160),
             blue=C(56, 102, 148), blue_edge=C(30, 34, 46), fleck=C(76, 108, 124), leg_back=C(170, 138, 72))


def fencelizard_skin(model, sex, seed=11):
    """Round 5 (the coordinator's read of run 29808: the round 4 stairs still read as a checker): V chevrons across the spine on
    the 4-texel-wide back (8.5 per unit): the arms dark on the back's outer rows, the apex one row behind on the two middle
    rows (crossing the spine), each dark with a pale texel behind it, then a ground row, so each chevron is a clean V; the
    stair runs on down the flank's top row one row ahead of the arm. Three on the body and five fading bands down the tail
    (eight in all). The male's blue belly patch just showing on the lower flank. Painted volume (methodology review 5): the back
    a little lighter, the flanks darkening toward the belly."""
    p = FENCE
    male = sex == "male"
    cv = Canvas(model, seed + (1 if male else 2))
    x_back = model.by["body"].box[0]
    dens = model.dens
    dark_c = mix(p["dark"], p["ground"], 0.25 if male else 0.12)
    pale_c = mix(p["ground"], p["pale"], 0.55)
    head_c = mix(p["ground"], p["dark"], 0.12)

    def fn(b, f, x, d, side, L):
        part = b.meta.get("part")
        ix, iz, iy, nx, nz, ny = gidx(b, f, L)
        out = np.tile(p["ground"], (len(x), 1))
        # the volume: +6 % on the back, down to -12 % at the belly's edge
        out = out * np.where(f == "up", 1.06, 1.0 - 0.24 * np.clip((d - 0.25) / 0.5, 0, 1))[:, None]
        if b.name == "body":
            g = np.floor((x - x_back) * dens + 1e-6).astype(int)
            if f == "up":
                outer = (iz == 0) | (iz == nz - 1)
                ph = np.where(outer, g % 3, (g - 1) % 3)       # the apex (middle rows) one row behind the arms
                out[ph == 0] = dark_c
                out[ph == 1] = pale_c * 1.04
            elif f in ("north", "south"):
                ph = (g + 1) % 3                                # the flank's top row one row ahead of the arm
                top_row = iy == 0
                out[top_row & (ph == 0)] = dark_c * 0.95
                out[top_row & (ph == 1)] = pale_c * 0.97
                if male and ny >= 2:
                    blue = (iy == ny - 1) & (g >= 2) & (g <= 5)
                    out[blue] = mix(p["blue"], p["ground"] * 0.85, 0.3)     # just showing on the lower flank
            elif f == "down":
                out[:] = p["belly"]
                if male:
                    out[((iz == 0) | (iz == nz - 1)) & (g >= 1) & (g <= 6)] = p["blue"]
        elif part == "tail":
            # the chevrons run on down the tail as bands (dark, pale behind), fading toward the tip
            fade = np.clip((x - 2.0) / 1.5, 0, 1)
            if f == "down":
                out[:] = p["belly"]
            else:
                dk = (ix % 3) == 1
                pl = (ix % 3) == 2
                out[dk] = mix(dark_c, out[dk], (0.15 + 0.7 * fade)[dk])
                out[pl] = mix(pale_c, out[pl], (0.4 + 0.6 * fade)[pl])
        elif part == "head":
            out[:] = head_c * (1.05 if f == "up" else 1.0)
            if f == "down":
                out[:] = p["belly"]
                if male:  # the paired blue throat patches
                    out[(iz == 0) | (iz == nz - 1)] = p["blue"] * 0.95
            if f in ("north", "south") and ny >= 2:
                out[iy == ny - 1] = mix(p["ground"], p["belly"], 0.4)   # the pale lip row
        elif part in ("leg", "foot"):
            out[:] = p["ground"] * 0.95
            band = (np.floor(np.abs(L[:, 2] - Z) * dens) % 2) == 1
            if part == "leg":
                out[band] = mix(p["ground"], p["dark"], 0.35)
            if b.name.startswith("B") and "upper" in b.name and f == "east":
                out[:] = p["leg_back"]      # the yellow-orange back of the thighs
            if part == "foot":
                # round 6: toes as paint on the slim foot: the palm by the leg, the toes' end a darker row (the claws), the
                # gaps between toes on a wider foot every other texel across it a shade darker
                out[:] = p["ground"] * 0.85
                if nx >= 2:
                    out[ix == 0 if b.name[0] == "F" else ix == nx - 1] = p["ground"] * 0.62
                if nz >= 2:
                    out[(iz % 2 == 1)] = out[(iz % 2 == 1)] * 0.88
        return out

    cv.paint(fn, ledge_parts=("head", "body"))
    img = cv.finish(grain=0.04, fleck=0.025)
    # the eye (the coordinator, round 5): one dark-mid texel on the head's upper row, a darker brow texel above it on the top
    _eyes(model, img, "head", 0.25, 0.75, np.round(head_c * 0.55 / 3) * 3, None, brow=np.round(head_c * 0.72 / 3) * 3)
    # round 6: no cut-out toes on the fence lizard (toes as paint, above)
    return img


def cut_toes(model, img):
    """The feet: the palm by the leg kept, the outer part cut into toes (every other texel column along the foot made
    transparent), so a foot reads as splayed toes, not a plate. On the one model grid a foot is only 2 texels long at the
    lizards' 7 per unit, too short for toes, so only a foot face 3 or more texels long is cut."""
    for rows, cols, P, L, n, b, f in model.texels():
        if not b.meta.get("toes"):
            continue
        ix, iz, iy, nx, nz, ny = gidx(b, f, L)
        if nx < 3:
            continue
        zc, s = b.meta["toes"]
        out = (L[:, 2] - zc) * s
        gap = (out > 0.02) & (ix % 2 == 1)
        img[rows[gap], cols[gap], 3] = 0


def _eyes(model, img, name, fx, fy, col, rim, diag=False, brow=None):
    """A 1x1 dark eye on each side of the head with a rim (the lids and iris) on the texels round it (round 2b: one dark
    texel, not a band through the head). fx, fy: the eye's place as fractions of the named box (x from its front, y from its
    bottom), so it stays on the head of a juvenile's scaled head."""
    bx = model.by[name].box
    ex, ey = bx[0] + fx * (bx[1] - bx[0]), bx[2] + fy * (bx[3] - bx[2])
    nb = ((-1, 0), (1, 0), (0, -1), (0, 1)) + (((-1, -1), (-1, 1)) if diag else ())
    for rows, cols, P, L, n, b, f in model.texels():
        if b.name != name or f not in ("north", "south"):
            continue
        dist = (L[:, 0] - ex) ** 2 + (L[:, 1] - ey) ** 2
        i = int(np.argmin(dist))
        r0, c0 = rows[i], cols[i]
        on = {(r, c) for r, c in zip(rows, cols)}
        for dr, dc in (nb if rim is not None else ()):
            if (r0 + dr, c0 + dc) in on:
                img[r0 + dr, c0 + dc, :3] = np.round(np.asarray(rim, float) * (0.88 if dr > 0 else 1.0) / 3) * 3
        img[r0, c0, :3] = col
    if brow is not None:   # the top face's texel over each eye, at the eye's x, on the head's outer edge
        for rows, cols, P, L, n, b, f in model.texels():
            if b.name != name or f != "up":
                continue
            for zs in (bx[4], bx[5]):
                i = int(np.argmin((L[:, 0] - ex) ** 2 + (L[:, 2] - zs) ** 2))
                img[rows[i], cols[i], :3] = brow


# ------------------------------------------------------------------------------------------------ horned lizards

HORNED = {
    "coast": dict(ground=C(150, 124, 96), dark=C(60, 44, 35), pale=C(208, 190, 154), belly=C(204, 192, 164),
                  horn=C(196, 174, 138), fringe=C(206, 188, 150), spot=C(96, 86, 74), blotches=(0.8, 1.13, 1.46), bw=0.085),
    "desert": dict(ground=C(194, 168, 132), dark=C(126, 96, 72), pale=C(222, 206, 174), belly=C(222, 212, 188),
                   horn=C(214, 196, 160), fringe=C(218, 200, 164), spot=None, blotches=(0.8, 1.13, 1.46), bw=0.075),
}


def hornedlizard_skin(model, kind, seed=21):
    """Round 4 (one grid, checklist 11): on the dome's top (10 x 5 texels on the adult, 6 x 3 on the hatchling) each blotch is
    one dark texel either side of the spine with one pale texel behind it, then a ground row, three pairs on the adult and two
    on the hatchling; the dark neck patches on the outer texels in front of them; the spine texel row a step lighter every third
    texel (dashes); the ring ledges of the lower, wider steps in the side colour at LEDGE_K."""
    p = HORNED[kind]
    cv = Canvas(model, seed + len(kind))
    dome = model.by["bodyN"]
    dens = model.dens

    def fn(b, f, x, d, side, L):
        part = b.meta.get("part")
        ix, iz, iy, nx, nz, ny = gidx(b, f, L)
        out = np.tile(p["ground"], (len(x), 1))
        out = mix(out, out * 0.9, np.clip((d - 0.3) / 0.4, 0, 1))
        if part == "body":
            # the volume: the dome's top a little lighter, the flanks darkening toward the belly (methodology review 5)
            out = out * (1.05 if f == "up" else 1.0)
            if b is dome and f == "up":
                # round 5 (the coordinator's read of run 29808: a checkerboard): a continuous pale midline; either side of it
                # a dark blotch two texels wide on one row and one texel (the inner) on the next, a wavy pair, with a pale
                # rear edge behind it, then ground; three pairs from the neck to the hips on the adult, two on the hatchling
                mid = nz // 2
                side_cols = np.abs(iz - mid) >= 1
                inner = np.abs(iz - mid) == 1
                pairs = max(1, min(3, (nx - 1) // 3))
                start = 1
                out[iz == mid] = mix(p["ground"], p["pale"], 0.45)
                for k in range(pairs):
                    r = start + 3 * k
                    dkc = mix(p["dark"], p["ground"], 0.08)
                    out[side_cols & (ix == r)] = dkc
                    out[inner & (ix == r + 1)] = dkc
                    out[side_cols & ~inner & (ix == r + 1)] = mix(p["ground"], p["pale"], 0.6)
                    out[inner & (ix == r + 2)] = mix(p["ground"], p["pale"], 0.6)
            if b.name == "bodyW" and f in ("north", "south", "east", "west"):
                out[:] = p["fringe"] * 0.95     # the fringe scales' lighter edge row along the flank
            elif f in ("north", "south", "east", "west"):
                tub = (cv.rng.random(len(x)) < 0.05)
                out[tub] = mix(out[tub], p["pale"], 0.5)
            if f == "down":
                out[:] = p["belly"]
                if p["spot"] is not None:
                    sp = cv.rng.random(len(x)) < 0.12
                    out[sp] = p["spot"]
        elif part == "spike":
            out[:] = p["fringe"]
            if f in ("north", "south", "east", "west") and ny >= 2:
                out[iy == ny - 1] = p["fringe"] * 0.88
        elif part == "horn":
            # round 6: horn-tan, not white: the base the head's colour fading to a paler tan tip
            base = mix(p["ground"], p["dark"], 0.15)
            tip = mix(p["ground"], p["horn"], 0.55)
            out = mix(base, tip, ix / max(nx - 1, 1))
        elif part == "head":
            out[:] = mix(p["ground"], p["dark"], 0.15)
            if f in ("north", "south") and ny >= 2:
                out[iy == ny - 1] = p["pale"] * 0.95          # the pale cheek row
            if f == "down":
                out[:] = p["belly"]
        elif part == "tail":
            out[(ix % 2 == 0) & (f != "down")] = mix(p["ground"], p["dark"], 0.55)
            if f == "down":
                out[:] = p["belly"]
        elif part in ("leg", "foot"):
            out[:] = p["ground"] * 0.97
            band = (np.floor(np.abs(L[:, 2] - Z) * dens) % 2) == 1
            if part == "leg":
                out[band] = mix(p["ground"], p["dark"], 0.35)
            else:
                out[:] = p["ground"] * 0.85
        return out

    cv.paint(fn, ledge_parts=("body", "head"))
    img = cv.finish(grain=0.07, fleck=0.04)
    # every horned lizard is under half a block: one dark-mid eye texel at 0.55 of the head's ground, no black, no rim
    # (methodology review 5; a full-black texel on the hatchling's 1-texel head side read as a hole)
    eye = np.round(mix(p["ground"], p["dark"], 0.15) * 0.55 / 3) * 3
    _eyes(model, img, "head", 0.478, 0.826, eye, None)
    cut_toes(model, img)
    return img
