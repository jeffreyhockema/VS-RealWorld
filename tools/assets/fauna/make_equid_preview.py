"""Offline preview of a Vintage Story entity shape: draws the cuboids side-on and top-down with PIL (no game needed).

    python make_equid_preview.py shape.json texture.png out.png [more shapes...]

Coordinates follow the shape format: a child element's from/to/rotationOrigin are relative to its parent's `from`, in the
parent's rotated frame; an element rotates about its rotationOrigin (z first, then y, then x). Front of the animal is -x.
Used by make_equid.py (`--preview`) to judge proportions; the rest pose only (no animation).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from vsjson import load  # noqa: E402


def rot(rx, ry, rz):
    def m(a, ax):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        if ax == 0: return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        if ax == 1: return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return m(rx, 0) @ m(ry, 1) @ m(rz, 2)


def boxes(shape, scale=1.0):
    """Yields (name, 8 world corners as an array, element) for every cuboid in the rest pose."""
    out = []

    def walk(els, chain):
        for e in els:
            f = np.array(e["from"], float); t = np.array(e["to"], float)
            o = np.array(e.get("rotationOrigin", [0, 0, 0]), float)
            R = rot(e.get("rotationX", 0) or 0, e.get("rotationY", 0) or 0, e.get("rotationZ", 0) or 0)
            ch = chain + [(R, o, f)]
            xs = [(f[0], t[0]), (f[1], t[1]), (f[2], t[2])]
            corners = np.array([[a, b, c] for a in xs[0] for b in xs[1] for c in xs[2]])
            w = []
            for p in corners:
                q = p
                # innermost first: rotate in own frame, then step to the parent's declared system (add parent's from)
                for i in range(len(ch) - 1, -1, -1):
                    Ri, oi, fi = ch[i]
                    q = Ri @ (q - oi) + oi
                    if i > 0:
                        q = q + ch[i - 1][2]
                w.append(q)
            out.append((e["name"], np.array(w) * scale, e))
            walk(e.get("children") or [], ch)
    walk(shape["elements"], [])
    return out


def colour_of(e, tex, tw, th):
    """Average texture colour of the element's side faces."""
    if tex is None: return (150, 120, 90)
    px = []
    for fn in ("east", "west", "north", "south", "up"):
        fc = (e.get("faces") or {}).get(fn)
        if not fc or "uv" not in fc: continue
        u1, v1, u2, v2 = fc["uv"]
        sx, sy = tex.shape[1] / tw, tex.shape[0] / th
        x1, x2 = sorted((int(u1 * sx), int(u2 * sx))); y1, y2 = sorted((int(v1 * sy), int(v2 * sy)))
        reg = tex[y1:max(y2, y1 + 1), x1:max(x2, x1 + 1)]
        reg = reg.reshape(-1, 4)
        reg = reg[reg[:, 3] > 128]
        if len(reg): px.append(reg[:, :3].mean(axis=0))
    return tuple(int(v) for v in np.mean(px, axis=0)) if px else (150, 120, 90)


HELPERS = ("LANTERN", "Storage", "Parent", "smallbow", "dummycrock", "TempGear", "Sleep", "pupil", "Hoof1", "Hoof2")


def hull(pts):
    pts = sorted(set(map(tuple, pts)))
    if len(pts) < 3: return pts
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo = []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def draw_view(shape, tex, size, side=True, k=12, label=None, mark=(), scale=1.0, human=False):
    tw, th = (shape.get("textureWidth") or 16), (shape.get("textureHeight") or 16)
    bx = boxes(shape, scale)
    allp = np.concatenate([b[1] for b in bx])
    # side: x horizontal (front on the left), y up; top: x horizontal, z vertical
    ax = (0, 1) if side else (0, 2)
    lo = allp.min(axis=0); hi = allp.max(axis=0)
    W = int((hi[ax[0]] - lo[ax[0]]) * k) + 30
    H = int((hi[ax[1]] - lo[ax[1]]) * k) + 30
    img = Image.new("RGB", (W, H), (214, 226, 232)); d = ImageDraw.Draw(img)
    depth = 2 if side else 1
    order = sorted(bx, key=lambda b: (b[1][:, depth].mean(), b[1][:, 1].mean()) if side else b[1][:, 1].mean())
    for name, c, e in order:
        if any(w in name for w in HELPERS): continue
        if np.ptp(c[:, 0]) < 0.35 and np.ptp(c[:, 1]) < 0.35 and np.ptp(c[:, 2]) < 0.35: continue
        pts = []
        for p in c:
            x = 15 + (p[ax[0]] - lo[ax[0]]) * k
            y = (H - 15 - (p[1] - lo[1]) * k) if side else (15 + (p[2] - lo[2]) * k)
            pts.append((x, y))
        col = colour_of(e, tex, tw, th)
        poly = hull(pts)
        if len(poly) >= 3:
            d.polygon(poly, fill=col, outline=tuple(int(v * 0.55) for v in col))
    if human:   # a 1.8 m player (16 units to the block), 0.6 m wide, beside the animal's rear
        hx = W - 8 - 0.6 * 16 * k; top = H - 15 - 1.8 * 16 * k
        if side: d.rectangle([hx, top, hx + 0.6 * 16 * k, H - 15], outline=(200, 40, 40))
    d.text((6, 4), label or "", fill=(0, 0, 0))
    return img


