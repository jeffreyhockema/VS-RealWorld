"""Box-rig helpers for make_turtles.py (desert tortoise, western pond turtle), adapted from make_pinniped.py's builder (copied, not
imported: that file belongs to the pinniped pass). Vanilla-format entity shapes: cuboids with a parent hierarchy, uv in voxel units,
a skin at 2 texels per voxel (vanilla's animals), keyframed animations.

Coordinates while building: absolute rest pose, the animal facing -X (nose near x = 0), standing on y = 0, centred on z = 0
(left side is +z). to_shape() turns that into parent-relative boxes centred on (8, 8) as vanilla's shapes are.
"""
import math

import numpy as np

PPV = 2  # texels per voxel, as vanilla's animals
TAU = 2 * math.pi
FACES = ("north", "east", "south", "west", "up", "down")
LEFT, RIGHT = 1, -1  # side signs (left is +z)

FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}  # BL, BR, TR, TL seen from outside (the game's cube tessellation); uv [u1,v1,u2,v2]: BL=(u1,v2) BR=(u2,v2) TR=(u2,v1)
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


class El:
    """One cuboid in absolute rest-pose coordinates. box = (x0, x1, y0, y1, z0, z1)."""

    def __init__(self, name, parent, box, origin=None, part="body", faces=FACES, rot=(0.0, 0.0, 0.0)):
        self.name, self.parent, self.part = name, parent, part
        self.box = [float(v) for v in box]
        for a, b in ((0, 1), (2, 3), (4, 5)):
            assert self.box[b] > self.box[a], (name, box)
        self.origin = tuple(origin) if origin else ((box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2)
        self.faces = faces
        self.rot = tuple(float(r) for r in rot)
        self.animated = False
        self.uv = {}

    @property
    def size(self):
        b = self.box
        return (b[1] - b[0], b[3] - b[2], b[5] - b[4])


def mirror_box(b):
    return (b[0], b[1], b[2], b[3], -b[5], -b[4])


def by_name(E):
    return {e.name: e for e in E}


def uv_size(e):
    """The box's size for its uv net: each side rounded to whole texels (half voxels), at least one texel, so every face covers a
    whole texel rectangle and no texel is shared by two faces (a face 1.8 voxels long gets 4 texels, stretched by 0.9)."""
    return tuple(max(1.0 / PPV, round(v * PPV) / PPV) for v in e.size)


def pack(E, width=32, pad=0.0, margin=1.0):
    """Gives every element with faces a box uv net (width 2(w+d), height d+h voxels) and packs them in rows (tallest first). Every net
    starts on a whole texel (half voxel) so faces never share texels; margin (voxels) keeps every face 2 px clear of the texture's
    border (the game's entity atlas bleeds a neighbour's texel into a face drawn at the edge; FAUNA brief, atlas bleed). Returns the
    atlas (W, H) in voxels, H rounded up to a power of 2."""
    items = []
    for e in E:
        if not e.faces:
            continue
        w, h, d = uv_size(e)
        items.append((d + h, 2 * (w + d), e))
    items.sort(key=lambda t: (-t[0], -t[1]))
    x = y = margin
    rowh = 0.0
    for nh, nw, e in items:
        nw, nh = math.ceil(nw * PPV) / PPV + pad, math.ceil(nh * PPV) / PPV + pad
        if nw > width - 2 * margin:
            return int(width), 1 << 20   # too narrow for this net: an atlas no width search will pick
        if x + nw > width - margin:
            x, y, rowh = margin, y + rowh, 0.0
        w, h, d = uv_size(e)
        u0, v0 = x, y
        e.uv = {
            "up": [u0 + d, v0, u0 + d + w, v0 + d], "down": [u0 + d + w, v0, u0 + d + 2 * w, v0 + d],
            "west": [u0, v0 + d, u0 + d, v0 + d + h], "north": [u0 + d, v0 + d, u0 + d + w, v0 + d + h],
            "east": [u0 + d + w, v0 + d, u0 + 2 * d + w, v0 + d + h], "south": [u0 + 2 * d + w, v0 + d, u0 + 2 * d + 2 * w, v0 + d + h],
        }
        x += nw
        rowh = max(rowh, nh)
    H = y + rowh + margin
    p = 8
    while p < H:
        p *= 2
    return int(width), int(p)


def to_shape(E, center_x, W, H, texture, animations, attach=True):
    """The vanilla-format shape JSON: absolute boxes become parent-relative ones, shifted so x = center_x lands on 8 and z = 0 on 8."""
    dx = 8 - center_x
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
              "rotationOrigin": r([o[i] - pf[i] for i in range(3)])}
        if e.faces:
            el["faces"] = {f: {"texture": "#skin", "uv": [round(c, 3) for c in e.uv[f]]} for f in e.faces}
        else:
            el["faces"] = {}
        if any(e.rot):
            el["rotationX"], el["rotationY"], el["rotationZ"] = [round(c, 3) for c in e.rot]
        if e.parent is None and attach:   # FloatUpWhenStuck looks for a "Center" attachment point
            el["attachmentpoints"] = [{"code": "Center", "posX": round((e.box[1] - e.box[0]) / 2, 3), "posY": round((e.box[3] - e.box[2]) / 2, 3),
                                       "posZ": round((e.box[5] - e.box[4]) / 2, 3), "rotationX": 0, "rotationY": 0, "rotationZ": 0}]
        if kids.get(e.name):
            el["children"] = [node(c) for c in kids[e.name]]
        return el

    return {"editor": {"allAngles": True, "entityTextureMode": True}, "textureWidth": W, "textureHeight": H,
            "textureSizes": {"skin": [W, H]}, "textures": {"skin": texture},
            "elements": [node(e) for e in kids[None]], "animations": animations}


