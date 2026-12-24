"""Pinnipeds (harbor seal, California sea lion, Steller sea lion, northern elephant seal): shapes, animations and textures.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped.py          # writes shapes and textures
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped_entity.py   # writes the entity, creature items patch, lang
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped_preview.py  # offline previews (scratchpad)

Vanilla has no marine mammal, so the rig is built here as vanilla-format entity shapes (cuboids with a parent hierarchy,
UVs in voxel units, a PNG at 2 texels per voxel like vanilla's bear, keyframed animations). Two body plans:

  phocid   (true seals: harbor seal, elephant seal): torpedo body, no ear flaps, short fore flippers held against the sides,
           hind flippers that trail backward and cannot turn forward, humping along on the belly ashore.
  otariid  (sea lions): long neck, small ear flaps, long fore flippers that lift the chest upright and walk, hind flippers
           that turn forward and out under the hips ashore.

Five shapes share the hierarchy (names are the contract with the entity JSON and with the animations):
    seal, sealmale (elephant seal bull: trunk nose and a thick neck), sealion, sealionmale (thick neck and a forehead crest).
    (the elephant seal's cow and pups use `seal`, a harbor seal's both sexes use `seal`.)

Shape space (as vanilla's fox, hare and wolf): the animal faces -X, +Y is up, left is +Z, 16 units to the block, the model
stands on y = 0 with its centre over x = 8, z = 8. `size` in the entity's client block scales it to the real animal.

Hierarchy: belly > chest > neck > head > (muzzle > noseTip, jaw, eyeL, eyeR, earL, earR, crest, trunk); chest > foreL, foreR;
belly > hip > hindL, hindR (> hindTipL, hindTipR), tail. Caps (a thinner box on a segment's back) round the cross section.

Textures are painted from 3D: every texel of every face is turned into its point on the model, and the colour is a
function of that point (countershading from the height on the body, spots in 3D so they run across the cuboid seams, fur grain
along the body, a per-texel jitter so almost every pixel has its own colour as vanilla's hand-painted fur does).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402

SHAPES_DIR = CONTENT / "shapes" / "entity" / "pinniped"
TEX_DIR = CONTENT / "textures" / "entity" / "pinniped"
TEX_PREFIX = f"{CONTENT_DOMAIN}:entity/pinniped"
PPV = 2  # texels per voxel, as vanilla's animals
TAU = 2 * math.pi
FACES = ("north", "east", "south", "west", "up", "down")

# ---------------------------------------------------------------- geometry

FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}  # BL, BR, TR, TL seen from outside (the game's cube tessellation); uv [u1,v1,u2,v2]: BL=(u1,v2) BR=(u2,v2) TR=(u2,v1)
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


class El:
    """One cuboid in absolute rest-pose coordinates (nose at x = 0, standing on y = 0, centred on z = 0)."""

    def __init__(self, name, parent, box, origin=None, part="body", faces=FACES):
        self.name, self.parent, self.part = name, parent, part
        self.box = [float(v) for v in box]  # x0 x1 y0 y1 z0 z1
        for a, b in ((0, 1), (2, 3), (4, 5)):
            assert self.box[b] > self.box[a], (name, box)
        self.origin = tuple(origin) if origin else ((box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2)
        self.faces = faces
        self.rot = (0.0, 0.0, 0.0)
        self.animated = False
        self.uv = {}

    @property
    def size(self):
        b = self.box
        return (b[1] - b[0], b[3] - b[2], b[5] - b[4])



# the sea lion cow's neck and head, fitted to the side photo overlay (pinnipeds-r2.md, r2-5; californiasealion-cow-trueside-3):
# the neck 4.8 long (was 3.6) and deeper, the head 1.25x (was about two thirds of the photo's), the snout moved forward with it
HD, MZ, MZ1, EYE = (4.2, 8.6, 1.9, 2.0, 2.1), (2.0, 3.4, 1.2, 1.7), (3.2, 4.5, -1.4, 1.0, 1.6), (1.0, 0.9)
# r2-6 (coordinator on run 21673: the neck a vertical chimney): three segments of 3.6, each narrower than the one below (0.85 and
# 0.7 of the root's section: steps under a texel a side), the upper two bending forward so the back line slopes as in the photo
# and the head is carried in front; the chest 2.2 longer in front (the photo's breast bulges forward under the throat). Fitted
# by overlay on californiasealion-cow-trueside-2 (pinnipeds-r2.md, r2-6): the photo's neck 0.62 of the chest's depth at the
# root and 0.38 under the head; ours 0.75 and 0.53 (the head stays at r2-5's size, the photo's)
# r2-7 (coordinator on run 50495: the three tilted segments read as an accordion, a ledge at each joint): two segments, the
# upper one texel inside the lower on every side (2.5 of 3.0) and reaching 1.8 voxels down into it, bent 8 deg at the joint
# (r2-6's two bends together), the head where r2-6 had it (the segments 5.4 long); the curve painted, not stepped
NK, NH2, NS = 3.0, 3.0, 5.4
NECK_TAPER, NECK3, NECK2ROT, HEADROT, COW_LIFT, COW_CX0 = 2.5 / 3.0, None, -8, 22, (-28, -24, 32), 8.8
NECK2_OVER = 1.8
SEAL_FRONT_K = 1.0   # the seal head tiers' fronts (west faces), against their sides

def mirror_box(b):
    return (b[0], b[1], b[2], b[3], -b[5], -b[4])


def sided(els, name, parentL, parentR, box, origin, part="body"):
    els.append(El(name + "L", parentL, box, origin, part))
    els.append(El(name + "R", parentR, mirror_box(box), (origin[0], origin[1], -origin[2]), part))


def interp(pts, x):
    xs = [p[0] for p in pts]
    return [float(np.interp(x, xs, [p[k] for p in pts])) for k in range(1, len(pts[0]))]


def lathe(E, name, segs, pts, part="body", step=1.25, dx=0.0):
    """A smooth spindle from slices: segs = [(parent, x0, x1)], pts = [(x, ybottom, ytop, halfwidth)] control points.
    Every slice is three boxes (a narrow belly tier, the full-width middle, a narrow back ridge), so the cross section is round."""
    for parent, x0, x1 in segs:
        n = max(1, int(round((x1 - x0) / step)))
        for i in range(n):
            xa = x0 + (x1 - x0) * i / n
            xb = x0 + (x1 - x0) * (i + 1) / n
            yb, yt, hw = interp(pts, (xa + xb) / 2 - dx)
            h = yt - yb
            k = f"{name}{len(E)}"
            E.append(El(k + "a", parent, (xa, xb, yb, yb + h * 0.30, -hw * 0.76, hw * 0.76), part=part))
            E.append(El(k + "b", parent, (xa, xb, yb + h * 0.30, yb + h * 0.80, -hw, hw), part=part))
            E.append(El(k + "c", parent, (xa, xb, yb + h * 0.80, yt, -hw * 0.60, hw * 0.60), part="cap"))


def tiers(E, name, parent, x0, x1, yb, yt, hw, rotz=0.0, part="body"):
    """One torso section as three long boxes (a narrow belly tier, the full-width middle, a narrow back tier) that share one pivot, so
    the section's cross section is round without a ridge across the back."""
    h = yt - yb
    org = ((x0 + x1) / 2, (yb + yt) / 2, 0.0)
    for k, (a, b, w, pt) in enumerate(((0.0, 0.34, 0.80, part), (0.28, 0.80, 1.0, part), (0.72, 1.0, 0.64, "cap"))):
        e = El(f"{name}{'abc'[k]}", parent, (x0, x1, yb + h * a, yb + h * b, -hw * w, hw * w), org, pt)
        e.rot = (0, 0, rotz)
        E.append(e)


def pivot(E, name, parent, box, origin):
    E.append(El(name, parent, box, origin, faces=()))


def flipper(E, name, side, parent, chain, rot=(0, 0, 0), part="flipper"):
    """chain = [(name, box (left side), origin)]; each is a child of the previous; the first gets the rest rotation."""
    prev = parent
    for i, (nm, box, org) in enumerate(chain):
        b = box if side > 0 else mirror_box(box)
        o = org if side > 0 else (org[0], org[1], -org[2])
        e = El(nm + ("L" if side > 0 else "R"), prev, b, o, part)
        if i == 0:
            e.rot = (rot[0], rot[1] * side, rot[2])
        prev = e.name
        E.append(e)


def fan(E, side, parent, x0, x1, zc, y0, y1, w, spread, part="hindflipper", tag="hindFan"):
    """A fan of three lobes (centre and two splayed) hanging off a hind flipper, with a web between them."""
    sfx = "L" if side > 0 else "R"
    zc = zc * side
    for nm, ang, ww in (("A", 0, w), ("B", spread, w * 0.9), ("C", -spread, w * 0.9)):
        b = (x0, x1, y0, y1, zc - ww / 2, zc + ww / 2)
        e = El(f"{tag}{nm}{sfx}", parent, b, (x0, (y0 + y1) / 2, zc), part)
        e.rot = (0, ang * side, 0)
        E.append(e)


# control points (x, ybottom, ytop, halfwidth) from the neck base to the end of the rump
SEAL_PTS = [(7.0, 0.8, 6.4, 3.0), (9.0, 0.4, 7.6, 4.0), (12.0, 0.0, 8.4, 4.7), (15.0, 0.0, 8.2, 4.6), (18.0, 0.0, 7.2, 4.1),
            (21.0, 0.2, 5.8, 3.3), (23.5, 0.6, 4.4, 2.4), (25.0, 1.0, 3.4, 1.7)]
SEALMALE_PTS = [(7.0, 0.4, 7.6, 3.8), (9.0, 0.2, 9.0, 4.9), (12.0, 0.0, 9.2, 5.2), (15.0, 0.0, 8.6, 4.8), (18.0, 0.0, 7.4, 4.2),
                (21.0, 0.2, 5.8, 3.3), (23.5, 0.6, 4.4, 2.4), (25.0, 1.0, 3.4, 1.7)]
SEALION_PTS = [(10.0, 1.0, 8.0, 3.4), (12.0, 0.4, 9.2, 4.0), (14.5, 0.2, 9.8, 4.4), (17.5, 0.2, 9.2, 4.3), (20.5, 0.3, 8.0, 3.7),
               (23.5, 0.5, 6.4, 2.9), (26.0, 0.8, 4.9, 2.1), (27.5, 1.2, 4.0, 1.5)]
SEALIONMALE_PTS = [(10.0, 0.6, 9.2, 4.2), (12.0, 0.2, 10.4, 4.9), (14.5, 0.0, 10.8, 5.2), (17.5, 0.2, 9.8, 4.6), (20.5, 0.3, 8.2, 3.8),
                   (23.5, 0.5, 6.4, 2.9), (26.0, 0.8, 4.9, 2.1), (27.5, 1.2, 4.0, 1.5)]


def capped(E, names, hfrac=0.3, inset=1 / 6, xin=0.3, noend=(), habs=None):
    """r2-3 (coordinator on run 5097: the big forms read as cubes; the vanilla bear's way): each named torso block becomes a wider
    lower box and a narrower top cap (about 1/6 of the width in from each side, the top hfrac of the height) on the same parent,
    pivot and tilt, so the back reads round and each cap rides its own (tilted) segment. noend: blocks whose back (east) end sits
    inside the next segment; their end faces (and their caps') are dropped, so no seam line shows where the segments meet."""
    out = []
    for e in E:
        out.append(e)
        if e.name not in names:
            continue
        x0, x1, y0, y1, z0, z1 = e.box
        h, w = (habs if habs else (y1 - y0) * hfrac), (z1 - z0) / 2
        e.box[3] = y1 - h
        # (the cap reaches half a voxel down into its block, hidden there: with 0.15 a see-through slit showed along the flank
        # in the offline side views)
        faces = tuple(f for f in FACES if not (f == "east" and e.name in noend))
        if e.name in noend:
            e.faces = tuple(f for f in e.faces if f != "east")
        c = El(e.name + "Top", e.parent, (x0 + xin, x1 - (0 if e.name in noend else xin), y1 - h - 0.5, y1, z0 + 2 * w * inset, z1 - 2 * w * inset),
               part=e.part, faces=faces)
        c.origin, c.rot = e.origin, e.rot
        out.append(c)
    E[:] = out


def tilt(e, deg):
    """Tilt a box about its front-bottom edge (negative = the tail end down), so a block tapers toward the tail with no stair."""
    e.origin = (e.box[0], e.box[2], 0.0)
    e.rot = (0, 0, deg)
    return e


