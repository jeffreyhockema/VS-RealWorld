"""Box-model toolkit for the squamates (western rattlesnake, western fence lizard, horned lizards; make_squamates.py).

Our own rigs, not a vanilla shape re-proportioned (vanilla has no reptile): boxes are given in absolute model units (16 per
block, the head toward -x like every vanilla animal), each with a parent and a joint; to_shape() turns them into the game's
nested elements (a child's from/to/rotationOrigin in its parent's frame, counted from the parent's `from`).

    Model(density)             PNG pixels per model unit, one density for the whole model (the shape declares textureWidth
                               = half the PNG's width and uv in half pixels, vanilla's 2x convention)
    m.add(name, parent, box, joint, rot=(0,0,0), faces=None, **meta)   box = (x0, x1, y0, y1, z0, z1), absolute
    m.pack()                   lays every face out on the skin (shelf packing, no face uv rotation: the game turns 90/270 face
                               uvs the other way from tools/assets/entityrender.py, commit 3b1b3928, so we never use them)
    m.texels()                 per face texel: (row, col, rest-pose point, normal, box, face): the painters work in model space,
                               so a pattern runs on across the seams between boxes (the mammals' lesson: paint across the joints)
    m.to_shape(anims)          the shape JSON; anims = [Anim, ...]
    Anim(code, frames)         keyframes; a.key(frame, {element: dict(rx=, ry=, rz=, ox=, oy=, oz=)})
    fk(m, pose)                rest or posed world boxes (corner points) for centring, ground contact and previews

Rest rotations are kept to leaf boxes (horns): a parent's rest rotation would move its children in to_shape().
"""
import json
import math
from pathlib import Path

import numpy as np

D2R = math.pi / 180

# the game's cube tessellation (tools/assets/fauna/make_pinniped.py FACE_DEF): corners BL, BR, TR, TL seen from outside, as box
# fractions; uv [u1, v1, u2, v2]: TL = (u1, v1), TR = (u2, v1), BL = (u1, v2)
FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
FACES = ("north", "east", "south", "west", "up", "down")


def rx(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], float)


def ry(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], float)


def rz(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)


