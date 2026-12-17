"""Helpers for make_rodents.py (California ground squirrel, American beaver, mountain beaver).

The 3D skin painter is a copy of equid_paint.py (owned by the equids pass; copied, not imported, so their changes cannot move
ours): every texel knows its rest-pose world position, its place inside its box and its face normal, so countershading, the
squirrel's shoulder mantle or the beaver's tail scales run on across box edges.

    relayout(shape, ppu)        fresh uv atlas, one rectangle per enabled face, no face rotation (so the game's 90/270 uv turn
                                cannot flip anything), integer textureWidth/Height
    paint(shape, ppu, size, fn) fn(ctx) -> RGB per face; ctx: P world positions (h, w, 3), L positions inside the box (0..1),
                                n world normal, el, face, name
    bleed(img)                  fills the gutters with the edge colours
Shape helpers:
    put(shape, name, f, t, o, r)    sets an element's box, origin and rotation; children keep their place in the model
    add(shape, parent, name, f, t, o, r)   a new element (all six faces) under a parent
    skin_key(shape)             every face on "#skin", textureSizes set by relayout
    ground(shape)               moves the root so the rest pose's lowest point is on y = 0
    anim(shape, code, frames)   adds (or replaces) an animation: frames = [(frame, {element: {rotationZ: ..}})]
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import entityrender as er  # noqa: E402
from make_coyote_cougar_lib import (boxes, find, walk as walk_parent, edit_box)  # noqa: E402,F401

FACES = ("north", "east", "south", "west", "up", "down")


def walk(els):
    for e in els:
        yield e
        yield from walk(e.get("children") or [])


# ---------------------------------------------------------------- shapes

def put(shape, name, f=None, t=None, o=None, r=None):
    """Element box (from f, to t), rotation origin o and rotation r = (rx, ry, rz), all in the parent's frame. A changed `from`
    moves the children back by the same amount, so they stay where they were in the model."""
    e = edit_box(shape, name, frm=f, to=t)
    if o is not None:
        e["rotationOrigin"] = [round(v, 4) for v in o]
    if r is not None:
        for k, v in zip(("rotationX", "rotationY", "rotationZ"), r):
            if v is not None:
                e[k] = v
    return e


def cube_faces(key="skin"):
    return {f: {"texture": "#" + key, "uv": [0, 0, 1, 1]} for f in FACES}


def add(shape, parent, name, f, t, o=None, r=(0, 0, 0), faces=None, key="skin"):
    e = {"name": name, "from": [round(v, 4) for v in f], "to": [round(v, 4) for v in t],
         "rotationOrigin": [round(v, 4) for v in (o or f)],
         "faces": faces or cube_faces(key)}
    for k, v in zip(("rotationX", "rotationY", "rotationZ"), r):
        if v:
            e[k] = v
    p = find(shape, parent)
    p.setdefault("children", []).append(e)
    return e


def drop(shape, name):
    for e, parent in walk_parent(shape["elements"]):
        if e["name"] == name:
            (parent["children"] if parent else shape["elements"]).remove(e)
            return
    raise KeyError(name)


def skin_key(shape, key="skin"):
    for e in walk(shape["elements"]):
        for fc in (e.get("faces") or {}).values():
            if "texture" in fc:
                fc["texture"] = "#" + key
    shape["textures"] = {key: "game:entity/animal/mammal/hare/european-male1"}
    shape.pop("textureSizes", None)
    return shape


def lowest(shape):
    return min(p[1] for _, pts, _, _ in boxes(shape) for p in pts)


def ground(shape, at=0.0):
    d = at - lowest(shape)
    root = shape["elements"][0]
    for k in ("from", "to", "rotationOrigin"):
        root[k][1] = round(root[k][1] + d, 4)
    return d


def plant(shape, leg, foot, target=0.0, iters=5):
    """Lengthens (or shortens) a leg at its lower end, its foot moving with it, until the foot's lowest point is at `target`:
    every foot on the ground in the rest pose, none floating (re-proportioned bodies leave them off it)."""
    for _ in range(iters):
        lo = min(p[1] for n, pts, _, _ in boxes(shape) if n == foot for p in pts)
        d = lo - target
        if abs(d) < 0.01:
            break
        e = find(shape, leg)
        e["from"][1] = round(e["from"][1] - d, 4)
    return shape


def anim(shape, code, frames, qf=30, name=None, on_end="Repeat", on_stop="EaseOut"):
    """frames: [(frame, {element: {"rotationZ": .., "offsetY": ..}})]; missing channels default to 0 (the game's rule: a
    keyframe element must carry all three of a channel)."""
    kfs = []
    for fr, els in frames:
        out = {}
        for n, ch in els.items():
            d = {}
            if any(k.startswith("offset") for k in ch):
                d.update({"offsetX": ch.get("offsetX", 0.0), "offsetY": ch.get("offsetY", 0.0), "offsetZ": ch.get("offsetZ", 0.0)})
            if any(k.startswith("rotation") for k in ch):
                d.update({"rotationX": ch.get("rotationX", 0.0), "rotationY": ch.get("rotationY", 0.0), "rotationZ": ch.get("rotationZ", 0.0)})
            out[n] = d
        kfs.append({"frame": fr, "elements": out})
    a = {"name": name or code.capitalize(), "code": code, "quantityframes": qf, "onActivityStopped": on_stop, "onAnimationEnd": on_end,
         "keyframes": kfs}
    anims = shape.setdefault("animations", [])
    anims[:] = [x for x in anims if x.get("code") != code]
    anims.append(a)
    return a


def anim_drop_elements(shape, names):
    """Removes keyframe channels for elements that no longer exist."""
    for a in shape.get("animations", []):
        for kf in a["keyframes"]:
            for n in list(kf["elements"]):
                if n in names:
                    del kf["elements"][n]


def anim_scale(shape, code, element, k, channels=("rotationX", "rotationY", "rotationZ")):
    """Scales an element's keyframed rotations in one animation (k < 1 calms a motion that was sized for longer limbs)."""
    for a in shape.get("animations", []):
        if a["code"] != code:
            continue
        for kf in a["keyframes"]:
            e = kf["elements"].get(element)
            if e:
                for c in channels:
                    if c in e:
                        e[c] = round(e[c] * k, 3)