def elephant_bull():
    """r2-5 rebuild of the elephant seal bull (coordinator on trial run 27972: a row of crates, flat at 3 for two runs; side fitted
    to the photo overlay elephantseal-bull-trueside-2, a bull lying flat; pinnipeds-r2.md). A long tapering slug: four long torso
    segments (the shield falling to the head, the level chest at the high point, the middle and the hip falling to the tail) that
    meet at the same height and width at every joint, each tipped about the joint's top edge, so the back line bends instead of
    stepping; the parts this puts under the belly line sit in the sand. No caps and no flank boxes (the folds are painted). The head
    out in front, low (the chin on the ground, its top under the shield's), about 0.58 of the chest's width, a wedge (the crown
    narrower than the cheeks), the proboscis hanging over the mouth."""
    E = []
    add = lambda *a, **k: E.append(El(*a, **k))
    W, HC = 5.2, 8.8                     # the chest's half width and height (photo: 0.24 of the length at the shoulders)
    pivot(E, "belly", None, (15, 24, 0, HC, -W, W), (18.0, HC / 2, 0))
    pivot(E, "chest", "belly", (8.0, 16.0, 0, HC, -W, W), (16.0, HC / 2, 0))
    pivot(E, "neck", "chest", (2.6, 10.0, 0.5, HC - 1, -4.0, 4.0), (9.6, HC / 2, 0))
    pivot(E, "hip", "belly", (24.0, 30.0, 0.3, 6.0, -4.9, 4.9), (24.6, 3.0, 0))
    # (each block ends where the next one's top leaves its own: a corner past the joint stood above the bend as a step)
    add("torsoChest", "chest", (9.8, 16.0, 0.0, HC, -W, W), part="chest")
    # r2-6 (coordinator on run 21673: the forequarters a flat-topped crate): the hump one tier, a texel high, inset on every side
    # (review 5), its top painted as the back's continuation; the rest of the rounding is painted
    # r2-7 (coordinator on run 50626: a flat plate along the back like a lid): no hump tier now; the rounding is the paint
    # the shield: the chest's section, tipped nose-down 17 deg about its back top edge (its front top 6.6 over the head's back)
    add("collar", "neck", (2.6, 10.0, 0.0, HC, -W + 0.05, W - 0.05), (10.0, HC, 0.0), part="neck")
    E[-1].rot = (0, 0, 17)
    # the middle: the chest's section, tipped tail-down 16 deg about its front top edge (6.4 high at the hip)
    a = math.radians(16)
    add("torsoMid", "belly", (16.0, 24.7, 0.0, HC, -W + 0.03, W - 0.03), (16.0, HC, 0.0))
    E[-1].rot = (0, 0, -16)
    hx, hy = 16.0 + 8.7 * math.cos(a), HC - 8.7 * math.sin(a)
    # the hip: down to the sand at the joint, tipped 32 deg (3.4 high at the rump); a little narrower (the hips of the photos)
    add("torsoHip", "hip", (hx, hx + 5.2, -0.2, hy, -4.9, 4.9), (hx, hy, 0.0))
    E[-1].rot = (0, 0, -32)
    tx, ty = hx + 5.2 * math.cos(math.radians(32)), hy - 5.2 * math.sin(math.radians(32))
    # (the tail bends up from the hip: it reaches a voxel into the hip, or a notch opens under the joint)
    add("tailBase", "hip", (tx - 1.0, tx + 2.2, ty - 2.8, ty, -3.0, 3.0), (tx, ty, 0.0), part="tail")
    E[-1].rot = (0, 0, -12)
    # the head (photo: a big blunt head, nose on the sand, its top 1.3 under the shield's where they meet)
    pivot(E, "head", "neck", (-0.5, 5.5, 0.2, 6.0, -3.0, 3.0), (4.8, 3.0, 0))
    add("skull", "head", (0.2, 5.4, 0.2, 5.5, -3.0, 3.0), part="head")
    add("crown", "head", (0.9, 5.0, 5.0, 6.0, -2.3, 2.3), part="head")   # r2-6: the crown's step one texel (review 5)
    add("snout1", "head", (-0.7, 0.5, 0.4, 4.2, -2.4, 2.4), part="muzzle1")
    # r2-7 (coordinator on run 50626: the proboscis three stacked boxes): no muzzle box between the snout and the trunk; the
    # trunk and its tip, the tip one texel narrower a side and standing 0.4 out
    add("jaw", "head", (-1.1, 2.2, 0.0, 0.6, -1.6, 1.6), (2.2, 0.6, 0), part="jaw")
    sided(E, "eye", "head", "head", (1.0, 2.1, 3.6, 4.6, 2.92, 3.12), (1.55, 4.1, 3.02), "eye")
    add("trunk", "head", (-1.6, 0.6, 2.8, 5.4, -1.35, 1.35), (0.6, 5.4, 0), part="trunk")
    E[-1].rot = (0, 0, 6)
    add("trunkTip", "trunk", (-2.0, -0.6, 0.2, 3.2, -0.95, 0.95), part="trunk")
    for side in (1, -1):
        flipper(E, "fore", side, "chest",
                [("fore", (11.4, 13.8, 0.3, 2.0, W - 0.6, W + 0.4), (11.6, 1.6, W - 0.2)),
                 ("foreTip", (13.8, 16.0, 0.2, 1.6, W - 0.5, W + 0.3), (13.8, 1.0, W - 0.1))], rot=(0, -16, 20))
        flipper(E, "hind", side, "hip",
                [("hind", (29.6, 31.6, 0.4, 1.6, 0.05, 2.0), (29.6, 1.0, 1.0)), ("hindTip", (31.6, 33.4, 0.4, 1.3, -0.2, 2.7), (31.6, 0.85, 1.2))],
                rot=(0, -14, 0), part="hindflipper")
    # (r2-6: the length the shape is centred by: the span -2.0 .. 33.4 centred on the entity (run 21673: centred as 33 long, the
    # bull sat 0.8 block nose-ward of his position and his side shot touched the frame's edge))
    return E, 31.4


