"""Otters (North American river otter, sea otter): shapes, animations and skins (fauna push 2026-12-14, agent new-otters;
docs/reviews/graphics/otters-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters.py          # writes shapes and textures
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters_entity.py   # entities, creature items, lang
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters_sheet.py    # offline sheets (reference/photos/graphics/otters/)

Vanilla has no mustelid, so the rigs are built here as vanilla-format entity shapes, the way make_pinniped.py builds the seals
(the primitives El / pack / to_shape / keyframes / vnoise / face_points are copied from it, not imported: that file belongs to
the pinniped agent and changes under us). Box count and texel density are vanilla's raccoon's (about 20 boxes, 2 texels a voxel).

  riverotter  Lontra canadensis, ~1.1 m with the tail: a long low sleek body on short legs, the back humped over the hips, a
              small flat broad head with tiny ears, a thick tail tapering from a wide base, broad webbed feet; dark brown with
              a pale grey-brown throat and cheeks. Lopes on land, swims with the head up.
  seaotter    Enhydra lutris, ~1.3 m: a heavy barrel body, a big round blunt head (frosted pale grey on old males), a short
              flattened tail, small mitten fore paws, large flipper-like hind feet. Floats on its back (the "floatback" pose).
  *pup        the same plan with a bigger head, a shorter body and tail (the entity's size scales the whole).

Shape space as vanilla's fox and hare: the animal faces -X, +Y up, left +Z, 16 units to the block; the model stands on y = 0,
centred on (8, 8). Elements (the contract with the animations): body (root, the torso's middle) > chest > neck > head >
(muzzle, jaw, earL, earR); chest > foreL > forePawL (and R); body > hip > tail1 > tail2 [> tail3]; hip > hindL > hindFootL (and R).

Skins are painted in 3D (make_pinniped.py's method): every texel knows its rest-pose point on the model, so the countershading,
the pale throat, the frosted head and the fur grain run across the box seams.
"""
import json
import os
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402

SHAPES_DIR = CONTENT / "shapes" / "entity" / "animal" / "otter"
TEX_DIR = CONTENT / "textures" / "entity" / "animal" / "otter"
if os.environ.get("OTTERS_OUT"):   # a scratch folder (offline checks while a rig run builds the working tree)
    SHAPES_DIR = TEX_DIR = Path(os.environ["OTTERS_OUT"])
TEX_PREFIX = f"{CONTENT_DOMAIN}:entity/animal/otter"
PPV = 2  # texels per voxel, as vanilla's raccoon and fox
TAU = 2 * math.pi
FACES = ("north", "east", "south", "west", "up", "down")

# ---------------------------------------------------------------- geometry (copied from make_pinniped.py)

FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}  # BL, BR, TR, TL seen from outside (the game's cube tessellation)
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


def mirror_box(b):
    return (b[0], b[1], b[2], b[3], -b[5], -b[4])


def pack(E, width=32):
    """A box UV net per element (width 2(w+d), height d+h voxels), packed in rows. Returns (W, H) in voxels."""
    items = []
    for e in E:
        if not e.faces:
            continue
        w, h, d = e.size
        items.append((d + h, 2 * (w + d), e))
    items.sort(key=lambda t: (-t[0], -t[1]))
    x = y = rowh = 0.0
    for nh, nw, e in items:
        nw, nh = math.ceil(nw * 2 + 0.5) / 2, math.ceil(nh * 2 + 0.5) / 2   # half a voxel (a texel) of gutter
        if x + nw > width:
            x, y, rowh = 0.0, y + rowh, 0.0
        w, h, d = e.size
        u0, v0 = x, y
        e.uv = {
            "up": [u0 + d, v0, u0 + d + w, v0 + d], "down": [u0 + d + w, v0, u0 + d + 2 * w, v0 + d],
            "west": [u0, v0 + d, u0 + d, v0 + d + h], "north": [u0 + d, v0 + d, u0 + d + w, v0 + d + h],
            "east": [u0 + d + w, v0 + d, u0 + 2 * d + w, v0 + d + h], "south": [u0 + 2 * d + w, v0 + d, u0 + 2 * d + 2 * w, v0 + d + h],
        }
        x += nw
        rowh = max(rowh, nh)
    return int(width), int(math.ceil((y + rowh) / 4) * 4)


def to_shape(E, length, W, H, texture, animations):
    """The vanilla-format shape JSON: absolute boxes become parent-relative ones, the model centred on (8, 8)."""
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
        if e.parent is None:   # the "Center" attachment point FloatUpWhenStuck looks for
            el["attachmentpoints"] = [{"code": "Center", "posX": round((e.box[1] - e.box[0]) / 2, 3), "posY": round((e.box[3] - e.box[2]) / 2, 3),
                                       "posZ": round((e.box[5] - e.box[4]) / 2, 3), "rotationX": 0, "rotationY": 0, "rotationZ": 0}]
        if kids.get(e.name):
            el["children"] = [node(c) for c in kids[e.name]]
        return el

    return {"editor": {"allAngles": True, "entityTextureMode": True}, "textureWidth": W, "textureHeight": H,
            "textureSizes": {"skin": [W, H]}, "textures": {"skin": texture},
            "elements": [node(e) for e in kids[None]], "animations": animations}


# ---------------------------------------------------------------- rigs

KINDS = ("riverotter", "riverotterpup", "seaotter", "seaotterpup")