def tr(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


class Box:
    def __init__(self, name, parent, box, joint, rot=(0, 0, 0), faces=None, **meta):
        self.name, self.parent = name, parent
        self.box = [float(v) for v in box]
        for a, b in ((0, 1), (2, 3), (4, 5)):
            assert self.box[b] > self.box[a], (name, box)
        self.joint = tuple(float(v) for v in joint)
        self.rot = tuple(float(v) for v in rot)
        self.faces = tuple(faces or FACES)
        self.meta = meta
        self.uv = {}

    @property
    def lo(self):
        return np.array(self.box[0::2])

    @property
    def size(self):
        b = self.box
        return np.array([b[1] - b[0], b[3] - b[2], b[5] - b[4]])

    def face_px(self, f, dens):
        dx, dy, dz = self.size * dens * self.meta.get("dk", 1)   # dk: a box painted at a multiple of the model's density
        w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
        return max(1, int(round(w))), max(1, int(round(h)))


class Model:
    def __init__(self, density, texture="skin"):
        self.dens = density
        self.texture = texture
        self.boxes = []
        self.by = {}
        self.W = self.H = 0

    def add(self, name, parent, box, joint=None, rot=(0, 0, 0), faces=None, **meta):
        assert name not in self.by, name
        assert parent is None or parent in self.by, (name, parent)
        if joint is None:
            joint = ((box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2)
        b = Box(name, parent, box, joint, rot, faces, **meta)
        if parent and any(self.by[parent].rot):
            raise ValueError(f"{parent} has a rest rotation and cannot hold children ({name})")
        self.boxes.append(b)
        self.by[name] = b
        return b

    def children(self, name):
        return [b for b in self.boxes if b.parent == name]

    # ------------------------------------------------------------ uv
    def pack(self, width=None):
        rects = []
        for b in self.boxes:
            for f in b.faces:
                w, h = b.face_px(f, self.dens)
                rects.append((h, w, b, f))
        # group a box's faces on one shelf where they fit (reads like a hand-made unwrap); tallest first
        rects.sort(key=lambda r: (-r[0], -r[1]))
        area = sum(r[0] * r[1] for r in rects)
        W = width or 1 << max(4, math.ceil(math.log2(math.sqrt(area * 1.35))))
        while True:
            x = y = shelf = 0
            ok = True
            for h, w, b, f in rects:
                if w > W:
                    ok = False
                    break
                if x + w > W:
                    x, y, shelf = 0, y + shelf, 0
                b.uv[f] = [x, y, x + w, y + h]
                x += w
                shelf = max(shelf, h)
            H = y + shelf
            if ok and H <= W:
                break
            W *= 2
        self.W = self.H = W
        return W

    def texels(self):
        """Yields (rows, cols, points (n,3), local points (n,3), normal, box, face) per face: texel centres mapped to the rest-pose
        box surface (points: posed by the rest rotations; local: the box's own unrotated coordinates)."""
        for b in self.boxes:
            R = rest_matrix(self, b)
            for f in b.faces:
                u1, v1, u2, v2 = b.uv[f]
                w, h = u2 - u1, v2 - v1
                BL, BR, TR, TL = (np.array(c, float) for c in FACE_DEF[f])
                cols, rows = np.meshgrid(np.arange(w), np.arange(h))
                a = (cols + 0.5) / w
                c = (rows + 0.5) / h
                frac = TL[None, None] + a[..., None] * (TR - TL)[None, None] + c[..., None] * (BL - TL)[None, None]
                pts = b.lo[None, None] + frac * b.size[None, None]
                P = np.concatenate([pts.reshape(-1, 3), np.ones((w * h, 1))], 1) @ R.T
                n = R[:3, :3] @ np.array(NORMAL[f], float)
                yield (rows.ravel() + v1, cols.ravel() + u1, P[:, :3], pts.reshape(-1, 3), n, b, f)

    # ------------------------------------------------------------ JSON
    def to_shape(self, anims=(), tex_path=None):
        def el(b):
            p = self.by[b.parent].lo if b.parent else np.zeros(3)
            e = {"name": b.name,
                 "from": [round(v, 4) for v in (b.lo - p)],
                 "to": [round(v, 4) for v in (b.lo + b.size - p)],
                 "rotationOrigin": [round(v, 4) for v in (np.array(b.joint) - p)]}
            for k, v in zip(("rotationX", "rotationY", "rotationZ"), b.rot):
                if v:
                    e[k] = round(v, 3)
            # vanilla's convention: the PNG at twice the declared texture size, so the uv are in half pixels
            e["faces"] = {f: {"texture": "#" + self.texture, "uv": [v / 2 for v in b.uv[f]]} for f in FACES if f in b.faces}
            if b.meta.get("attach"):  # {code: absolute point}: attachment points (vanilla's Center, for FloatUpWhenStuck)
                e["attachmentpoints"] = [{"code": c, **{k: round(float(v), 4) for k, v in zip(("posX", "posY", "posZ"), np.array(pt) - b.lo)},
                                          "rotationX": 0, "rotationY": 0, "rotationZ": 0} for c, pt in b.meta["attach"].items()]
            kids = self.children(b.name)
            if kids:
                e["children"] = [el(k) for k in kids]
            return e

        shape = {"textureWidth": self.W // 2, "textureHeight": self.H // 2,
                 "textures": {self.texture: tex_path or "game:unknown"},
                 "elements": [el(b) for b in self.boxes if b.parent is None]}
        dx = (self.meta or {}).get("shift_x", 0) if hasattr(self, "meta") else 0
        if dx:  # the model built from x 0 moved so its middle sits on the entity's origin (x 8): the root elements only
            for e in shape["elements"]:
                for k in ("from", "to", "rotationOrigin"):
                    e[k][0] = round(e[k][0] + dx, 4)
        if anims:
            shape["animations"] = [a.json(self) for a in anims]
        return shape


def rest_matrix(m, b):
    """World matrix of a box in the rest pose (applied to absolute points)."""
    M = np.eye(4)
    if any(b.rot):
        M = tr(*b.joint) @ rx(b.rot[0]) @ ry(b.rot[1]) @ rz(b.rot[2]) @ tr(*(-np.array(b.joint)))
    if b.parent:
        M = rest_matrix(m, m.by[b.parent]) @ M
    return M


def world_matrix(m, b, pose):
    """World matrix of a box in a pose {name: dict(rx, ry, rz, ox, oy, oz)} (the game's order: origin, X, Y, Z, offset)."""
    p = pose.get(b.name, {}) if pose else {}
    j = np.array(b.joint)
    M = tr(*j) @ rx(b.rot[0] + p.get("rx", 0)) @ ry(b.rot[1] + p.get("ry", 0)) @ rz(b.rot[2] + p.get("rz", 0)) @ \
        tr(*(-j + np.array([p.get("ox", 0), p.get("oy", 0), p.get("oz", 0)])))
    if b.parent:
        M = world_matrix(m, m.by[b.parent], pose) @ M
    return M


def fk(m, pose=None):
    """{name: 8 corner points (8,3)} of every box in the pose."""
    out = {}
    for b in m.boxes:
        M = world_matrix(m, b, pose)
        lo, hi = b.lo, b.lo + b.size
        c = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        out[b.name] = (c @ M.T)[:, :3]
    return out


class Anim:
    def __init__(self, code, frames, end="Repeat", stopped="EaseOut", name=None):
        self.code, self.frames, self.end, self.stopped = code, frames, end, stopped
        self.name = name or code
        self.keys = {}
        self.partial = set()

    def key(self, frame, pose, partial=False):
        """A keyframe. The elements a full key leaves out are at rest (zero); a partial key moves only its own and leaves the
        others to the keys around it (the snake lay straight for a moment at every tongue flick: the coil was zeroed there)."""
        k = self.keys.setdefault(int(frame), {})
        if partial:
            self.partial.add(int(frame))
        for n, d in pose.items():
            k.setdefault(n, {}).update(d)
        return self

    def json(self, m):
        names = sorted({n for k in self.keys.values() for n in k})
        kfs = []
        for f in sorted(self.keys):
            els = {}
            for n in names:  # every animated element in every keyframe (the game interpolates per element between its keys)
                if f in self.partial and n not in self.keys[f]:
                    continue
                d = self.keys[f].get(n, {})
                els[n] = {"offsetX": round(d.get("ox", 0), 4), "offsetY": round(d.get("oy", 0), 4), "offsetZ": round(d.get("oz", 0), 4),
                          "rotationX": round(d.get("rx", 0), 3), "rotationY": round(d.get("ry", 0), 3), "rotationZ": round(d.get("rz", 0), 3)}
            kfs.append({"frame": f, "elements": els})
        for n in names:
            assert n in m.by, (self.code, n)
        return {"name": self.name, "code": self.code, "quantityframes": self.frames, "onActivityStopped": self.stopped,
                "onAnimationEnd": self.end, "keyframes": kfs}


def dump(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
