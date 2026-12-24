"""Shared code of the badger family's generators (make_badger.py: American badger; make_badger_ringtail.py: ringtail;
docs/reviews/graphics/badger-f2.md).

A shape is a list of parts given the way one thinks of an animal: every part has its joint (pivot) and its angles in MODEL space at rest,
and its box relative to that joint; `Rig` turns that into the game's nested elements. Animations are written as joint angles for the
trunk, head and tail plus a wanted place for every foot; the legs are solved (two-bone, in the leg's own side plane) so the feet stay
on the ground. Skins are painted texel by texel on an atlas packed here, one unrotated rectangle a face, 2 texels a unit as vanilla's.

    Rig(parts)         the tree; .matrices(pose) world matrices, .shape(...) the game's JSON
    pack(rig)          atlas; .faces: per face the pixel rectangle and the rest-pose position of every texel
    strokes(...)       one-texel fur strokes along a direction, mixed with the brushwork of vanilla's bear and raccoon skins
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from make_mustelids_lib import FACE_DEF, NORMAL, VANILLA, WC  # noqa: E402,F401

PPV = 2           # texels per model unit, vanilla's grid
PAD = 1           # texels of margin round every rectangle in the atlas
FACE_AX = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}
D2R = math.pi / 180


def rot(rx, ry, rz):
    a, b, c = rx * D2R, ry * D2R, rz * D2R
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return X @ Y @ Z


def euler(m):
    """Angles (degrees) of m = Rx Ry Rz, the game's order."""
    y = math.asin(max(-1, min(1, m[0, 2])))
    return [math.atan2(-m[1, 2], m[2, 2]) / D2R, y / D2R, math.atan2(-m[0, 1], m[0, 0]) / D2R]


def _t(p):
    m = np.eye(4)
    m[:3, 3] = p
    return m


def _r(r):
    m = np.eye(4)
    m[:3, :3] = r
    return m


def part(name, parent, pivot, size, off, r=(0, 0, 0), faces=None, tags=()):
    """pivot: the joint, model space; size: box; off: the box's low corner from the joint, in the part's own axes; r: angles in model
    space at rest; faces: which faces are drawn (None = all with an area)."""
    return dict(name=name, parent=parent, pivot=np.array(pivot, float), size=np.array(size, float), off=np.array(off, float),
                r=r, faces=faces, tags=set(tags))


def mirror(p):
    """The right-hand twin (z mirrored about 8) of a left part; names swap 'L ' for 'R '."""
    q = dict(p)
    q["name"] = p["name"].replace("L ", "R ", 1)
    q["parent"] = p["parent"].replace("L ", "R ", 1) if p["parent"] else None
    q["pivot"] = p["pivot"] * [1, 1, -1] + [0, 0, 16]
    q["off"] = np.array([p["off"][0], p["off"][1], -p["off"][2] - p["size"][2]])
    q["r"] = (-p["r"][0], -p["r"][1], p["r"][2])
    sw = {"north": "south", "south": "north"}
    q["faces"] = None if p["faces"] is None else [sw.get(f, f) for f in p["faces"]]
    return q


