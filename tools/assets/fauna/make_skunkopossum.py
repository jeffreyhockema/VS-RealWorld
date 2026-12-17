"""Striped skunk (with the western spotted skunk as a second type) and Virginia opossum: shapes, skins, entities, creative items and
names (fauna push 2026-12-14; docs/reviews/graphics/skunkopossum-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_skunkopossum.py      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/skunk/{adult,baby}.json, shapes/entity/animal/opossum/{adult,baby}.json
                        make_skunkopossum_shape.py: vanilla's raccoon rig (names, hierarchy, animations) with new boxes, plus our
                        warnwalk / spray / handstand (skunks) and playdead / hiss (opossum) animations
    textures/entity/animal/skunk/{striped-adult1,striped-adult2,spotted-adult,striped-baby,spotted-baby}.png
    textures/entity/animal/opossum/{adult,baby}.png
                        painted in 3D on a fresh 2 px per voxel atlas (make_skunkopossum_paint.py)
    entities/animal/{skunk,opossum}-{adult,baby}.json      vanilla's raccoon entity with the animal's size, AI, drops, sounds, spawn
    itemtypes/creature/creature-{skunk,opossum}.json        creative spawner items
    lang/parts/skunkopossum.json                            names
    patches/opossum-prey.json                               vanilla's wolves and foxes hunt the opossum where they hunt hares

Spawn heights are placeholders: Wildlife.Own (the coordinator's) sets the real metres; the proposed rows are in the review doc.
"""
import copy
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from make_coyote_cougar_lib import (DOMAIN, WC, boxes, dump, find_behavior, game_paths, save_shape, tasks, update_lang,  # noqa: E402
                                    vanilla_entity, write_creature_item)
import make_skunkopossum_shape as SH  # noqa: E402
import make_skunkopossum_paint as PT  # noqa: E402
from make_skunkopossum_paint import hash01, lattice, smoothstep, strands  # noqa: E402

D = DOMAIN
SKUNK_TYPES = ["striped", "spotted"]
# The AI tasks that walk the animal. Removing taskai leaves the walk running (rig runs 19812-1925: opossums and kits kept walking
# off after "behavior removed"), so the rig stops these by id first.
MOVING = ("wander", "fleeentity", "seekentity", "stayclosetoentity", "seekfoodandeat", "getoutofwater")
PREDATORS = ["player", "wolf-*", "bear-*", "hyena-*", "coyote-*", "cougar-*", "felinae-*", "caninae-*"]


# ---------------------------------------------------------------- geometry helpers for the painters

class Geo:
    """World-space facts of a shape's rest pose: per element its corner box; the nose and rump x for a 0..1 body coordinate."""

    def __init__(self, shape):
        self.box = {}
        self.frame = {}
        for name, pts, _, _ in boxes(shape):
            a = np.array(pts)
            self.box[name] = (a.min(0), a.max(0))
            # the element's own frame (corner order of boxes(): x outer, then y, then z): origin and edge vectors, so a tilted
            # box is painted round its own axes (batch 10: the abdomen tilted 22 degrees broke the stripes on its axis-aligned box)
            self.frame[name] = (a[0], a[4] - a[0], a[2] - a[0], a[1] - a[0])
        # the head's features are placed on the whole wedge (lower head, crown and cheeks: the old head box's extent)
        self.box["head box"] = self.box["head"]
        parts = [self.box[k] for k in ("head", "crown", "cheek fur") if k in self.box]
        self.box["head"] = (np.min([a for a, _ in parts], 0), np.max([b for _, b in parts], 0))
        self.x0 = self.box["nose"][0][0]
        self.x1 = self.box["abdomen"][1][0]
        self.cz = 8.0

    def s(self, P):
        return (P[..., 0] - self.x0) / (self.x1 - self.x0)

    def local(self, P, name):
        """P in the element's own box as fractions (0..1 along its x, y, z edges), whatever its rotation."""
        o, ex, ey, ez = self.frame[name]
        d = P - o
        return [(d @ e) / max(e @ e, 1e-9) for e in (ex, ey, ez)]

    def angle(self, P, name):
        """0 on the element's top centre line, 90 at the middle of its side, 180 under it (degrees), scale-free; measured in the
        element's own frame, so a tilted segment's top is still its top."""
        _, v, w = self.local(P, name)
        return np.degrees(np.arctan2(np.abs(w - 0.5) * 2, (v - 0.5) * 2))

    def frac(self, P, name, axis):
        lo, hi = self.box[name]
        return (P[..., axis] - lo[axis]) / max(hi[axis] - lo[axis], 1e-6)


def mix(a, b, t):
    t = np.asarray(t, float)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def col(shape_hw, rgb):
    return np.broadcast_to(np.asarray(rgb, float), shape_hw + (3,)).copy()


def shade(rgb, n, P, seed, amp, top=1.0, under=0.84, side=0.94, jitter=8):
    """Baked light like vanilla's skins (tops a touch lighter, undersides darker) plus stepped fur strands."""
    k = side + (top - side) * max(n[1], 0) - (side - under) * max(-n[1], 0)
    x, y, z = lattice(P)
    jit = (hash01(x + 3 * seed, y + 1, z + 7) - 0.5) * jitter               # a few levels of per-texel jitter: no flat runs
    return np.clip(rgb * k * (1 + amp * strands(P, seed))[..., None] + jit[..., None], 0, 255)


def ring(m):
    """Texels just outside mask m (4-neighbours on the face's texel grid), on a checker: the one dither row vanilla puts on the
    edge of a pale field (fauna checklist 3)."""
    m = np.asarray(m, bool)
    d = np.zeros_like(m)
    d[1:, :] |= m[:-1, :]
    d[:-1, :] |= m[1:, :]
    d[:, 1:] |= m[:, :-1]
    d[:, :-1] |= m[:, 1:]
    i, j = np.indices(m.shape)
    return d & ~m & ((i + j) % 2 == 0)