# per kind: torso segments (x0, x1, ybottom, ytop, halfwidth) for chest, body, hip; neck; head; muzzle; jaw; ear;
# tail segments; legs (fore: upper (x0, x1, ytop), paw (x0, x1, h, halfwidth, zc)); hind likewise
RIG = {
    # r2 (coordinator verdict on run 65402): the back one line from neck to tail root (segment tops flush, widths alike), each
    # torso segment bevelled (BEVEL: a narrower strip on top, and under the sea otter, so the cross-section reads round), short
    # legs on wider, flatter paws
    "riverotter": dict(
        # r8 (coordinator, run 49791; photos/riverotter-side.jpg, numbers in otters-r1.md): legs short and thick (the belly
        # 1.05 over the ground, was 1.5: the photo's belly clearance is 0.1-0.2 of the trunk's depth on a slope, 0.36 here;
        # everything above the legs 0.45 lower), legs 1.6-1.7 long and 1.34-1.54 wide (were 0.9-1.2 by 0.84-1.04)
        chest=(4.6, 8.0, 1.05, 3.97, 1.55), body=(7.7, 10.9, 0.95, 4.07, 1.6), hip=(10.6, 13.1, 1.1, 4.17, 1.55),
        # the head (r8, run 49791: head, muzzle and nose telescoped like a platypus): one broad flat box, wider than the neck
        # (hw 1.5 over 1.3), 3.6 from the nose to the skull's back (photo: length / width about 1.0), the muzzle one texel
        # narrower a side and 0.35 of the head's length (photo 0.31), a voxel under the forehead; no crown, rounded in paint
        neck=(2.7, 5.0, 1.5, 3.8, 1.3), head=(1.25, 3.6, 1.6, 3.6, 1.5), muzzle=(0.0, 1.25, 1.6, 2.6, 1.0),
        jaw=(0.1, 2.3, 1.25, 1.67, 0.9), ear=(2.9, 3.4, 3.4, 4.0, 0.95, 0.35),
        tail=[(12.7, 15.1, 2.1, 4.0, 1.25, -9), (14.9, 17.3, 2.35, 3.7, 0.85, -5), (17.1, 19.4, 2.6, 3.4, 0.45, -4)],
        fore=(5.3, 6.9, 0.4, 1.65, 0.67, 1.0), forepaw=(4.9, 7.0, 0.0, 0.42, 0.75, 1.0),
        hind=(11.2, 12.9, 0.4, 2.25, 0.77, 1.0), hindfoot=(10.3, 13.0, 0.0, 0.45, 0.85, 1.05),
        bevel=dict(top=None, bottom=None, head=None, neck=None)),
    "seaotter": dict(
        # r7 overlay (flat side render over seaotter-side.jpg, trunk lengths matched): the trunk about 20 % too deep for its
        # length; the tops 0.5 lower
        chest=(5.4, 10.0, 1.05, 4.7, 2.45), body=(9.6, 14.4, 0.95, 4.8, 2.55), hip=(14.0, 17.3, 1.35, 4.3, 2.15),
        # r7 (run 43750: "a long pale tube"; photo ratios in otters-r1.md): the muzzle 30 % shorter (0.95 from 1.35, 0.6 ahead
        # of the face), the head widest at the cheeks (hw 1.95 over a neck of 1.6) and 3.4 long behind the muzzle tip... nose to
        # skull back 4.1 x 3.9 wide x 3.05 high (photo: length/width 1.13, length/height 1.43); the ear at 0.9 of the length
        neck=(3.4, 5.9, 1.55, 4.45, 1.6), head=(0.8, 4.3, 1.6, 4.65, 1.95), muzzle=(0.2, 1.15, 1.7, 3.3, 1.3),
        jaw=(0.45, 2.6, 1.35, 1.75, 1.0), ear=(3.7, 4.12, 4.1, 4.45, 1.5, 0.3),
        tail=[(16.8, 19.3, 2.15, 3.55, 1.45, -6), (19.1, 21.4, 2.3, 3.25, 1.2, -4)],
        fore=(6.7, 7.6, 0.5, 1.6, 0.45, 1.75), forepaw=(6.4, 7.7, 0.0, 0.66, 0.56, 1.75),
        hind=(14.5, 15.9, 0.36, 2.2, 0.62, 1.85), hindfoot=(14.15, 17.65, 0.0, 0.4, 1.08, 2.25),
        bevel=dict(top=None, bottom=None, head=(0.5, 0.5), neck=None),
        # r8 (run 49791: the pale face a flat disc): the head's front half-voxel a separate face box one texel lower and one
        # texel in at the sides, so the face's edge is rounded
        face_drop=True),
}


def _pup(base, head_k, body_k, tail_k, leg_k):
    """A pup's proportions from the adult's: the head (and neck) scaled by head_k about its own back, the torso shortened by
    body_k, the tail by tail_k, the legs by leg_k (heights). The whole model is then scaled down by the entity's size."""
    P = json.loads(json.dumps(base))
    hx = P["neck"][1]                       # the head and neck hang off the chest's front: scale them about that point

    def sx(x, k, about):
        return about + (x - about) * k
    # torso: shorten each segment about the chest front
    c0 = P["chest"][0]
    for k in ("chest", "body", "hip"):
        x0, x1, yb, yt, hw = P[k]
        P[k] = (sx(x0, body_k, c0), sx(x1, body_k, c0), yb, yt, hw)
    end = P["hip"][1]
    old_end = base["hip"][1]
    for k in ("neck", "head", "muzzle", "jaw"):
        v = list(P[k])
        v[0], v[1] = sx(v[0], head_k, hx), sx(v[1], head_k, hx)
        ymid = (v[2] + v[3]) / 2
        v[2], v[3] = ymid + (v[2] - ymid) * head_k, ymid + (v[3] - ymid) * head_k
        v[4] = v[4] * head_k
        P[k] = tuple(v)
    e = list(P["ear"])
    e[0], e[1] = sx(e[0], head_k, hx), sx(e[1], head_k, hx)
    P["ear"] = tuple(e)
    sh = end - old_end
    t = []
    t0 = P["tail"][0][0] + sh
    for x0, x1, yb, yt, hw, rz in P["tail"]:
        t.append((t0 + (x0 + sh - t0) * tail_k, t0 + (x1 + sh - t0) * tail_k, yb, yt, hw, rz))
    P["tail"] = t
    for k in ("fore", "forepaw", "hind", "hindfoot"):
        v = list(P[k])
        if k in ("hind", "hindfoot"):
            v[0], v[1] = sx(v[0], body_k, c0), sx(v[1], body_k, c0)
        else:
            v[0], v[1] = sx(v[0], body_k, c0), sx(v[1], body_k, c0)
        if k in ("fore", "hind"):
            v[2] = v[2]
            v[3] = v[2] + (v[3] - v[2]) * leg_k
        P[k] = tuple(v)
    return P


RIG["riverotterpup"] = _pup(RIG["riverotter"], 1.28, 0.86, 0.78, 1.0)
RIG["seaotterpup"] = _pup(RIG["seaotter"], 1.3, 0.84, 0.8, 1.0)