def rig(kind):
    """The element list of a shape: seal, sealmale, sealion, sealionmale. Returns (elements, length).

    Built as vanilla builds its bear and wolf: few large boxes. A deep chest block, a belly block and a hip block, each overlapping
    the one before and tilted a little tail-down so the body tapers toward the tail; a tail base; the neck; a small rounded head
    (skull, cheeks, short muzzle, nose pad, jaw, eyes, small ears on sea lions); fore flippers angled down, hind flippers fanned
    behind. The texture does the shading (darker back, lighter belly). The animated joints are invisible pivots (belly, chest,
    neck, head, hip). About 20-25 boxes with faces (in-game verdict on run 13874: many small offset slabs read as plates)."""
    E = []
    add = lambda *a, **k: E.append(El(*a, **k))
    male = kind.endswith("male")
    if kind.startswith("seal") and not kind.startswith("sealion"):
        # ---- phocid: a fat spindle, fattest at mid-body, tapering to a round head with no neck and to the hind flippers held
        #      together like a tail; short fore flippers held tight to the sides (run 47160: "grey sausage of hard-seamed boxes,
        #      paddles sticking out")
        bull = male  # elephant seal bull: long and low, a heavy chest shield, the proboscis
        if bull:
            return elephant_bull()
        # r2 pups (coordinator: pup proportions, as vanilla's wolf and fox pups differ from the adults): `sealpup` (harbor seal pup:
        # a bigger round head, big eyes, a plumper body, shorter flippers), `sealweaner` (the elephant seal weaner: a fat round
        # sausage with a small head and big dark eyes)
        pup, fat = kind in ("sealpup", "sealweaner"), kind == "sealweaner"
        # run 22434: the harbor seal stepped down in three box tiers; the hip now only about a voxel below the middle
        # run 26121: dark seam lines between the segments, where a block's end stood above the next one's top: the heights and
        # tilts now chosen so each block's end sits within about 0.2 voxel of the next one's top at both ends of the overlap
        # r2 (pinnipeds-r2.md): the elephant bull on the harbor seal's accepted plan (batches 14-19: chest tipped to a high point,
        # middle and hip falling away, ends meeting within 0.2 voxel), scaled up and front-heavy; no separate shield box (it read as a
        # frame round the neck): the shield is painted on the deep collar and chest; a larger seal head with a two-box proboscis
        # hanging over the mouth (the old one was three boxes sticking forward like a beak)
        hc, hm, hh = (9.5, 9.4, 8.0) if bull else (9.0, 9.1, 8.3) if fat else (8.4, 8.5, 7.7)     # the arch's high point on the chest's back end
        # run 30960: the side faces of the chest, middle and hip showed as step lines (different widths): chest and middle one
        # width now, the hip only a little narrower
        wc, wm, wh = (5.4, 5.37, 4.7) if bull else (5.4, 5.37, 5.0) if fat else (4.9, 4.87, 4.5) if pup else (4.5, 4.47, 4.1)   # (the middle a hair inside: coplanar sides would z-fight)
        # r2-3 (coordinator on run 5097: seams between the segments of the cow and weaner): the hip nearly the middle's width (0.05
        # in), so the middle's back end shows no strip of end face at the hip; the bull's hips stay narrower (front-heavy)
        if not bull:
            wh = wm - 0.05
        pivot(E, "belly", None, (15, 21, 0, hm, -wm, wm), (18.0, hm / 2, 0))
        pivot(E, "chest", "belly", (9.5, 16, 0, hc, -wc, wc), (16.0, hc / 2, 0))
        pivot(E, "neck", "chest", (6.6, 10.6, 0.8, hc - 0.8, -3.7, 3.7), (9.6, hc / 2, 0))
        pivot(E, "hip", "belly", (21, 26, 0.3, hh, -wh, wh), (21.0, hh / 2, 0))
        # an arched back (run 2675: "a flat-topped slab"): the collar, the chest rising in a second step to the high point
        # about 40% of the length from the nose (its back end, x 15: the chest tipped front-down), then the middle
        # and the hips falling away at 8 and 14 deg; no top plane runs the whole length
        add("torsoChest", "chest", (8.6 if not bull else 9.2, 15.6, 0.0, hc, -wc, wc), part="body" if not bull else "chest")   # (26121: the ends overlap half a voxel)
        E[-1].origin, E[-1].rot = (15.0, hc, 0.0), (0, 0, 8 if not bull else 5)
        if bull:   # r2-3 (coordinator: the shield a wide, low, rounded mass, lower at the front; run 5097 read as a cube with the
            #        head sunk into its front face): the collar wide and low, tipped front-down, the chest starting behind it
            add("collar", "neck", (4.8, 10.8, 0.3, 7.6, -wc + 0.5, wc - 0.5), part="neck")
            E[-1].origin, E[-1].rot = (10.8, 7.6, 0.0), (0, 0, 8)
        else:  # the neck region narrower and lower than the chest and as wide as the head: the round head sits straight on it
            cw = 3.4 if not pup else 3.8 if not fat else 4.3
            add("collar", "neck", (5.6, 10.2, 0.5, 7.3 if not fat else 7.8, -cw, cw))
            # r2-7 (coordinator on run 50495: hard vertical edges between the trunk segments; the chest's front a wall round the
            # collar in the 3/4 view): a second collar tier half way between the collar's and the chest's widths, so the front
            # tapers from the chest to the head in steps of about a texel a side
            c2 = (cw + wc) / 2
            add("collar2", "neck", (7.4, 10.4, 0.4, 7.4 if not fat else 7.9, -c2, c2))
        E.append(tilt(El("torsoMid", "belly", (13.3, 22.7, 0.0, hm, -wm, wm)), -8))
        E.append(tilt(El("torsoHip", "hip", (20.1, 28.3, 0.8, hh, -wh, wh)), -14))
        tw = 3.1 if bull else 3.4 if fat else 2.8
        E.append(tilt(El("tailBase", "hip", (27.0, 29.8, 0.7, 4.6 if not (bull or fat) else 5.0, -tw, tw), part="tail"), -6))
        if bull:
            # the seal head 1.25x on the deep neck; the proboscis (photos elephantseal-bull-*): a soft lobe that hangs straight down
            # from the brow in front of the mouth to below the chin, narrower than the snout, so from the front it is a tall
            # lobe between the eyes and from the side a hook in front of the face (the old one was three boxes sticking forward)
            hy = 0.5   # (the head small against the neck: about 0.15 of the body with the nose, as the bulls in the photos)
            head0 = len(E)
            pivot(E, "head", "neck", (2.8, 8.0, 1.0 + hy, 7.6 + hy, -3.2, 3.2), (7.4, 4.0 + hy, 0))
            add("skull", "head", (3.0, 7.8, 1.0 + hy, 7.2 + hy, -3.0, 3.0), part="head")
            add("snout1", "head", (2.1, 3.3, 1.3 + hy, 6.0 + hy, -2.45, 2.45), part="muzzle1")
            add("muzzle", "head", (1.3, 2.3, 1.5 + hy, 4.1 + hy, -1.9, 1.9), part="muzzle")
            add("jaw", "head", (1.6, 4.6, 1.0 + hy, 1.6 + hy, -1.6, 1.6), (4.6, 1.6 + hy, 0), part="jaw")
            sided(E, "eye", "head", "head", (3.9, 5.0, 4.8 + hy, 6.0 + hy, 2.92, 3.12), (4.45, 5.4 + hy, 3.02), "eye")
            # r2-2 (run 5097, p40-34front and -front: one tall flat slab over the face, a box on a box): the proboscis in two
            # steps, broad where it leaves the brow and narrower where it droops over the mouth, the snout's sides showing beside it
            add("trunk", "head", (0.4, 2.3, 3.6 + hy, 6.2 + hy, -1.35, 1.35), (2.3, 6.2 + hy, 0), part="trunk")
            E[-1].rot = (0, 0, 6)
            add("trunkTip", "trunk", (0.0, 1.5, 0.5 + hy, 3.8 + hy, -0.95, 0.95), part="trunk")
            # r2-3 (coordinator: the head OUT in front of the chest, about 0.55 of its width): the whole head 2 voxels forward, its
            # back end just inside the low collar's front
            for e in E[head0:]:
                e.box[0] -= 2.0
                e.box[1] -= 2.0
                e.origin = (e.origin[0] - 2.0, e.origin[1], e.origin[2])
        else:
            head0 = len(E)
            # a round head and a short muzzle (run 30960: skull, dome, cheeks, muzzle and nose pad read as a layered stack; now one
            # head block, one short snout block with the jaw flush under it, the nose a thin dark pad on the snout's front)
            pivot(E, "head", "neck", (2.4, 7.8, 1.0, 6.6, -2.8, 2.8), (7.4, 3.6, 0))
            # run 53760: the snout still a separate block on the head: the head now tapers to it in two steps, the colour
            # blended across them (muzzle1 half way between the head's and the muzzle's)
            # r2-6 (review 4's cube heads; coordinator: a wedge): the crown a tier one texel high, inset half a voxel on every side,
            # so the cheeks are the widest and the forehead narrows to it
            add("skull", "head", (2.6, 7.6, 1.0, 6.0, -2.7, 2.7), part="head")
            add("crown", "head", (3.1, 7.1, 5.5, 6.5, -2.2, 2.2), part="head")
            # r2-7 (coordinator on run 50495: the harbor head a forehead box over a muzzle box; on run 50626: the weaner's front
            # steps down in three tiers): one head box and one muzzle step, one texel in on every side (top, sides and bottom),
            # standing 1.0 out in front; the rounding is painted (the muzzle colour fading back over the skull, the muzzle's
            # front darker toward its edges)
            add("muzzle", "head", (1.6, 3.0, 1.5, 5.5, -2.2, 2.2), part="muzzle")
            # run 4885: the dark nose pad on the snout's front read as a mailbox slot, the eye as a large slot: no pad box now
            # (nostrils, mouth line and whisker pads are painted on the snout, see paint), the eye a 1 voxel round patch
            add("jaw", "head", (1.8, 4.6, 1.0, 1.6, -1.7, 1.7), (4.6, 1.6, 0), part="jaw")
            sided(E, "eye", "head", "head", (3.85, 4.85, 4.0, 5.0, 2.62, 2.82), (4.35, 4.5, 2.72), "eye")
            if pup:   # the head scaled about its back-bottom corner (x 7.6, y 1): the pup's bigger, the weaner's smaller; eyes bigger
                # (r2-6, review 5: a young animal's eye is one dark-mid texel; a 2 x 2 black eye reads as a hole)
                hs, es = (1.18, 0.5) if not fat else (0.92, 0.5)
                for e in E[head0:]:
                    b = e.box
                    e.box = [7.6 + (b[0] - 7.6) * hs, 7.6 + (b[1] - 7.6) * hs, 1.0 + (b[2] - 1.0) * hs, 1.0 + (b[3] - 1.0) * hs, b[4] * hs, b[5] * hs]
                    o = e.origin
                    e.origin = (7.6 + (o[0] - 7.6) * hs, 1.0 + (o[1] - 1.0) * hs, o[2] * hs)
                    if e.part == "eye":
                        cx, cy = (e.box[0] + e.box[1]) / 2, (e.box[2] + e.box[3]) / 2
                        hx, hy2 = (e.box[1] - e.box[0]) / 2 * es, (e.box[3] - e.box[2]) / 2 * es
                        e.box[0], e.box[1], e.box[2], e.box[3] = cx - hx, cx + hx, cy - hy2, cy + hy2
        for side in (1, -1):
            if True:  # short, from the lower chest, swept back and a little out from the flank (run 22434: read as a dark square
                #        pasted flat on the side; r2: the elephant bull's too, it had a plate stuck on the flank)
                flipper(E, "fore", side, "chest",
                        [("fore", (11.4, 13.8, 0.3, 2.0, wc - 0.6, wc + 0.4), (11.6, 1.6, wc - 0.2)),
                         ("foreTip", (13.8, 16.0 if not pup else 15.2, 0.2, 1.6, wc - 0.5, wc + 0.3), (13.8, 1.0, wc - 0.1))], rot=(0, -16, 20))
            # hind flippers: held together behind like a tail, the webbed tips only a little apart
            flipper(E, "hind", side, "hip",
                    [("hind", (28.6, 30.8, 0.7, 1.9, 0.05, 2.0), (28.6, 1.3, 1.0)), ("hindTip", (30.8, 33.0, 0.7, 1.6, -0.2, 2.7), (30.8, 1.15, 1.2))],
                    rot=(0, -4 if not bull else -14, 0), part="hindflipper")
        # (the small seals' collar stays whole: capped, its narrow top fell inside the head's width and left a notch behind the head)
        # r2-4 (run 55093: caps on the tilted middle and hip and the collar read as stacked slabs in game): the chest's cap only
        # r2-6 (review 5: a step meant as a taper is at most 1 texel high): the chest cap's step half a voxel, inset 1/6
        capped(E, ("torsoChest",), habs=0.5, xin=0.6)
        return E, 33.0
    # ---- otariid: a tapered torpedo, a deep but narrow chest, a long visible neck carrying a small head high, long angled fore
    #      paddles, a narrow hip. Three variants (run 47160 verdict): the cow; the California bull (a narrow pointed muzzle, a
    #      tall sagittal crest on the forehead, a thick neck but no mane); the Steller bull (a massive maned neck and shoulders,
    #      a small head with a short broad blunt muzzle)
    steller = "steller" in kind
    if kind == "sealionpup":
        # r2 pups (coordinator): the cow's plan with a bigger, rounder head, a short muzzle, big eyes, a shorter thicker neck, a plumper
        # body and shorter paddles, as vanilla's wolf pup differs from the wolf
        P = dict(hc=8.8, wc=4.1, hm=8.8, wm=4.07, hh=7.6, wh=3.4, nk=3.1, nh2=2.9, ns=2.8, hd=(4.4, 8.6, 1.9, 2.0, 2.2),
                 mz=(2.9, 3.8, 1.05, 1.35), mz1=(3.6, 4.6, -1.3, 1.0, 1.6), tip=None, mane=0, crest=None, fore=(1.2, 2.6), taper=1.0,
                 ear=(0.5, 0.6, 0.3), chestx=(17.2, 7), torso=(15.4, 25.8, 23.6, 30.6, -10, -16), eye=(0.5, 0.5), paddle=4.6)
    elif not male:
        # r2 (pinnipeds-r2.md): the cow (and the pups, the same shape) on the Steller bull's accepted plan (run 4885, 4.5), slimmer:
        # a long thick neck with the upper neck the lower's section (no plate at the bend), a small head (about 0.15 of the body,
        # was 0.22: a camel or dog head) tapering in two steps to a short pointed muzzle, tiny ears; chest, middle and hip blocks
        # whose ends meet (the old cow's body stepped down in three bricks)
        P = dict(hc=8.0, wc=3.6, hm=8.0, wm=3.57, hh=6.9, wh=3.0, nk=NK, nh2=NH2, ns=NS, hd=HD,
                 mz=MZ, mz1=MZ1, tip=None, mane=0, crest=None, fore=(1.3, 3.0), taper=NECK_TAPER, eye=EYE, neck3=NECK3,
                 neck2rot=NECK2ROT, headrot=HEADROT, cx0=COW_CX0, over=NECK2_OVER,
                 ear=(0.5, 0.6, 0.3), chestx=(17.2, 7), torso=(15.4, 25.8, 23.6, 30.6, -10, -16))
    elif steller:
        # run 59236: the first Steller bull (mane slabs, a big head with a nose plate) read as a pig or a bear; now the California
        # bull's working plan scaled up: a thicker neck and chest that taper into a small head, a short broad muzzle narrower
        # than the head, no crest, no mane boxes (the mane is in the paint), a 2x1 px nose at the very tip
        # run 9148: that read as a horse or camel head (a long narrow muzzle on a neck tapering toward the head); now the neck
        # stays massive to the head (wider than it), the head is small and the muzzle short, broad and blunt, the ears tiny
        # run 18650: the torso read as 3-4 stacked boxes with steps: the middle and the hip now step down by about a voxel each
        # run 30960: a plate on top of the neck where the narrower upper neck met the lower; the head a stack at brow and snout:
        # the upper neck now the lower's section, the head one block plus one snout block (no tip step)
        # run 26121: the neck and head read as one big ramp slab, the body as 3 boxes with steps and gaps, the hind flippers as 4
        # loose slabs: now a short thick neck narrowing into a smaller head with a tapered snout, the middle and hip overlapping
        # more with smaller steps, and one clean paddle per hind flipper fanned back
        # (heights and tilts chosen so each block's end sits within about 0.2 voxel of the next one's top across the overlap)
        # r2-7 (coordinator on run 50626: the neck and mane one huge cube with a small face stuck on its front; measure neck depth
        # against head length on a side photo): stellersealion-bull-side-1 has the neck 1.45x the head's length deep under the
        # head and 2.2x at the shoulders, the head 0.73 of the neck's width. The neck in two overlapping segments, the upper one
        # texel inside the lower on every side (the mane tapering toward the head); the head as long as before (5.2 with the
        # muzzle) but 5.0 wide (was 3.7) and deeper, set a voxel back into the upper neck so the face comes out of the mane
        P = dict(hc=10.0, wc=4.6, hm=10.0, wm=4.45, hh=8.7, wh=3.85, nk=4.0, nh2=3.5, ns=3.1, hd=(5.6, 8.6, 1.9, 2.0, 2.5),
                 mz=(3.4, 4.7, 1.6, 2.5), mz1=(4.5, 5.8, -1.8, 1.3, 2.0), tip=None, mane=0, crest=None, fore=(1.5, 3.4), taper=1.0, ear=(0.5, 0.6, 0.3),
                 chestx=(17.2, 7), torso=(15.4, 25.8, 23.6, 30.6, -10, -16), hind1=True, over=1.8, headback=1.0)
    else:
        # r2: the California bull on the Steller bull's accepted plan as well (the old plan's long dog head, open jaw and a neck
        # thinner than the chest read as a dog or a horse): a massive neck the upper neck's section, a small head with the tall
        # sagittal crest, a muzzle a little longer and narrower than the Steller's
        P = dict(hc=9.4, wc=4.2, hm=9.4, wm=4.17, hh=8.1, wh=3.5, nk=3.4, nh2=3.1, ns=4.0, hd=(5.4, 8.6, 1.5, 1.6, 1.75),
                 mz=(2.9, 4.6, 1.0, 1.55), mz1=(4.3, 5.6, -1.3, 0.9, 1.4), tip=None, mane=0, crest=(6.4, 7.8, 0.5, 0.8), fore=(1.5, 3.3),
                 taper=0.8, ear=(0.5, 0.6, 0.3), chestx=(17.2, 7), torso=(15.4, 25.8, 23.6, 30.6, -10, -16), hind1=True)
    hc, wc, hm, wm, hh, wh = P["hc"], P["wc"], P["hm"], P["wm"], P["hh"], P["wh"]
    wh = max(wh, wm - 0.45)   # r2-6 (coordinator: seams at most half a voxel proud): the hip at most 0.45 inside the middle
    pivot(E, "belly", None, (18, 23, 0.4, 7.0, -3.4, 3.4), (20.5, 3.8, 0))
    pivot(E, "chest", "belly", (11.5, 18, 0.4, hc - 0.6, -wc, wc), (18, 4.4, 0))
    pivot(E, "hip", "belly", (23, 27, 0.6, 5.0, -2.6, 2.6), (23, 3.0, 0))
    ce, rc = P.get("chestx", (19.6, 0))
    # (r2-3's narrower breast block in front of the chest read as a separate plate in run 55093: merged back into the chest)
    add("torsoChest", "chest", (P.get("cx0", 11.0), ce, 0.2, hc, -wc, wc))
    if rc:   # tipped front-down about its back top edge, so the back arches from the chest into the middle
        E[-1].origin, E[-1].rot = (ce, hc, 0.0), (0, 0, rc)
    m0x, m1x, h0x, h1x, tm, th = P.get("torso", (17.4, 25.6, 23.6, 30.4, -5, -11))
    E.append(tilt(El("torsoMid", "belly", (m0x, m1x, 0.2, hm, -wm, wm)), tm))
    E.append(tilt(El("torsoHip", "hip", (h0x, h1x, 0.4, hh, -wh, wh)), th))
    add("tailBase", "hip", (29.6, 31.6, 0.9, 3.0, -1.6, 1.6), part="tail")
    nb = 12.6                       # the neck's root, at the top front of the chest
    ns = P["ns"]                    # neck segment length
    nh = hc - P["nh2"] + 0.2        # neck centre height
    nk, n2 = P["nk"], P["nh2"]
    E.append(El("neck", "chest", (nb - ns, nb + 0.8, nh - n2, nh + n2, -nk, nk), (nb, nh, 0), "neck"))
    E[-1].rot = (0, 0, -24)
    if P["mane"]:  # the Steller bull's mane: a deep collar of coarse fur over the neck and shoulders
        add("mane", "neck", (nb - ns + 0.2, nb + 2.4, nh - n2 - 0.6, nh + n2 + 1.2, -nk - 0.6, nk + 0.6), part="neck")
    tp = P.get("taper", 0.84)       # the upper neck against the lower: the Steller's heavy neck narrows into the small head
    ty_, tz_ = (tp + 0.01, tp - 0.02) if tp < 1 else (1.0, 1.0)
    if P.get("over"):                # r2-7 cow: the upper neck exactly one texel inside on every side (review 5, rule 1)
        ty_, tz_ = (n2 - 0.5) / n2, (nk - 0.5) / nk   # taper 1: the upper neck the lower's section (no plate at the bend)
    ov = P.get("over", 1.0)          # how far the upper neck reaches into the lower (r2-7 cow: 1.8, so no notch opens at the bend)
    E.append(El("neck2", "neck", (nb - 2 * ns + 0.6, nb - ns + ov, nh - n2 * ty_, nh + n2 * ty_, -nk * tz_, nk * tz_), (nb - ns + 0.5, nh, 0), "neck"))
    E[-1].rot = (0, 0, P.get("neck2rot", -10))
    hparent, hx0 = "neck2", nb - 2 * ns + 0.6
    if P.get("neck3"):
        # r2-6 (coordinator on run 21673: the cow's neck a vertical chimney, one section to a small head): three segments, each
        # narrower than the one below, bending forward so the head is carried in front (photo californiasealion-cow-trueside-2:
        # the neck 0.62 of the chest's depth at its root and 0.38 under the head)
        t3, r3 = P["neck3"]
        E.append(El("neck3", "neck2", (nb - 3 * ns + 1.2, nb - 2 * ns + 1.2, nh - n2 * t3, nh + n2 * t3, -nk * (t3 - 0.02), nk * (t3 - 0.02)),
                    (nb - 2 * ns + 1.0, nh, 0), "neck"))
        E[-1].rot = (0, 0, r3)
        hparent, hx0 = "neck3", nb - 3 * ns + 1.2
    if P["mane"]:
        add("mane2", "neck2", (nb - 2 * ns + 1.0, nb - ns + 0.8, nh - n2 * 0.85 - 0.2, nh + n2 * 0.85 + 0.6, -nk * 0.9, nk * 0.9), part="neck")
    hx = hx0 - 8.6 + 0.6 + P.get("headback", 0.0)
    H = lambda x: x + hx
    h0, h1, hb, ht, hw = P["hd"]
    # r2-6 (review 4's shared fault, the cube head): a wedge, the crown a tier half a voxel (one texel) high, inset on every side
    E.append(El("head", hparent, (H(h0), H(h1), nh - hb, nh + ht - 0.5, -hw, hw), (H(8.4), nh, 0), "head"))
    E[-1].rot = (0, 0, P.get("headrot", 26))
    add("crown", "head", (H(h0 + 0.5), H(h1 - 0.3), nh + ht - 1.0, nh + ht, -hw + 0.45, hw - 0.45), part="head")
    m0, m1, mw, mh = P["mz"]
    if P.get("mz1"):   # a step between the head and the snout (run 53760: the Steller's snout a box stuck on the head)
        a0, a1, ylo, yhi, aw = P["mz1"]
        add("snout1", "head", (H(a0), H(a1), nh + ylo, nh + yhi, -aw, aw), part="muzzle1")
    add("muzzle", "head", (H(m0), H(m1), nh - hb + 0.1, nh - hb + 0.1 + mh, -mw, mw), part="muzzle")
    if P["tip"]:   # a narrow pointed muzzle in two steps
        t0, t1, tw = P["tip"]
        add("muzzleTip", "muzzle", (H(t0), H(t1), nh - hb + 0.3, nh - hb + mh - 0.1, -tw, tw), part="muzzle")
        add("noseTip", "muzzleTip", (H(t0 - 0.4), H(t0 + 0.2), nh - hb + mh - 0.8, nh - hb + mh - 0.1, -tw + 0.1, tw - 0.1), part="nose")
    else:          # a short broad blunt muzzle; the dark nose only at its very tip, 2 px wide and 1 px high (not a plate)
        add("noseTip", "muzzle", (H(m0 - 0.2), H(m0 + 0.2), nh - hb + mh - 0.6, nh - hb + mh - 0.1, -0.5, 0.5), part="nose")
    j0 = m0 + 0.2 if P.get("mz1") else m0 - 0.4
    if steller:   # (accepted at 4.5 in run 4885: unchanged)
        add("jaw", "head", (H(j0), H(m0 + 3.0), nh - hb - 0.8, nh - hb + 0.1, -mw + 0.15, mw - 0.15), (H(m0 + 3.0), nh - hb + 0.1, 0), part="jaw")
    else:         # r2: a chin tucked under the muzzle (starts further back, narrower, its top inside the muzzle: no mouth gap)
        add("jaw", "head", (H(m0 + 0.6), H(m0 + 3.0), nh - hb - 0.6, nh - hb + 0.4, -mw + 0.3, mw - 0.3), (H(m0 + 3.0), nh - hb + 0.1, 0), part="chin")
    ex, ey = P.get("eye", (0.9, 0.8))
    sided(E, "eye", "head", "head", (H(h0 + 0.5), H(h0 + 0.5 + ex), nh + 0.1, nh + 0.1 + ey, hw - 0.05, hw + 0.15), (H(h0 + 0.5 + ex / 2), nh + 0.1 + ey / 2, hw + 0.05), "eye")
    # small ear nubs standing out from the sides of the head behind the eyes
    el, eh, eo = P.get("ear", (0.8, 0.9, 0.65))   # ear nub length, height, how far it stands out
    sided(E, "ear", "head", "head", (H(h1 - 0.6 - el), H(h1 - 0.6), nh + 0.2, nh + 0.2 + eh, hw - 0.1, hw - 0.1 + eo), (H(h1 - 1.0), nh + 0.6, hw), "ear")
    if P["crest"]:  # the California bull's sagittal crest
        # r2-7 (coordinator on run 50495: a separate tan box on the head like a hat): one texel high, inset on every side of the
        # crown (whose top is nh + ht), its top at LEDGE_K; the rest of the crest is the pale forehead painted round it
        c0, c1, ch, cw = P["crest"]
        add("crest", "head", (H(c0), H(c1), nh + ht - 0.3, nh + ht + ch, -cw, cw), part="crest")
    fa, fw = P["fore"]
    for side in (1, -1):
        # the fore flipper: a short stout arm and a long broad paddle (in the idle the arm points down and the paddle lies
        # forward and out on the ground)
        # r2-3 (coordinator: still a vertical post plus a plank): the arm flattened and leaning out (8 deg), the paddle tapered in
        # two (a broad base, a narrower tip half), so the flipper angles out and forward and narrows to its tip
        pl = P.get("paddle", 6.4)
        flipper(E, "fore", side, "chest",
                [("fore", (12.4, 16.0, 1.2, 1.2 + fa + 0.3, wc - 0.6, wc + 1.3), (12.8, 2.0, wc)),
                 ("foreTip", (16.0, 16.0 + pl * 0.55, 1.4, 1.4 + fa * 0.7, wc - 0.4, wc - 0.4 + fw), (16.0, 1.9, wc + 0.8)),
                 # r2-5 (coordinator on trial 27972: the cow's paddles read as thin sticks): the cows' and pups' blade tip 1.5x
                 # wider (as broad as the blade's base, as in the photos); the bulls' unchanged
                 ("foreEnd", (16.0 + pl * 0.55 - 0.1, 16.0 + pl, 1.45, 1.35 + fa * 0.6, wc - 0.4 + fw * (0.12 if male else 0.03),
                              wc - 0.4 + fw * (0.74 if male else 0.93)),
                  (16.0 + pl * 0.55, 1.9, wc + 0.8))], rot=(-8 * side, -10, 0))   # r2-4: 8 deg (22 read as raised arms)
        if P.get("hind1"):   # one paddle per side, fanned back; the tip joint stays as an invisible pivot for the animations
            flipper(E, "hind", side, "hip", [("hind", (30.2, 36.0, 0.5, 1.5, -0.3, 2.9), (30.2, 1.0, 1.3))], rot=(0, -22, 0), part="hindflipper")
            b = (34.0, 34.4, 0.8, 1.2, 1.1, 1.5)
            pivot(E, "hindTip" + ("L" if side > 0 else "R"), "hind" + ("L" if side > 0 else "R"),
                  b if side > 0 else mirror_box(b), (34.0, 1.0, 1.3 * side))
        else:
            flipper(E, "hind", side, "hip",
                    [("hind", (30.6, 32.8, 0.6, 1.8, 0.0, 2.6), (30.6, 1.2, 1.3)), ("hindTip", (32.8, 35.4, 0.6, 1.5, -0.5, 3.4), (32.8, 1.1, 1.4))],
                    rot=(0, -16, 0), part="hindflipper")
    capped(E, ("torsoChest",), habs=0.5, xin=0.6)   # r2-4: the chest's cap only; r2-6: its step one texel (review 5)
    minx = min(e.box[0] for e in E)
    for e in E:
        e.box[0] -= minx
        e.box[1] -= minx
        e.origin = (e.origin[0] - minx, e.origin[1], e.origin[2])
    return E, max(e.box[1] for e in E)