def sheet(shapes, out, k=12):
    """shapes: list of (label, shape dict, texture RGBA array or None). Side view above, top view below, each column a shape."""
    cols = []
    for item in shapes:
        label, sh, tex = item[:3]; sc = item[3] if len(item) > 3 else 1.0
        a = draw_view(sh, tex, None, True, k, label, scale=sc, human=True)
        b = draw_view(sh, tex, None, False, k, "", scale=sc)
        cols.append((a, b))
    W = sum(max(a.width, b.width) for a, b in cols) + 10 * len(cols)
    H = max(a.height for a, b in cols) + max(b.height for a, b in cols) + 20
    img = Image.new("RGB", (W, H), (240, 240, 240)); x = 5
    for a, b in cols:
        img.paste(a, (x, 5)); img.paste(b, (x, a.height + 15)); x += max(a.width, b.width) + 10
    img.save(out)
    return img


if __name__ == "__main__":
    shp = []
    args = sys.argv[1:]
    out = args[2]
    sh = load(args[0]); tex = np.asarray(Image.open(args[1]).convert("RGBA"))
    sheet([(os.path.basename(args[0]), sh, tex)], out)


# ---------------------------------------------------------------------------- a small textured renderer (orthographic, z-buffered)

def _faces(e, f, t):
    """Corners (A at uv1,v1; B at u2,v1; D at u1,v2) of each face, guessed from the format: side faces read left to right as a viewer outside sees them."""
    x0, y0, z0 = f; x1, y1, z1 = t
    return {
        "north": ((x1, y1, z0), (x0, y1, z0), (x1, y0, z0), (0, 0, -1)),
        "south": ((x0, y1, z1), (x1, y1, z1), (x0, y0, z1), (0, 0, 1)),
        "east": ((x1, y1, z1), (x1, y1, z0), (x1, y0, z1), (1, 0, 0)),
        "west": ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0), (-1, 0, 0)),
        "up": ((x0, y1, z0), (x1, y1, z0), (x0, y1, z1), (0, 1, 0)),
        "down": ((x0, y0, z1), (x1, y0, z1), (x0, y0, z0), (0, -1, 0)),
    }


def _chain_points(shape):
    """Per element: its world transform as a function on points (in the element's declared frame)."""
    out = []

    def walk(els, chain):
        for e in els:
            f = np.array(e["from"], float)
            o = np.array(e.get("rotationOrigin", [0, 0, 0]), float)
            R = rot(e.get("rotationX", 0) or 0, e.get("rotationY", 0) or 0, e.get("rotationZ", 0) or 0)
            ch = chain + [(R, o, f)]

            def tf(p, ch=ch):
                q = np.array(p, float)
                for i in range(len(ch) - 1, -1, -1):
                    Ri, oi, fi = ch[i]
                    q = Ri @ (q - oi) + oi
                    if i > 0: q = q + ch[i - 1][2]
                return q
            out.append((e, tf, ch))
            walk(e.get("children") or [], ch)
    walk(shape["elements"], [])
    return out