def rig(kind):
    """The element list and model length of one shape (see the module docstring for the hierarchy)."""
    P = RIG[kind]
    sea = kind.startswith("seaotter")
    E = []

    def add(name, parent, box, origin=None, part="body", faces=FACES):
        e = El(name, parent, box, origin, part, faces)
        E.append(e)
        return e

    BV = P.get("bevel") or {}
    tb, bb = BV.get("top"), BV.get("bottom")

    def seg(k, bev=True):
        """A torso segment's main box: with the bevels its top (and bottom) come in by the strip's height."""
        x0, x1, yb, yt, hw = P[k]
        if bev and tb:
            yt -= tb[0]
        if bev and bb:
            yb += bb[0]
        return (x0, x1, yb, yt, -hw, hw)

    bx = P["body"]
    add("body", None, seg("body"), ((bx[0] + bx[1]) / 2, (bx[2] + bx[3]) / 2, 0))
    cx = P["chest"]
    # the chest's back end sits inside the body: its east face is hidden (an exposed sliver lights up as a line, equids 380cfb76)
    add("chest", "body", seg("chest"), (cx[1] - 0.3, (cx[2] + cx[3]) / 2, 0), faces=("north", "south", "west", "up", "down"))
    hx = P["hip"]
    add("hip", "body", seg("hip"), (hx[0] + 0.3, (hx[2] + hx[3]) / 2, 0), faces=("north", "east", "south", "up", "down"))
    # the caps (checklist item 10, FAUNA-2026-12-14.md): one continuous cap along each run of segments that share a back line
    # (CAPS in RIG; separate caps per segment made ledge lines in game, new-mustelids run 2), a child of the group's root
    # segment, as high as the group's highest top and reaching 0.8 down into the segments so a flexing spine opens no slit.
    # The segments' own tops (and bottoms) differ by at least 0.1, so their ledges never share a plane
    # r6 (checklist 10, "a cap must not span two animated elements"; run 52257: the sea otter's chest-body cap stood off the
    # hunched chest as a plank): within a group each segment carries its own cap, all at the group's height and width, cut
    # at the joint's pivot (a child's pivot: chest x1 - 0.3, hip x0 + 0.3) and meeting flush there, the inner ends unfaced
    piv = {"chest": P["chest"][1] - 0.3, "hip": P["hip"][0] + 0.3}
    for grp in P.get("caps", [("chest", "body", "hip")]):
        yt, yb = max(P[k][3] for k in grp), min(P[k][2] for k in grp)
        hw = min(P[k][4] for k in grp)
        for i, k in enumerate(grp):
            x0 = P[k][0] if i == 0 else piv.get(k, piv.get(grp[i - 1]))
            x1 = P[k][1] if i == len(grp) - 1 else piv.get(k, piv.get(grp[i + 1]))
            fc = ["north", "south"] + (["west"] if i == 0 else []) + (["east"] if i == len(grp) - 1 else [])
            if tb:
                add("cap" + k.capitalize(), k, (x0, x1, yt - tb[0] - 0.8, yt, -(hw - tb[1]), hw - tb[1]), faces=tuple(fc + ["up"]))
            if bb:
                add("belly" + k.capitalize(), k, (x0, x1, yb, yb + bb[0] + 0.8, -(hw - bb[1]), hw - bb[1]), faces=tuple(fc + ["down"]))
    n = P["neck"]
    nb = BV.get("neck")
    ny1 = n[3] - (nb[0] if nb else 0)
    add("neck", "chest", (n[0], n[1], n[2], ny1, -n[4], n[4]), (n[1] - 0.4, (n[2] + n[3]) / 2, 0), part="neck",
        faces=("north", "south", "west", "up", "down"))
    if nb:
        add("neckTop", "neck", (n[0], n[1], ny1, n[3], -(n[4] - nb[1]), n[4] - nb[1]), part="neck", faces=("north", "south", "west", "up"))
    h = P["head"]
    hb = BV.get("head")
    hy1 = h[3] - (hb[0] if hb else 0)
    fd = 0.5 if P.get("face_drop") else 0.0
    add("head", "neck", (h[0] + fd, h[1], h[2], hy1, -h[4], h[4]), (h[1] - 0.3, (h[2] + h[3]) / 2, 0), part="head")
    if fd:
        add("face", "head", (h[0], h[0] + fd, h[2], hy1 - 0.5, -(h[4] - 0.5), h[4] - 0.5), part="head",
            faces=("north", "south", "west", "up", "down"))
    if hb:   # the round crown: the sea otter's blunt head is not a cube
        # one texel high, inset on every side, front and back included (brief, methodology review 5: a taper step)
        add("headTop", "head", (h[0] + hb[1], h[1] - hb[1], hy1, h[3], -(h[4] - hb[1]), h[4] - hb[1]), part="head")
    m = P["muzzle"]
    add("muzzle", "head", (m[0], m[1] + 0.25, m[2], m[3], -m[4], m[4]), part="muzzle", faces=("north", "south", "west", "up", "down"))
    j = P["jaw"]
    add("jaw", "head", (j[0], j[1], j[2], j[3], -j[4], j[4]), (j[1], j[3], 0), part="jaw")
    e0, e1, ey0, ey1, ez, ew = P["ear"]
    # on the head's top edge (the pup's bigger head carries them up); with a crown, low on its shoulder at the sides
    ey0, ey1 = hy1 - (0.15 if hb else 0.2), hy1 - (0.15 if hb else 0.2) + (ey1 - ey0)
    for side, sfx in ((1, "L"), (-1, "R")):
        hw = h[4]
        b = (e0, e1, ey0, ey1, hw - ew * 0.6, hw + ew * 0.4)
        add("ear" + sfx, "head", b if side > 0 else mirror_box(b), ((e0 + e1) / 2, ey0, (hw - 0.1) * side), part="ear")
    # tail: a chain, each segment a child of the one before, each drooping a little more
    prev = "hip"
    for i, (x0, x1, yb, yt, hw, rz) in enumerate(P["tail"]):
        t = add(f"tail{i + 1}", prev, (x0, x1, yb, yt, -hw, hw), (x0 + 0.2, (yb + yt) / 2, 0), part="tail",
                faces=FACES if i == len(P["tail"]) - 1 else ("north", "south", "up", "down", "east") if i == 0 else FACES)
        t.rot = (0, 0, rz)
        if sea:   # the sea otter's tail is a flat paddle: its sides are thin, painted as the edge
            pass
        prev = t.name
    # legs
    fx0, fx1, fy0, fy1, fhw, fz = P["fore"]
    px0, px1, py0, py1, phw, pz = P["forepaw"]
    hx0, hx1, hy0, hy1, hhw, hz = P["hind"]
    qx0, qx1, qy0, qy1, qhw, qz = P["hindfoot"]
    for side, sfx in ((1, "L"), (-1, "R")):
        b = (fx0, fx1, fy0, fy1, fz - fhw, fz + fhw)
        add("fore" + sfx, "chest", b if side > 0 else mirror_box(b), ((fx0 + fx1) / 2, fy1 - 0.2, fz * side), part="leg",
            faces=("north", "east", "south", "west", "down"))
        b = (px0, px1, py0, py1, pz - phw, pz + phw)
        add("forePaw" + sfx, "fore" + sfx, b if side > 0 else mirror_box(b), ((fx0 + fx1) / 2, py1, pz * side), part="paw")
        b = (hx0, hx1, hy0, hy1, hz - hhw, hz + hhw)
        add("hind" + sfx, "hip", b if side > 0 else mirror_box(b), ((hx0 + hx1) / 2, hy1 - 0.25, hz * side), part="leg",
            faces=("north", "east", "south", "west", "down"))
        b = (qx0, qx1, qy0, qy1, qz - qhw, qz + qhw)
        f = add("hindFoot" + sfx, "hind" + sfx, b if side > 0 else mirror_box(b), ((hx0 + hx1) / 2, qy1, qz * side), part="foot")
        if sea:   # flipper-like hind feet splay out and back
            f.rot = (0, -14 * side, 0)
            # the broad webbed end of the flipper (coordinator, run 61394: flat planks), a little wider than the foot and lifted
            # off its sole so no faces share a plane; the toes painted along it
            b = (qx1 - 0.3, qx1 + 0.7, qy0 + 0.05, qy1 - 0.08, qz - qhw - 0.3, qz + qhw + 0.3)
            add("hindToes" + sfx, "hindFoot" + sfx, b if side > 0 else mirror_box(b), part="foot")
    minx = min(e.box[0] for e in E)
    for e in E:
        e.box[0] -= minx
        e.box[1] -= minx
        e.origin = (e.origin[0] - minx, e.origin[1], e.origin[2])
    return E, max(e.box[1] for e in E)


def by_name(E):
    return {e.name: e for e in E}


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


LEFT, RIGHT = 1, -1


def legs(d, fl, fr, hl, hr, fpl=0.0, fpr=0.0, hfl=0.0, hfr=0.0):
    """Leg swings (rotZ: + swings the foot forward, toward -x) and paw / foot flexes."""
    d["foreL"], d["foreR"] = dict(rz=fl), dict(rz=fr)
    d["hindL"], d["hindR"] = dict(rz=hl), dict(rz=hr)
    d["forePawL"], d["forePawR"] = dict(rz=fpl), dict(rz=fpr)
    d["hindFootL"], d["hindFootR"] = dict(rz=hfl), dict(rz=hfr)
    return d