def by_name(E):
    return {e.name: e for e in E}


# ---------------------------------------------------------------- UV atlas

def pack(E, width=96):
    """Gives every element a box UV net (width 2(w+d), height d+h voxels) and packs them in rows. Returns (W, H) in voxels."""
    items = []
    for e in E:
        if not e.faces:
            continue
        w, h, d = e.size
        items.append((d + h, 2 * (w + d), e))
    items.sort(key=lambda t: (-t[0], -t[1]))
    x = y = rowh = 0.0
    for nh, nw, e in items:
        nw, nh = math.ceil(nw * 2) / 2, math.ceil(nh * 2) / 2
        if x + nw > width:
            x, y, rowh = 0.0, y + rowh, 0.0
        e.net = (x, y)
        w, h, d = e.size
        u0, v0 = x, y
        e.uv = {
            "up": [u0 + d, v0, u0 + d + w, v0 + d], "down": [u0 + d + w, v0, u0 + d + 2 * w, v0 + d],
            "west": [u0, v0 + d, u0 + d, v0 + d + h], "north": [u0 + d, v0 + d, u0 + d + w, v0 + d + h],
            "east": [u0 + d + w, v0 + d, u0 + 2 * d + w, v0 + d + h], "south": [u0 + 2 * d + w, v0 + d, u0 + 2 * d + 2 * w, v0 + d + h],
        }
        x += nw
        rowh = max(rowh, nh)
    return int(width), int(math.ceil((y + rowh) / 2) * 2)