def eye(ctx, geo, rgb, at=(0.3, 0.62), dark=(18, 16, 20), glint=(150, 150, 156)):
    """A 2x2 dark eye with a one-texel catch-light on each side face of the head."""
    if ctx["name"] != "head" or ctx["face"] not in ("north", "south"):
        return rgb
    P = ctx["P"]
    fx, fy = geo.frac(P, "head", 0), geo.frac(P, "head", 1)
    lo, hi = geo.box["head"]
    ex, ey = lo[0] + at[0] * (hi[0] - lo[0]), lo[1] + at[1] * (hi[1] - lo[1])
    m = (np.abs(P[..., 0] - ex) < 0.5) & (np.abs(P[..., 1] - ey) < 0.5)
    rgb[m] = dark
    g = m & (P[..., 0] < ex) & (P[..., 1] > ey)
    rgb[g] = glint
    return rgb


# ---------------------------------------------------------------- skunk skins

# the torso caps (and the skunk's shoulder strip) are painted by the angle round the segment they ride on
CAP_OF = {"back": "body", "body cap": "body", "abdomen cap": "abdomen"}
# the wedge head's crown and cheek boxes are painted as the head (Geo's "head" box is the whole wedge)
HEAD_OF = {"crown": "head", "cheek fur": "head"}
# In game a top face shows about 1.35x as light as the sunlit side under it (make_mustelids.LEDGE_K, run 13769): a step's exposed
# top ledge is painted at 0.74 of the side's value, so it reads as the slope it stands for, not as a lit step (review 5). Batch 9
# has no trunk caps (one box per segment), so the ledges left are the head's: its top beside and behind the crown, and the
# cheek fur's top
LEDGE_K = 0.74
SIDE_K = 0.94          # shade()'s side factor (tops 1.0)


def ledge(ctx, geo, rgb):
    """The exposed top ledges of the wedge head (beside and behind the crown) and of the cheek fur: the side's value x LEDGE_K."""
    name, n, P = ctx["name"], ctx["n"], ctx["P"]
    if n[1] <= 0.6:
        return rgb
    if name == "cheek fur":
        return rgb * (SIDE_K * LEDGE_K)
    if name == "head" and "crown" in geo.box:
        lo, hi = geo.box["crown"]
        m = (P[..., 0] >= lo[0]) & ((P[..., 2] < lo[2]) | (P[..., 2] > hi[2]) | (P[..., 0] > hi[0]))
        rgb = rgb.copy()
        rgb[m] = rgb[m] * (SIDE_K * LEDGE_K)
    return rgb


TRUNK = ("neck", "body", "abdomen")


def volume(ctx, geo, rgb):
    """Paint the volume (methodology review 5, the destrier benchmark): on the trunk a vertical value gradient, about +8 % at the
    back to -12 % at the belly, and a 1-texel darker rim behind the shoulder and behind the haunch on the flanks, so the shading
    is painted and the box edges don't have to carry it."""
    name, n, P = ctx["name"], ctx["n"], ctx["P"]
    if name not in TRUNK:
        return rgb
    lo, hi = geo.box[name]
    h = np.clip((P[..., 1] - lo[1]) / max(hi[1] - lo[1], 1e-6), 0, 1)
    k = np.interp(h, [0.0, 0.45, 1.0], [0.88, 0.97, 1.08])
    if n[1] > 0.6:
        k = np.full_like(h, 1.08)
    elif n[1] < -0.6:
        k = np.full_like(h, 0.88)
    rgb = rgb * k[..., None]
    if abs(n[2]) > 0.6 and name in ("body", "abdomen"):          # the flanks
        leg = "L front leg" if name == "body" else "L back leg"
        if leg in geo.box:
            xr = geo.box[leg][1][0] + 0.25                          # just behind the leg's top
            tex = 1.0 / PT.PPU
            m = (np.abs(P[..., 0] - xr) < tex / 2) & (h > 0.15) & (h < 0.75)
            rgb[m] = rgb[m] * 0.84
    return rgb

BLACK = (40, 37, 41)
WHITE = (222, 214, 200)   # warm off-white (checklist 3); run 19812's (226, 222, 211) rendered paper-white in game


