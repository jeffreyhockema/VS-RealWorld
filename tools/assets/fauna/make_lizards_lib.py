"""Rig toolkit of the desert and oak-woodland lizards (make_lizards.py; docs/reviews/graphics/lizards-f2.md).

Built the way vanilla builds its hare: few boxes, each turned at its joint, every box a child of the one it hangs on. Unlike
make_squamates_lib.py (absolute boxes, no rest rotations under children) a box here is given in its parent's own frame with its
rest rotation, so the arched back, the raised head, the curve of the tail and the bent legs are in the shape itself and every
animation moves on from them.

    m = Rig()
    m.box(name, parent, joint, size, at, rot, part, **meta)
        joint   where it hangs, in the parent's own coordinates (0..size of the parent; the root: model units, 16 a block)
        size    (dx, dy, dz) in units; 2 PNG pixels a unit (vanilla's convention), so sizes are multiples of 0.5
        at      the same joint in the box's own coordinates
        rot     (rx, ry, rz) in degrees, the game's order X * Y * Z
    m.leg(...)  a two-bone leg solved from its foot: thigh, shin and a flat foot, whatever the trunk above it does
    m.paint(fn) fn(Face) -> (n, 3) or (n, 4) colours of the face's texels, by whole texel (no resampling, no model-space noise)
    m.shape(anims, texture)  the game's shape JSON
"""
import json
import math
from pathlib import Path

import numpy as np

D2R = math.pi / 180
PPU = 2                 # PNG pixels per model unit: vanilla's 2x convention
SOLE = 0.36               # the sole's height over the ground: clear of the ground's own face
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
    """(rx, ry, rz) with M = Rx Ry Rz; of the equal solutions, the one nearest `near` (keyframes are interpolated per axis)."""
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
    """One face's texels: the box, the face name, and per texel the whole-texel index along each axis of the box
    (ix head to tail, iy down from the top, iz from the right side, -z, to the left) with the counts nx, ny, nz."""
    def __init__(self, b, f, w, h):
        self.b, self.f, self.w, self.h = b, f, w, h
        c, r = np.meshgrid(np.arange(w), np.arange(h))
        c, r = c.ravel(), r.ravel()
        n = [max(1, int(round(s * PPU))) for s in b.size]
        zero = np.zeros(w * h, int)
        last = lambda k: zero + n[k] - 1
        self.nx, self.ny, self.nz = n
        if f == "north":
            self.ix, self.iy, self.iz = w - 1 - c, r, zero
        elif f == "south":
            self.ix, self.iy, self.iz = c, r, last(2)
        elif f == "west":
            self.ix, self.iy, self.iz = zero, r, c
        elif f == "east":
            self.ix, self.iy, self.iz = last(0), r, w - 1 - c
        elif f == "up":
            self.ix, self.iy, self.iz = c, zero, r
        else:
            self.ix, self.iy, self.iz = c, last(1), h - 1 - r
        self.r, self.c = r, c