# ---------------------------------------------------------------- animation helpers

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


def keyframes(frames, loop, fn, present, k=None):
    """Samples fn(t) into keyframes (at least 8 a cycle for loops); only elements that exist."""
    if k is None:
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
            e = {"rotationX": round(p.get("rx", 0.0), 2), "rotationY": round(p.get("ry", 0.0), 2), "rotationZ": round(p.get("rz", 0.0), 2)}
            if any(c in p for c in ("ox", "oy", "oz")):
                e["offsetX"], e["offsetY"], e["offsetZ"] = round(p.get("ox", 0.0), 3), round(p.get("oy", 0.0), 3), round(p.get("oz", 0.0), 3)
            if any(c in p for c in ("sx", "sy", "sz")):
                e["stretchX"], e["stretchY"], e["stretchZ"] = round(p.get("sx", 1.0), 4), round(p.get("sy", 1.0), 4), round(p.get("sz", 1.0), 4)
            els[name] = e
        out.append({"frame": f, "elements": els})
    return out


# ---------------------------------------------------------------- texture helpers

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


def face_points(e, face, w_px, h_px):
    """Rest-pose model points (absolute, unrotated box) of the texel centres of one face: array (h_px, w_px, 3), top row first."""
    c = FACE_DEF[face]
    org = np.array([e.box[0], e.box[2], e.box[4]])
    size = np.array(e.size)
    corner = [org + np.array(p) * size for p in c]  # BL BR TR TL
    s = (np.arange(w_px) + 0.5) / w_px
    t = (np.arange(h_px) + 0.5) / h_px
    S_, T_ = np.meshgrid(s, t)
    bottom = corner[0][None, None, :] + (corner[1] - corner[0])[None, None, :] * S_[..., None]
    top = corner[3][None, None, :] + (corner[2] - corner[3])[None, None, :] * S_[..., None]
    return top + (bottom - top) * T_[..., None]


def face_rect(e, f):
    """The face's texel rectangle in the skin: (px0, py0, w, h)."""
    u1, v1, u2, v2 = e.uv[f]
    px0, py0, px1, py1 = int(round(u1 * PPV)), int(round(v1 * PPV)), int(round(u2 * PPV)), int(round(v2 * PPV))
    return px0, py0, px1 - px0, py1 - py0


def stepped_jitter(rng, shape, pair_axis=1):
    """Per-texel jitter in stepped levels (-0.5..0.5 in quarters), paired along one axis: vanilla's hand-pixelled grain."""
    g = rng.random(shape)
    g = 0.6 * g + 0.4 * np.roll(g, 1, axis=pair_axis)
    return np.round((g - 0.5) * 4) / 4