class Rig:
    def __init__(self, parts):
        self.parts = {p["name"]: p for p in parts}
        self.order = [p["name"] for p in parts]
        for p in parts:
            R = rot(*p["r"])
            if p["parent"]:
                q = self.parts[p["parent"]]
                p["lr"] = euler(q["R"].T @ R)
                p["origin"] = q["R"].T @ (p["pivot"] - q["corner"])
            else:
                p["lr"], p["origin"] = list(p["r"]), p["pivot"].copy()
            p["R"] = R
            p["corner"] = p["pivot"] + R @ p["off"]
            p["from"] = p["origin"] + p["off"]

    def matrices(self, pose=None):
        """World matrix (corner of the box at 0) of every part; pose {name: dict(r=[..], o=[..])} is added as the game adds it."""
        out = {}
        for n in self.order:
            p = self.parts[n]
            k = (pose or {}).get(n, {})
            r, o = k.get("r", (0, 0, 0)), k.get("o", (0, 0, 0))
            m = _t(p["origin"]) @ _r(rot(*[p["lr"][i] + r[i] for i in range(3)])) @ _t(p["off"] + np.array(o, float))
            out[n] = out[p["parent"]] @ m if p["parent"] else m
        return out

    def point(self, name, local, pose=None):
        """A point given from the part's joint (own axes), in the world."""
        p = self.parts[name]
        return (self.matrices(pose)[name] @ np.append(np.array(local, float) - p["off"], 1))[:3]

    def corners(self, pose=None):
        out = {}
        for n, m in self.matrices(pose).items():
            s = self.parts[n]["size"]
            out[n] = np.array([(m @ np.array([a * s[0], b * s[1], c * s[2], 1]))[:3] for a in (0, 1) for b in (0, 1) for c in (0, 1)])
        return out

    # ---- legs
    def solve_leg(self, pose, leg, target, paw_pitch=0.0):
        """leg = (upper, lower, paw): turns upper and lower about z so that the paw's joint comes to target (x, y), then turns the paw
        to stand paw_pitch degrees from its rest attitude. Writes into pose."""
        up, lo, pw = leg
        tx = np.array(target, float)
        a = np.array([pose.get(up, {}).get("r", (0, 0, 0))[2], pose.get(lo, {}).get("r", (0, 0, 0))[2]], float)
        rx = pose.get(up, {}).get("r", (0, 0, 0))[0]

        def f(v):
            pose[up] = dict(pose.get(up, {}), r=[rx, 0, v[0]])
            pose[lo] = dict(pose.get(lo, {}), r=[0, 0, v[1]])
            return self.point(pw, (0, 0, 0), pose)[:2] - tx
        for _ in range(40):
            e = f(a)
            if np.hypot(*e) < 0.004:
                break
            J = np.array([(f(a + d) - e) / 0.5 for d in (np.array([0.5, 0]), np.array([0, 0.5]))]).T
            step = np.linalg.solve(J.T @ J + 2e-5 * np.eye(2), J.T @ e)
            a = a - np.clip(step, -14, 14)
            a = np.clip(a, -95, 95)
        f(a)
        base = self.matrices(None)[pw][:3, :3]
        want = rot(0, 0, paw_pitch) @ base
        have = self.matrices(pose)[lo][:3, :3]
        e = euler(have.T @ want)
        pose[pw] = dict(pose.get(pw, {}), r=[e[i] - self.parts[pw]["lr"][i] for i in range(3)])
        for n in (up, lo, pw):
            pose[n]["r"] = [round(float(x), 2) for x in pose[n]["r"]]
        return pose

    # ---- JSON
    def shape(self, atlas, texture, animations):
        els = {}
        roots = []
        for n in self.order:
            p = self.parts[n]
            f = [round(float(x), 3) for x in p["from"]]
            e = {"name": n, "from": f, "to": [round(f[i] + float(p["size"][i]), 3) for i in range(3)],
                 "rotationOrigin": [round(float(x), 3) for x in p["origin"]]}
            for ax, v in zip("XYZ", p["lr"]):
                if abs(v) > 0.005:
                    e["rotation" + ax] = round(float(v), 2)
            e["faces"] = {fc: {"texture": "#skin", "uv": atlas.uv[(n, fc)]} for fc in atlas.faces_of(p)}
            if n == self.order[0]:
                e["attachmentpoints"] = [{"code": "Center", "posX": str(round(p["size"][0] / 2, 1)), "posY": str(round(p["size"][1] / 2, 1)),
                                          "posZ": str(round(p["size"][2] / 2, 1)), "rotationX": "0.0", "rotationY": "0.0", "rotationZ": "0.0"}]
            els[n] = e
            if p["parent"]:
                els[p["parent"]].setdefault("children", []).append(e)
            else:
                roots.append(e)
        return {"textureWidth": atlas.W // PPV, "textureHeight": atlas.H // PPV, "textureSizes": {}, "textures": {"skin": texture},
                "elements": roots, "animations": animations}