def to_shape(E, length, W, H, texture, animations):
    """The vanilla-format shape JSON: absolute boxes become parent-relative ones, shifted so the model is centred on (8, 8)."""
    dx = 8 - length / 2
    ab = {e.name: e for e in E}
    off = lambda v: (v[0] + dx, v[1], v[2] + 8)
    kids = {}
    for e in E:
        kids.setdefault(e.parent, []).append(e)

    def r(v):
        return [round(c, 4) for c in v]

    def node(e):
        o = off(e.origin)
        if e.parent is None:
            pf = (0, 0, 0)
        else:
            p = ab[e.parent]
            pf = off((p.box[0], p.box[2], p.box[4]))
        fr = off((e.box[0], e.box[2], e.box[4]))
        to = off((e.box[1], e.box[3], e.box[5]))
        el = {"name": e.name, "from": r([fr[i] - pf[i] for i in range(3)]), "to": r([to[i] - pf[i] for i in range(3)]),
              "rotationOrigin": r([o[i] - pf[i] for i in range(3)]),
              "faces": {f: {"texture": "#skin", "uv": [round(c, 3) for c in e.uv[f]]} for f in e.faces}}
        if any(e.rot):
            el["rotationX"], el["rotationY"], el["rotationZ"] = [round(c, 3) for c in e.rot]
        if e.parent is None:   # the root carries the "Center" attachment point FloatUpWhenStuck looks for (run 9148 warnings)
            el["attachmentpoints"] = [{"code": "Center", "posX": round((e.box[1] - e.box[0]) / 2, 3), "posY": round((e.box[3] - e.box[2]) / 2, 3),
                                       "posZ": round((e.box[5] - e.box[4]) / 2, 3), "rotationX": 0, "rotationY": 0, "rotationZ": 0}]
        if kids.get(e.name):
            el["children"] = [node(c) for c in kids[e.name]]
        return el

    return {"editor": {"allAngles": True, "entityTextureMode": True}, "textureWidth": W, "textureHeight": H,
            "textureSizes": {"skin": [W, H]}, "textures": {"skin": texture},
            "elements": [node(e) for e in kids[None]], "animations": animations}


# ---------------------------------------------------------------- animations

def S(x):
    return math.sin(TAU * x)


def C(x):
    return math.cos(TAU * x)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def bump(t, a, b, c, d):
    """0 before a, rises to 1 at b, holds to c, falls to 0 at d."""
    if t <= a or t >= d:
        return 0.0
    if t < b:
        return smooth((t - a) / (b - a))
    if t <= c:
        return 1.0
    return 1 - smooth((t - c) / (d - c))


LEFT, RIGHT = 1, -1  # side signs (left is +z)


def mk(kind):
    """The animations of one shape as {code: (frames, loop, fn(t) -> {element: {rx,ry,rz,ox,oy,oz,sx,sy,sz}})}."""
    oto = kind.startswith("sealion")
    male = kind.endswith("male")
    A = {}

    def stretch(s):
        return dict(sx=1 + 0.5 * s, sy=1 + s, sz=1 + 0.5 * s)

    # flipper side helpers: outward yaw for fore and hind flippers
    out = lambda side, deg: -side * deg

    # --- idle (default): breathing, slow head turns
    def idle(t):
        lift = (((-25, 6, 12) if "steller" in kind else (-31, 4, 14)) if male else (COW_LIFT if kind == "sealion" else (-26, -24, 32))) if oto else (-5, 1, 3) if male else (-4, 4, 1)  # the Steller
        # bull's chest a little lower (run 2675: it read as rearing up on the rail)  # phocids lie level (the bull rears in the bark)  # sea lions: chest up (bulls higher, as massive as
        # a bear sitting), the long neck upright, the head level on top
        d = {"chest": dict(rz=lift[0], **stretch(0.03 * S(t))), "belly": stretch(0.026 * S(t - 0.08)),
                "neck": dict(rz=lift[1], ry=8 * S(t * 1.0)), "head": dict(rz=lift[2] + 1.5 * S(2 * t), ry=22 * S(t) * (0.6 + 0.4 * S(t))),
                # r2: the sea lions' paddles splayed out about 30 deg (they lay parallel to the body and vanished from the front)
                "foreL": dict(rz=-68 if oto else 4, ry=out(LEFT, 30) if oto else 0), "foreR": dict(rz=-68 if oto else 4, ry=out(RIGHT, 30) if oto else 0),
                "foreTipL": dict(rz=88 if oto else 0), "foreTipR": dict(rz=88 if oto else 0),
                "jaw": dict(rz=0.4 + 0.8 * max(0, S(2 * t)))}   # r2: the mouth closed at rest (a gap read as an open beak)
        return d
    A["idle"] = (90, True, idle)

    # --- rest: lying, an occasional head lift
    def rest(t):
        up = bump(t, 0.40, 0.48, 0.66, 0.76)
        look = bump(t, 0.50, 0.56, 0.62, 0.72) * S(t * 3)
        return {"chest": dict(rz=-2 * up, **stretch(0.025 * S(2 * t))), "belly": stretch(0.022 * S(2 * t - 0.1)),
                "neck": dict(rz=9 - 22 * up, ry=10 * look), "head": dict(rz=6 - 12 * up, ry=26 * look),
                "foreL": dict(rz=6 if not oto else 4), "foreR": dict(rz=6 if not oto else 4),
                "hindL": dict(ry=out(LEFT, 8)), "hindR": dict(ry=out(RIGHT, 8))}
    A["rest"] = (120, True, rest)

    # --- sleep: head down, slow breathing
    def sleep(t):
        return {"chest": stretch(0.035 * S(2 * t)), "belly": stretch(0.03 * S(2 * t - 0.1)),
                "neck": dict(rz=16 + 1.5 * S(2 * t)), "head": dict(rz=10, ry=-8),
                "hindL": dict(ry=out(LEFT, 10)), "hindR": dict(ry=out(RIGHT, 10))}
    A["sleep"] = (120, True, sleep)

    # --- stand: chest propped up (sea lions on their fore flippers, seals only lifting their heads)
    def stand(t):
        if oto:
            return {"chest": dict(rz=-30, **stretch(0.02 * S(t))), "neck": dict(rz=30, ry=10 * S(t)), "head": dict(rz=-4, ry=26 * S(t) * (0.5 + 0.5 * S(t))),
                    "foreL": dict(rz=-60, ry=out(LEFT, -6)), "foreR": dict(rz=-60, ry=out(RIGHT, -6)),
                    "foreTipL": dict(rz=90), "foreTipR": dict(rz=90),
                    "hindL": dict(ry=out(LEFT, -100)), "hindR": dict(ry=out(RIGHT, -100)),
                    "hindTipL": dict(ry=out(LEFT, -20)), "hindTipR": dict(ry=out(RIGHT, -20)), "jaw": dict(rz=0.5)}
        return {"chest": dict(rz=-13, **stretch(0.025 * S(t))), "neck": dict(rz=14, ry=8 * S(t)), "head": dict(rz=-2, ry=24 * S(t) * (0.5 + 0.5 * S(t))),
                "foreL": dict(rz=-12, ry=out(LEFT, -8)), "foreR": dict(rz=-12, ry=out(RIGHT, -8)), "jaw": dict(rz=0.5)}
    A["stand"] = (60, True, stand)

    # --- walk / run: sea lions on four flippers, seals humping along on the belly
    def locomote(speed):
        def fn(t):
            a = speed
            if oto:
                lp = lambda side: -66 + a * 28 * S(t + (0 if side == LEFT else 0.5))
                return {"belly": dict(oy=0.35 * a * S(2 * t + 0.1), ry=3 * a * S(t)), "chest": dict(rz=-24 + 4 * a * S(2 * t), ry=-5 * a * S(t)),
                        "neck": dict(rz=22, ry=7 * a * S(t + 0.25)), "head": dict(rz=-2, ry=-8 * a * S(t) + 6 * a * S(t + 0.25)),
                        "hip": dict(ry=6 * a * S(t), rz=3 * a * S(2 * t)),
                        "foreL": dict(rz=lp(LEFT), ry=out(LEFT, -6)), "foreR": dict(rz=lp(RIGHT), ry=out(RIGHT, -6)),
                        "foreTipL": dict(rz=86), "foreTipR": dict(rz=86),
                        "hindL": dict(ry=out(LEFT, -96 + 14 * a * S(t + 0.5))), "hindR": dict(ry=out(RIGHT, -96 + 14 * a * S(t))),
                        "hindTipL": dict(ry=out(LEFT, -20)), "hindTipR": dict(ry=out(RIGHT, -20)),
                        "jaw": dict(rz=0.5)}
            # phocid: the chest rises and reaches, the flippers pull, the rump arches and follows
            reach = 0.5 + 0.5 * S(t)
            return {"belly": dict(oy=0.5 * a * max(0, S(t - 0.25)), rz=-4 * a * S(t - 0.25)),
                    "chest": dict(rz=-10 * a * reach, oy=0.0, ry=-4 * a * S(2 * t)), "neck": dict(rz=10 * a * reach, ry=5 * a * S(2 * t + 0.25)),
                    "head": dict(rz=-2 - 3 * a * reach, ry=-6 * a * S(2 * t)),
                    "hip": dict(rz=5 * a * S(t - 0.25), ry=4 * a * S(2 * t)),
                    "foreL": dict(ry=out(LEFT, 6 + 38 * a * max(0, S(t))), rz=-6 * a * reach), "foreR": dict(ry=out(RIGHT, 6 + 38 * a * max(0, S(t))), rz=-6 * a * reach),
                    "hindL": dict(ry=out(LEFT, 6 + 10 * a * S(t - 0.25))), "hindR": dict(ry=out(RIGHT, 6 + 10 * a * S(t - 0.25))),
                    "jaw": dict(rz=0.5)}
        return fn
    A["walk"] = (32, True, locomote(0.8))
    A["run"] = (20, True, locomote(1.5))

    # --- swim: a body wave from the chest to the hips; sea lions row with the fore flippers, seals with the hind ones
    def swimmer(amp, fore):
        def fn(t):
            ph = lambda lag: t - lag
            d = {"belly": dict(oy=0.3 * amp * S(t), rz=2.5 * amp * S(t - 0.2)),
                 "chest": dict(ry=-5 * amp * S(ph(0.12)), rz=-3 * amp * S(t - 0.1)),
                 "neck": dict(ry=-4 * amp * S(ph(0.05)), rz=2), "head": dict(ry=6 * amp * S(ph(0.12)), rz=-2),
                 "hip": dict(ry=10 * amp * S(ph(0.30)), rz=-3 * amp * S(t - 0.3)),
                 "jaw": dict(rz=1.0)}
            if oto:
                for side, ph0 in ((LEFT, 0.0), (RIGHT, 0.0)):
                    n = "L" if side == LEFT else "R"
                    stroke = S(t * fore + ph0)
                    d["fore" + n] = dict(rz=-30 + 40 * stroke, ry=out(side, -4), rx=-side * 10 * C(t * fore))
                    d["foreTip" + n] = dict(rz=8 * stroke)
                    d["hind" + n] = dict(ry=out(side, 6 + 6 * amp * S(ph(0.5))))
                    d["hindTip" + n] = dict(ry=out(side, 8 * amp * S(ph(0.62))), rz=6 * amp * S(ph(0.55)))
            else:
                for side in (LEFT, RIGHT):
                    n = "L" if side == LEFT else "R"
                    d["fore" + n] = dict(rz=12 + 6 * S(t * fore + (0.0 if side == LEFT else 0.5)), ry=out(side, -4))
                    d["hind" + n] = dict(ry=out(side, 6 + 20 * amp * S(ph(0.45) + (0.0 if side == LEFT else 0.5))))
                    d["hindTip" + n] = dict(ry=out(side, 14 * amp * S(ph(0.6) + (0.0 if side == LEFT else 0.5))))
            return d
        return fn
    A["swim"] = (36, True, swimmer(1.0, 1.0))
    A["swimfast"] = (20, True, swimmer(1.7, 1.0))

    # --- bark: head up, mouth open, twice
    def bark(t):
        up = bump(t, 0.05, 0.22, 0.85, 1.0)
        o1 = bump(t, 0.22, 0.30, 0.40, 0.48)
        o2 = bump(t, 0.55, 0.62, 0.72, 0.80)
        op = max(o1, o2)
        bull_es = kind == "sealmale"   # r2: the elephant bull rears high to roar, the head thrown back (photo elephantseal-bull-side-1)
        return {"chest": dict(rz=(-26 if oto else -30 if bull_es else -14) * up), "neck": dict(rz=(24 if oto else 6 if bull_es else 10) * up - 10 * op),
                "head": dict(rz=-30 * up - 4 * op, ry=0), "jaw": dict(rz=2 + 34 * op),
                "foreL": dict(rz=(-64 if oto else -12) * up), "foreR": dict(rz=(-64 if oto else -12) * up),
                "foreTipL": dict(rz=(88 if oto else 0) * up), "foreTipR": dict(rz=(88 if oto else 0) * up),
                "hindL": dict(ry=out(LEFT, -100 * up if oto else 0)), "hindR": dict(ry=out(RIGHT, -100 * up if oto else 0))}
    A["bark"] = (36, False, bark)

    # --- hurt: a flinch
    def hurt(t):
        k = math.sin(math.pi * t)
        return {"belly": dict(rz=-5 * k, ry=4 * S(t * 1.5)), "chest": dict(rz=-10 * k, ry=-7 * k), "neck": dict(rz=-8 * k), "head": dict(rz=-22 * k, ry=14 * k),
                "jaw": dict(rz=22 * k), "hip": dict(ry=9 * k), "foreL": dict(rz=-30 * k), "foreR": dict(rz=-30 * k)}
    A["hurt"] = (14, False, hurt)

    # --- die: rolls onto its side, the head and flippers go slack
    def die(t):
        k = smooth(t / 0.7)
        s = smooth(t)
        return {"belly": dict(rx=-82 * k, oy=-0.2 * k), "chest": dict(rz=0, rx=-4 * s), "neck": dict(rz=18 * s, ry=14 * s), "head": dict(rz=10 * s, ry=-12 * s),
                "jaw": dict(rz=14 * s), "foreL": dict(rz=-40 * s), "foreR": dict(rz=30 * s),
                "hindL": dict(ry=out(LEFT, 10 * s)), "hindR": dict(ry=out(RIGHT, -4 * s)), "hip": dict(rx=-6 * s)}
    A["die"] = (30, False, die)
    return A


