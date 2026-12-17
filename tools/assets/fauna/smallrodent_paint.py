"""Paints an entity skin from the shape itself, the way a texture artist paints in 3D: every texel knows where it sits on the animal
(its rest-pose world position, its place inside its box, the face's normal), so a colour or a gradient runs on across box edges
and the shoulder, barrel and rump read as one mass instead of a row of panels (the luminance-recoloured elk skin carried the elk's
dark box ends and pale patches into every coat: light seams and a dark-necked, pale-rumped horse).

    relayout(shape, ppu)            fresh uv atlas: one rectangle per enabled face, ppu texels per voxel, 1 px gutters, no face
                                    rotation or mirroring; sets textureWidth/Height (uv units = ppu px)
    paint(shape, ppu, size, fn)     calls fn(ctx) per face; ctx has P (h, w, 3) world positions, L (h, w, 3) positions inside the
                                    box (0..1), n the world normal, el the element, face, name, rect; fn returns RGB (h, w, 3)
    bleed(img)                      fills the gutters with the neighbouring face colours (no light or dark seams from mip bleed)

A copy of equid_paint.py (qa-horse's, commit cfe0de17) for the marmots and pika (make_smallrodent.py), so changes to the
equids' painter don't move these skins; make_pinniped's FACE_DEF is copied in too. Rest pose only; names must be unique in the
shape.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import entityrender as er  # noqa: E402

# the game's cube tessellation (copied from make_pinniped.py): BL, BR, TR, TL of each face seen from outside
FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}

FACES = ("north", "east", "south", "west", "up", "down")


def walk(els):
    for e in els:
        yield e
        yield from walk(e.get("children") or [])


def enabled(fc):
    return fc.get("enabled") is not False and fc.get("texture") not in (None, "#null")


def face_dims(e, f):
    """(u, v) extent of a face in voxels: north/south x by y, east/west z by y, up/down x by z."""
    s = [e["to"][i] - e["from"][i] for i in range(3)]
    return {"north": (s[0], s[1]), "south": (s[0], s[1]), "east": (s[2], s[1]), "west": (s[2], s[1]),
            "up": (s[0], s[2]), "down": (s[0], s[2])}[f]


def relayout(shape, ppu=2, width=None, gap=2, texname=None):
    """Packs every enabled face into a new atlas (shelf packing, tallest first). Returns (pw, ph) in pixels."""
    items = []
    for e in walk(shape["elements"]):
        for f, fc in (e.get("faces") or {}).items():
            if not enabled(fc):
                continue
            du, dv = face_dims(e, f)
            w, h = max(1, int(abs(du) * ppu + 0.3)), max(1, int(abs(dv) * ppu + 0.3))     # rounds a little down: thin faces would inflate the density
            items.append((h, w, e["name"], f, fc))
    area = sum((w + gap) * (h + gap) for h, w, *_ in items)
    if width is None:
        width = 16 * int(np.ceil(np.sqrt(area * 1.15) / 16))
    items.sort(key=lambda t: (-t[0], -t[1], t[2], t[3]))
    x = y = gap // 2
    row = 0
    for h, w, name, f, fc in items:
        if x + w + gap // 2 > width:
            x = gap // 2; y += row + gap; row = 0
        fc["uv"] = [x / ppu, y / ppu, (x + w) / ppu, (y + h) / ppu]
        fc.pop("rotation", None)
        x += w + gap; row = max(row, h)
    height = 16 * int(np.ceil((y + row + gap) / 16))
    # the game reads textureWidth/Height and textureSizes as integers ("96.0" fails to deserialize and the shape does not load):
    # width and height are multiples of 16 px, so they divide by ppu exactly
    assert width % ppu == 0 and height % ppu == 0, (width, height, ppu)
    tw, th = width // ppu, height // ppu
    shape["textureWidth"], shape["textureHeight"] = int(tw), int(th)
    if texname:
        shape["textureSizes"] = {texname: [int(tw), int(th)]}
    return width, height


def paint(shape, ppu, size, fn, poses=None):
    """size = (pw, ph) pixels. Returns float RGBA (ph, pw, 4)."""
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
        if rot == 90:
            s_, t_ = YS, XS
        elif rot == 180:
            s_, t_ = 1 - XS, YS
        elif rot == 270:
            s_, t_ = 1 - YS, 1 - XS
        else:
            s_, t_ = XS, 1 - YS
        P0, P1, P2, P3 = [np.array(p, float) for p in pts]          # BL BR TR TL
        P = P0 + s_[..., None] * (P1 - P0) + t_[..., None] * (P3 - P0)
        c = [np.array(q, float) for q in FACE_DEF[f]]
        L = c[0] + s_[..., None] * (c[1] - c[0]) + t_[..., None] * (c[3] - c[0])
        ctx = dict(P=P, L=L, n=np.array(n, float), el=e, face=f, name=name, rect=(x1, y1, x2, y2), s=s_, t=t_)
        rgb = fn(ctx)
        img[y1:y2, x1:x2, :3] = rgb
        img[y1:y2, x1:x2, 3] = 255
    return img


def bleed(img, passes=2):
    """Grows every painted rectangle into the transparent gutter around it by `passes` pixels (edge colours)."""
    a = img.copy()
    for _ in range(passes):
        op = a[..., 3] > 0
        acc = np.zeros(a.shape[:2] + (3,)); cnt = np.zeros(a.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(a, dy, 0), dx, 1)
            so = np.roll(np.roll(op, dy, 0), dx, 1)
            acc += sh[..., :3] * so[..., None]; cnt += so
        fill = (~op) & (cnt > 0)
        a[fill, :3] = acc[fill] / cnt[fill][:, None]
        a[fill, 3] = 255
    return a


def stepped_grain(shape_hw, seed, amp=0.05, strand=2, spread=5.0):
    """Vanilla's hand-pixelled fur: stepped light/dark texels in short vertical strands (multiplier around 1)."""
    rng = np.random.default_rng(seed)
    h, w = shape_hw
    g = rng.random((h + strand, w))
    k = sum(g[i:i + h] for i in range(strand)) / strand * 0.6 + 0.4 * g[:h]
    k = np.round((k - 0.5) * spread) / 4         # a wider spread leaves fewer texels on the middle step (flat runs)
    return 1 + amp * 2 * np.clip(k, -1, 1)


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
