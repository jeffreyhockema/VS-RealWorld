"""3D skin painting for the skunks and the opossum (adapted copy of equid_paint.py, which belongs to the horse agent).

Every texel knows its rest-pose world position, its place inside its box and its face normal, so a stripe or a grizzle runs on
across box edges. A fresh uv atlas: one rectangle per enabled face, PPU texels per voxel (vanilla's 2 px per model unit, uv in
model units, so the shape's texture density is 1.0 like every vanilla mammal), no face rotation or mirroring (so the game's
90/270 uv turn, which entityrender draws the other way, never comes up).

    relayout(shape)            new atlas; sets textureWidth/Height; returns (pw, ph) in pixels
    paint(shape, size, fn)     fn(ctx) per face -> RGB (h, w, 3); ctx: P world positions, L inside-box 0..1, n normal, name, face
    bleed(img)                 grows every face rectangle 1 px into its 3 px gutter (no seams from mip bleed; the middle stays clear)
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import entityrender as er  # noqa: E402

PPU = 2


def walk(els):
    for e in els:
        yield e
        yield from walk(e.get("children") or [])


def enabled(fc):
    return fc.get("enabled") is not False and fc.get("texture") not in (None, "#null")


def face_dims(e, f):
    s = [e["to"][i] - e["from"][i] for i in range(3)]
    return {"north": (s[0], s[1]), "south": (s[0], s[1]), "east": (s[2], s[1]), "west": (s[2], s[1]),
            "up": (s[0], s[2]), "down": (s[0], s[2])}[f]


def relayout(shape, ppu=PPU, gap=3):
    items = []
    for e in walk(shape["elements"]):
        for f, fc in (e.get("faces") or {}).items():
            if not enabled(fc):
                continue
            du, dv = face_dims(e, f)
            w, h = max(1, int(abs(du) * ppu + 0.45)), max(1, int(abs(dv) * ppu + 0.45))
            items.append((h, w, e["name"], f, fc))
    area = sum((w + gap) * (h + gap) for h, w, *_ in items)
    width = 16 * int(np.ceil(np.sqrt(area * 1.2) / 16))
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
    shape["textureWidth"], shape["textureHeight"] = int(width // ppu), int(height // ppu)
    shape["textureSizes"] = {"skin": [int(width // ppu), int(height // ppu)]}
    return width, height


def paint(shape, size, fn, ppu=PPU):
    pw, ph = size
    img = np.zeros((ph, pw, 4))
    els = {e["name"]: e for e in walk(shape["elements"])}
    for f, pts, n, uv, name, rot, plane in er.quads2(shape, None):
        e = els[name]
        u1, v1, u2, v2 = uv
        x1, x2 = int(round(min(u1, u2) * ppu)), int(round(max(u1, u2) * ppu))
        y1, y2 = int(round(min(v1, v2) * ppu)), int(round(max(v1, v2) * ppu))
        if x2 <= x1 or y2 <= y1:
            continue
        xs = ((np.arange(x1, x2) + 0.5) / ppu - u1) / (u2 - u1)
        ys = ((np.arange(y1, y2) + 0.5) / ppu - v1) / (v2 - v1)
        s_, t_ = np.meshgrid(xs, ys)
        t_ = 1 - t_
        P0, P1, P2, P3 = [np.array(p, float) for p in pts]          # BL BR TR TL
        P = P0 + s_[..., None] * (P1 - P0) + t_[..., None] * (P3 - P0)
        c = [np.array(q, float) for q in er.mp.FACE_DEF[f]]
        L = c[0] + s_[..., None] * (c[1] - c[0]) + t_[..., None] * (c[3] - c[0])
        ctx = dict(P=P, L=L, n=np.array(n, float), el=e, face=f, name=name, rect=(x1, y1, x2, y2), s=s_, t=t_)
        img[y1:y2, x1:x2, :3] = fn(ctx)
        img[y1:y2, x1:x2, 3] = 255
    return img


def bleed(img, passes=1):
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


def hash01(*ints):
    """A repeatable pseudo-random 0..1 per integer lattice point (arrays allowed)."""
    h = np.zeros(np.broadcast(*ints).shape, dtype=np.uint64)
    for i, v in enumerate(ints):
        h = h ^ (np.asarray(v).astype(np.int64).astype(np.uint64) * np.uint64([0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D][i % 3]))
        h = (h ^ (h >> np.uint64(13))) * np.uint64(0x5BD1E995)
        h = h & np.uint64(0xFFFFFFFF)
    return (h % np.uint64(10007)).astype(float) / 10007.0


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def lattice(P, ppu=PPU):
    """Integer texel lattice of world positions (half a voxel per texel), for noise that is the same on both sides of a seam."""
    q = np.floor(P * ppu + 1e-4).astype(np.int64)
    return q[..., 0], q[..., 1], q[..., 2]


def strands(P, seed, length=2):
    """Vanilla's hand-pixelled fur: a value per short vertical strand of texels (-1..1, stepped to quarters)."""
    x, y, z = lattice(P)
    g = 0.6 * hash01(x + seed, (y // length) + 7 * seed, z) + 0.4 * hash01(x, y + seed, z + 3)
    return np.clip(np.round((g - 0.5) * 5) / 4, -1, 1)