def _rot(rx, ry, rz):
    """The renderer's and the game's element rotation, Rx @ Ry @ Rz (degrees)."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return X @ Y @ Z


def body_pose(kind, rx=0.0, ry=0.0, rz=0.0, about=None, lift=(0.0, 0.0, 0.0), **extra):
    """The root's pose for a rotation that keeps the point `about` (absolute rest-pose model coordinates, before the nose shift)
    where it was, then moves the whole by `lift` (world voxels). An animation offset is in the element's rotated frame (the
    renderer: T(origin) R T(from - origin + offset)), so the offset is R^T (Q - O) - (Q - O) + R^T lift."""
    P = RIG[kind]
    b = P["body"]
    O = np.array([(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, 0.0])
    Q = np.array(about if about is not None else O, float)
    R = _rot(rx, ry, rz)
    off = R.T @ (Q - O) - (Q - O) + R.T @ np.array(lift, float)
    d = dict(rx=rx, ry=ry, rz=rz, ox=float(off[0]), oy=float(off[1]), oz=float(off[2]))
    d.update(extra)
    return d


def mk(kind):
    """{code: (frames, loop, fn(t) -> {element: {rx, ry, rz, ox, oy, oz, sx, sy, sz}})}.
    Signs (checked in the offline renders, as the game turns elements): rotZ + tips a part that points to -x (body, neck, head)
    nose DOWN, and a tail (pointing to +x) tip UP; rotZ + swings a leg's foot BACKWARD (toward the tail); rotY + swings a nose to
    the animal's left (+z); rotX 180 on the root puts it on its back."""
    sea = kind.startswith("seaotter")
    P = RIG[kind]
    A = {}
    ntail = len(P["tail"])
    hind_foot = ((P["hind"][0] + P["hind"][1]) / 2, 0.2, 0.0)      # where the hind feet stand (the rearing pivot)

    def tail(d, amp_y, amp_z, t, lag=0.12, base=0.0):
        for i in range(ntail):
            d[f"tail{i + 1}"] = dict(ry=amp_y * S(t - lag * (i + 1)), rz=base + amp_z * S(t - lag * (i + 1)))
        return d

    def breathe(s):
        return dict(sx=1, sy=1 + s, sz=1 + s * 0.8)

    # --- idle (land, default): breathing, the head looks about; the river otter's back humped over the hips, head carried low
    def idle(t):
        look = S(t) * (0.6 + 0.4 * S(2 * t + 0.2))
        if sea:
            # the sea otter ashore hunches (coordinator, run 61394: a flat plank): the back arched, highest over the hips, the
            # chest and head carried low, the hip and tail drooping behind; the legs turned back to stand plumb
            d = {"body": breathe(0.025 * S(2 * t)), "chest": dict(rz=5), "hip": dict(rz=-10),
                 "neck": dict(rz=5 + 2 * S(t * 2), ry=10 * look), "head": dict(rz=-4 + 3 * S(2 * t + 0.3), ry=16 * look),
                 "jaw": dict(rz=0.5)}
            tail(d, 6, 2, t * 1.0, base=-4)
            legs(d, -7, -7, 12, 12)
            return d
        d = {"body": breathe(0.025 * S(2 * t)), "chest": dict(rz=2),
             "neck": dict(rz=-4 + 2 * S(t * 2), ry=10 * look), "head": dict(rz=4 + 3 * S(2 * t + 0.3), ry=16 * look),
             "jaw": dict(rz=0.5)}
        tail(d, 6, 2, t * 1.0)
        legs(d, -2, -2, 2, 2)
        return d
    A["idle"] = (100, True, idle)

    # --- walk / run: the otter's lope, a bound. arch > 0: the hind feet reach forward under the humped back while the fore legs
    #     push back; arch < 0: the body stretches out, fore paws reaching forward, hind legs pushing back
    def lope(a):
        def fn(t):
            arch = S(t)
            d = {"body": dict(oy=0.3 * a * max(0.0, S(2 * t + 0.1)), rz=2 * a * arch),
                 "chest": dict(rz=6 * a * arch), "hip": dict(rz=-9 * a * arch),
                 "neck": dict(rz=-4 - 5 * a * arch), "head": dict(rz=4 + 2 * a * arch), "jaw": dict(rz=0.5)}
            tail(d, 3 * a, 6 * a, t + 0.3, 0.1, base=2)
            fore = 34 * a * S(t + 0.1)
            hind = -38 * a * S(t - 0.05)
            legs(d, fore, fore * 0.92, hind, hind * 0.92,
                 18 * a * max(0, S(t + 0.1)), 18 * a * max(0, S(t + 0.1)), 16 * a * max(0, -S(t - 0.05)), 16 * a * max(0, -S(t - 0.05)))
            return d
        return fn
    A["walk"] = (30, True, lope(0.75 if not sea else 0.55))
    A["run"] = (18, True, lope(1.2 if not sea else 0.9))

    # --- swim: belly down, the head held up out of the water, a body wave from the chest to the tail (otters swim by a vertical
    #     undulation), the fore legs tucked back along the chest, the hind feet kicking together
    def swimmer(amp):
        def fn(t):
            d = {"body": dict(rz=-3 + 2 * amp * S(t), oy=0.2 * amp * S(t + 0.25)),
                 "chest": dict(rz=-3 + 3 * amp * S(t + 0.1)), "hip": dict(rz=6 * amp * S(t - 0.15)),
                 "neck": dict(rz=-16 - 3 * amp * S(t + 0.2)), "head": dict(rz=10 + 3 * amp * S(t + 0.2)), "jaw": dict(rz=0.5)}
            for i in range(ntail):
                d[f"tail{i + 1}"] = dict(rz=(8 + 4 * i) * amp * S(t - 0.25 - 0.12 * i))
            legs(d, 64 + 8 * amp * S(t), 64 + 8 * amp * S(t + 0.5), 62 + 24 * amp * S(t - 0.2), 62 + 24 * amp * S(t - 0.2),
                 20, 20, 10 + 24 * amp * S(t - 0.3), 10 + 24 * amp * S(t - 0.3))
            return d
        return fn
    A["swim"] = (30, True, swimmer(1.0))
    A["swimfast"] = (18, True, swimmer(1.7))

    if sea:
        # --- floatback (idle afloat, the signature pose; also triggered by the Idle+Swim controls): on its back, the chest and belly
        #     out of the water, the head raised to look past its chest, the fore paws held together on the chest (now and then
        #     rubbing the face), the big hind feet lifted out of the water at the far end, the flat tail trailing, a slow bob.
        #     rotX 180 turns the frame over: from here a rotZ + lifts a part in the world.
        def floatback(t, bob=True):
            groom = bump(t, 0.55, 0.62, 0.8, 0.88)
            rub = groom * S(6 * t)
            d = {"body": body_pose(kind, rx=180, rz=-2.0 * S(t + 0.2) if bob else 0.0, lift=(0, FLOAT_LIFT[kind] + (0.12 * S(t) if bob else 0), 0)),
                 "chest": dict(rz=8 + 6 * groom), "neck": dict(rz=30 + 12 * groom, ry=12 * S(t) * (1 - groom)),
                 "head": dict(rz=-16 + 14 * groom, ry=10 * S(t + 0.3) * (1 - groom)), "jaw": dict(rz=0.5),
                 "hip": dict(rz=4), "tail1": dict(rz=6 + 3 * S(t)), "tail2": dict(rz=-2)}
            legs(d, 100 - 40 * groom + 8 * rub, 100 - 40 * groom - 8 * rub, -24 + 4 * S(t + 0.4), -24 + 4 * S(t + 0.9),
                 -30 - 10 * groom, -30 - 10 * groom, -20 + 6 * S(t + 0.3), -20 + 6 * S(t + 0.8))
            d["foreL"]["rx"], d["foreR"]["rx"] = 22, -22
            d["hindL"]["rx"], d["hindR"]["rx"] = -10, 10
            return d
        A["floatback"] = (120, True, floatback)

        # --- swimback: moving on its back, sculling with the hind feet and the tail
        def swimback(t):
            d = floatback(0.1, bob=False)
            d["body"] = body_pose(kind, rx=180, rz=1.5 * S(t), lift=(0, FLOAT_LIFT[kind], 0))
            d["neck"]["ry"] = 0
            d["head"]["ry"] = 0
            for s, n in ((0.0, "L"), (0.5, "R")):
                d["hind" + n]["rz"] = -24 + 24 * S(t + s)
                d["hindFoot" + n]["rz"] = -20 + 22 * S(t + s + 0.15)
            d["tail1"] = dict(rz=6 + 10 * S(t - 0.2))
            d["tail2"] = dict(rz=-2 + 10 * S(t - 0.35))
            return d
        A["swimback"] = (36, True, swimback)
    else:
        # --- swimidle (afloat and still, Idle+Swim controls): the head up, treading water with all four feet
        def swimidle(t):
            d = {"body": dict(rz=-7, oy=0.15 * S(t)), "chest": dict(rz=-4), "neck": dict(rz=-18), "head": dict(rz=12, ry=18 * S(t)),
                 "jaw": dict(rz=0.5), "hip": dict(rz=3)}
            tail(d, 8, 6, t)
            legs(d, 20 + 30 * S(2 * t), 20 + 30 * S(2 * t + 0.5), 30 + 30 * S(2 * t + 0.5), 30 + 30 * S(2 * t), 0, 0, -10, -10)
            return d
        A["swimidle"] = (48, True, swimidle)

    # --- stand: the river otter rears up on its hind feet to look about (the "periscope"), the tail as a prop behind; the sea
    #     otter sits up hunched on its haunches
    def stand(t):
        look = S(t) * (0.5 + 0.5 * S(2 * t))
        if sea:
            d = {"body": body_pose(kind, rz=-30, about=hind_foot), "chest": dict(rz=-8), "neck": dict(rz=14, ry=12 * look),
                 "head": dict(rz=18, ry=16 * look), "hip": dict(rz=24), "jaw": dict(rz=0.5), "tail1": dict(rz=20), "tail2": dict(rz=-6)}
            legs(d, 10, 10, 30, 30, -10, -10, -24, -24)
            return d
        d = {"body": body_pose(kind, rz=-58, about=hind_foot), "chest": dict(rz=-10), "neck": dict(rz=34, ry=14 * look),
             "head": dict(rz=30, ry=22 * look), "hip": dict(rz=36), "jaw": dict(rz=0.5), "tail1": dict(rz=22), "tail2": dict(rz=-6), "tail3": dict(rz=-4)}
        legs(d, 40, 40, 54, 54, 20, 20, -50, -50)
        return d
    A["stand"] = (80, True, stand)

    # --- rest: lying on the belly, the chin on the fore paws stretched forward, the hind legs out behind, an occasional look round
    def rest(t):
        up = bump(t, 0.42, 0.5, 0.64, 0.74)
        low = P["body"][2] - 0.25
        d = {"body": dict(oy=-low, **breathe(0.02 * S(2 * t))), "chest": dict(rz=1), "neck": dict(rz=6 - 16 * up, ry=10 * up * S(3 * t)),
             "head": dict(rz=2 - 4 * up, ry=14 * up * S(3 * t)), "hip": dict(rz=1), "jaw": dict(rz=0.5)}
        tail(d, 3, 0, t)
        legs(d, -78, -78, 80, 80, 10, 10, -10, -10)
        return d
    A["rest"] = (120, True, rest)

    # --- sleep: lying curled on the ground, the head tucked round toward the tail, slow breathing
    def sleep(t):
        low = P["body"][2] - 0.25
        d = {"body": dict(oy=-low, **breathe(0.03 * S(t))), "chest": dict(ry=24, rz=2), "neck": dict(ry=26, rz=6), "head": dict(ry=24, rz=4),
             "hip": dict(ry=-22), "jaw": dict(rz=0)}
        for i in range(ntail):
            d[f"tail{i + 1}"] = dict(ry=-(26 if not sea else 18), rz=-4)
        legs(d, -78, -78, 80, 80, 10, 10, -10, -10)
        return d
    A["sleep"] = (120, True, sleep)

    # --- sniff: the nose down to the ground, quick sniffs
    def sniff(t):
        dn = bump(t, 0.05, 0.25, 0.75, 0.95)
        d = {"chest": dict(rz=6 * dn), "neck": dict(rz=22 * dn), "head": dict(rz=12 * dn - 2.5 * dn * S(6 * t)), "jaw": dict(rz=0.5),
             "body": dict(rz=2 * dn)}
        legs(d, -6 * dn, -6 * dn, 2 * dn, 2 * dn)
        tail(d, 6, 0, t)
        return d
    A["sniff"] = (50, False, sniff)

    # --- attack: a lunge and a bite
    def attack(t):
        k = bump(t, 0.0, 0.35, 0.5, 0.9)
        b = bump(t, 0.3, 0.4, 0.5, 0.65)
        d = {"body": dict(ox=-1.2 * k), "chest": dict(rz=-4 * k), "neck": dict(rz=-12 * k), "head": dict(rz=8 * k), "jaw": dict(rz=2 + 30 * b)}
        legs(d, -30 * k, -24 * k, 20 * k, 20 * k)
        return d
    A["attack"] = (20, False, attack)

    # --- hurt: a flinch
    def hurt(t):
        k = math.sin(math.pi * t)
        return {"body": dict(rz=-5 * k, ry=6 * S(t * 1.5)), "chest": dict(rz=-6 * k), "neck": dict(rz=-10 * k), "head": dict(rz=-12 * k, ry=10 * k),
                "jaw": dict(rz=18 * k), "hip": dict(rz=5 * k)}
    A["hurt"] = (14, False, hurt)

    # --- die: rolls onto its side on the ground, the head and legs go slack
    def die(t):
        k = smooth(t / 0.7)
        s = smooth(t)
        b = P["body"]
        hw = max(P["chest"][4], P["body"][4], P["hip"][4])
        d = {"body": body_pose(kind, rx=-86 * k, lift=(0, -((b[2] + b[3]) / 2 - hw) * k, 0)),
             "chest": dict(rz=4 * s), "neck": dict(rz=8 * s, ry=10 * s), "head": dict(rz=10 * s, ry=-8 * s),
             "jaw": dict(rz=10 * s), "hip": dict(ry=6 * s)}
        legs(d, -30 * s, -10 * s, 20 * s, 36 * s)
        return d
    A["die"] = (30, False, die)
    return A