class Rig:
    def __init__(self):
        self.boxes, self.by, self.legs, self.meta = [], {}, [], {}

    def box(self, name, parent, joint, size, at, rot=(0, 0, 0), part="body", faces=FACES, **meta):
        assert name not in self.by, name
        b = Box()
        b.name, b.parent, b.part, b.faces, b.meta = name, parent, part, tuple(faces), meta
        b.origin = np.array(joint, float)
        b.size = np.array(size, float)
        b.frm = b.origin - np.array(at, float)
        b.rot = np.array(rot, float)
        b.uv = {}
        self.boxes.append(b)
        self.by[name] = b
        return b

    # ------------------------------------------------------------ transforms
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

    def point(self, name, p, pose=None):
        R, t = self.world(name, pose)
        return R @ np.array(p, float) + t

    def corners(self, pose=None):
        out = {}
        for b in self.boxes:
            R, t = self.world(b.name, pose)
            c = np.array([[x, y, z] for x in (0, b.size[0]) for y in (0, b.size[1]) for z in (0, b.size[2])])
            out[b.name] = c @ R.T + t
        return out

    # ------------------------------------------------------------ legs
    def leg(self, tag, parent, hip, foot, L1, L2, t1, t2, pole, yaw, fsize, side=1, ankle=0.45, part="leg", toes=()):
        """A sprawled leg solved from its foot. hip: in the parent's coordinates; foot: where the ankle stands, world (x, z) with
        the ankle `ankle` units up; L1, L2: thigh and shin; t1, t2: (x, z) thicknesses; pole: the way the knee points (world);
        yaw: the foot's heading in degrees (0 = forward, + = outward); fsize: (length, width) of the sole; toes: per toe, inner to outer,
        (length, angle outward) from the sole's front edge. Sole and toes have an up face only: the game draws entity faces from both
        sides, and with a down face in the same plane (its skin mirrored) the first run showed the claws lying across the gaps."""
        s = side
        leg = dict(tag=tag, parent=parent, hip=np.array(hip, float), foot=np.array([foot[0], ankle, foot[1]], float), L1=L1, L2=L2,
                   pole=np.array(pole, float), yaw=yaw * s, s=s)
        th, sh, ft = self._solve(leg, None, leg["foot"], leg["yaw"])
        self.box(tag + "Thigh", parent, hip, (t1[0], L1, t1[1]), (t1[0] / 2, L1 - 0.25, t1[1] / 2), th, part, side=s)
        self.box(tag + "Shin", tag + "Thigh", (t1[0] / 2, 0.0, t1[1] / 2), (t2[0], L2, t2[1]), (t2[0] / 2, L2 - 0.25, t2[1] / 2), sh, part, side=s)
        # the foot: a flat sole under the ankle and its toes, each a strip one texel wide, fanned and dipping to the ground
        self.box(tag + "Foot", tag + "Shin", (t2[0] / 2, 0.0, t2[1] / 2), (fsize[0], 0.0, fsize[1]), (fsize[0] / 2, ankle - SOLE, fsize[1] / 2),
                 ft, "foot", faces=("up",), side=s)
        gap = (fsize[1] - 0.5) / max(1, len(toes) - 1)
        for i, (length, fan) in enumerate(toes):
            z = fsize[1] / 2 + s * (0.25 + gap * i - fsize[1] / 2)
            self.box(f"{tag}FootToe{i + 1}", tag + "Foot", (0.0, 0.0, z), (length, 0.0, 0.5), (length, 0.0, 0.25), (0, s * fan, 3), "foot",
                     faces=("up",), side=s)
        self.legs.append(leg)
        return leg

    def _solve(self, leg, pose, foot, yaw, near=None):
        """Euler angles of thigh, shin and foot that stand the ankle on `foot` (world)."""
        Rp, tp = self.world(leg["parent"], pose)
        hip = Rp @ leg["hip"] + tp
        l1, l2 = leg["L1"] - 0.25, leg["L2"] - 0.25
        v = np.array(foot, float) - hip
        d = float(np.linalg.norm(v))
        d2 = min(max(d, abs(l1 - l2) + 0.05), l1 + l2 - 0.02)
        u = v / d
        pole = leg["pole"] * np.array([1, 1, 1.0])
        pole = pole - u * (pole @ u)
        pole /= np.linalg.norm(pole)
        ca = (l1 * l1 + d2 * d2 - l2 * l2) / (2 * l1 * d2)
        sa = math.sqrt(max(0.0, 1 - ca * ca))
        d1 = u * ca + pole * sa                         # thigh direction
        knee = d1 * l1
        dd = u * d2 - knee
        dd /= np.linalg.norm(dd)
        n = np.cross(d1, dd)
        n /= max(np.linalg.norm(n), 1e-9)
        if n[0] < 0:                                    # the hinge axis, one way round for both sides
            n = -n
        frame = lambda dr: np.stack([n, -dr, np.cross(n, -dr)], 1)
        Ru, Rl = frame(d1), frame(dd)
        near = near or (None, None, None)
        leg["stretch"] = d / (l1 + l2)
        return (euler(Rp.T @ Ru, near[0]), euler(Ru.T @ Rl, near[1]), euler(Rl.T @ ry(yaw), near[2]))

    def plant(self, pose, feet=None, prev=None):
        """Adds to a pose the leg turns that keep every foot where it stands ({tag: (dx, dy, dz, dyaw)} moves it)."""
        out = {k: dict(v) for k, v in pose.items()}
        for leg in self.legs:
            t = leg["tag"]
            mv = (feet or {}).get(t, (0, 0, 0, 0))
            names = [t + "Thigh", t + "Shin", t + "Foot"]
            rest = [self.by[n].rot for n in names]
            near = [r + np.array([prev[n][k] for k in ("rx", "ry", "rz")]) for n, r in zip(names, rest)] if prev else rest
            sol = self._solve(leg, pose, leg["foot"] + np.array(mv[:3]), leg["yaw"] + mv[3] * leg["s"], near)
            for n, r, s in zip(names, rest, sol):
                out[n] = dict(rx=s[0] - r[0], ry=s[1] - r[1], rz=s[2] - r[2])
        return out

    # ------------------------------------------------------------ skin
    def face_px(self, b, f):
        dx, dy, dz = b.size * PPU
        w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}[f]
        return max(1, int(round(w))), max(1, int(round(h)))

    def pack(self):
        rects = sorted(((self.face_px(b, f), b, f) for b in self.boxes for f in b.faces), key=lambda r: (-r[0][1], -r[0][0], r[1].name, r[2]))
        W = 16
        while True:
            x = y = shelf = 0
            for (w, h), b, f in rects:
                if x + w > W:
                    x, y, shelf = 0, y + shelf, 0
                b.uv[f] = (x, y, x + w, y + h)
                x += w
                shelf = max(shelf, h)
            if y + shelf <= W and max(r[0][0] for r in rects) <= W:
                break
            W *= 2
        self.W = W
        return W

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
        return np.clip(np.rint(img), 0, 255)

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
            e["faces"] = {f: {"texture": "#" + texture, "uv": [v / PPU for v in b.uv[f]]} for f in b.faces}
            if attach and b.parent is None:
                e["attachmentpoints"] = [{"code": c, "posX": p[0], "posY": p[1], "posZ": p[2], "rotationX": 0, "rotationY": 0, "rotationZ": 0}
                                         for c, p in attach.items()]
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
                els[n] = {"offsetX": round(float(d.get("ox", 0)), 4), "offsetY": round(float(d.get("oy", 0)), 4), "offsetZ": round(float(d.get("oz", 0)), 4),
                          "rotationX": round(float(d.get("rx", 0)), 3), "rotationY": round(float(d.get("ry", 0)), 3), "rotationZ": round(float(d.get("rz", 0)), 3)}
            kfs.append({"frame": f, "elements": els})
        return {"name": self.code, "code": self.code, "quantityframes": self.frames, "onActivityStopped": self.stopped,
                "onAnimationEnd": self.end, "keyframes": kfs}


def dump(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
