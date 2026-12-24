"""Rig toolkit of the tree squirrels (make_treesquirrel.py; docs/reviews/graphics/treesquirrel-f2.md).

The transform, uv packing and JSON follow make_lizards_lib.py (a box is given in its parent's own frame with its rest rotation, the
way vanilla builds its hare and raccoon), with what a hunched mammal needs instead of a sprawled lizard:

    m = Rig()
    m.box(name, parent, joint, size, at, rot, part, faces=...)     as in the lizards' toolkit; a size of 0 on one axis is a fur plane
    m.limb(tag, parent, hip, thigh, shin, foot, ankle, pitch)      a two-bone limb in the side plane, solved from where its foot is:
                                                                   thigh and shin are slabs of any shape round their bone
    m.plant(pose, feet)                                            adds the limb turns that put every foot where the pose wants it
    m.paint(fn), m.shape(anims, texture)

Units are model units (16 a block at size 1), 2 PNG pixels each: vanilla's convention.
"""
import json
import math
from pathlib import Path

import numpy as np

D2R = math.pi / 180
PPU = 2
FACES = ("north", "east", "south", "west", "up", "down")


def rx(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def euler(M, near=None):
    """(rx, ry, rz) with M = Rx Ry Rz; of the equal solutions the one nearest `near` (keys are interpolated axis by axis)."""
    b = math.asin(max(-1.0, min(1.0, M[0, 2])))
    a = math.atan2(-M[1, 2], M[2, 2])
    c = math.atan2(-M[0, 1], M[0, 0])
    sols = [np.array([a, b, c]) / D2R, np.array([a + math.pi, math.pi - b, c + math.pi]) / D2R]
    near = np.zeros(3) if near is None else np.array(near, float)
    sols = [near + (s - near + 180) % 360 - 180 for s in sols]
    return min(sols, key=lambda s: np.abs(s - near).sum())


class Box:
    pass


class Face:
    """One face's texels, by whole-texel index along each axis of the box: ix from the head end, iy down from the top, iz from the right
    side (-z) to the left, with the counts nx, ny, nz; r, c the row and column in the picture. A plane has one texel across it."""
    def __init__(self, b, f, w, h):
        self.b, self.f, self.w, self.h = b, f, w, h
        c, r = np.meshgrid(np.arange(w), np.arange(h))
        c, r = c.ravel(), r.ravel()
        n = [max(1, int(round(s * PPU))) for s in b.size]
        zero = np.zeros(w * h, int)
        self.nx, self.ny, self.nz = n
        last = lambda k: zero + n[k] - 1
        self.ix, self.iy, self.iz = {"north": (w - 1 - c, r, zero), "south": (c, r, last(2)), "west": (zero, r, c), "east": (last(0), r, w - 1 - c),
                                     "up": (c, zero, r), "down": (c, last(1), h - 1 - r)}[f]
        self.r, self.c, self.n = r, c, w * h

    @property
    def lat(self):
        """0 at the middle of the animal to 1 at its side."""
        return np.abs((self.iz + 0.5) / self.nz * 2 - 1)


class Rig:
    def __init__(self):
        self.boxes, self.by, self.limbs = [], {}, []

    def box(self, name, parent, joint, size, at, rot=(0, 0, 0), part="body", faces=FACES, **meta):
        assert name not in self.by, name
        b = Box()
        b.name, b.parent, b.part, b.faces, b.meta = name, parent, part, tuple(faces), meta
        b.origin, b.size = np.array(joint, float), np.array(size, float)
        b.frm, b.rot, b.uv = b.origin - np.array(at, float), np.array(rot, float), {}
        self.boxes.append(b)
        self.by[name] = b
        return b

    def world(self, name, pose=None):
        """(R, t): the box's own coordinates (0..size) to the world."""
        if name is None:
            return np.eye(3), np.zeros(3)
        b = self.by[name]
        R, t = self.world(b.parent, pose)
        p = (pose or {}).get(name, {})
        rot = b.rot + np.array([p.get("rx", 0), p.get("ry", 0), p.get("rz", 0)])
        off = np.array([p.get("ox", 0), p.get("oy", 0), p.get("oz", 0)], float)
        Rl = rx(rot[0]) @ ry(rot[1]) @ rz(rot[2])
        return R @ Rl, R @ (b.origin + Rl @ (b.frm - b.origin + off)) + t

    def corners(self, pose=None):
        out = {}
        for b in self.boxes:
            R, t = self.world(b.name, pose)
            c = np.array([[x, y, z] for x in (0, b.size[0]) for y in (0, b.size[1]) for z in (0, b.size[2])])
            out[b.name] = c @ R.T + t
        return out

    # ------------------------------------------------------------ limbs
    def limb(self, tag, parent, hip, thigh, shin, foot, ankle, pitch, pole, side, part, toe=0.0, names=("Thigh", "Shin", "Foot"), zref=None):
        """hip: in the parent's coordinates. thigh, shin, foot: (size, start joint, end joint) in the box's own coordinates (the foot has only
        a start joint). ankle: its rest place in the world. pitch: the foot's turn in the side plane (0 = flat, toes forward).
        pole: where the knee points (world x, y, and outward if given). toe: how far the foot turns outward."""
        v = lambda b: np.array(b[2][:2], float) - np.array(b[1][:2], float)
        L = dict(tag=tag, parent=parent, hip=np.array(hip, float), ankle=np.array(ankle, float), pitch=pitch, pole=np.array([pole[0], pole[1], pole[2] * side if len(pole) > 2 else 0.0]),
                 v1=v(thigh), v2=v(shin), names=[tag + n for n in names], toe=toe * side, near=None, zref=zref)
        rots = self._solve(L, None, L["ankle"], pitch)
        L["near"] = rots
        self.box(L["names"][0], parent, hip, thigh[0], thigh[1], rots[0], part + "1", side=side)
        self.box(L["names"][1], L["names"][0], thigh[2], shin[0], shin[1], rots[1], part + "2", side=side)
        self.box(L["names"][2], L["names"][1], shin[2], foot[0], foot[1], rots[2], part + "3", side=side)
        self.limbs.append(L)

    def _solve(self, L, pose, ankle, pitch, near=None):
        Rp, tp = self.world(L["parent"], pose)
        hip = Rp @ L["hip"] + tp
        l1, l2 = np.linalg.norm(L["v1"]), np.linalg.norm(L["v2"])
        v = np.array(ankle, float) - hip
        d = float(np.linalg.norm(v))
        d2 = min(max(d, abs(l1 - l2) + 0.05), l1 + l2 - 0.02)
        L["stretch"] = d / (l1 + l2)
        u = v / d
        pole = L["pole"] - u * (L["pole"] @ u)
        pole /= np.linalg.norm(pole)
        ca = (l1 * l1 + d2 * d2 - l2 * l2) / (2 * l1 * d2)
        d1 = u * ca + pole * math.sqrt(max(0.0, 1 - ca * ca))
        dd = u * d2 - d1 * l1
        dd /= np.linalg.norm(dd)
        zref = Rp @ np.array(L.get("zref") or [0, 0, 1.0], float)         # which way the slabs' outer face looks; a pose may turn it (glide: up)

        def frame(dr, vb):
            z = zref - dr * (zref @ dr)
            z /= np.linalg.norm(z)
            y = -dr
            F = np.stack([np.cross(y, z), y, z], 1)          # box axes when the bone runs straight down the box
            return F @ rz(-math.degrees(math.atan2(vb[0], -vb[1])))
        R1, R2 = frame(d1, L["v1"]), frame(dd, L["v2"])
        near = near or L["near"] or (None, None, None)
        return (euler(Rp.T @ R1, near[0]), euler(R1.T @ R2, near[1]), euler(R2.T @ ry(L["toe"]) @ rz(pitch), near[2]))

    def plant(self, pose, feet=None):
        """Adds to a pose the limb turns that keep every foot on its rest place; feet {tag: (dx, dy, dz, dpitch)} moves one."""
        out = {k: dict(v) for k, v in pose.items()}
        for L in self.limbs:
            mv = (feet or {}).get(L["tag"], (0, 0, 0, 0))
            sol = self._solve(L, pose, L["ankle"] + np.array(mv[:3]), L["pitch"] + mv[3])
            if L["stretch"] > 1.2:
                print(f"    limb {L['tag']} over-reached {L['stretch']:.2f}")
            for n, s in zip(L["names"], sol):
                r = self.by[n].rot
                out[n] = dict(rx=s[0] - r[0], ry=s[1] - r[1], rz=s[2] - r[2])
        return out

    # ------------------------------------------------------------ skin
    def face_px(self, b, f):
        dx, dy, dz = b.size * PPU
        w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
        return max(1, int(round(w))), max(1, int(round(h)))

    def pack(self, pad=2):
        """Shelf-packs the faces, 2 texels apart so no face can pick up its neighbour's colour, 2 texels clear of the border."""
        rects = sorted(((self.face_px(b, f), b, f) for b in self.boxes for f in b.faces), key=lambda r: (-r[0][1], -r[0][0], r[1].name, r[2]))
        W = 32
        while True:
            x = y = 2
            shelf = 0
            for (w, h), b, f in rects:
                if x + w > W - 2:
                    x, y, shelf = 2, y + shelf + pad, 0
                b.uv[f] = (x, y, x + w, y + h)
                x += w + pad
                shelf = max(shelf, h)
            if y + shelf <= W - 2 and max(r[0][0] for r in rects) <= W - 4:
                break
            W *= 2
        self.W = W
        return W

    def part_uv(self, b, f):
        """The face's texels; a side thinner than a texel (a foot's edge) shows only that part of its texel, so the grid keeps its scale."""
        u1, v1, u2, v2 = b.uv[f]
        dx, dy, dz = (s * PPU for s in b.size)
        w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
        return u1, v1, (u1 + w if 0 < w < 0.9 else u2), (v1 + h if 0 < h < 0.9 else v2)

    def paint(self, fn):
        img = np.zeros((self.W, self.W, 4), float)
        for b in self.boxes:
            for f in b.faces:
                u1, v1, u2, v2 = b.uv[f]
                F = Face(b, f, u2 - u1, v2 - v1)
                col = np.asarray(fn(F), float)
                if col.shape[1] == 3:
                    col = np.concatenate([col, np.full((len(col), 1), 255.0)], 1)
                img[F.r + v1, F.c + u1] = col
        # bleed: the free texel round a face takes the nearest painted colour (opaque faces only), as vanilla's skins are filled all over
        out = np.clip(np.rint(img), 0, 255)
        for b in self.boxes:
            for f in b.faces:
                u1, v1, u2, v2 = b.uv[f]
                if min(b.size) < 0.01:
                    continue
                for (ys, xs), src in (((v1 - 1, slice(u1, u2)), (v1, slice(u1, u2))), ((v2, slice(u1, u2)), (v2 - 1, slice(u1, u2))),
                                      ((slice(v1, v2), u1 - 1), (slice(v1, v2), u1)), ((slice(v1, v2), u2), (slice(v1, v2), u2 - 1))):
                    free = out[ys, xs][..., 3] == 0
                    t = out[ys, xs]
                    t[free] = out[src][free]
                    out[ys, xs] = t
        return out

    # ------------------------------------------------------------ JSON
    def shape(self, anims, tex_path, texture="skin", attach=None):
        kids = {}
        for b in self.boxes:
            kids.setdefault(b.parent, []).append(b)

        def el(b):
            e = {"name": b.name, "from": [round(float(v), 4) for v in b.frm], "to": [round(float(v), 4) for v in b.frm + b.size],
                 "rotationOrigin": [round(float(v), 4) for v in b.origin]}
            for k, v in zip(("rotationX", "rotationY", "rotationZ"), b.rot):
                if abs(v) > 1e-3:
                    e[k] = round(float(v), 3)
            e["faces"] = {f: {"texture": "#" + texture, "uv": [v / PPU for v in self.part_uv(b, f)]} for f in b.faces}
            pts = (attach or {}).get(b.name)
            if pts:
                e["attachmentpoints"] = [{"code": c, "posX": p[0], "posY": p[1], "posZ": p[2], "rotationX": 0, "rotationY": 0, "rotationZ": 0}
                                         for c, p in pts.items()]
            if kids.get(b.name):
                e["children"] = [el(k) for k in kids[b.name]]
            return e

        return {"textureWidth": self.W // PPU, "textureHeight": self.W // PPU, "textures": {texture: tex_path},
                "elements": [el(b) for b in kids[None]], "animations": [a.json(self) for a in anims]}


class Anim:
    def __init__(self, code, frames, end="Repeat", stopped="EaseOut"):
        self.code, self.frames, self.end, self.stopped, self.keys = code, frames, end, stopped, {}

    def key(self, frame, pose):
        assert frame < self.frames, (self.code, frame)
        self.keys[int(frame)] = pose
        return self

    def json(self, m):
        names = sorted({n for k in self.keys.values() for n in k})
        kfs = []
        for f in sorted(self.keys):
            els = {}
            for n in names:
                assert n in m.by, (self.code, n)
                d = self.keys[f].get(n, {})
                els[n] = {**{"offset" + a.upper(): round(float(d.get("o" + a, 0)), 4) for a in "xyz"},
                          **{"rotation" + a.upper(): round(float(d.get("r" + a, 0)), 3) for a in "xyz"}}
            kfs.append({"frame": f, "elements": els})
        return {"name": self.code, "code": self.code, "quantityframes": self.frames, "onActivityStopped": self.stopped,
                "onAnimationEnd": self.end, "keyframes": kfs}


def dump(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