# how far the floating sea otter's root is lifted (voxels, model space): where the waterline falls on it is set by the game's
# swim physics (Entity.SwimmingOffsetY = 0.66 of the hitbox height); tuned in game
# how far (voxels) the floating model rides over the entity's position. Run 49981: with floatatsurface depth 0.28 only the head
# cleared the water. The position can't rise much (the game counts the animal as swimming only while a point 0.66 up its
# hitbox is in a water block: depth at least 0.16 for the adult), so the model is lifted instead: chest, paws and head clear
FLOAT_LIFT = {"seaotter": 1.5, "seaotterpup": 0.6}


def keyframes(frames, loop, fn, present):
    """Samples fn into keyframes (at least 8 a cycle for loops); only elements that exist (copied from make_pinniped.py)."""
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


NAMES = {"idle": "Idle", "walk": "Walk", "run": "Run", "swim": "Swim", "swimfast": "Swim fast", "swimidle": "Swim idle",
         "floatback": "Float on back", "swimback": "Swim on back", "stand": "Stand", "rest": "Rest", "sleep": "Sleep",
         "sniff": "Sniff", "attack": "Attack", "hurt": "Hurt", "die": "Die"}


def animations_json(kind, E):
    present = {e.name for e in E}
    out = []
    for code, (frames, loop, fn) in mk(kind).items():
        kf = keyframes(frames, loop, fn, present)
        used = set()
        for k in kf:
            used |= set(k["elements"])
        for e in E:
            if e.name in used:
                e.animated = True
        out.append({"name": NAMES[code], "code": code, "quantityframes": frames,
                    "onActivityStopped": "PlayTillEnd" if code in ("die", "hurt", "attack", "sniff") else "EaseOut",
                    "onAnimationEnd": "Repeat" if loop else ("Hold" if code == "die" else "Stop"), "keyframes": kf})
    return out