def skunk_painter(geo, variant, baby=False):
    """variant: 'narrow' (two clear stripes), 'broad' (wide stripes, white across the back), 'spotted' (western spotted skunk)."""
    seed = {"narrow": 3, "broad": 9, "spotted": 7}[variant] + (20 if baby else 0)

    def white_mask(ctx):
        P, name, n = ctx["P"], ctx["name"], ctx["n"]
        hw = P.shape[:2]
        if name == "cheek fur" and variant != "spotted":
            return np.zeros(hw, bool)
        name = HEAD_OF.get(name, name)
        x, y, z = lattice(P)
        jit = (hash01(x + seed, y, z) - 0.5) * (0.5 if baby else 1.0)  # a texel of ragged edge (a kit's edges cleaner)
        dz = np.abs(P[..., 2] - geo.cz)
        s = geo.s(P)
        m = np.zeros(hw, bool)
        if variant != "spotted":
            if name in ("head", "mouth"):
                # the narrow blaze up the snout and forehead, widening into the crown at the back of the head
                lo, hi = geo.box["head"]
                fx = (P[..., 0] - lo[0]) / (hi[0] - lo[0])
                half = 0.42 + np.clip(fx - 0.55, 0, 1) * 2.2 * (1.3 if variant == "broad" else 1.0)
                up = n[1] > 0.3 or (n[0] < -0.5 and name == "head")
                if up:
                    m = dz < half + 0.25 * jit
                if name == "mouth":
                    m &= (geo.frac(P, "mouth", 0) > 0.35) & (n[1] > 0.3)
                if name == "head" and n[0] < -0.5:                    # the front face: the blaze runs from the brow to the snout
                    m = (dz < 0.42 + 0.2 * jit) & (geo.frac(P, "head", 1) > 0.45)
            elif name in ("neck", "body", "abdomen", "back", "abdomen cap"):
                a = geo.angle(P, CAP_OF.get(name, name))
                # a white cap on the nape that SPLITS at the shoulders into two stripes along the upper sides, black down the
                # spine between them, the two closing in again over the rump and running into the tail (coordinator, run 19812:
                # the broad skin's all-white back read as a badger). The two skins differ only in the stripes' width.
                # run 1925: the cap was a blob over the shoulders and the stripes covered the flank's whole upper half. Now a
                # narrow cap splitting right behind the ears, and stripes about a quarter of the side's height (the side face
                # runs from 45 to 135 degrees), black below them to the belly
                if variant == "narrow":
                    centre = np.interp(s, [0.2, 0.25, 0.34, 0.85, 1.02], [0, 0, 47, 50, 32])
                    half = np.interp(s, [0.2, 0.25, 0.34, 0.85, 1.02], [42, 32, 11, 10, 16])
                else:
                    centre = np.interp(s, [0.2, 0.25, 0.34, 0.85, 1.02], [0, 0, 47, 49, 30])
                    half = np.interp(s, [0.2, 0.25, 0.34, 0.85, 1.02], [48, 38, 16, 15, 21])
                m = np.abs(a - centre) < half + (5 if variant == "narrow" else 1.5) * jit   # the broad stripes' edges straighter
                m |= (a < 8 + 5 * jit) & (s < 0.27)               # the cap closes over the nape
            elif name == "tail":
                a = geo.angle(P, "tail")
                m = a < (48 if variant == "broad" else 40) + 6 * jit
            elif name == "tail tip":
                # the fanned tip (run 24794: "a plume that widens toward the tip, with the white edge painted, not boxed"): the white
                # ridge of the tail end runs on over the top, a frosted fringe along the upper edges, black underneath; the end face
                # white only over its upper part, so the tip is not a white cube
                a = geo.angle(P, "tail tip")
                ridge = a < 30 + 8 * jit
                fringe = (a > 35) & (a < 70 + 10 * jit) & (hash01(x // 2 + seed, y // 2, z) < (0.45 if not baby else 0.3))
                m = ridge | fringe
                if n[0] > 0.5:                                          # the end face: white hair over the top half only
                    m = (geo.frac(P, "tail tip", 1) > 0.55 + 0.1 * jit) & (hash01(x, y + seed, z + 2) > 0.25)
            elif name == "tail end":
                # the plume: black hair with a white streak along the top running out into a frosted white tip, and long
                # white guard hairs as streaks along the tail (one value per row of texels across it, in runs of three)
                a = geo.angle(P, "tail end")
                fx = geo.frac(P, "tail end", 0)
                streak = hash01(y + seed, z, (x // 3)) > 0.78 - 0.35 * fx
                frost = (a < 75 + 25 * jit) & (hash01(x // 2 + seed, y, z) < 0.5)   # hair tips in two-texel runs, not salt and pepper       # white-tipped hair over the upper plume
                tip = np.zeros_like(fx, bool)                                       # the tip is its own box now
                if baby:                     # a kit's plume is short soft fur: the top streak, no frosted guard hairs
                    streak[:] = False
                    frost[:] = False
                m = (a < 34 + 10 * jit) | (streak & (a < 120)) | frost | tip     # the ridge runs on into the tip box
        else:
            # western spotted skunk, bolder (run 24794: "the spot pattern is weak at distance"): fewer, larger white marks, every
            # one at least 2 x 2 texels - two broken stripes a side over the front half, big square spots on the rump, a forehead
            # spot, a spot under each ear and the tail's last two voxels white
            if name == "head":
                fx, fy = geo.frac(P, "head", 0), geo.frac(P, "head", 1)
                if n[0] < -0.5:                                         # the forehead spot
                    m = (dz < 0.6) & (fy > 0.5) & (fy < 0.95)
                elif n[1] > 0.3:
                    m = (dz < 0.6) & (fx < 0.35)
                else:                                                   # the spot under each ear
                    m = (np.abs(fx - 0.74) < 0.2) & (np.abs(fy - 0.5) < 0.24)
            elif name in TRUNK:
                a = geo.angle(P, name)
                xs = P[..., 0] * PT.PPU
                # two stripes a side, at 30 and 90 degrees (the upper one wraps the back's edge), 12 degrees half-width (about
                # 2.5 texels on the flank), wandering a little as they run back
                wav = 5 * np.sin(xs * 0.3)
                on = (np.abs(a - 30 - wav) < 12) | (np.abs(a - 90 + wav) < 12)
                # broken into dashes of four texels or more behind the shoulders
                cell = np.floor(xs / 4)
                gap = hash01(cell.astype(int) + seed, (a > 55).astype(int), 3) < np.interp(s, [0.3, 0.6], [0.0, 0.45])
                m = on & ~gap & (s < 0.68)
                # the rump: square spots of 2 x 2 texels on a 3-texel grid, nearly half the cells
                gx, gy, gz = x // 3, y // 3, z // 3
                inner = ((x % 3) < 2) & ((y % 3) < 2) & ((z % 3) < 2)
                spot = inner & (hash01(gx + seed, gy, gz + 1) < (0.45 if not baby else 0.35)) & (a < 120)
                m |= spot & (s >= 0.62)
            elif name == "tail end":                                    # the last two voxels of the tail white, no tip box
                lo, hi = geo.box["tail end"]
                m = P[..., 0] > hi[0] - 2.0
        return m

    def fn(ctx):
        P, n = ctx["P"], ctx["n"]
        hw = P.shape[:2]
        rgb = col(hw, BLACK)
        # a faint brown cast low on the flanks and legs, as real skunks fade to rusty black
        if ctx["name"] in ("body", "abdomen", "back", "abdomen cap", "body cap") or "leg" in ctx["name"] or "feet" in ctx["name"]:
            rgb = mix(rgb, (52, 44, 40), 0.4 * smoothstep(0.6, 0.0, (P[..., 1]) / 6.0))
        w = white_mask(ctx)
        # black fur mottled like the raccoon's coat (checklist 4): rusty and deep single texels through the black
        x, y, z = lattice(P)
        h = hash01(x + 2 * seed, y + 5, z + 3)
        rgb[h < 0.1] = mix(rgb[h < 0.1], (60, 53, 51), {"spotted": 0.38, "broad": 0.3}.get(variant, 0.5) if not baby else 0.15)   # kits: softer fur
        rgb[h > 0.9] = mix(rgb[h > 0.9], (28, 26, 30), {"spotted": 0.38, "broad": 0.3}.get(variant, 0.5) if not baby else 0.15)
        rgb[w] = WHITE
        if not baby:    # the adults' stripe edges (on a kit's small atlas it is noise)
            e = ring(w)
            rgb[e] = mix(rgb[e], WHITE, 0.22)
        lowwhite = w & (n[1] < 0.3)
        rgb[lowwhite] = mix(rgb[lowwhite], (196, 190, 178), 0.35)
        blk = ~w
        rgb[blk] = rgb[blk] * (1 + (0.16 if not baby else 0.1) * strands(P, seed + 1)[blk])[..., None]   # black fur needs its own visible strands
        rgb = shade(rgb, n, P, seed, 0.08 if not baby else 0.06)
        name = ctx["name"]
        if name == "nose":
            rgb = col(hw, (30, 28, 30))
            if n[1] > 0.3:
                rgb[:] = (54, 50, 52)
        if name.endswith("front feet") and n[0] < -0.5:                 # long digging claws
            rgb[geo.frac(P, name, 1) < 0.4] = (150, 146, 136)
        if name.endswith("ear") and n[0] < -0.5:
            rgb[:] = (28, 26, 28)
        rgb = ledge(ctx, geo, volume(ctx, geo, rgb))
        return eye(ctx, geo, rgb, at=(0.32, 0.6), dark=(12, 11, 14), glint=(96, 96, 104))   # a black eye in black fur: only a dull catch-light

    return fn


# ---------------------------------------------------------------- opossum skin

def opossum_painter(geo, baby=False):
    seed = 11 + (20 if baby else 0)
    GREY_TIP = (64, 60, 60)
    UNDER = (214, 210, 200)
    FACE = (232, 228, 216)
    LEG = (40, 36, 38)
    TAIL = (206, 178, 170)
    PINK = (214, 150, 158)

    def fur(ctx, dark_share, guard_share=0.1):
        """Grizzle: a light grey coat (white underfur, white guard hairs) flecked with black hair tips, each fleck a short vertical
        strand of two texels; stepped light/dark texels between, as vanilla paints fur. guard_share: the share of white guard-hair
        texels (more along the back's midline, review 5)."""
        P = ctx["P"]
        x, y, z = lattice(P)
        base = mix((112, 109, 105), (200, 196, 186), np.clip(1 - dark_share, 0, 1) ** 0.8)
        g = strands(P, seed)
        base = base * (1 + 0.05 * g)[..., None]
        fleck = hash01(x + seed, y // 2, z) < dark_share * 0.45
        base[fleck] = mix(base[fleck], GREY_TIP, 0.48 if not baby else 0.3)
        guard = hash01(x, y // 2 + seed, z + 5) > 1 - np.asarray(guard_share)
        base[guard] = mix(base[guard], (236, 234, 228), 0.45)
        return base

    def fn(ctx):
        P, n, name = ctx["P"], ctx["n"], HEAD_OF.get(ctx["name"], ctx["name"])
        hw = P.shape[:2]
        s = geo.s(P)
        if name in ("body", "abdomen", "neck", "body cap", "abdomen cap"):
            a = geo.angle(P, CAP_OF.get(name, name))
            # darkest over the shoulders and down the forelegs, greyer on the back, pale under; the neck pales into the face
            dark = np.interp(a, [0, 60, 110, 180], [0.72, 0.62, 0.36, 0.12]) + 0.12 * np.exp(-((s - 0.38) / 0.12) ** 2)
            if baby:
                dark = dark * 0.85
            # lighter guard hairs along the back's midline (review 5: paint the volume)
            rgb = fur(ctx, dark, np.interp(a, [0, 25, 50], [0.3, 0.2, 0.1]))
            if name == "neck":
                rgb = mix(rgb, FACE, smoothstep(0.42, 0.2, s) * 0.7)
            rgb = shade(rgb, n, P, seed, 0.03, under=0.86, jitter=3)
        elif name in ("head", "mouth", "jaw"):
            rgb = col(hw, FACE)
            if name == "head":
                fx, fy = geo.frac(P, "head", 0), geo.frac(P, "head", 1)
                dz = np.abs(P[..., 2] - geo.cz)
                if n[1] > 0.3:            # the grey crown stripe from between the ears onto the brow
                    m = (dz < 0.75) & (fx > 0.25)
                    rgb[m] = mix(rgb[m], (126, 122, 118), np.clip((fx[m] - 0.25) * 2.2, 0.3, 0.85))
                if ctx["face"] in ("north", "south"):   # the dusky smudge round the eye, and the grey back of the cheek
                    lo, hi = geo.box["head"]
                    ex, ey = lo[0] + 0.33 * (hi[0] - lo[0]), lo[1] + 0.64 * (hi[1] - lo[1])
                    d = np.hypot(P[..., 0] - ex, (P[..., 1] - ey) * 1.3)
                    rgb = mix(rgb, (150, 144, 138), smoothstep(1.1, 0.5, d) * 0.7)
                    rgb = mix(rgb, (186, 182, 174), smoothstep(0.65, 1.0, fx) * smoothstep(0.4, 0.9, fy) * 0.6)
                if ctx["face"] != "west":     # the white face breaks into the grey of the neck at the back of the head
                    back = (fx > 0.84) & ((lattice(P)[0] + lattice(P)[1]) % 2 == 0)
                    rgb[back] = mix(rgb[back], fur(ctx, 0.45)[back], 0.75)
            if name == "mouth" and n[1] < -0.3:
                rgb[:] = (200, 192, 182)
            rgb = shade(rgb, n, P, seed, 0.04, under=0.82, jitter=5)
        elif name == "nose":
            rgb = shade(col(hw, PINK), n, P, seed, 0.03)
            if n[0] < -0.5:            # nostrils
                rgb[np.abs(P[..., 2] - geo.cz) > 0.12] = (150, 96, 104)
        elif name.endswith("ear"):
            fy = geo.frac(P, name, 1)
            rgb = col(hw, (30, 28, 30))
            rgb[fy > 0.78] = (206, 186, 182)                      # the pale rim on the tip
            rgb = shade(rgb, n, P, seed, 0.04)
        elif "leg" in name or "feet" in name:
            rgb = col(hw, LEG)
            if "leg" in name:          # grizzled fur runs down onto the upper leg
                fy = geo.frac(P, name, 1)
                g = fur(ctx, 0.62)
                rgb = mix(rgb, g, smoothstep(0.2, 1.0, fy) * 0.9)          # the black fades up into the grey over several texels
            if "feet" in name:        # pink-white toes at the front of each foot
                fx = geo.frac(P, name, 0)
                toes = (fx < 0.22) & ((n[1] > 0.3) | (n[0] < -0.5))
                rgb[toes] = (204, 170, 166)
            rgb = shade(rgb, n, P, seed, 0.07)
        else:                          # tail, tail end, tail tip: a furred black base, then bare pink-grey scaly skin
            dist = P[..., 0] - geo.box["tail"][0][0]
            L = geo.box["tail tip"][1][0] - geo.box["tail"][0][0]
            u = dist / L
            rgb = mix((40, 36, 38), TAIL, smoothstep(0.28, 0.42, u))
            x, y, z = lattice(P)
            rings = ((x % 2) == 0)                                  # scale rings across the tail
            rgb[rings] *= 0.93
            if name == "tail":
                rgb = mix(rgb, fur(ctx, 0.75), smoothstep(0.16, 0.0, u) * 0.8)
            rgb = shade(rgb, n, P, seed, 0.03, jitter=5)
        rgb = ledge(ctx, geo, volume(ctx, geo, rgb))
        return eye(ctx, geo, rgb, at=(0.33, 0.64), dark=(16, 14, 16), glint=(120, 118, 122)) if ctx["name"] == "head" else rgb

    return fn


# ---------------------------------------------------------------- shapes and skins

def make_skin(shape, painter_of, out):
    sys.path.insert(0, str(HERE.parent))
    from texlib import save
    geo = Geo(shape)
    raw = PT.paint(shape, (shape["textureWidth"] * PT.PPU, shape["textureHeight"] * PT.PPU), painter_of(geo))
    img = PT.bleed(raw)
    gut = (raw[..., 3] == 0) & (img[..., 3] > 0)          # the bled gutter: a little jitter, so it is not a run of copies
    yy, xx = np.nonzero(gut)
    img[yy, xx, :3] = np.clip(img[yy, xx, :3] + ((hash01(xx, yy, 5) - 0.5) * 8)[:, None], 0, 255)
    save(img, out)


def shapes_and_skins():
    tex = WC / "textures" / "entity" / "animal"
    out = {}
    for kind in ("skunk", "opossum"):
        for age in ("adult", "baby"):
            s = SH.build(kind, age == "baby")
            PT.relayout(s)
            s["textures"] = {"skin": f"{D}:entity/animal/{kind}/" + ("striped-adult1" if kind == "skunk" and age == "adult" else
                                                                     "striped-baby" if kind == "skunk" else age)}
            save_shape(s, WC / "shapes" / "entity" / "animal" / kind / f"{age}.json")
            out[(kind, age)] = s
            baby = age == "baby"
            if kind == "skunk":
                # the western spotted skunk has its own shape (batch 9: no tail tip box, its white tip painted on the tail end)
                sp = SH.build(kind, baby, spotted=True)
                PT.relayout(sp)
                sp["textures"] = {"skin": f"{D}:entity/animal/skunk/spotted-{age}"}
                save_shape(sp, WC / "shapes" / "entity" / "animal" / kind / f"spotted-{age}.json")
                out[(kind, "spotted-" + age)] = sp
                if baby:
                    make_skin(s, lambda g: skunk_painter(g, "narrow", True), tex / "skunk" / "striped-baby.png")
                    make_skin(sp, lambda g: skunk_painter(g, "spotted", True), tex / "skunk" / "spotted-baby.png")
                else:
                    make_skin(s, lambda g: skunk_painter(g, "narrow"), tex / "skunk" / "striped-adult1.png")
                    make_skin(s, lambda g: skunk_painter(g, "broad"), tex / "skunk" / "striped-adult2.png")
                    make_skin(sp, lambda g: skunk_painter(g, "spotted"), tex / "skunk" / "spotted-adult.png")
            else:
                make_skin(s, lambda g: opossum_painter(g, baby), tex / "opossum" / f"{age}.png")
    return out


# ---------------------------------------------------------------- entities

def raccoon(age):
    e = game_paths(vanilla_entity("raccoon-" + age))
    e["server"].pop("spawnconditions", None)
    e["server"].pop("spawnconditionsByType", None)
    for side in ("client", "server"):
        e[side]["behaviors"] = [b for b in e[side]["behaviors"] if b["code"] not in ("ropetieable", "mouthinventory", "collectitems")]
    ts = tasks(e)
    ts[:] = [t for t in ts if t["code"] not in ("followleadholder", "useinventory")]
    return e


def night_sleep(predators):
    """Asleep in the den by day (nocturnal); vanilla's idle with day frames, woken by anything coming close."""
    return {"code": "idle", "priority": 1.38, "priorityForCancel": 1.38, "minduration": 200000, "maxduration": 800000,
            "mincooldown": 10000, "maxcooldown": 30000, "animation": "Sleep",
            "whenNotInEmotionState": "aggressiveondamage",
            "duringDayTimeFrames": [{"fromHour": 7, "toHour": 19}],
            "stopOnNearbyEntityCodes": predators, "stopRange": 6, "stopOnHurt": True}


def spawn(kind):
    """Placeholder climate and heights (Wildlife.Own sets the real ones); runtime spawns only in the dark (TimeOfDaySunLight <= 7)."""
    if kind == "skunk":
        comp = [f"{D}:skunk-{{type}}-adult-female", f"{D}:skunk-{{type}}-baby-male", f"{D}:skunk-{{type}}-baby-female"]
        tries, chance, grp = 0.05, 0.0006, (1, 1)
        clim = {"minTemp": -6, "maxTemp": 26, "minRain": 0.1, "maxRain": 1.0, "maxForest": 0.85, "minY": 0.95, "maxY": 2}
    else:
        comp = [f"{D}:opossum-adult-female", f"{D}:opossum-baby-male", f"{D}:opossum-baby-female"]
        tries, chance, grp = 0.05, 0.0006, (1, 1)
        clim = {"minTemp": 4, "maxTemp": 24, "minRain": 0.3, "maxRain": 1.0, "maxForest": 0.9, "minY": 0.95, "maxY": 1.3}
    block = ["game:air", "game:tallgrass-*", "game:snowlayer-1"]
    wg = {"TriesPerChunk": {"avg": tries, "var": 0}, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]},
          "insideBlockCodes": block, "companions": comp, **clim}
    rt = {"group": "neutral", "chance": chance, "maxQuantity": 3, "maxQuantityByGroup": {"code": f"{D}:{kind}-*", "maxQuantity": 6},
          "MinDistanceToPlayer": 18, "tryOnlySurface": True, "maxLightLevel": 7, "lightLevelType": "TimeOfDaySunLight",
          "groupSize": {"dist": "verynarrowgaussian", "avg": 1, "var": 0}, "insideBlockCodes": block, "companions": comp, **clim}
    return {"worldgen": wg, "runtime": rt}


def common(e, kind, age):
    e["code"] = kind
    e["tags"] = ["animal", "huntable", age, "habitat-land"]
    vg = [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    if kind == "skunk":
        vg.insert(0, {"code": "type", "states": SKUNK_TYPES})
    e["variantgroups"] = vg
    grp = "creaturegroup-" + kind
    e["attributes"]["handbook"] = {"groupcode": grp, "trappableGroupCode": f"{grp}-{{age}}"}
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.5 if age == "adult" else 0.7, "trapDestroyChance": 0.02}}
    e["attributes"]["creatureDiet"] = {
        "foodCategories": ["Fruit", "Protein"] if kind == "opossum" else ["Protein", "Fruit"],
        "weightedFoodTags": [{"weight": 1, "code": "egg"}, {"weight": 0.9, "code": "fruit"}, {"weight": 0.8, "code": "sweetBerryBush"},
                             {"weight": 0.6, "code": "lootableSweet"}, {"weight": 0.3, "code": "meat"}]}
    c = e["client"]
    c.pop("shape", None)
    c.pop("texture", None)
    if kind == "skunk":
        # by type only (Rig notes: a *ByType key silently overrides the plain one, so there is no plain shape)
        c["shapeByType"] = {"*-spotted-*": {"base": f"{D}:entity/animal/skunk/spotted-{age}"},
                            "*": {"base": f"{D}:entity/animal/skunk/{age}"}}
    else:
        c["shape"] = {"base": f"{D}:entity/animal/{kind}/{age}"}
    if kind == "skunk":
        if age == "adult":
            c["texturesByType"] = {
                "*-striped-*": {"skin": {"base": f"{D}:entity/animal/skunk/striped-adult1",
                                         "alternates": [{"base": f"{D}:entity/animal/skunk/striped-adult2"}]}},
                "*-spotted-*": {"skin": {"base": f"{D}:entity/animal/skunk/spotted-adult"}}}
        else:
            c["texturesByType"] = {"*": {"skin": {"base": f"{D}:entity/animal/skunk/{{type}}-baby"}}}
        # the western spotted skunk is about two thirds of the striped skunk's length (35-45 cm against 57-80)
        c.pop("size", None)
        c["sizeByType"] = {"*-spotted-*": round(SH.size("skunk", age == "baby") * 0.66, 4), "*": SH.size("skunk", age == "baby")}
    else:
        c["textures"] = {"skin": {"base": f"{D}:entity/animal/opossum/{age}"}}
        c["size"] = SH.size("opossum", age == "baby")
    anims = [a for a in c["animations"] if a["code"] != "walk"]
    anims.append({"code": "walk", "animation": "walk", "weight": 5})
    if kind == "skunk":
        anims += [{"code": "warnwalk", "animation": "warnwalk", "weight": 6, "blendMode": "Average"},
                  {"code": "spray", "animation": "spray", "weight": 10, "blendMode": "Average"},
                  {"code": "handstand", "animation": "handstand", "weight": 10, "blendMode": "Average"}]
    else:
        anims += [{"code": "playdead", "animation": "playdead", "weight": 10, "blendMode": "Average", "easeInSpeed": 6},
                  {"code": "hiss", "animation": "hiss", "weight": 8, "blendMode": "AddAverage"}]
    c["animations"] = anims
    return e


def ai(e, kind, age):
    adult = age == "adult"
    ts = tasks(e)
    keep = {t["code"]: t for t in ts}
    out = []
    if kind == "skunk":
        if adult:
            # warning, then the spray: the stamp and the U-turn with the tail up, a hiss; a light poison hit at close range
            out.append({"code": "meleeattack", "entityCodes": PREDATORS, "priority": 3, "damage": 1.5, "damageType": "Poison",
                        "slot": 1, "mincooldown": 3000, "maxcooldown": 4500, "attackDurationMs": 1500, "damagePlayerAtMs": 1000,
                        "animation": "Spray", "animationByType": {"*-spotted-*": "Handstand", "*": "Spray"}, "animationSpeed": 1,
                        "sound": "game:effect/extinguish1", "whenInEmotionState": "aggressiveondamage"})
            out.append({"code": "seekentity", "entityCodes": PREDATORS, "priority": 2.5, "movespeed": 0.012, "seekingRange": 5,
                        "animation": "warnwalk", "animationSpeed": 1.5, "whenInEmotionState": "aggressiveondamage"})
        # a skunk does not bolt: it walks off with the plume straight up (the warning every predator knows)
        out.append({"code": "fleeentity", "entityCodes": PREDATORS, "priority": 2, "movespeed": 0.011, "animationSpeed": 1.6,
                    "seekingRange": 7, "fleeDurationMs": 6000, "animation": "warnwalk"})
    else:
        if adult:
            out.append({"code": "meleeattack", "entityCodes": PREDATORS, "priority": 3, "damage": 2, "slot": 1, "mincooldown": 1800,
                        "maxcooldown": 2600, "attackDurationMs": 1300, "damagePlayerAtMs": 700, "animation": "Hiss", "animationSpeed": 1.2,
                        "sound": "game:creature/raccoon/aggro", "whenInEmotionState": "aggressiveondamage"})
        # playing possum: when hurt it drops on its side, mouth agape, and lies still for half a minute, then slips away
        out.append({"code": "idle", "priority": 2.6, "priorityForCancel": 4, "minduration": 18000, "maxduration": 40000,
                    "mincooldown": 45000, "maxcooldown": 90000, "animation": "Playdead", "animationSpeed": 1,
                    "whenInEmotionState": "fleeondamage"})
        out.append({"code": "fleeentity", "entityCodes": PREDATORS, "priority": 2, "movespeed": 0.022, "animationSpeed": 2.2,
                    "seekingRange": 9, "animation": "Run"})
    out.append(keep["seekfoodandeat"])
    out.append(keep["getoutofwater"])
    mother = f"{kind}-{{type}}-adult-female" if kind == "skunk" else f"{kind}-adult-female"
    if not adult:   # kits and joeys keep to their mother (a joey rides her back; here it trots at her heels)
        out.append({"code": "stayclosetoentity", "priority": 1.4, "entityCode": mother, "movespeed": 0.02, "animationSpeed": 2.5,
                    "maxDistance": 3, "searchRange": 25, "animation": "Run"})
    out.append(night_sleep(PREDATORS))
    for t in ts:
        if t["code"] in ("idle", "wander", "lookaround"):
            out.append(t)
    for t in out:
        if t["code"] == "idle" and "stopOnNearbyEntityCodes" in t and t.get("animation") != "Sleep":
            t["stopOnNearbyEntityCodes"] = ["player"]
        if t["code"] == "wander":
            t["movespeed"] = 0.007 if kind == "skunk" else 0.008
        if t["code"] in MOVING:     # an id, so the rig can `/entity cmd ... stoptask <id>` (stops the walk) before `rmbh taskai`
            t["id"] = t["code"]
    ts[:] = out
    if not any(b["code"] == "emotionstates" for b in e["server"]["behaviors"]):
        i = next(i for i, b in enumerate(e["server"]["behaviors"]) if b["code"] == "taskai")
        e["server"]["behaviors"].insert(i, {"code": "emotionstates", "states": [
            {"code": "aggressiveondamage", "duration": 5, "chance": 0, "slot": 0, "priority": 2, "accumType": "noaccum"},
            {"code": "fleeondamage", "duration": 10, "chance": 1, "slot": 0, "priority": 1, "accumType": "max"}]})
    em = find_behavior(e, "server", "emotionstates")
    st = {s["code"]: s for s in em["states"]}
    if kind == "skunk":
        st["aggressiveondamage"].update(duration=6, chance=0.85 if adult else 0.0)
        st["fleeondamage"].update(duration=12, chance=1)
    else:
        st["aggressiveondamage"].update(duration=4, chance=0.3 if adult else 0.0)
        st["fleeondamage"].update(duration=50, chance=1)
    if not adult:
        em["states"] = [s for s in em["states"] if s["code"] != "aggressiveondamage"]


def adult(kind):
    e = common(raccoon("adult"), kind, "adult")
    sk = kind == "skunk"
    e["weight"] = 2.5 if sk else 3.0
    e["weightByType"] = {"*-spotted-*": 0.7, "*": 2.5} if sk else None
    if e["weightByType"] is None:
        e.pop("weightByType")
    else:
        e.pop("weight")
    e["hitboxSize"] = {"x": 0.55, "y": 0.35} if sk else {"x": 0.6, "y": 0.38}
    e["deadHitboxSize"] = {"x": 0.55, "y": 0.25} if sk else {"x": 0.6, "y": 0.28}
    e["eyeHeight"] = 0.22 if sk else 0.24
    if sk:
        e["hitboxSizeByType"] = {"*-spotted-*": {"x": 0.38, "y": 0.24}, "*": e.pop("hitboxSize")}
    hp = 4 if sk else 5
    find_behavior(e, "server", "health").update({"currenthealth": hp, "maxhealth": hp})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-small"
    find_behavior(e, "server", "harvestable")["drops"] = [
        {"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": 1.5 if sk else 2, "var": 0.5}},
        {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 1, "var": 0}},
        {"type": "item", "code": "game:fat", "quantity": {"avg": 0.25 if sk else 0.4, "var": 0}}]
    mid = "{type}-" if sk else ""
    e["server"]["behaviors"].insert(5, {
        "code": "multiply", "enabledByType": {"*-female": True, "*": False},
        "spawnEntityCodes": [{"code": f"{D}:{kind}-{mid}baby-male"}, {"code": f"{D}:{kind}-{mid}baby-female"}],
        "requiresNearbyEntityCode": f"{D}:{kind}-{mid}adult-male", "requiresNearbyEntityRange": 14,
        "spawnQuantityMin": 2, "spawnQuantityMax": 4, "eatAnyway": True, "pregnancyDays": 9 if sk else 4,
        "multiplyCooldownDaysMin": 30, "multiplyCooldownDaysMax": 60, "portionsEatenForMultiply": 3,
        "growthCapEntityCodes": [f"{D}:{kind}-{mid}{k}" for k in ("adult-male", "adult-female", "baby-male", "baby-female")],
        "growthCapQuantity": 6})
    e["client"]["behaviors"].insert(4, {"code": "multiply", "enabledByType": {"*-female": True, "*": False}})
    ai(e, kind, "adult")
    e["server"]["spawnconditionsByType"] = ({"*-striped-adult-male": spawn(kind), "*-spotted-adult-male": spawn(kind), "*": None} if sk
                                            else {"*-adult-male": spawn(kind), "*": None})
    sounds(e, kind, "adult")
    return e


def baby(kind):
    e = common(raccoon("baby"), kind, "baby")
    sk = kind == "skunk"
    e["weight"] = 0.5
    e["hitboxSize"] = {"x": 0.3, "y": 0.2}
    e["deadHitboxSize"] = {"x": 0.3, "y": 0.15}
    e["eyeHeight"] = 0.14
    find_behavior(e, "server", "health").update({"currenthealth": 1.5, "maxhealth": 1.5})
    find_behavior(e, "server", "harvestable")["drops"] = [{"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": 0.4, "var": 0.2}}]
    dd = [b for b in e["server"]["behaviors"] if b["code"] == "deaddecay"]
    if dd:
        dd[0]["decayedBlock"] = "game:carcass-tiny"
    mid = "{type}-" if sk else ""
    find_behavior(e, "server", "grow").update({"hoursToGrow": 1100 if sk else 1500, "adultEntityCodes": [f"{D}:{kind}-{mid}adult-{{gender}}"]})
    ai(e, kind, "baby")
    sounds(e, kind, "baby")
    return e


def sounds(e, kind, age):
    pup = "pup-" if age == "baby" else ""
    hi = 1.25 if kind == "skunk" else 0.85
    e["sounds"] = {"hurt": f"game:creature/raccoon/{pup}hurt", "death": f"game:creature/raccoon/{pup}death",
                   "idle": {"path": f"game:creature/raccoon/{pup}idle", "pitch": {"avg": hi, "var": 0.15}}}
    e["idleSoundChance"] = 0.004


def items():
    gui = lambda sc: {"rotate": True, "translation": {"x": 1, "y": 0, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},  # noqa: E731
                      "origin": {"x": 0.5, "y": 0.2, "z": 0.5}, "scale": sc}
    hand = lambda sc: {"translation": {"x": -1.3, "y": -0.8, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156}, "scale": sc}  # noqa: E731
    states, shp, tex = [], {}, {}
    for typ in SKUNK_TYPES:
        for age in ("adult", "baby"):
            for g in ("male", "female"):
                code = f"skunk-{typ}-{age}-{g}"
                states.append(code)
                shp[f"creature-{code}"] = {"base": f"{D}:entity/animal/skunk/{age}"}
                tex[f"creature-{code}"] = f"{D}:entity/animal/skunk/" + (f"{typ}-baby" if age == "baby" else
                                                                         "striped-adult1" if typ == "striped" else "spotted-adult")
    write_creature_item("skunk", states, shp, tex, {"creature-skunk-*": gui(2.6)}, {"creature-skunk-*": hand(1.0)})
    states, shp, tex = [], {}, {}
    for age in ("adult", "baby"):
        for g in ("male", "female"):
            code = f"opossum-{age}-{g}"
            states.append(code)
            shp[f"creature-{code}"] = {"base": f"{D}:entity/animal/opossum/{age}"}
            tex[f"creature-{code}"] = f"{D}:entity/animal/opossum/{age}"
    write_creature_item("opossum", states, shp, tex, {"creature-opossum-*": gui(2.3)}, {"creature-opossum-*": hand(0.9)})


def lang():
    k = {}
    names = {("skunk", "striped"): "Striped skunk", ("skunk", "spotted"): "Western spotted skunk", ("opossum", None): "Virginia opossum"}
    for (kind, typ), nm in names.items():
        for age in ("adult", "baby"):
            an = nm if age == "adult" else nm + (" kit" if kind == "skunk" else " joey")
            for g in ("male", "female"):
                code = f"{kind}-{typ}-{age}-{g}" if typ else f"{kind}-{age}-{g}"
                k[f"item-creature-{code}"] = f"{an} ({g})"
                k[f"item-dead-creature-{code}"] = f"Dead {an[0].lower() + an[1:]} ({g})"
                k[f"deathmsg-{code.replace('-', '')}-1"] = "Player {0} got too close to " + ("a skunk." if kind == "skunk" else "an opossum.")
    k["itemdesc-creature-skunk-*"] = "A night forager in black and white. Given room, it stamps, raises its tail and walks away; cornered, it sprays."
    k["itemdesc-creature-opossum-*"] = "North America's only marsupial, brought to California in 1910 and here to stay. Hurt or cornered, it plays dead."
    for kind, gname, young in (("skunk", "Skunk", "Skunk kit"), ("opossum", "Opossum", "Opossum joey")):
        for key, val in ((f"creaturegroup-{kind}", gname), (f"creaturegroup-{kind}-adult", "Adult " + gname.lower()),
                         (f"creaturegroup-{kind}-baby", young)):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{kind}-*"] = "a " + gname.lower() if kind == "skunk" else "an opossum"
    update_lang(k, part="skunkopossum")


def prey_patch():
    """Vanilla's wolves and foxes take the opossum wherever they take hares ("hare-*", path-only codes, as
    patches/lagomorph-prey.json); skunks stay off every prey list, and bears are left alone (coordinator, 2026-12-15)."""
    import vsjson
    from make_lagomorphs_lib import VANILLA
    out = []
    for fname in ("fox-adult", "fox-baby", "wolf-adult"):
        data = vsjson.load(str(VANILLA / "entities" / "animal" / "mammal" / (fname + ".json")))

        def scan(o, path):
            if isinstance(o, list):
                if "hare-*" in o and all(isinstance(x, str) for x in o):
                    out.append({"file": f"game:entities/animal/mammal/{fname}.json", "op": "add", "path": path + "/-",
                                "value": "opossum-*", "side": "Server"})
                for i, x in enumerate(o):
                    scan(x, f"{path}/{i}")
            elif isinstance(o, dict):
                for k, v in o.items():
                    scan(v, f"{path}/{k}")
        scan(data, "")
    return out


if __name__ == "__main__":
    shapes_and_skins()
    for kind in ("skunk", "opossum"):
        dump(adult(kind), WC / "entities" / "animal" / f"{kind}-adult.json")
        dump(baby(kind), WC / "entities" / "animal" / f"{kind}-baby.json")
    items()
    lang()
    dump(prey_patch(), WC / "patches" / "opossum-prey.json")
    print("skunk and opossum done; run tools/assets/merge_lang.py")