def render3d(shape, tex, yaw=0.0, pitch=0.0, k=14, scale=1.0, bg=(214, 226, 232), pad=24):
    """tex: RGBA uint8 array sized like the shape's texture (any multiple). Returns a PIL image."""
    tw, th = shape["textureWidth"], shape["textureHeight"]
    sx, sy = tex.shape[1] / tw, tex.shape[0] / th
    cy, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    Ry = np.array([[cy, 0, sy_], [0, 1, 0], [-sy_, 0, cy]]); Rp = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    V = Rp @ Ry
    items = [(e, tf) for e, tf, ch in _chain_points(shape) if not any(w in e["name"] for w in HELPERS)]
    # extent
    pts = []
    for e, tf in items:
        f, t = e["from"], e["to"]
        for a in (f[0], t[0]):
            for b in (f[1], t[1]):
                for c in (f[2], t[2]): pts.append(V @ (tf((a, b, c)) * scale))
    pts = np.array(pts)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    W = int((hi[0] - lo[0]) * k) + 2 * pad; H = int((hi[1] - lo[1]) * k) + 2 * pad
    img = np.zeros((H, W, 3), dtype=np.float64); img[:] = bg
    zb = np.full((H, W), -1e9)
    light = np.array([-0.4, 0.8, 0.45]); light /= np.linalg.norm(light)
    for e, tf in items:
        f, t = e["from"], e["to"]
        if max(t[i] - f[i] for i in range(3)) < 0.35: continue
        fc = _faces(e, f, t)
        for fn, fd in (e.get("faces") or {}).items():
            if fd.get("enabled") is False or fd.get("texture") == "#null": continue
            A, B, D, n = fc[fn]
            A, B, D = (V @ (tf(p) * scale) for p in (A, B, D))
            # a face's world normal
            Aw, Bw, Dw = (tf(p) * scale for p in fc[fn][:3])
            nw = np.cross(Bw - Aw, Dw - Aw)
            nn = np.linalg.norm(nw)
            if nn < 1e-9: continue
            nw = nw / nn
            if fn in ("north", "west", "up", "down"): pass
            outward = np.array(fc[fn][3], float)
            # the outward normal after the element's rotation
            c0 = tf(((f[0] + t[0]) / 2, (f[1] + t[1]) / 2, (f[2] + t[2]) / 2)) * scale
            c1 = tf(tuple(np.array([(f[0] + t[0]) / 2, (f[1] + t[1]) / 2, (f[2] + t[2]) / 2]) + outward * 0.5)) * scale
            on = c1 - c0; on = on / (np.linalg.norm(on) + 1e-9)
            vn = V @ on
            if vn[2] <= 0: continue                      # back face (camera looks along -z)
            shade = 0.5 + 0.5 * max(0.0, float(on @ light))
            P = [np.array([(p[0] - lo[0]) * k + pad, H - ((p[1] - lo[1]) * k + pad)]) for p in (A, B, D)]
            z = [p[2] for p in (A, B, D)]
            M = np.array([[P[1][0] - P[0][0], P[2][0] - P[0][0]], [P[1][1] - P[0][1], P[2][1] - P[0][1]]])
            if abs(np.linalg.det(M)) < 1e-6: continue
            Mi = np.linalg.inv(M)
            xs = [P[0][0], P[1][0], P[2][0], P[1][0] + P[2][0] - P[0][0]]; ys = [P[0][1], P[1][1], P[2][1], P[1][1] + P[2][1] - P[0][1]]
            x1, x2 = max(int(min(xs)) - 1, 0), min(int(max(xs)) + 2, W); y1, y2 = max(int(min(ys)) - 1, 0), min(int(max(ys)) + 2, H)
            if x2 <= x1 or y2 <= y1: continue
            gx, gy = np.meshgrid(np.arange(x1, x2) + 0.5, np.arange(y1, y2) + 0.5)
            a = Mi[0, 0] * (gx - P[0][0]) + Mi[0, 1] * (gy - P[0][1]); b = Mi[1, 0] * (gx - P[0][0]) + Mi[1, 1] * (gy - P[0][1])
            m = (a >= 0) & (a < 1) & (b >= 0) & (b < 1)
            if not m.any(): continue
            u1, v1, u2, v2 = fd["uv"]
            rot_ = (fd.get("rotation") or 0) // 90 % 4
            aa, bb = a, b
            for _ in range(rot_): aa, bb = bb, 1 - aa
            uu = u1 + aa * (u2 - u1); vv = v1 + bb * (v2 - v1)
            px = np.clip((uu * sx).astype(int), 0, tex.shape[1] - 1); py = np.clip((vv * sy).astype(int), 0, tex.shape[0] - 1)
            texel = tex[py, px]
            zz = z[0] + a * (z[1] - z[0]) + b * (z[2] - z[0])
            ok = m & (texel[..., 3] > 128) & (zz > zb[y1:y2, x1:x2])
            sub = img[y1:y2, x1:x2]; zsub = zb[y1:y2, x1:x2]
            sub[ok] = texel[..., :3][ok] * shade
            zsub[ok] = zz[ok]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def contact(rows, out, label_h=14):
    """rows: list of (label, PIL image); lays them side by side."""
    W = sum(i.width for _, i in rows) + 6 * len(rows); H = max(i.height for _, i in rows) + label_h
    sheet_ = Image.new("RGB", (W, H), (240, 240, 240)); d = ImageDraw.Draw(sheet_); x = 3
    for lab, im in rows:
        sheet_.paste(im, (x, label_h)); d.text((x + 4, 1), lab, fill=(0, 0, 0)); x += im.width + 6
    sheet_.save(out)
