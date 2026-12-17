"""Offline render of ANY entity shape (ours or vanilla's) with its skin, at a fixed camera and a fixed scale, so our animal and the
nearest vanilla animal can sit in one sheet at the same pixels-per-block (feed the PNGs to sheet.py). Mammals and birds alike.
Reuses the software renderer of fauna/make_pinniped_preview.py (the game's element transform, textured faces, z-buffer).

    tools/.venv/Scripts/python.exe tools/assets/entityrender.py --shape realworldassets:entity/animal/coyote/adult \\
        --tex realworldassets:entity/animal/coyote/adult1 --views side,three --out reference/photos/graphics/mammals/r1/coyote-ours.png
    tools/.venv/Scripts/python.exe tools/assets/entityrender.py --shape game:entity/animal/mammal/wolf/eurasian-adult \\
        --tex game:entity/animal/mammal/wolf/eurasian-adult1 --views side,three --out .../coyote-vanilla.png
    tools/.venv/Scripts/python.exe tools/assets/entityrender.py --ours coyote --views side,three      # finds shape + skin by name
    tools/.venv/Scripts/python.exe tools/assets/entityrender.py --vanilla wolf                         # vanilla's, by folder name

options
  --shape ID    "domain:entity/..." (realworldassets / game), a shapes/ id; or a path to a shape JSON
  --tex ID      "domain:entity/..." texture id or a PNG path
  --ours NAME / --vanilla NAME   look the shape and skin up by name (first skin that matches; --skin N picks another)
  --views       comma list of side, three, front, top, rear (default side,three), one panel each, left to right
  --anim CODE --frame N   pose from the shape's animation (default: rest pose); --anim idle --frame 0, --anim walk --frame 8
  --ppb 120     pixels per block: use the same value for ours and vanilla (default 120)
  --win 3.2x2.2 window in blocks per panel (default 3.2x2.2; make it larger for horses, elk; the same for both sides of a pair)
  --scale S     entity size factor (client.size of the entity json: coyote 0.7, wolf 0.95 ...); default 1
  --fit         scale the subject (same factor in every view) to fill the window; for small animals. Overrides --ppb
  --flip        mirror the panels (shapes face -x in the model; render shows the head on the left in "side")
  --bg transparent|grey|sky   background (default grey, as sheet.py)
The window is centred on the shape's bounding box and sits on the ground line (y = 0), so a sheet of several renders lines the
feet up. Panels are 16 voxels per block, which is what the game uses.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "fauna"))
import make_pinniped as mp  # noqa: E402
import make_pinniped_preview as pp  # noqa: E402
import vsjson  # noqa: E402
from mods import MOD_ROOTS, assets_of  # noqa: E402
from texlib import VANILLA  # noqa: E402

DOMAINS = {assets_of(r).name: assets_of(r) for r in MOD_ROOTS}
DOMAINS["game"] = Path(VANILLA)
BG = {"grey": (92, 96, 102, 255), "sky": (150, 185, 230, 255), "transparent": (0, 0, 0, 0)}


def resolve(ref, sub, ext):
    if ref.lower().endswith(ext) and Path(ref).exists():
        return Path(ref)
    dom, _, path = ref.rpartition(":") if ":" in ref else ("game", "", ref)
    path = path[:-len(ext)] if path.endswith(ext) else path
    for d in ([DOMAINS[dom]] if dom in DOMAINS else []) + ([Path(VANILLA)] if dom == "game" else []):
        p = d / sub / (path + ext)
        if p.exists():
            return p
    raise SystemExit(f"not found: {ref} ({sub}/*{ext})")


def shape_for_tex(tex_path, root):
    """The shape of an entity skin: in shapes/<skin folder>/ the file sharing most name words with the skin, else
    shapes/<skin folder>.json (one shape per species)."""
    rel = Path(tex_path).relative_to(root / "textures")
    toks = set(t for t in re.split(r"[-_]|\d+", rel.stem) if t)
    d = root / "shapes" / rel.parent
    sub = d / re.split(r"[-_]|\d", rel.stem)[0]  # deer/elk-adult.png -> shapes/.../deer/elk/*.json
    if sub.is_dir() and list(sub.glob("*.json")):
        d = sub
        toks = set(t for t in toks if t != sub.name)
    c = sorted(d.glob("*.json")) if d.is_dir() else []
    if c:
        c.sort(key=lambda x: (-len(toks & set(re.split(r"[-_]", x.stem))), "antler" in x.stem, "baby" in x.stem and "baby" not in toks, x.stem))
        return c[0]
    up = root / "shapes" / (rel.parent.as_posix() + ".json")
    if up.exists():
        return up
    raise SystemExit(f"no shape found for {tex_path}")


def lookup(name, ours, pick):
    roots = [d for k, d in DOMAINS.items() if k != "game"] if ours else [Path(VANILLA)]
    hits = []
    for r in roots:
        for f in sorted((r / "textures" / "entity").rglob("*.png")):
            if name in f.parent.name or f.stem.startswith(name) or name in f.stem:
                rank = (f.parent.name != name, "fish" in f.parts or "invertebrate" in f.parts, "baby" in f.stem or "pup" in f.stem)
                hits.append((rank, f, r))
    if not hits:
        raise SystemExit(f"no skin matching '{name}' in {'our mods' if ours else 'vanilla'}")
    hits.sort(key=lambda h: h[0])
    _, f, r = hits[min(pick, len(hits) - 1)]
    return shape_for_tex(f, r), f


def quads2(shape, poses):
    """pp.quads plus what the game's tessellator also uses: the face's uv rotation (0/90/180/270) and whether the element is a
    plane (zero thickness: ears, tails, feathers), which the game draws from both sides."""
    out = []

    def walk(els, pm):
        for e in els:
            p = (poses or {}).get(e["name"], {})
            o = e.get("rotationOrigin", [0, 0, 0])
            r = p.get("r", [0, 0, 0])
            s_ = p.get("s", [1, 1, 1])
            off = p.get("o", [0, 0, 0])
            m = pp.tr(*o) @ pp.rx(e.get("rotationX", 0) + r[0]) @ pp.ry(e.get("rotationY", 0) + r[1]) @ pp.rz(e.get("rotationZ", 0) + r[2]) @ pp.sc(*s_)
            m = m @ pp.tr(e["from"][0] - o[0] + off[0], e["from"][1] - o[1] + off[1], e["from"][2] - o[2] + off[2])
            w = pm @ m
            size = [e["to"][i] - e["from"][i] for i in range(3)]
            plane = min(abs(x) for x in size) < 1e-6
            for f, fd in e["faces"].items():
                if fd.get("enabled") is False or "uv" not in fd:
                    continue
                pts = [(w @ np.array([c[0] * size[0], c[1] * size[1], c[2] * size[2], 1.0]))[:3] for c in mp.FACE_DEF[f]]
                n = w[:3, :3] @ np.array(mp.NORMAL[f], float)
                n = n / (np.linalg.norm(n) + 1e-9)
                out.append((f, pts, n, fd["uv"], e["name"], int(fd.get("rotation", 0)) % 360, plane))
            if e.get("children"):
                walk(e["children"], w)

    walk(shape["elements"], np.eye(4))
    return out


def render2(qs, shape, tex, R, U, Dv, ppv, box, bg, light=(0.45, 0.8, 0.5)):
    """pp.render with face uv rotation (clockwise quarter turns of the texture on the face) and two-sided planes."""
    wpx, hpx = int((box[1] - box[0]) * ppv), int((box[3] - box[2]) * ppv)
    img = np.zeros((hpx, wpx, 4), float)
    img[:] = bg
    zb = np.full((hpx, wpx), 1e9)   # depth = distance along the view direction: the nearest face wins (was inverted: far faces showed through)
    tw, th = tex.size
    tarr = np.asarray(tex.convert("RGBA"), float)
    L = np.array(light) / np.linalg.norm(light)
    for f, pts, n, uv, name, rot, plane in qs:
        if plane:
            if np.dot(n, Dv) > 0:
                n = -n  # back side of a plane: same face, lit from its other normal
        elif np.dot(n, Dv) > 0.02:
            continue
        P = [np.array(c) for c in pts]
        a = np.array([(c @ R - box[0]) * ppv for c in P])
        b = np.array([(box[3] - c @ U) * ppv for c in P])
        depth = [c @ Dv for c in P]
        es = np.array([a[1] - a[0], b[1] - b[0]])
        et = np.array([a[3] - a[0], b[3] - b[0]])
        det = es[0] * et[1] - es[1] * et[0]
        if abs(det) < 1e-6:
            continue
        x0, x1 = max(0, int(np.floor(a.min()))), min(wpx, int(np.ceil(a.max())) + 1)
        y0, y1 = max(0, int(np.floor(b.min()))), min(hpx, int(np.ceil(b.max())) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5 - a[0], np.arange(y0, y1) + 0.5 - b[0])
        s_ = (gx * et[1] - gy * et[0]) / det
        t_ = (-gx * es[1] + gy * es[0]) / det
        inside = (s_ >= -0.001) & (s_ <= 1.001) & (t_ >= -0.001) & (t_ <= 1.001)
        sc_, tc_ = np.clip(s_, 0, 1), np.clip(t_, 0, 1)
        # face image coords: xs along the face's u (BL->BR), ys down the face (TL->BL); rotate by quarter turns
        xs, ys = sc_, 1 - tc_
        if rot == 90:
            xs, ys = 1 - ys, xs
        elif rot == 180:
            xs, ys = 1 - xs, 1 - ys
        elif rot == 270:
            xs, ys = ys, 1 - xs
        u1, v1, u2, v2 = uv
        U_ = (u1 + xs * (u2 - u1)) * mp.PPV
        V_ = (v1 + ys * (v2 - v1)) * mp.PPV
        ix = np.clip(np.floor(U_).astype(int), 0, tw - 1)
        iy = np.clip(np.floor(V_).astype(int), 0, th - 1)
        col = tarr[iy, ix].copy()
        col[..., :3] *= 0.50 + 0.50 * max(0.0, float(np.dot(n, L)))
        d = depth[0] + (depth[1] - depth[0]) * s_ + (depth[3] - depth[0]) * t_
        sub, zsub = img[y0:y1, x0:x1], zb[y0:y1, x0:x1]
        mask = inside & (d < zsub + (1e-3 if plane else 0)) & (col[..., 3] > 0)
        sub[mask] = col[mask]
        zsub[mask] = d[mask]
    return Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8), "RGBA")


def camera(v):
    if v == "three":
        Dv = np.array([0.62, -0.42, -0.66]); Dv /= np.linalg.norm(Dv)
        R = np.cross(Dv, [0, 1.0, 0]); R /= np.linalg.norm(R)
        return R, np.cross(R, Dv), Dv
    return pp.VIEWS[v]


def build(shape_path, tex_path, views, anim, frame, ppb, win, scale, flip, bg, fit=False):
    shape = vsjson.load(shape_path)
    tex = Image.open(tex_path).convert("RGBA")
    mp.PPV = tex.width / float(shape.get("textureWidth", 16))  # skin texels per shape texture unit
    poses = None
    if anim:
        a = next((x for x in shape.get("animations", []) if x.get("code", "").lower() == anim.lower()), None)
        if a is None:
            raise SystemExit(f"animation '{anim}' not in shape; has: {[x.get('code') for x in shape.get('animations', [])]}")
        poses = pp.pose_at(a, frame)
    qs = quads2(shape, poses)
    pts = np.array([p for q in qs for p in q[1]])
    ppv = ppb / 16.0 * scale
    wv, hv = win[0] * 16 / scale, win[1] * 16 / scale  # window in voxels
    if fit:  # one scale for every view: the largest that keeps the whole subject inside the window with a 6% margin
        k = 1e9
        for v in views:
            R, U, _ = camera(v)
            k = min(k, win[0] * ppb / (np.ptp(pts @ R) * 1.12 + 1e-6), win[1] * ppb / (np.ptp(pts @ U) * 1.12 + 1e-6))
        ppv = k
    panels = []
    for v in views:
        R, U, Dv = camera(v)
        sx, sy = pts @ R, pts @ U
        cx, cy = (sx.min() + sx.max()) / 2, (sy.min() + sy.max()) / 2
        if fit:
            wv2, hv2 = win[0] * ppb / ppv, win[1] * ppb / ppv
        else:
            wv2, hv2 = wv, hv
        if v == "top" or fit:
            box = (cx - wv2 / 2, cx + wv2 / 2, cy - hv2 / 2, cy + hv2 / 2)
        else:
            box = (cx - wv2 / 2, cx + wv2 / 2, -0.04 * hv2, hv2 * 0.96)
        im = render2(qs, shape, tex, R, U, Dv, ppv, box, BG[bg])
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        panels.append(im)
    W = sum(p.width for p in panels)
    out = Image.new("RGBA", (W, max(p.height for p in panels)), BG[bg])
    x = 0
    for p in panels:
        out.alpha_composite(p, (x, 0))
        x += p.width
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shape")
    ap.add_argument("--tex")
    ap.add_argument("--ours")
    ap.add_argument("--vanilla")
    ap.add_argument("--skin", type=int, default=0)
    ap.add_argument("--views", default="side,three")
    ap.add_argument("--anim")
    ap.add_argument("--frame", type=float, default=0)
    ap.add_argument("--ppb", type=float, default=120)
    ap.add_argument("--win", default="3.2x2.2")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--flip", action="store_true")
    ap.add_argument("--fit", action="store_true", help="scale the subject to fill the window (foals, pups, birds); ignores --ppb")
    ap.add_argument("--bg", default="grey", choices=list(BG))
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.ours or a.vanilla:
        sp, tp_ = lookup(a.ours or a.vanilla, bool(a.ours), a.skin)
    elif a.shape and a.tex:
        sp, tp_ = resolve(a.shape, "shapes", ".json"), resolve(a.tex, "textures", ".png")
    else:
        ap.error("give --shape and --tex, or --ours NAME / --vanilla NAME")
    views = a.views.split(",")
    win = tuple(float(x) for x in a.win.split("x"))
    # (2026-12-13: a --win given in pixels, 1200x700, asked for a 48000 x 28000 px panel per view and grew past 30 GB)
    if win[0] * a.ppb * win[1] * a.ppb > 40e6 or max(win) > 40:
        sys.exit(f"--win {a.win} at --ppb {a.ppb:g} is {win[0] * a.ppb:.0f} x {win[1] * a.ppb:.0f} px per view: --win is in blocks (e.g. 3.2x2.2)")
    im = build(sp, tp_, views, a.anim, a.frame, a.ppb, win, a.scale, a.flip, a.bg, a.fit)
    d = ImageDraw.Draw(im)
    d.text((6, 4), f"{Path(sp).stem} / {Path(tp_).stem}  {"fit" if a.fit else format(a.ppb, "g") + " px/block"}", fill=(255, 255, 255, 255))
    out = Path(a.out) if a.out else HERE.parents[1] / "reference" / "photos" / "graphics" / "_entityrender" / f"{Path(tp_).stem}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    print("wrote", out, f"{im.width}x{im.height}", "shape", sp, "skin", tp_)


if __name__ == "__main__":
    main()