def keyframes(frames, loop, fn, present):
    """Samples fn into keyframes (about every 2 frames, at least 8 a cycle for loops); only elements that exist."""
    k = max(8, min(frames // 2, 16)) if loop else max(4, min(frames, 10))
    out = []
    seen = set()
    for i in range(k):
        t = i / k if loop else i / (k - 1)
        f = int(round(i * frames / k)) if loop else int(round(i * (frames - 1) / (k - 1)))
        if f in seen:
            continue
        seen.add(f)
        els = {}
        for name, p in fn(t).items():
            if name not in present:
                continue
            e = {}
            rx, ry, rz = p.get("rx", 0.0), p.get("ry", 0.0), p.get("rz", 0.0)
            e["rotationX"], e["rotationY"], e["rotationZ"] = round(rx, 2), round(ry, 2), round(rz, 2)
            if any(c in p for c in ("ox", "oy", "oz")):
                e["offsetX"], e["offsetY"], e["offsetZ"] = round(p.get("ox", 0.0), 3), round(p.get("oy", 0.0), 3), round(p.get("oz", 0.0), 3)
            if any(c in p for c in ("sx", "sy", "sz")):
                e["stretchX"], e["stretchY"], e["stretchZ"] = round(p.get("sx", 1.0), 4), round(p.get("sy", 1.0), 4), round(p.get("sz", 1.0), 4)
            els[name] = e
        out.append({"frame": f, "elements": els})
    return out


def animations_json(kind, E):
    present = {e.name for e in E}
    out = []
    names = {"idle": "Idle", "rest": "Rest", "sleep": "Sleep", "stand": "Stand", "walk": "Walk", "run": "Run", "swim": "Swim",
             "swimfast": "Swim fast", "bark": "Bark", "hurt": "Hurt", "die": "Die"}
    for code, (frames, loop, fn) in mk(kind).items():
        kf = keyframes(frames, loop, fn, present)
        used = set()
        for k in kf:
            used |= set(k["elements"])
        for e in E:
            if e.name in used:
                e.animated = True
        out.append({"name": names[code], "code": code, "quantityframes": frames,
                    "onActivityStopped": "PlayTillEnd" if code in ("die", "hurt", "bark") else "EaseOut",
                    "onAnimationEnd": "Repeat" if loop else "Hold", "keyframes": kf})
    return out


# ---------------------------------------------------------------- textures

def srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def vnoise(P, freq, seed):
    """Smooth 3D value noise (0..1) of an (..., 3) array of points; freq is per axis."""
    q = P * np.asarray(freq, float)
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)

    def h(ix, iy, iz):
        n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        n ^= n >> 16
        return (n & 0xFFFF) / 65535.0

    c = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                c = c + w * h(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
    return c


# Colours, in vanilla's muted fur palette (bear, wolf, hyena, raccoon): dorsal, flank, ventral, then head/muzzle/flipper tints.
# "spots" = harbor seal's dark spots with pale rings (count, dark colour, ring colour).
TEX = {
    "harborseal-male": dict(dorsal="#5c5a55", flank="#7d7a72", ventral="#b9b4a6", muzzle="#8c887c", flipper="#4d4b47", spots=(150, "#3a3935", "#9a968a"), jit=0.05),
    "harborseal-female": dict(dorsal="#68645c", flank="#8a867a", ventral="#c4bfb0", muzzle="#979284", flipper="#55534d", spots=(135, "#42413c", "#a29e90"), jit=0.05),
    "harborseal-pup": dict(dorsal="#79756b", flank="#9a9588", ventral="#cfcabb", muzzle="#a8a395", flipper="#66635b", spots=(80, "#52514a", "#aaa699"), jit=0.05),
    "californiasealion-male": dict(dorsal="#3a2a1e", flank="#523a29", ventral="#6e5440", muzzle="#4a3425", flipper="#271b14", crest="#a8855c", mane="#352519", jit=0.05),
    "californiasealion-female": dict(dorsal="#7a5a3a", flank="#8e6c47", ventral="#b0916a", muzzle="#a58660", flipper="#4a3624", jit=0.05),
    "californiasealion-pup": dict(dorsal="#2e221a", flank="#45362a", ventral="#76624e", muzzle="#5a4838", flipper="#1d1510", jit=0.05),
    # run 18650: the darker body (batch 11) went chocolate; an adult Steller bull is pale tawny-blond to golden-buff: the body
    # about #b8935a again, the belly, the muzzle tip and the flippers one value step darker
    "stellersealion-male": dict(dorsal="#b8935a", flank="#a8854f", ventral="#8a6c42", muzzle="#8e7048", flipper="#5a4430", crest="#b08c58", mane="#8f6c45", jit=0.05),
    "stellersealion-female": dict(dorsal="#a8855a", flank="#94744c", ventral="#6a553c", muzzle="#ad8c5e", flipper="#45362a", jit=0.05),
    "stellersealion-pup": dict(dorsal="#382c20", flank="#504032", ventral="#806a52", muzzle="#625040", flipper="#271e16", jit=0.05),
    "elephantseal-male": dict(dorsal="#6c6355", flank="#7c7262", ventral="#8f8571", muzzle="#7a6e5e", flipper="#4a4338", shield="#8f7a62", scars="#b08f7a", jit=0.06),
    "elephantseal-female": dict(dorsal="#7a7060", flank="#8a8070", ventral="#a39a86", muzzle="#8f8574", flipper="#5a5245", jit=0.05),
    # r2: the pup is the weaner (coordinator: a fat round sausage): the silver-grey coat after the black natal coat moults
    "elephantseal-pup": dict(dorsal="#6e6c66", flank="#8a877f", ventral="#a9a59a", muzzle="#7d7a73", flipper="#4a4843", jit=0.05),
}
# which shape a texture is painted for (its atlas)
SHAPE_OF = {"harborseal-male": "seal", "harborseal-female": "seal", "harborseal-pup": "sealpup",
            "elephantseal-male": "sealmale", "elephantseal-female": "seal", "elephantseal-pup": "sealweaner",
            "californiasealion-male": "sealionmale", "californiasealion-female": "sealion", "californiasealion-pup": "sealionpup",
            "stellersealion-male": "sealionstellermale", "stellersealion-female": "sealion", "stellersealion-pup": "sealionpup"}


def face_points(e, face, w_px, h_px, ab_shift=(0, 0, 0)):
    """Rest-pose model points (absolute, before centring) of the texel centres of one face: arrays (h_px, w_px, 3)."""
    c = FACE_DEF[face]
    sx, sy, sz = e.size
    org = np.array([e.box[0], e.box[2], e.box[4]])
    size = np.array([sx, sy, sz])
    corner = [org + np.array(p) * size for p in c]  # BL BR TR TL
    s = (np.arange(w_px) + 0.5) / w_px
    t = (np.arange(h_px) + 0.5) / h_px
    S_, T_ = np.meshgrid(s, t)
    bottom = corner[0][None, None, :] + (corner[1] - corner[0])[None, None, :] * S_[..., None]
    top = corner[3][None, None, :] + (corner[2] - corner[3])[None, None, :] * S_[..., None]
    return top + (bottom - top) * T_[..., None]


def _rotm(rot):
    ax, ay, az = (math.radians(v) for v in rot)
    rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    return rx @ ry @ rz


def world_points(e, ab, P):
    """The rest-pose points P of element e with its own and its parents' rotations applied (positive z droops the -x end)."""
    Q = np.asarray(P, float)
    el = e
    while el is not None:
        if any(el.rot):
            o = np.array(el.origin, float)
            Q = (Q - o) @ _rotm(el.rot).T + o
        el = ab.get(el.parent)
    return Q


def paint(kind, name, E, W, H, spec, length):
    """The skin PNG (2 texels a voxel) for one shape and one species form."""
    rng = np.random.default_rng(sum(map(ord, name)) * 7919)
    img = np.zeros((H * PPV, W * PPV, 4), float)
    col = {k: srgb(v) for k, v in spec.items() if isinstance(v, str)}
    spots = None
    if "spots" in spec:
        n, dk, rg = spec["spots"]
        srng = np.random.default_rng(11 + sum(map(ord, name)))
        n = int(n * 0.9)   # 1-2 px blotches and 3 px rings, irregular (run 47160: one-texel square dots)
        cx = srng.uniform(2.0, 30.0, n)
        cy = srng.uniform(1.0, 9.0, n)
        cz = srng.uniform(-5.0, 5.0, n)
        # run 26121: every spot came out as the same plus or X stamp. Now sizes from 1 to 3 texels, each stretched along its own
        # axes, rings with varied wall thickness and broken in places, and the spots in loose clusters (varied spacing)
        rad = srng.uniform(0.3, 1.0, n)
        ringed = (srng.random(n) < 0.4) & (rad > 0.62)
        clus = srng.integers(0, max(1, n // 4), n)
        ctr = np.stack([srng.uniform(2.0, 30.0, n), srng.uniform(1.0, 9.0, n), srng.uniform(-5.0, 5.0, n)], 1)
        mix = srng.random(n) < 0.5
        cx = np.where(mix, ctr[clus, 0] + srng.normal(0, 1.4, n), cx)
        cy = np.where(mix, ctr[clus, 1] + srng.normal(0, 1.0, n), cy)
        cz = np.where(mix, ctr[clus, 2] + srng.normal(0, 1.4, n), cz)
        stretch = srng.uniform(0.65, 1.45, (n, 3))
        inner = srng.uniform(0.4, 0.72, n)
        # run 53760: the smallest spots (about a texel round) came out as "+" and "x" stamps. Every spot at least 0.55 voxel now,
        # and each blotch gets a smaller lobe off to one side, so no mark is symmetric
        rad = np.maximum(rad, srng.uniform(0.55, 0.7, n))
        stretch = srng.uniform(0.55, 1.7, (n, 3))
        ang = srng.uniform(0, 2 * np.pi, n)
        el = srng.uniform(-0.8, 0.8, n)
        off = np.stack([np.cos(ang) * np.cos(el), np.sin(el), np.sin(ang) * np.cos(el)], 1) * (rad * srng.uniform(0.6, 1.0, n))[:, None]
        c0 = np.stack([cx, cy, cz], 1)
        lobe = ~ringed
        spots = (np.concatenate([c0, (c0 + off)[lobe]]), np.concatenate([rad, (rad * srng.uniform(0.45, 0.7, n))[lobe]]),
                 srgb(dk), srgb(rg), np.concatenate([ringed, np.zeros(lobe.sum(), bool)]),
                 np.concatenate([stretch, srng.uniform(0.55, 1.5, (lobe.sum(), 3))]), np.concatenate([inner, inner[lobe]]))
    pup = name.endswith("pup")
    oto = kind.startswith("sealion")
    ab = by_name(E)
    jit = spec.get("jit", 0.05)
    # the torso's top and belly line along x, smoothed: side faces of the torso blocks are countershaded by the height within
    # this profile, not by the absolute height, so the dorsal colour runs across the block seams onto the lower hip and the tail
    # (run 47160: a tone jump between the body boxes, the low hip box never reached the dorsal colour)
    TORSO = ("torsoChest", "torsoMid", "torsoHip", "tailBase", "collar", "collar2", "shield", "mane", "torsoChestTop")
    under_cap = {e.name[:-3] for e in E if e.name.endswith("Top")}
    # r2-7 (coordinator on run 50495: a hard vertical edge between the harbor seal's trunk segments; "one gradient, not per box",
    # as new-turtles painted its shells): the profile, the gradient, the spots and the grain of the trunk blocks are taken at the
    # texels' rest-pose positions with the blocks' tilts applied, so they run on across a joint between blocks tilted apart
    # (in each block's own untilted frame the same point on the flank came out at different heights)
    pxs = np.arange(-2.0, 42.0, 0.25)
    top = np.full(pxs.shape, np.nan)
    bot = np.full(pxs.shape, np.nan)
    for e in E:
        if e.name in TORSO and e.faces:
            xs_ = np.arange(e.box[0], e.box[1] + 1e-6, 0.1)
            for yy, fn in ((e.box[3], np.fmax), (e.box[2], np.fmin)):
                q = world_points(e, ab, np.stack([xs_, np.full_like(xs_, yy), np.zeros_like(xs_)], 1))
                idx = np.clip(np.rint((q[:, 0] - pxs[0]) / 0.25).astype(int), 0, len(pxs) - 1)
                arr = top if fn is np.fmax else bot
                for i_, v_ in zip(idx, q[:, 1]):
                    arr[i_] = fn(arr[i_], v_)
    ok, okb = ~np.isnan(top), ~np.isnan(bot)   # (tilted, a block's top and bottom edges cover different spans of x)
    top = np.interp(pxs, pxs[ok], top[ok])
    bot = np.interp(pxs, pxs[okb], bot[okb])
    kern = np.ones(17) / 17                     # 4 voxels
    top = np.convolve(np.pad(top, 8, mode="edge"), kern, "valid")
    bot = np.convolve(np.pad(bot, 8, mode="edge"), kern, "valid")
    for e in E:
        for f in e.faces:
            u1, v1, u2, v2 = e.uv[f]
            px0, py0, px1, py1 = int(round(u1 * PPV)), int(round(v1 * PPV)), int(round(u2 * PPV)), int(round(v2 * PPV))
            wpx, hpx = px1 - px0, py1 - py0
            if wpx <= 0 or hpx <= 0:
                continue
            P = face_points(e, f, wpx, hpx)
            P0 = P
            if e.name in TORSO:
                P = world_points(e, ab, P0)
            n = np.array(NORMAL[f], float)
            # height inside the part, 0 = belly side, 1 = back
            y0, y1 = e.box[2], e.box[3]
            ny = (P0[..., 1] - y0) / max(1e-6, y1 - y0)
            body_y = np.clip(P[..., 1] / (8.2 if not oto else 9.4), 0, 1)
            if e.name in TORSO:
                tp, bt = np.interp(P[..., 0], pxs, top), np.interp(P[..., 0], pxs, bot)
                body_y = np.clip((P[..., 1] - bt) / np.maximum(1.0, tp - bt), 0, 1)
            # countershading: dorsal above ~0.62 of body height (and always on top faces), ventral below ~0.28
            # r2-7 (review 5, rule 1): the head's tier tops too (the skull's strip beside its crown, the snout tiers' steps; the
            # sea lion head's strip beside its crown), so the tiers read as one sloping forehead, not nested frames
            ledge = f == "up" and (e.name in under_cap or e.name == "skull" or (oto and e.name == "head"))
            # r2-3: the strip of a capped block's top beside its cap: coloured and
            if ledge:                                  # shaded as the side below it, so it reads as one rounded flank, not a pale line
                k = body_y
            elif f == "up":
                k = np.ones_like(ny)
            elif f == "down":
                k = np.zeros_like(ny)
            else:
                k = body_y
                if e.name in TORSO and f in ("east", "west"):
                    # run 26121: the end faces of the tilted torso blocks show as thin strips between the segments; coloured as
                    # the side they sit against they read as dark seam lines, so their upper part takes the back's colour
                    k = np.maximum(k, np.clip(ny * 1.4 - 0.2, 0, 1))
            dorsal, flank, ventral = col["dorsal"], col["flank"], col["ventral"]
            lo = np.clip((0.55 - k) / 0.3, 0, 1)[..., None]
            hi = np.clip((k - 0.45) / 0.35, 0, 1)[..., None]
            c = flank[None, None, :] * (1 - lo) * (1 - hi) + ventral[None, None, :] * lo + dorsal[None, None, :] * hi
            c = c / np.maximum(1e-6, (1 - lo) * (1 - hi) + lo + hi)
            part = e.part
            if part == "chin":   # r2: the sea lion chin and throat in the belly tone, a step darker: it reads as a chin, not teeth
                c = c * 0.3 + col["ventral"][None, None, :] * 0.6 * 0.9 + col["muzzle"][None, None, :] * 0.1
            elif part in ("muzzle", "jaw"):
                m = col["muzzle"][None, None, :]
                c = c * 0.35 + m * 0.65 if kind not in ("seal", "sealpup", "sealweaner") else c * 0.45 + m * 0.55
            elif part == "muzzle1":   # the step between head and snout: half way, so the colour blends across the joint
                c = (c * 0.78 + col["muzzle"][None, None, :] * 0.22) * 0.5 + (c * 0.35 + col["muzzle"][None, None, :] * 0.65) * 0.5
            elif part == "flipper" and name.startswith("harborseal"):   # fore flippers: the body colour a step darker (run 22434: near-black)
                c = c * 0.72
            elif part == "flipper" and oto and e.name in ("foreL", "foreR"):
                # r2: the sea lion's upper fore flipper is furred like the body down to the wrist (a dark post read as a leg)
                m = col["flipper"][None, None, :]
                c = c * 0.6 + m * 0.4
            elif part == "flipper" and oto and e.name[:-1] in ("foreTip", "foreEnd"):
                # r2-3 (coordinator: leading edge darker, the flat lighter): the paddle's flat (up and down) a step lighter than
                # the bare flipper colour, its edges the flipper colour a step darker
                m = col["flipper"][None, None, :]
                c = (c * 0.35 + m * 0.65) if f in ("up", "down") else m * 0.8
            elif part in ("flipper", "hindflipper"):
                m = col["flipper"][None, None, :]
                c = (c * 0.15 + m * 0.85) * 0.9
            elif part == "head":
                c = c * 0.78 + col["muzzle"][None, None, :] * 0.22
                if kind in ("seal", "sealpup", "sealweaner"):
                    # r2-7: the muzzle colour fades back over the front of the skull, so the one muzzle step is no colour edge
                    w_ = (np.clip((ab["skull"].box[0] + 2.2 - P[..., 0]) / 2.2, 0, 1) * 0.35)[..., None]
                    c = c * (1 - w_) + col["muzzle"][None, None, :] * w_
            if part in ("head", "crest") and "crest" in ab and "crest" in col:
                # r2-7 (coordinator on run 50495: the crest a tan box on the head like a hat): the crest is mostly paint, a pale
                # forehead centred on the low crest box, fading back, forward and down into the dark head over two to three voxels
                cb = ab["crest"].box
                d_ = np.sqrt(((P[..., 0] - (cb[0] + cb[1]) / 2) / 3.0) ** 2 + ((P[..., 1] - cb[2] - 0.3) / 2.4) ** 2 + (P[..., 2] / 2.6) ** 2)
                pa = (np.clip(1.0 - d_, 0, 1) ** 0.9 * 0.75)[..., None]
                c = c * (1 - pa) + col["crest"][None, None, :] * pa
            elif part == "ear":
                c = c * 0.5 + col["flipper"][None, None, :] * 0.5
            elif part == "crest" and "crest" in col:
                c = c * 0.78 + col["muzzle"][None, None, :] * 0.22   # (as the head: the pale comes from the forehead fade below)
            elif part == "neck" and "mane" in col and name.startswith("steller") and "neck" in ab:
                # r2-7 (coordinator on run 50626): the Steller's mane darker toward the head, fading into the body colour toward
                # the chest (rule 5), along the neck from its root to the head
                nx1 = ab["neck"].box[1]
                nx0 = ab["neck2"].box[0] if "neck2" in ab else ab["neck"].box[0]
                t_ = np.clip((nx1 - P[..., 0]) / max(1e-6, nx1 - nx0), 0, 1)
                w_ = (0.1 + 0.45 * t_ * t_ * (3 - 2 * t_))[..., None]
                c = c * (1 - w_) + col["mane"][None, None, :] * w_
            elif part == "neck" and "mane" in col:
                c = c * 0.45 + col["mane"][None, None, :] * 0.55
            elif part == "trunk":
                c = c * 0.4 + col["shield"][None, None, :] * 0.6 if "shield" in col else c
                # r2: soft wrinkles across the hanging proboscis (a darker band every 1.5 voxels down it)
                wr = (np.floor(P[..., 1] * 1.35) % 2 == 0)
                c = c * np.where(wr, 0.86, 1.0)[..., None]
            elif part == "nose":
                c = np.broadcast_to(srgb("#1a1614"), c.shape).copy()
            elif part == "eye" and kind in ("sealpup", "sealweaner", "sealionpup"):
                c = c * 0.55   # r2-6 (review 5): the young's eye one dark-mid texel, about 0.55 of the head ground, no black
            elif part == "eye":
                c = np.broadcast_to(srgb("#16110f"), c.shape).copy()
            elif part == "tail":
                c = c * 0.5 + col["flipper"][None, None, :] * 0.5
            # elephant bull's chest shield: bare, pinkish and scarred, over the chest and neck sides
            if "shield" in col and part in ("neck", "chest", "chestCap") and f not in ("down",):
                sh = np.clip(1.0 - np.abs(P[..., 0] - 9.0) / 5.0, 0, 1) * np.clip(1 - k * 0.4, 0, 1)
                nz = vnoise(P, (1.6, 1.6, 1.6), 5)
                c = c * (1 - sh[..., None] * 0.7) + (col["shield"] * (0.85 + 0.3 * nz[..., None])) * sh[..., None] * 0.7
                scar = (vnoise(P, (3.5, 1.2, 3.5), 9) > 0.78) & (sh > 0.25)
                c[scar] = c[scar] * 0.5 + col["scars"] * 0.5
            # r2-5 (the rebuilt elephant bull: no flank boxes, the folds painted): heavy folds across the shield and the chest's
            # sides, one texel wide and about 20% darker (checklist 7), wavy, fading toward the belly and the back
            if kind == "sealmale" and part in ("neck", "chest") and f in ("north", "south"):
                wave = np.floor(P[..., 0] * 2 + 1.3 * np.sin(P[..., 1] * 0.8 + P[..., 0] * 0.3)).astype(int)
                fold = (wave % 5 == 0) & (k > 0.12) & (k < 0.9) & (vnoise(P, (0.8, 2.0, 0.8), 41) > 0.3)
                c[fold] = c[fold] * 0.8
            # sea lion bulls: pale fight scars, short streaks across the neck and the mane
            if "mane" in col and part == "neck" and f != "down":
                # r2: on the California bull's massive neck the streaks read as a pattern of pale patches: fewer and thinner there
                scar = (vnoise(P, (4.0, 0.9, 4.0), 13) > (0.80 if not name.startswith("californiasealion") else 0.87))
                c[scar] = c[scar] * 0.45 + srgb("#b89c80") * 0.55
            # fur grain: noise stretched along the body so strands read along it, plus a per-texel jitter
            g1 = vnoise(P, (0.55, 1.6, 1.6), 3)
            g2 = vnoise(P, (1.4, 3.2, 3.2), 4)
            L = 1.0 + 0.22 * (g1 - 0.5) + 0.14 * (g2 - 0.5)
            g = rng.random(L.shape)
            g = 0.55 * g + 0.45 * np.roll(g, 1, axis=1)          # pairs of texels: short strands along the face
            g = np.round((g - 0.5) * 4) / 4                       # stepped levels, as hand-pixelled fur
            amp = jit * (0.55 if part in ("flipper", "hindflipper", "nose", "eye") else 1.35)
            c = c * (L + 2 * amp * g)[..., None] + (90 * amp * g * (L > 0))[..., None] * np.clip(1 - c.mean(-1, keepdims=True) / 140, 0, 1)
            # (dark coats get an added step as well: a pure multiply leaves near-black fur flat)
            # wet sheen: a lighter band along the upper flank (side faces), broken by the grain
            if f in ("north", "south", "east", "west") and part not in ("eye", "nose", "flipper", "hindflipper"):
                # r2-3: the wet sheen softer and wider (with the caps, a narrow strong band read as a pale line along the flank)
                band = np.clip(1 - np.abs(body_y - (0.70 if oto else 0.64)) / 0.2, 0, 1)
                c = c * (1 + 0.1 * band * (g > 0))[..., None]
            if part in ("flipper", "hindflipper"):                # the paddle's outer edge a little paler, as bare skin
                edge = np.zeros(L.shape, bool)
                if f in ("up", "down"):
                    edge[:, -1:] = True
                c[edge] = c[edge] * 1.25
            # harbor seal: dark spots with pale rings, denser on the back
            if spots is not None and part not in ("eye", "nose"):
                cs, rad, dk, rg, ringed, stretch, inner = spots
                d = np.sqrt((((P[..., None, :] - cs[None, None, :, :]) / stretch[None, None, :, :]) ** 2).sum(-1))  # (h, w, n)
                wob = 0.6 + 0.8 * vnoise(P, (1.3, 1.3, 1.3), 21)[..., None]     # irregular outlines, not spheres
                r = d / (rad[None, None, :] * wob)
                back = np.clip((k - 0.2) / 0.4, 0, 1)
                keep = back > rng.uniform(0.0, 0.7, back.shape)               # sparser low on the flank, none on the belly
                blot = ((r < 1.0) & ~ringed[None, None, :]).any(-1) & keep
                broken = vnoise(P, (0.9, 0.9, 0.9), 33) > 0.28                     # rings broken in places
                ringm = ((r < 1.0) & (r > inner[None, None, :]) & ringed[None, None, :]).any(-1) & keep & broken
                halo = ((r >= 1.0) & (r < 1.35)).any(-1) & (back > 0.5) & ~blot & ~ringm
                c[halo] = c[halo] * 0.7 + rg * 0.3
                dark = blot | ringm
                c[dark] = dk * (0.85 + 0.3 * rng.random(dark.sum()))[:, None]
            # whisker dots on the muzzle's sides
            if part == "muzzle" and f in ("north", "south"):
                xs = np.floor(P[..., 0] * 1.4 + P[..., 1] * 0.0).astype(int)
                ys = np.floor(P[..., 1] * 1.4).astype(int)
                dots = ((xs % 2 == 0) & (ys % 2 == 0)) & (P[..., 0] > 0.4) & (P[..., 0] < 2.2)
                c[dots] = c[dots] * 0.78  # faint whisker pits, not dark blotches
            # run 4885 (the seal shape: harbor seal, elephant seal cow and pup): a round dog-like face. Two small dark nostrils in
            # a V on the top front of the snout, a thin mouth line across its front (not a slot), pale whisker pads on its sides
            # and front corners; the forward faces of the skull and the step a mid-tone, so the steps read as rounded
            if kind in ("seal", "sealpup", "sealweaner") and part == "muzzle":
                x0, y0, y1 = P[..., 0].min(), P[..., 1].min(), P[..., 1].max()
                az = np.abs(P[..., 2])
                pale = srgb("#d8d0c4") if name.startswith("harborseal") else col["muzzle"] * 1.08
                # run 18029: the front read as a smiley (the nostrils as eyes, the mouth line as a grin): no mouth line now,
                # the nostrils dark brown-grey slits at the top edge, and lighter whisker spots on the pads
                row = np.floor((P[..., 1] - y0) * 2).astype(int)
                spot = srgb("#ece6dc")
                # r2-6 (coordinator on run 21673: the harbor seal's muzzle a square pale plate with a nose dot): no pale plate; the
                # pads a shade paler than the face with darker whisker-pit dots, the front the muzzle's own colour with two dark
                # nostril commas (each one texel at the top edge and one lower and further in, the pair a narrow V as a seal's
                # nostrils), in a mid-dark brown, not black
                col_ = np.floor((P[..., 0] - x0) * 2).astype(int)
                if f in ("north", "south"):
                    c = c * 0.82 + pale * 0.18
                    ws = (P[..., 0] < x0 + 1.5) & ((row == 1) | (row == 3)) & (col_ % 2 == (row // 2) % 2)
                    c[ws] = c[ws] * 0.72
                if f == "west":
                    # r2-7 (the head one box and one muzzle step, rounded in paint): the front darker toward its edges
                    hwm = max(1e-6, az.max())
                    edge = np.maximum(az / hwm, np.abs(P[..., 1] - (y0 + y1) / 2) / max(1e-6, (y1 - y0) / 2))
                    c = c * (1 - 0.14 * np.clip((edge - 0.55) / 0.45, 0, 1))[..., None]
                    low = P[..., 1] < y0 + (y1 - y0) * 0.5
                    c[low] = c[low] * 0.9 + pale * 0.1
                    ws = (az > 0.95) & low & (row % 2 == 0)
                    c[ws] = c[ws] * 0.72
                    c[(P[..., 1] > y1 - 0.5) & (az > 0.5) & (az < 1.0)] = srgb("#4a3f38")
                if f == "up":   # each comma's tail curls back over the top (a lower texel in front read as a mouth: a face)
                    tail = (P[..., 0] < x0 + 0.5) & (az > 0.5) & (az < 1.0)
                    c[tail] = c[tail] * 0.6
            if kind in ("seal", "sealpup", "sealweaner") and f == "west" and part in ("muzzle1", "head"):
                c = c * SEAL_FRONT_K
            # eyes: a pale glint on the side face's upper front texel
            if part == "eye" and f in ("north", "south") and kind not in ("sealpup", "sealweaner", "sealionpup"):
                c[0:1, 0:1] = srgb("#5e5650")  # a dull wet glint: a white texel reads as a goggle at 2 texels a voxel
                if kind in ("seal", "sealpup", "sealweaner"):
                    c[0:1, 0:1] = srgb("#8c8680")   # run 10077: a 2 x 2 dark eye with one lighter catch-light texel
            # the underside of a face and its shade (vanilla fur has baked light: lighter top, darker sides and underside)
            # (the ledge in the side's own colour at 0.74 of its value: the game lights a top face about 1.35x the side beside it,
            # FAUNA brief, LEDGE_K)
            shade = 0.94 * 0.74 if ledge or (part == "crest" and f == "up") else {"up": 0.9, "down": 0.78}.get(f, 0.94)
            if e.name in TORSO and f in ("east", "west"):
                shade = 0.92  # tops darker than vanilla's bake: the noon sun lifts them to cream in game
            if e.part == "neck" and f in ("east", "west"):
                shade = 0.94 * 0.74   # r2-6: the neck segments' ends (the steps of the taper face up in the idle): at LEDGE_K
            c = c * shade
            # r2-6 (methodology review 5, "paint the volume"; coordinator on run 21673: the bull's forequarters a crate with a hard
            # dark top edge, the Steller's trunk boxes slabs with hard seams): the r2-4 dark band along the top of the sides is gone;
            # the trunk, neck and shield sides get one vertical value gradient instead, about +8 % at the back to -12 % at the belly,
            # over the whole body height (not per box), so the shading runs across the seams
            if oto and part == "neck" and f in ("north", "south") and "neck" in ab:
                # r2-7 (coordinator on run 50495: the cow's neck a smooth thick tapering column, its curve painted): across the
                # neck from the throat (-12 %) to the nape (+8 %), measured on the root segment's section for both segments so the
                # fade runs on across the joint, eased so the throat and nape edges darken and lighten softly
                nb_ = ab["neck"].box
                t_ = np.clip((P[..., 1] - nb_[2]) / (nb_[3] - nb_[2]), 0, 1)
                c = c * (0.88 + 0.20 * (t_ * t_ * (3 - 2 * t_)))[..., None]
            elif (e.name in TORSO or part in ("neck", "chest")) and f in ("north", "south", "east", "west"):
                c = c * (0.88 + 0.20 * body_y)[..., None]
            if e.name in TORSO and f == "up":
                # the back: lightest along the spine, a soft fall-off over the outer 40 % toward the flanks (no hard edge line)
                hw_ = max(1e-6, (e.box[5] - e.box[4]) / 2)
                c = c * (1.04 - 0.12 * np.clip((np.abs(P[..., 2]) / hw_ - 0.6) / 0.4, 0, 1))[..., None]
            if oto and e.name in ("torsoChest", "torsoHip") and f in ("north", "south"):
                # a darker rim on the back edge of the shoulder and the haunch (review 5); r2-7: soft (over 1.5 voxels, 8 % at
                # most, fading out toward the back and the belly), the sea lions only (on the seals' even spindle the r2-6
                # one-texel rim drew a hard vertical seam line down the flank, run 50495)
                fade = np.clip((P0[..., 0] - (e.box[1] - 1.5)) / 1.5, 0, 1) * np.clip(1 - np.abs(body_y - 0.5) / 0.4, 0, 1)
                c = c * (1 - 0.08 * fade)[..., None]
            c = np.clip(c, 0, 255)
            img[py0:py1, px0:px1, :3] = c
            img[py0:py1, px0:px1, 3] = 255
    out = np.clip(np.rint(img), 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------- build

def build():
    """Writes the shapes and textures; returns {kind: (E, length, W, H, anims)}."""
    SHAPES_DIR.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    built = {}
    for kind in ("seal", "sealmale", "sealpup", "sealweaner", "sealion", "sealionmale", "sealionstellermale", "sealionpup"):
        E, length = rig(kind)
        W, H = pack(E)
        anims = animations_json(kind, E)
        default_tex = {"sealpup": "harborseal-pup", "sealweaner": "elephantseal-pup", "sealionpup": "californiasealion-pup", "seal": "harborseal-male", "sealmale": "elephantseal-male", "sealion": "californiasealion-female", "sealionmale": "californiasealion-male", "sealionstellermale": "stellersealion-male"}[kind]
        shape = to_shape(E, length, W, H, f"{TEX_PREFIX}/{default_tex}", anims)
        (SHAPES_DIR / f"{kind}.json").write_text(json.dumps(shape, indent=1) + "\n", encoding="utf-8")
        built[kind] = (E, length, W, H, anims)
    for name, spec in TEX.items():
        kind = SHAPE_OF[name]
        E, length, W, H, _ = built[kind]
        paint(kind, name, E, W, H, spec, length).save(TEX_DIR / f"{name}.png", optimize=True)
    return built


def validate(built):
    errs = []
    for kind, (E, length, W, H, anims) in built.items():
        names = [e.name for e in E]
        if len(set(names)) != len(names):
            errs.append(f"{kind}: duplicate element names")
        n_anim = sum(1 for e in E if e.animated)
        if n_anim >= 46:
            errs.append(f"{kind}: {n_anim} animated elements (limit 45)")
        for e in E:
            for f, (u1, v1, u2, v2) in e.uv.items():
                if u1 < 0 or v1 < 0 or u2 > W + 1e-6 or v2 > H + 1e-6:
                    errs.append(f"{kind}: {e.name}.{f} uv outside the atlas")
        codes = {a["code"] for a in anims}
        for need in ("idle", "rest", "sleep", "stand", "walk", "run", "swim", "swimfast", "bark", "hurt", "die"):
            if need not in codes:
                errs.append(f"{kind}: no animation {need}")
        print(f"{kind}: {len(E)} elements ({n_anim} animated), atlas {W}x{H} voxels = {W * PPV}x{H * PPV} px, length {length}")
    return errs


if __name__ == "__main__":
    # 2026-12-21 rework (pinnipeds-f3.md): the shapes and skins come from make_pinniped3.py now; this file keeps the helpers other
    # families import, and the old rig() above only for reference. Running it writes the rework's files, not the old ones.
    import make_pinniped3
    sys.exit(make_pinniped3.main())
    b = build()
    errs = validate(b)
    for e in errs:
        print("ERROR", e)
    sys.exit(1 if errs else 0)