class Atlas:
    def __init__(self, rig):
        self.rig = rig
        rects = []
        for n in rig.order:
            p = rig.parts[n]
            for f in self.faces_of(p):
                w, h = (max(1, int(math.floor(p["size"][a] * PPV + 0.35))) for a in FACE_AX[f])
                rects.append(((n, f), w, h))
        rects.sort(key=lambda r: (-r[2], -r[1], r[0]))
        best = None
        for W in (32, 48, 64, 80, 96, 112, 128, 160, 192, 256):
            x = y = shelf = 2
            x, y, shelf = 1, 1, 0
            pos, ok = {}, True
            for k, w, h in rects:
                if w + 2 * PAD + 2 > W:
                    ok = False
                    break
                if x + w + 2 * PAD > W - 1:
                    x, y, shelf = 1, y + shelf, 0
                pos[k] = (x + PAD, y + PAD, w, h)
                x += w + 2 * PAD
                shelf = max(shelf, h + 2 * PAD)
            if ok and y + shelf + 1 <= W:
                best = (W, int(math.ceil((y + shelf + 1) / 16) * 16), pos)
                break
        self.W, self.H, self.pos = best
        self.uv = {k: [x / PPV, y / PPV, (x + w) / PPV, (y + h) / PPV] for k, (x, y, w, h) in self.pos.items()}

    def faces_of(self, p):
        s = p["size"]
        out = []
        for f, (a, b) in FACE_AX.items():
            if p["faces"] is not None and f not in p["faces"]:
                continue
            if p["faces"] is None and (s[a] < 1e-6 or s[b] < 1e-6):
                continue
            out.append(f)
        return out

    def texels(self):
        """Per face: dict(name, face, x0, y0, w, h, P (h, w, 3) rest-pose places, L (h, w, 3) places from the part's joint in its own
        axes, F (h, w, 3) 0..1 in the box, N)."""
        M = self.rig.matrices()
        for (n, f), (x0, y0, w, h) in self.pos.items():
            p = self.rig.parts[n]
            c = [np.array(q, float) for q in FACE_DEF[f]]
            S, T = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
            top = c[3] + (c[2] - c[3]) * S[..., None]
            bot = c[0] + (c[1] - c[0]) * S[..., None]
            F = top + (bot - top) * T[..., None]
            loc = F * p["size"]
            P = loc @ M[n][:3, :3].T + M[n][:3, 3]
            N = M[n][:3, :3] @ np.array(NORMAL[f], float)
            yield dict(name=n, face=f, x0=x0, y0=y0, w=w, h=h, P=P, L=loc + p["off"], F=F, N=N, tags=p["tags"])

    @staticmethod
    def jitter(t, c, amp=3.2):
        """A few steps of value from texel to texel, as in vanilla's skins (no two neighbours quite the same); black and alpha stay."""
        rng = np.random.default_rng([5, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        j = np.zeros_like(c)
        j[..., :3] = np.clip(rng.normal(0, amp, (t["h"], t["w"], 1)), -7, 7) * (c[..., :3].max(axis=-1, keepdims=True) > 30)
        return j

    def image(self, paint):
        """paint(face dict) -> (h, w, 4) float 0..255."""
        im = np.zeros((self.H, self.W, 4))
        for t in self.texels():
            c = paint(t)
            c = c + self.jitter(t, c)
            c = np.clip(np.rint(c), 0, 255)
            x0, y0, w, h = t["x0"], t["y0"], t["w"], t["h"]
            ext = np.pad(c, ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")
            im[y0 - PAD:y0 + h + PAD, x0 - PAD:x0 + w + PAD] = ext
        return Image.fromarray(im.astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- paint

def _patch(path, box, turn=False):
    a = np.asarray(Image.open(VANILLA / "textures/entity/animal/mammal" / path).convert("L").crop(box), float)
    if turn:
        a = a.T
    k = np.ones((5, 5)) / 25
    pad = np.pad(a, 2, mode="reflect")
    blur = np.array([[np.sum(pad[i:i + 5, j:j + 5] * k) for j in range(a.shape[1])] for i in range(a.shape[0])])
    r = a - blur
    return r / (r.std() + 1e-6)


_BRUSH = {}


def brush(kind, w, h, rng):
    """A w x h piece of the brushwork (luminance less its local mean, unit deviation) of a vanilla skin, strokes running down."""
    if not _BRUSH:
        _BRUSH["bear"] = _patch("bear/black-adult1.png", (70, 72, 142, 138), turn=True)       # flank fur, drawn sideways in the skin
        _BRUSH["raccoon"] = _patch("raccoon/common-male1.png", (4, 32, 60, 54))
    b = _BRUSH[kind]
    b = np.tile(np.block([[b, b[:, ::-1]], [b[::-1], b[::-1, ::-1]]]), (1 + h // b.shape[0], 1 + w // b.shape[1]))
    y, x = rng.integers(0, b.shape[0] - h), rng.integers(0, b.shape[1] - w)
    return b[y:y + h, x:x + w]


def strokes(w, h, rng, slant=0.0, length=(2, 5), horizontal=False, mix=0.35, kind="bear"):
    """(h, w) of about -1..1: each texel belongs to a one-texel stroke `length` texels long that leans `slant` texels sideways a texel
    down (or runs along the rows if horizontal)."""
    if horizontal:
        return strokes(h, w, rng, slant, length, False, mix, kind).T
    n = w + int(abs(slant) * h) + 4
    cols = np.zeros((h + 8, n))
    for c in range(n):
        y = -rng.integers(0, length[1])
        prev = 0.0
        while y < h + 8:
            L = rng.integers(length[0], length[1] + 1)
            v = rng.normal(0, 0.6)
            if abs(v - prev) < 0.35:
                v = -v if abs(v) > 0.3 else v + math.copysign(0.45, v)
            cols[max(0, y):max(0, y + L), c] = v
            if y + L - 1 >= 0 and y + L - 1 < h + 8:
                cols[y + L - 1, c] += 0.18 * np.sign(v)
            prev = v
            y += L
    out = np.zeros((h, w))
    base = int(abs(slant) * h) + 1 if slant > 0 else 1
    for j in range(h):
        sh = int(round(j * slant))
        idx = np.clip(np.arange(w) - sh + base, 0, n - 1)
        out[j] = cols[j, idx]
    return (1 - mix) * out + mix * 0.6 * brush(kind, w, h, rng)


def ramp(cols, v):
    """Colour steps: cols (n, 3) dark to light, v 0..1 -> the nearest step (flat steps, no blends: hand-pixelled)."""
    cols = np.asarray(cols, float)
    i = np.clip(np.rint(v * (len(cols) - 1)), 0, len(cols) - 1).astype(int)
    return cols[i]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- animation JSON

def anim(code, frames, keys, stop="EaseOut", end="Repeat"):
    """keys: {frame: pose}; every track is completed to whole triplets."""
    kfs = []
    for f in sorted(keys):
        els = {}
        for n, k in keys[f].items():
            e = {}
            if "o" in k:
                e.update({"offset" + a: round(float(v), 3) for a, v in zip("XYZ", k["o"])})
            if "r" in k:
                e.update({"rotation" + a: round(float(v), 2) for a, v in zip("XYZ", k["r"])})
            if e:
                els[n] = e
        kfs.append({"frame": int(f), "elements": els})
    assert max(keys) < frames, code
    return {"name": code, "code": code, "quantityframes": frames, "onActivityStopped": stop, "onAnimationEnd": end, "keyframes": kfs}


def save(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")