# ---------------------------------------------------------------- skins

def srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def vnoise(P, freq, seed):
    """Smooth 3D value noise (0..1) of an (..., 3) array of points; freq is per axis (copied from make_pinniped.py)."""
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


def face_points(e, face, w_px, h_px):
    """Rest-pose model points of the texel centres of one face: an (h_px, w_px, 3) array."""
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


# Colours in vanilla's muted fur bands (raccoon, fox, bear): dorsal, flank, ventral; throat (pale bib), muzzle, paw, nose.
# frost: the sea otter's pale head and neck (colour, strength; old males the palest); grizzle: pale-tipped guard hairs.
TEX = {
    "riverotter-adult": dict(kind="riverotter", dorsal="#3f2e22", flank="#56402e", ventral="#6f5844", throat="#988870", muzzle="#8a7a66",
                             paw="#2e221a", nose="#1c1613", jit=0.09, sheen=0.22, grizzle=0.0),
    "riverotter-pup": dict(kind="riverotterpup", dorsal="#3a2b21", flank="#4a382b", ventral="#5e4b3c", throat="#857664", muzzle="#76675a",
                           paw="#2a201a", nose="#1c1613", jit=0.09, sheen=0.08, grizzle=0.0),
    "seaotter-male": dict(kind="seaotter", dorsal="#3b2c22", flank="#46362a", ventral="#56443a", throat="#8a7c6c", muzzle="#9c8f7e",
                          paw="#2a211b", nose="#2a2320", frost=("#a69a86", 0.72), jit=0.07, sheen=0.1, grizzle=0.025),
    "seaotter-female": dict(kind="seaotter", dorsal="#40302a", flank="#4a3a2e", ventral="#5b483b", throat="#7c6c5c", muzzle="#8e806e",
                            paw="#2a211b", nose="#2a2320", frost=("#9a8c78", 0.6), jit=0.07, sheen=0.1, grizzle=0.02),
    "seaotter-pup": dict(kind="seaotterpup", dorsal="#7a6248", flank="#866d52", ventral="#94795c", throat="#b39e82", muzzle="#b8a68c",
                         paw="#3a2e24", nose="#221b17", frost=("#b9a88e", 0.55), jit=0.08, sheen=0.0, grizzle=0.0),
}


CAPPED = ("chest", "body", "hip", "neck", "head")   # elements whose up face is only a ledge beside a cap or crown
LEDGE_K = 0.74   # a ledge top: its side's colour times this (the game lights a top ~1.35x its side; FAUNA brief, checklist 10)