def anim_offset_scale(shape, k):
    """Scales every keyframe offset (the rig is smaller or larger than the one the animation was made for)."""
    for a in shape.get("animations", []):
        for kf in a["keyframes"]:
            for e in kf["elements"].values():
                for c in ("offsetX", "offsetY", "offsetZ"):
                    if c in e:
                        e[c] = round(e[c] * k, 3)


def pose_lowest(shape, a, frame):
    poses = er.pp.pose_at(a, frame)
    qs = er.quads2(shape, poses)
    return min(p[1] for q in qs for p in q[1])


def ground_anim(shape, code, root="body", at=0.0, iters=3):
    """Shifts the root element in every keyframe of one animation so the pose's lowest point is on the ground (at). The game
    applies a keyframe offset in the element's rotated frame, so the world shift is turned into that frame first."""
    a = next(x for x in shape["animations"] if x["code"] == code)
    e = find(shape, root)
    for _ in range(iters):
        for kf in a["keyframes"]:
            ch = kf["elements"].setdefault(root, {})
            d = at - pose_lowest(shape, a, kf["frame"])
            if abs(d) < 1e-3:
                continue
            rx = math.radians(e.get("rotationX", 0) + ch.get("rotationX", 0))
            ry = math.radians(e.get("rotationY", 0) + ch.get("rotationY", 0))
            rz = math.radians(e.get("rotationZ", 0) + ch.get("rotationZ", 0))
            R = (er.pp.rx(math.degrees(rx)) @ er.pp.ry(math.degrees(ry)) @ er.pp.rz(math.degrees(rz)))[:3, :3]
            loc = R.T @ np.array([0.0, d, 0.0])
            for k, v in zip(("offsetX", "offsetY", "offsetZ"), loc):
                ch[k] = round(ch.get(k, 0.0) + float(v), 3)
    return a


