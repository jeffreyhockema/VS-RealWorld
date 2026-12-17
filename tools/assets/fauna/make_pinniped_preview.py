"""Offline previews of the pinniped shapes: an orthographic software renderer that follows the game's element transform
(ShapeElement.GetLocalTransformMatrix: T(origin) Rx Ry Rz S T(from - origin + offset), child in the parent's frame), with the
skin textures on the faces.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped_preview.py [outdir]

Writes to outdir (default: the session scratchpad fauna-pinnipeds folder): views-<shape>-<texture>.png (side, front, top, rear),
anim-<shape>.png (filmstrips of the animations), lineup.png (every species and form at real scale beside a 1.8 m player bar and
a vanilla wolf and bear), and style.png (our textures beside vanilla animal textures, with the numbers stylecheck.py prints).
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_pinniped as mp  # noqa: E402
from texlib import VANILLA  # noqa: E402

DEFAULT_OUT = Path(r"C:\Users\<user>\AppData\Local\Temp\claude\s\745112318998\scratchpad\fauna-pinnipeds")
D2R = math.pi / 180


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


def sc(x, y, z):
    return np.diag([x, y, z, 1.0])


def load_shape(kind):
    return json.loads((mp.SHAPES_DIR / f"{kind}.json").read_text(encoding="utf-8"))


def pose_at(anim, frame):
    """Poses {name: dict} of a shape's animation at a (fractional) frame, with the game's rules (Animation.GenerateFrameForElement)."""
    qf = anim["quantityframes"]
    tracks = {}
    for kf in anim["keyframes"]:
        for name, e in kf["elements"].items():
            t = tracks.setdefault(name, {"o": [], "r": [], "s": []})
            if "offsetX" in e:
                t["o"].append((kf["frame"], [e["offsetX"], e["offsetY"], e["offsetZ"]]))
            if "rotationX" in e:
                t["r"].append((kf["frame"], [e["rotationX"], e["rotationY"], e["rotationZ"]]))
            if "stretchX" in e:
                t["s"].append((kf["frame"], [e["stretchX"], e["stretchY"], e["stretchZ"]]))

    def interp(lst):
        if not lst:
            return None
        lst = sorted(lst, key=lambda a: a[0])
        li = -1
        for i, (f, _) in enumerate(lst):
            if f <= frame:
                li = i
        left = lst[li] if li >= 0 else lst[-1]
        right = lst[li + 1] if 0 <= li and li + 1 < len(lst) else lst[0]
        if left is right or left[0] == right[0] or left[0] == frame:
            return list(left[1])
        if right[0] < left[0]:
            t = ((frame - left[0]) % qf) / (right[0] + (qf - left[0]))
        else:
            t = (frame - left[0]) / (right[0] - left[0])
        return [a + (b - a) * t for a, b in zip(left[1], right[1])]

    poses = {}
    for name, t in tracks.items():
        p = {}
        o, r, s = interp(t["o"]), interp(t["r"]), interp(t["s"])
        if o:
            p["o"] = o
        if r:
            p["r"] = r
        if s:
            p["s"] = s
        poses[name] = p
    return poses


def quads(shape, poses):
    """[(face, 4 world points BL BR TR TL, normal, uv, element name)] of the posed shape."""
    out = []

    def walk(els, pm):
        for e in els:
            p = (poses or {}).get(e["name"], {})
            o = e.get("rotationOrigin", [0, 0, 0])
            r = p.get("r", [0, 0, 0])
            s = p.get("s", [1, 1, 1])
            off = p.get("o", [0, 0, 0])
            m = tr(*o) @ rx(e.get("rotationX", 0) + r[0]) @ ry(e.get("rotationY", 0) + r[1]) @ rz(e.get("rotationZ", 0) + r[2]) @ sc(*s)
            m = m @ tr(e["from"][0] - o[0] + off[0], e["from"][1] - o[1] + off[1], e["from"][2] - o[2] + off[2])
            w = pm @ m
            size = [e["to"][i] - e["from"][i] for i in range(3)]
            for f, fd in e["faces"].items():
                pts = [(w @ np.array([c[0] * size[0], c[1] * size[1], c[2] * size[2], 1.0]))[:3] for c in mp.FACE_DEF[f]]
                n = w[:3, :3] @ np.array(mp.NORMAL[f], float)
                n = n / (np.linalg.norm(n) + 1e-9)
                out.append((f, pts, n, fd["uv"], e["name"]))
            if e.get("children"):
                walk(e["children"], w)

    walk(shape["elements"], np.eye(4))
    return out


VIEWS = {  # name: (screen right vector, screen up vector, view direction (into the screen)) in model space
    "side": (np.array([1, 0, 0.0]), np.array([0, 1, 0.0]), np.array([0, 0, -1.0])),    # from the left (+z): the head (-x) on the left
    "front": (np.array([0, 0, 1.0]), np.array([0, 1, 0.0]), np.array([1, 0, 0.0])),     # from the front (-x)
    "top": (np.array([1, 0, 0.0]), np.array([0, 0, -1.0]), np.array([0, -1, 0.0])),     # from above, left side at the bottom
    "rear": (np.array([0, 0, -1.0]), np.array([0, 1, 0.0]), np.array([-1, 0, 0.0])),
    "three": (np.array([0.8, 0, -0.6]), np.array([0, 0.86, 0.0]) + np.array([0.3, 0, 0.0]) * 0, np.array([0.6, -0.5, 0.62])),
}


def render(shape, tex, view, poses=None, ppv=10, box=None, bg=(0, 0, 0, 0), light=(0.45, 0.8, 0.5)):
    """RGBA image of the posed shape. box = (xmin, xmax, ymin, ymax) of the screen window in voxels (auto if None)."""
    R, U, Dv = VIEWS[view]
    if view == "three":  # orthonormal camera for a 3/4 view: from front-left, above
        Dv = np.array([0.62, -0.42, -0.66])
        Dv = Dv / np.linalg.norm(Dv)
        R = np.cross(Dv, np.array([0, 1.0, 0]))
        R = R / np.linalg.norm(R)
        U = np.cross(R, Dv)
    qs = quads(shape, poses)
    pts = np.array([p for q in qs for p in q[1]])
    sx = pts @ R
    sy = pts @ U
    if box is None:
        box = (sx.min() - 1, sx.max() + 1, sy.min() - 1, sy.max() + 1)
    wpx, hpx = int((box[1] - box[0]) * ppv), int((box[3] - box[2]) * ppv)
    img = np.zeros((hpx, wpx, 4), float)
    img[:] = bg
    zb = np.full((hpx, wpx), 1e9)   # the nearest face wins (was inverted: far faces showed through)
    tw, th = tex.size
    tarr = np.asarray(tex.convert("RGBA"), float)
    L = np.array(light) / np.linalg.norm(light)
    for f, p, n, uv, name in qs:
        if np.dot(n, Dv) > 0.02:  # facing away
            continue
        P = [np.array(c) for c in p]
        a = np.array([(c @ R - box[0]) * ppv for c in P])
        b = np.array([(box[3] - c @ U) * ppv for c in P])
        depth = [c @ Dv for c in P]
        # BL, BR, TR, TL; parallelogram from BL with es (BL->BR) and et (BL->TL)
        es = np.array([a[1] - a[0], b[1] - b[0]])
        et = np.array([a[3] - a[0], b[3] - b[0]])
        det = es[0] * et[1] - es[1] * et[0]
        if abs(det) < 1e-6:
            continue
        xs = [min(a), max(a)]
        ys = [min(b), max(b)]
        x0, x1 = max(0, int(math.floor(xs[0]))), min(wpx, int(math.ceil(xs[1])) + 1)
        y0, y1 = max(0, int(math.floor(ys[0]))), min(hpx, int(math.ceil(ys[1])) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5 - a[0], np.arange(y0, y1) + 0.5 - b[0])
        s_ = (gx * et[1] - gy * et[0]) / det
        t_ = (-gx * es[1] + gy * es[0]) / det
        inside = (s_ >= -0.001) & (s_ <= 1.001) & (t_ >= -0.001) & (t_ <= 1.001)
        u1, v1, u2, v2 = uv
        U_ = (u1 + np.clip(s_, 0, 1) * (u2 - u1)) * mp.PPV
        V_ = (v2 - np.clip(t_, 0, 1) * (v2 - v1)) * mp.PPV
        ix = np.clip(np.floor(U_).astype(int), 0, tw - 1)
        iy = np.clip(np.floor(V_).astype(int), 0, th - 1)
        col = tarr[iy, ix]
        shade = 0.55 + 0.45 * max(0.0, float(np.dot(n, -L) * -1))
        shade = 0.50 + 0.50 * max(0.0, float(np.dot(n, L)))
        col = col.copy()
        col[..., :3] *= shade
        d = depth[0] + (depth[1] - depth[0]) * s_ + (depth[3] - depth[0]) * t_
        sub = img[y0:y1, x0:x1]
        zsub = zb[y0:y1, x0:x1]
        mask = inside & (d < zsub) & (col[..., 3] > 0)
        sub[mask] = col[mask]
        zsub[mask] = d[mask]
    return Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8), "RGBA"), box


def over(bg, im, xy):
    bg.alpha_composite(im, xy)


def label(img, text, xy, fill=(255, 255, 255, 255)):
    ImageDraw.Draw(img).text(xy, text, fill=fill)


def checker(w, h, a=(86, 98, 108, 255), b=(78, 90, 100, 255), n=16):
    im = Image.new("RGBA", (w, h), a)
    d = ImageDraw.Draw(im)
    for y in range(0, h, n):
        for x in range(0, w, n):
            if (x // n + y // n) % 2:
                d.rectangle([x, y, x + n - 1, y + n - 1], fill=b)
    return im


def views_sheet(out, kind, texname, ppv=11):
    shape = load_shape(kind)
    tex = Image.open(mp.TEX_DIR / f"{texname}.png")
    ims = []
    for v in ("side", "three", "front", "top", "rear"):
        im, _ = render(shape, tex, v, None, ppv)
        ims.append((v, im))
    W = sum(i.width for _, i in ims) + 10 * (len(ims) + 1)
    H = max(i.height for _, i in ims) + 30
    sheet = checker(W, H)
    x = 10
    for v, im in ims:
        over(sheet, im, (x, 24))
        label(sheet, f"{kind} / {texname} / {v}", (x, 6))
        x += im.width + 10
    sheet.save(out / f"views-{kind}-{texname}.png")


def anim_sheet(out, kind, texname, codes, ppv=8, cols=8):
    shape = load_shape(kind)
    tex = Image.open(mp.TEX_DIR / f"{texname}.png")
    anims = {a["code"]: a for a in shape["animations"]}
    box = (-4, 36, -1, 14)
    rows = []
    for code in codes:
        a = anims[code]
        n = cols
        row = []
        for i in range(n):
            fr = (i * a["quantityframes"] / n) if a["onAnimationEnd"] == "Repeat" else i * (a["quantityframes"] - 1) / (n - 1)
            pz = pose_at(a, fr)
            im, _ = render(shape, tex, "side", pz, ppv, box)
            row.append(im)
        rows.append((code, row))
    w, h = rows[0][1][0].size
    sheet = checker(w * cols + 70, (h + 4) * len(rows))
    for r, (code, row) in enumerate(rows):
        label(sheet, f"{code}", (4, r * (h + 4) + 4))
        for i, im in enumerate(row):
            over(sheet, im, (70 + i * w, r * (h + 4)))
    sheet.save(out / f"anim-{kind}-{texname}.png")


def front_anim_sheet(out, kind, texname, codes, ppv=8, cols=8):
    shape = load_shape(kind)
    tex = Image.open(mp.TEX_DIR / f"{texname}.png")
    anims = {a["code"]: a for a in shape["animations"]}
    rows = []
    box = (0, 16, -1, 14)
    for code in codes:
        a = anims[code]
        row = []
        for i in range(cols):
            fr = (i * a["quantityframes"] / cols) if a["onAnimationEnd"] == "Repeat" else i * (a["quantityframes"] - 1) / (cols - 1)
            im, _ = render(shape, tex, "top", pose_at(a, fr), ppv, (-4, 36, -9, 9))
            row.append(im)
        rows.append((code, row))
    w, h = rows[0][1][0].size
    sheet = checker(w * cols + 70, (h + 4) * len(rows))
    for r, (code, row) in enumerate(rows):
        label(sheet, f"{code} (top)", (4, r * (h + 4) + 4))
        for i, im in enumerate(row):
            over(sheet, im, (70 + i * w, r * (h + 4)))
    sheet.save(out / f"animtop-{kind}-{texname}.png")


# real size of each form: (shape, texture, length in metres)  (the entity's client `size` makes the model this long)
FORMS = [
    ("harbor seal pup", "seal", "harborseal-pup", 0.85), ("harbor seal cow", "seal", "harborseal-female", 1.4), ("harbor seal bull", "seal", "harborseal-male", 1.6),
    ("Calif. sea lion pup", "sealion", "californiasealion-pup", 0.8), ("Calif. sea lion cow", "sealion", "californiasealion-female", 1.7), ("Calif. sea lion bull", "sealionmale", "californiasealion-male", 2.2),
    ("Steller pup", "sealion", "stellersealion-pup", 1.0), ("Steller cow", "sealion", "stellersealion-female", 2.4), ("Steller bull", "sealionmale", "stellersealion-male", 3.0),
    ("elephant seal pup", "seal", "elephantseal-pup", 1.25), ("elephant seal cow", "seal", "elephantseal-female", 3.0), ("elephant seal bull", "sealmale", "elephantseal-male", 4.5),
]


def lineup(out, ppm=64):
    """Every form side-on at the same scale (ppm pixels per metre = per block) beside a player-height bar, a vanilla wolf and bear."""
    items = []
    for label_, kind, tex, length in FORMS:
        shape = load_shape(kind)
        t = Image.open(mp.TEX_DIR / f"{tex}.png")
        model_len = {"seal": 28.6, "sealmale": 28.6, "sealion": 32.0, "sealionmale": 32.0}[kind]
        size = length / (model_len / 16)
        ppv = ppm / 16 * size
        im, box = render(shape, t, "side", None, ppv, (-1, 33, -0.2, 14))
        items.append((label_, im, size))
    W = 1700
    sheet = checker(W, 1000)
    x, y, rowh = 20, 20, 0
    d = ImageDraw.Draw(sheet)
    base_y = 0
    # rows of 4 along a ground line
    cols = 4
    for i, (lab, im, size) in enumerate(items):
        r, c = divmod(i, cols)
        ox = 130 + c * 410
        gy = 280 + r * 320
        # trim the model to its content
        bb = im.getbbox()
        if bb:
            ph = im.crop(bb)
            over(sheet, ph, (ox, gy - ph.height))
            label(sheet, f"{lab}  size {size:.2f}", (ox, gy + 6))
        d.line([(ox - 10, gy), (ox + 400, gy)], fill=(40, 50, 40, 255))
    # the player bar (1.8 m) at the left of each row
    for r in range(3):
        gy = 280 + r * 320
        d.rectangle([40, gy - int(1.8 * ppm), 60, gy], fill=(200, 80, 70, 255))
        label(sheet, "1.8 m", (36, gy + 6))
        d.line([(40, gy - ppm), (70, gy - ppm)], fill=(255, 255, 255, 255))
        label(sheet, "1 m", (72, gy - ppm - 5))
    sheet.save(out / "lineup.png")


def style(out):
    """Our skins beside vanilla animal skins, with stylecheck-like numbers."""
    V = Path(VANILLA) / "textures" / "entity" / "animal" / "mammal"
    vanilla = [V / "bear" / "black-adult1.png", V / "bear" / "brown-adult1.png", V / "wolf" / "eurasian-adult1.png", V / "fox" / "red-adult1.png" if (V / "fox" / "red-adult1.png").exists() else V / "raccoon" / "common-adult1.png"]
    vanilla = [p for p in vanilla if p.exists()]
    ours = [mp.TEX_DIR / f"{n}.png" for n in ("harborseal-male", "californiasealion-male", "californiasealion-female", "stellersealion-male", "elephantseal-male", "elephantseal-pup")]

    def stats(p):
        a = np.asarray(Image.open(p).convert("RGBA"), float)
        m = a[..., 3] > 0
        rgb = a[..., :3]
        lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])
        l = lum[m]
        hn = np.abs(np.diff(lum, axis=1))[(m[:, 1:] & m[:, :-1])]
        ncol = len({tuple(c) for c in rgb[m].astype(int)}) / max(1, m.sum())
        mx, mn = rgb.max(-1), rgb.min(-1)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)[m]
        return f"std {l.std():4.1f} loc {hn.mean():4.1f} ncol {ncol:.2f} p2 {np.percentile(l, 2):3.0f} p98 {np.percentile(l, 98):3.0f} sat {sat.mean():.2f}/{np.percentile(sat, 98):.2f}"

    tiles = []
    for p in vanilla + ours:
        im = Image.open(p).convert("RGBA")
        s = 2
        tiles.append((p.stem if p.parent.name not in ("pinniped",) else p.stem, p.parent.name, im.resize((im.width * s // 2 * 2 if False else im.width * s, im.height * s), Image.NEAREST), stats(p)))
    cw = max(t[2].width for t in tiles) + 20
    cols = 5
    rows = math.ceil(len(tiles) / cols)
    rh = max(t[2].height for t in tiles) + 50
    sheet = Image.new("RGBA", (cols * cw, rows * rh), (36, 36, 36, 255))
    d = ImageDraw.Draw(sheet)
    lines = []
    for i, (name, par, im, st) in enumerate(tiles):
        r, c = divmod(i, cols)
        over(sheet, im, (c * cw + 10, r * rh + 14))
        d.text((c * cw + 10, r * rh + 1), f"{par}/{name}", fill=(255, 255, 255, 255))
        d.text((c * cw + 10, r * rh + im.height + 18), st, fill=(200, 220, 200, 255))
        lines.append(f"{par}/{name}: {st}")
    sheet.save(out / "style.png")
    (out / "style.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    out.mkdir(parents=True, exist_ok=True)
    views_sheet(out, "seal", "harborseal-male")
    views_sheet(out, "sealion", "californiasealion-female")
    views_sheet(out, "sealionmale", "californiasealion-male")
    views_sheet(out, "sealmale", "elephantseal-male")
    anim_codes = ["idle", "rest", "stand", "walk", "run", "swim", "swimfast", "bark", "hurt", "die"]
    anim_sheet(out, "seal", "harborseal-male", anim_codes)
    anim_sheet(out, "sealion", "californiasealion-female", anim_codes)
    front_anim_sheet(out, "seal", "harborseal-male", ["walk", "swim", "stand", "die"])
    front_anim_sheet(out, "sealion", "californiasealion-female", ["walk", "swim", "stand", "die"])
    lineup(out)
    style(out)
    print("previews in", out)


if __name__ == "__main__":
    main()