def paint(name, E, W, H, spec):
    """The skin PNG (2 texels a voxel) of one shape for one form."""
    kind = spec["kind"]
    sea = kind.startswith("seaotter")
    pup = kind.endswith("pup")
    R = RIG[kind]
    rng = np.random.default_rng(sum(map(ord, name)) * 7919)
    img = np.zeros((H * PPV, W * PPV, 4), float)
    col = {k: srgb(v) for k, v in spec.items() if isinstance(v, str) and v.startswith("#")}
    minx = min(R["muzzle"][0], R["head"][0])
    head_back = R["neck"][1] - minx          # where the frosted head fades out, along the neck
    chest_front = R["chest"][0] - minx
    head_end = R["head"][1] - minx
    # the torso's top and belly lines along x (smoothed), so the countershading follows the body's own height, not the absolute
    # height (the low tail and the hunched sea otter keep their dorsal colour)
    pxs = np.arange(-2.0, 30.0, 0.25)
    top = np.full(pxs.shape, np.nan)
    bot = np.full(pxs.shape, np.nan)
    for e in E:
        if e.part in ("body", "neck", "head", "tail", "muzzle"):
            m = (pxs >= e.box[0]) & (pxs <= e.box[1])
            top[m] = np.fmax(top[m], e.box[3])
            bot[m] = np.fmin(bot[m], e.box[2])
    ok = ~np.isnan(top)
    top = np.interp(pxs, pxs[ok], top[ok])
    bot = np.interp(pxs, pxs[ok], bot[ok])
    kern = np.ones(9) / 9
    top = np.convolve(np.pad(top, 4, mode="edge"), kern, "valid")
    bot = np.convolve(np.pad(bot, 4, mode="edge"), kern, "valid")
    for e in E:
        for f in e.faces:
            u1, v1, u2, v2 = e.uv[f]
            px0, py0, px1, py1 = int(round(u1 * PPV)), int(round(v1 * PPV)), int(round(u2 * PPV)), int(round(v2 * PPV))
            wpx, hpx = px1 - px0, py1 - py0
            if wpx <= 0 or hpx <= 0:
                continue
            P = face_points(e, f, wpx, hpx)
            x, y, z = P[..., 0], P[..., 1], P[..., 2]
            tp, bt = np.interp(x, pxs, top), np.interp(x, pxs, bot)
            body_y = np.clip((y - bt) / np.maximum(0.8, tp - bt), 0, 1)
            BVr = R.get("bevel") or {}
            ledge = f == "up" and ((e.name in ("chest", "body", "hip") and bool(BVr.get("top")))
                                   or (e.name == "neck" and bool(BVr.get("neck"))) or (e.name == "head" and bool(BVr.get("head")))
                                   or e.name == "face")
            if ledge:
                # the ledge beside a cap: painted in the side colour (and a shade darker), since the game's top light turns a lit
                # ledge into a line (checklist item 10)
                k = np.clip(body_y, 0, 1)
            elif f == "up":
                k = np.ones_like(body_y)
            elif f == "down":
                k = np.zeros_like(body_y)
            else:
                k = body_y
            if e.part in ("leg", "paw", "foot"):
                k = np.clip(y / 3.0, 0, 1) * 0.6 + 0.2
            lo = np.clip((0.5 - k) / 0.35, 0, 1)[..., None]
            hi = np.clip((k - 0.42) / 0.4, 0, 1)[..., None]
            c = (col["flank"] * (1 - lo) * (1 - hi) + col["ventral"] * lo + col["dorsal"] * hi) / np.maximum(1e-6, (1 - lo) * (1 - hi) + lo + hi)
            part = e.part
            # the pale bib: river otter throat, cheeks and upper lip; the sea otter's chest a little paler too
            if not sea:
                bib = np.clip(1 - (x - (head_back + 1.2)) / 2.5, 0, 1) * np.clip((0.62 - k) / 0.3, 0, 1)
                bib *= (part in ("head", "neck", "muzzle", "jaw", "body")) * 1.0
                c = c * (1 - bib[..., None] * 0.85) + col["throat"] * bib[..., None] * 0.85
            if "frost" in spec:
                fc, fs = spec["frost"]
                # full over the head, fading across the neck into the chest's front (r1: it ended on a box edge)
                # r7: the pale ends a little behind the head (run 43750: frosted head and neck read as one long pale tube)
                # r8 (run 49791: a hard ring where the pale head meets the dark neck): faded across the junction, 1.5 voxels
                # (3 texels) centred on the head's back face
                f0, f1 = head_end - 0.75, head_end + 0.75
                fr = np.clip(1 - (x - f0) / (f1 - f0), 0, 1) * fs
                nz = vnoise(P, (1.8, 1.8, 1.8), 17)
                fr = np.clip(fr * (0.75 + 0.5 * nz), 0, 1)
                if part in ("leg", "paw", "foot", "tail", "ear"):
                    fr = fr * 0.0
                c = c * (1 - fr[..., None]) + srgb(fc) * fr[..., None]
                # the chest under the frosted throat: paler, grizzled
                if part == "body" or part == "neck":
                    ch = np.clip(1 - np.abs(x - chest_front - 1.5) / 3.5, 0, 1) * np.clip((0.55 - k) / 0.4, 0, 1) * fs * 0.45
                    c = c * (1 - ch[..., None]) + col["throat"] * ch[..., None]
            if part == "muzzle":
                c = c * 0.3 + col["muzzle"] * 0.7
            elif part == "jaw":
                c = c * 0.3 + (col["throat"] if not sea else col["muzzle"]) * 0.7
            elif part in ("paw", "foot"):
                c = c * 0.2 + col["paw"] * 0.8
            elif part == "leg":
                c = c * 0.55 + col["paw"] * 0.45
            elif part == "ear":
                c = c * 0.7 + col["paw"] * 0.3
            elif part == "tail":
                # the river otter's tail darkens toward the tip; the sea otter's flat paddle is dark all over
                tip = np.clip((x - R["tail"][0][0] + minx) / 6.0, 0, 1) if not sea else np.ones_like(x) * 0.6
                c = c * (1 - 0.3 * tip[..., None]) + col["paw"] * 0.3 * tip[..., None]
            # r7, paint the volume (brief, methodology review 5): the trunk, neck, tail and (half as much) the head shaded as round,
            # not by their box edges: sides from +8 % at the back to -12 % at the belly, the top lighter along the midline, the
            # belly darker
            if part in ("body", "neck", "tail", "head") and not e.name.startswith("hindToes"):
                if f in ("north", "south", "east", "west"):
                    vol = 0.88 + 0.20 * body_y
                elif f == "up":
                    vol = 1.04 + 0.06 * np.clip(1 - np.abs(z) / max(0.5, 0.6 * e.box[5]), 0, 1)
                else:
                    vol = np.full_like(body_y, 0.86)
                if part == "head":
                    vol = 1 + (vol - 1) * 0.5
                c = c * vol[..., None]
            # fur grain: noise stretched along the body (strands along it), plus stepped texel pairs, as hand-pixelled fur
            g1 = vnoise(P, (0.7, 2.0, 2.0), 3)
            g2 = vnoise(P, (1.6, 3.6, 3.6), 4)
            L = 1.0 + 0.2 * (g1 - 0.5) + 0.12 * (g2 - 0.5)
            g = rng.random(L.shape)
            g = 0.55 * g + 0.45 * np.roll(g, 1, axis=1)
            g = np.round((g - 0.5) * 4) / 4
            amp = spec["jit"] * (0.6 if part in ("paw", "foot") else 1.35)
            c = c * (L + 2 * amp * g)[..., None] + (80 * amp * g)[..., None] * np.clip(1 - c.mean(-1, keepdims=True) / 140, 0, 1)
            # grizzle: pale guard-hair tips (sea otters' frosted fur), sparse single texels
            if spec.get("grizzle") and part not in ("paw", "foot", "muzzle"):
                gz = (rng.random(L.shape) < spec["grizzle"]) & (k > 0.25)
                c[gz] = c[gz] * 0.8 + srgb("#a89a88") * 0.2
            # wet sheen: a lighter band along the upper flank (sleek river otter)
            if spec.get("sheen") and f in ("north", "south") and part in ("body", "neck", "head", "tail"):
                band = np.clip(1 - np.abs(body_y - 0.7) / 0.12, 0, 1)
                c = c * (1 + spec["sheen"] * band * (g >= 0))[..., None]
            # face: the nose pad (a dark rhinarium at the muzzle's front top), the whisker pads, the eyes painted on the head sides
            if part == "muzzle":
                x0m, y1m = e.box[0], e.box[3]
                if f == "west":
                    az = np.abs(z)
                    if sea:
                        # the sea otter's broad flat nose pad, a wide diamond over the corner (coordinator, run 61394: not a
                        # T): 2 texels on the top face's front row, 4 on the front face's top row, 2 under it; pale whisker
                        # pads either side below
                        # r6 (run 52257: the diamond read as a cross head-on): a flat bar, 4 texels on the front face's
                        # top row and 4 on the top face's front row, the whisker pads pale under it
                        nose = (y > y1m - 0.5) & (az < 1.0)
                        pad = (y <= y1m - 0.5) & (y > e.box[2] + 0.3)
                        c[pad] = c[pad] * 0.6 + srgb("#d2c7b6") * 0.4
                    else:
                        # r7 (run 43750: a vertical bar on a pale square read as a slot): the pad a dark trapezoid across the
                        # top, 2 texels on the front's top row (and 2 on the top's front row, wider in the 3/4 view), pale
                        # whisker pads either side and under it; the lip line is the jaw's top row
                        nose = (y > y1m - 0.5) & (az < 0.5)
                        pad = ~nose & (y > e.box[2] + 0.0)
                        c[pad] = c[pad] * 0.7 + srgb("#cfc4b4") * 0.3
                    if sea and pup:
                        # r8 (run 49791: the pup's black bar read as a gaping mouth): no black on a young face; a dark-mid
                        # nose pad, 2 texels over the top corner, and a 1-texel mouth line at the bottom
                        nose = (y > y1m - 0.5) & (az < 0.5)
                        c[nose] = c[nose] * 0.55
                        mouth = (y < e.box[2] + 0.5) & (az < 0.5)
                        c[mouth] = c[mouth] * 0.65
                    else:
                        c[nose] = col["nose"] * (0.9 + 0.2 * rng.random(nose.sum()))[:, None]
                        if sea:
                            mouth = (y < e.box[2] + 0.5) & (az < 0.3)
                            c[mouth] = c[mouth] * 0.7
                if f == "up":
                    nose = (x < x0m + 0.5) & (np.abs(z) < (0.5 if not sea or pup else 1.0))
                    c[nose] = c[nose] * 0.55 if (sea and pup) else col["nose"]
                if f in ("north", "south"):
                    # whisker pads: pale, with a row of darker dots
                    pad = (x < x0m + 1.1) & (y < y1m - 0.4)
                    c[pad] = c[pad] * 0.75 + srgb("#cfc4b4") * 0.25
                    dots = pad & ((np.floor(x * 2).astype(int) + np.floor(y * 2).astype(int)) % 2 == 0) & (y > e.box[2] + 0.5)
                    c[dots] = c[dots] * 0.8
            if part == "jaw" and f == "west" and not sea:
                # the river otter's lip line: the chin's front a dark row under the pale whisker pads (r7)
                c = c * 0.55
            if e.name == "head" and f in ("north", "south") and not sea:
                hx0, hy0, hy1 = e.box[0], e.box[2], e.box[3]
                # a small dark eye, high and forward (a 2 x 2 black square read as a hole, coordinator r1, checklist 2):
                # one dark texel with a half-dark rim texel behind it
                # r8: the head starts 0.35 further back; the eye at about 0.42 of the head's length from the nose (photo 0.41)
                ex, ey = hx0 + 0.0, hy1 - 0.75
                eye = (np.abs(x - (ex + 0.25)) < 0.25) & (np.abs(y - (ey + 0.25)) < 0.25)
                rim = (np.abs(x - (ex + 0.75)) < 0.25) & (np.abs(y - (ey + 0.25)) < 0.25)
                if pup:
                    # young eyes (brief, rule 4): one dark-mid texel, no black
                    c[eye] = c[eye] * 0.55
                else:
                    c[eye] = srgb("#1a1411")
                    c[rim] = c[rim] * 0.5 + srgb("#1a1411") * 0.5
            if e.name == "head" and sea and f in ("north", "south"):
                # the sea otter's eyes, set forward so they read from the front (coordinator, run 61394: no visible eyes from
                # the 3/4 front): 2 x 2 dark at the head's front corner, wrapping one texel onto the front face, a dull
                # catch-light texel at the upper front
                # r6 (run 52257: the 2 x 2 wrapping onto the front read as one dark hole): one texel wide, two tall, on the
                # side only, one texel back from the front edge; the upper texel a dull catch-light
                hx0, hy1 = e.box[0], e.box[3]
                ey0 = hy1 - 1.15
                # r8: the head box starts half a voxel back (the face box in front): the eye at the same place
                if pup:
                    # young eyes (brief, rule 4): one dark-mid texel, no black
                    eye = (y > ey0 + 0.5) & (y < ey0 + 1.0) & (x > hx0 + 0.5) & (x < hx0 + 1.0)
                    c[eye] = c[eye] * 0.55
                else:
                    eye = (y > ey0) & (y < ey0 + 1.0) & (x > hx0 + 0.5) & (x < hx0 + 1.0)
                    c[eye] = srgb("#1a1411")
                    gl = eye & (y > ey0 + 0.5)
                    c[gl] = srgb("#4a423c")
            if e.name.startswith("hindToes") and f in ("up", "down", "east"):
                # the webbed flipper's toes: darker webs between them along its length, the toe tips lighter
                web = np.floor((z - e.box[4]) * 2).astype(int) % 2 == 1
                c[web] = c[web] * 0.72
                if f == "east":
                    c[~web] = c[~web] * 1.15
            if part in ("paw", "foot") and f in ("up", "west"):
                # toes: darker gaps between the digits at the paw's front
                front = x < e.box[0] + (0.7 if f == "up" else 9)
                gap = front & (np.floor((z - e.box[4]) * 2).astype(int) % 3 == 2)
                c[gap] = c[gap] * 0.72
            if part == "head" and f == "west":
                # the forehead over the muzzle: a little lighter on the river otter (pale cheeks), the sea otter's frosted face
                pass
            shade = 0.96 * LEDGE_K if ledge else {"up": 0.93, "down": 0.8}.get(f, 0.96)
            c = np.clip(c * shade, 0, 255)
            img[py0:py1, px0:px1, :3] = c
            img[py0:py1, px0:px1, 3] = 255
    # bleed the colours one texel into the gutters (mip-maps and the atlas edge would otherwise pull in transparent black)
    a = img[..., 3] > 0
    for _ in range(2):
        grow = img.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(img, dy, 0), dx, 1)
            m = (grow[..., 3] == 0) & (sh[..., 3] > 0)
            grow[m] = sh[m]
        img = grow
    out = np.clip(np.rint(img), 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------- build

SHAPE_OF = {"riverotter-adult": "riverotter-adult", "riverotter-pup": "riverotter-pup", "seaotter-male": "seaotter-adult",
            "seaotter-female": "seaotter-adult", "seaotter-pup": "seaotter-pup"}
KIND_OF_SHAPE = {"riverotter-adult": "riverotter", "riverotter-pup": "riverotterpup", "seaotter-adult": "seaotter", "seaotter-pup": "seaotterpup"}
DEFAULT_TEX = {"riverotter-adult": "riverotter-adult", "riverotter-pup": "riverotter-pup", "seaotter-adult": "seaotter-male", "seaotter-pup": "seaotter-pup"}


def build(write=True):
    """Writes the shapes and textures; returns {shape name: (E, length, W, H, anims)}."""
    built = {}
    for sname, kind in KIND_OF_SHAPE.items():
        E, length = rig(kind)
        W, H = pack(E, 32)
        anims = animations_json(kind, E)
        shape = to_shape(E, length, W, H, f"{TEX_PREFIX}/{DEFAULT_TEX[sname]}", anims)
        built[sname] = (E, length, W, H, anims)
        if write:
            SHAPES_DIR.mkdir(parents=True, exist_ok=True)
            (SHAPES_DIR / f"{sname}.json").write_text(json.dumps(shape, indent=1) + "\n", encoding="utf-8")
    for name, spec in TEX.items():
        E, length, W, H, _ = built[SHAPE_OF[name]]
        im = paint(name, E, W, H, spec)
        if write:
            TEX_DIR.mkdir(parents=True, exist_ok=True)
            im.save(TEX_DIR / f"{name}.png", optimize=True)
    return built


def validate(built):
    errs = []
    for sname, (E, length, W, H, anims) in built.items():
        names = [e.name for e in E]
        if len(set(names)) != len(names):
            errs.append(f"{sname}: duplicate element names")
        n_anim = sum(1 for e in E if e.animated)
        for e in E:
            for f, (u1, v1, u2, v2) in e.uv.items():
                if u1 < 0 or v1 < 0 or u2 > W + 1e-6 or v2 > H + 1e-6:
                    errs.append(f"{sname}: {e.name}.{f} uv outside the atlas")
        faced = sum(1 for e in E if e.faces)
        print(f"{sname}: {len(E)} elements ({faced} with faces, {n_anim} animated), atlas {W}x{H} voxels = {W * PPV}x{H * PPV} px, "
              f"length {length:.2f} voxels, height {max(e.box[3] for e in E):.2f}")
    return errs


if __name__ == "__main__":
    # the 2026-12-21 rework (weasels-f3.md): shapes, skins and animations from make_otters_f3.py (same files, codes, model lengths);
    # the round-1 rig above is kept for reference only (build(write=False) still renders it)
    import make_otters_f3
    make_otters_f3.main()