def save_shape(shape, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    shape = copy.deepcopy(shape)
    shape.pop("editor", None)
    path.write_text(json.dumps(shape, indent=1) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- painter (copied from equid_paint.py)

def enabled(fc):
    return fc.get("enabled") is not False and fc.get("texture") not in (None, "#null")


def face_dims(e, f):
    s = [e["to"][i] - e["from"][i] for i in range(3)]
    return {"north": (s[0], s[1]), "south": (s[0], s[1]), "east": (s[2], s[1]), "west": (s[2], s[1]),
            "up": (s[0], s[2]), "down": (s[0], s[2])}[f]


def relayout(shape, ppu=2, width=None, gap=2, texname="skin"):
    items = []
    for e in walk(shape["elements"]):
        for f, fc in (e.get("faces") or {}).items():
            if not enabled(fc):
                continue
            du, dv = face_dims(e, f)
            if abs(du) < 1e-6 or abs(dv) < 1e-6:
                fc["enabled"] = False      # a face of a zero-thickness box (a plane seen edge-on)
                continue
            w, h = max(1, int(abs(du) * ppu + 0.3)), max(1, int(abs(dv) * ppu + 0.3))
            items.append((h, w, e["name"], f, fc))
    area = sum((w + gap) * (h + gap) for h, w, *_ in items)
    if width is None:
        width = 16 * int(np.ceil(np.sqrt(area * 1.15) / 16))
    items.sort(key=lambda t: (-t[0], -t[1], t[2], t[3]))
    x = y = gap // 2
    row = 0
    for h, w, name, f, fc in items:
        if x + w + gap // 2 > width:
            x = gap // 2
            y += row + gap
            row = 0
        fc["uv"] = [x / ppu, y / ppu, (x + w) / ppu, (y + h) / ppu]
        fc.pop("rotation", None)
        x += w + gap
        row = max(row, h)
    height = 16 * int(np.ceil((y + row + gap) / 16))
    assert width % ppu == 0 and height % ppu == 0, (width, height, ppu)
    tw, th = width // ppu, height // ppu
    shape["textureWidth"], shape["textureHeight"] = int(tw), int(th)
    if texname:
        shape["textureSizes"] = {texname: [int(tw), int(th)]}
    return width, height


def paint(shape, ppu, size, fn, poses=None):
    pw, ph = size
    img = np.zeros((ph, pw, 4))
    els = {e["name"]: e for e in walk(shape["elements"])}
    for f, pts, n, uv, name, rot, plane in er.quads2(shape, poses):
        e = els[name]
        u1, v1, u2, v2 = uv
        x1, x2 = int(round(min(u1, u2) * ppu)), int(round(max(u1, u2) * ppu))
        y1, y2 = int(round(min(v1, v2) * ppu)), int(round(max(v1, v2) * ppu))
        if x2 <= x1 or y2 <= y1:
            continue
        px = (np.arange(x1, x2) + 0.5) / ppu
        py = (np.arange(y1, y2) + 0.5) / ppu
        xs = (px - u1) / (u2 - u1)
        ys = (py - v1) / (v2 - v1)
        XS, YS = np.meshgrid(xs, ys)
        s_, t_ = XS, 1 - YS
        P0, P1, P2, P3 = [np.array(p, float) for p in pts]
        P = P0 + s_[..., None] * (P1 - P0) + t_[..., None] * (P3 - P0)
        c = [np.array(q, float) for q in er.mp.FACE_DEF[f]]
        L = c[0] + s_[..., None] * (c[1] - c[0]) + t_[..., None] * (c[3] - c[0])
        ctx = dict(P=P, L=L, n=np.array(n, float), el=e, face=f, name=name, rect=(x1, y1, x2, y2), s=s_, t=t_)
        img[y1:y2, x1:x2, :3] = fn(ctx)
        img[y1:y2, x1:x2, 3] = 255
    return img


def bleed(img, passes=2):
    a = img.copy()
    for _ in range(passes):
        op = a[..., 3] > 0
        acc = np.zeros(a.shape[:2] + (3,))
        cnt = np.zeros(a.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(a, dy, 0), dx, 1)
            so = np.roll(np.roll(op, dy, 0), dx, 1)
            acc += sh[..., :3] * so[..., None]
            cnt += so
        fill = (~op) & (cnt > 0)
        a[fill, :3] = acc[fill] / cnt[fill][:, None]
        a[fill, 3] = 255
    return a


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def hash01(*ints):
    """A repeatable pseudo-random 0..1 per integer lattice point (arrays allowed)."""
    h = np.zeros(np.broadcast(*ints).shape, dtype=np.uint64)
    for i, v in enumerate(ints):
        h = h ^ (np.asarray(v).astype(np.int64).astype(np.uint64) * np.uint64([0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D][i % 3]))
        h = (h ^ (h >> np.uint64(13))) * np.uint64(0x5BD1E995)
        h = h & np.uint64(0xFFFFFFFF)
    return (h % np.uint64(10007)).astype(float) / 10007.0


def vnoise(P, scale, seed=0):
    """Smooth value noise over world positions P (..., 3), cell size `scale` voxels: vanilla's soft low-frequency blotches."""
    q = P / scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * hash01(i[..., 0] + dx + seed * 131, i[..., 1] + dy, i[..., 2] + dz)
    return out


def texel_noise(P, ppu, seed=0):
    """Per-texel 0..1 noise fixed to the texel's world position (the same texel always gets the same value)."""
    q = np.floor(P * ppu + 0.5).astype(np.int64)
    return hash01(q[..., 0] + seed * 7919, q[..., 1], q[..., 2])


def mix(a, b, t):
    """a + (b - a) t; t a scalar, a per-texel (h, w) field, or per channel (h, w, 3)."""
    t = np.asarray(t, float)
    if t.ndim == 2 or t.ndim == 1:
        t = t[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def save_png(img, path):
    from PIL import Image
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8), "RGBA").save(path)
