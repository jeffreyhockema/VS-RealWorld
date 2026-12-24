"""Offline sheets for the equids (fauna rework 2026-12-21): our shapes built and painted in memory (nothing written into the
mod), rendered beside vanilla's elk at one scale, so a change can be judged before it goes into the tree or the rig.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_equid_sheet.py [what ...]
      what: views (default: bay stallion, burro, bay foal, burro foal beside the elk; side, 3/4 front, front)
            coats (all horse and burro coats, side and 3/4)  |  anim (walk, trot, canter, gallop, eat, lie filmstrips)
            flat (one flat colour per element, side and 3/4)  |  tack (the elk's tack hung on the horse and the burro)
Output: reference/photos/graphics/horse/f3-offline/<what>.png (untracked).
"""
import copy
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import entityrender as er  # noqa: E402
import make_equid as ME  # noqa: E402
import make_pinniped as mp  # noqa: E402
import make_pinniped_preview as pp  # noqa: E402
from texlib import save  # noqa: E402

OUT = HERE.parents[2] / "reference" / "photos" / "graphics" / "horse" / "f3-offline"
VAN = Path(r"G:\Games\Vintagestory\assets\survival")
ELK = (VAN / "shapes/entity/animal/mammal/hooved/deer/elk/female.json", VAN / "textures/entity/animal/mammal/hooved/deer/elk-adult.png", 1.0)
BG = (120, 128, 112, 255)
SIZE = {"horse": 0.92, "burro": 0.7}


def built(kind, coat, foal=False):
    sh = ME.baby_shape(kind) if foal else ME.adult_shape(kind)
    img = ME.paint_skin(kind, coat, sh, foal=foal)
    tex = Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8), "RGBA")
    return sh, tex


def render(sh, tex, view, ppb, win, scale=1.0, anim=None, frame=0, cx=None, y0=None):
    """One panel: win (w, h) in blocks, ppb pixels a block; the ground 8 % above the lower edge."""
    sh = copy.deepcopy(sh)
    mp.PPV = tex.width / float(sh.get("textureWidth", 16))
    poses = None
    if anim:
        a = next(x for x in sh["animations"] if x["code"] == anim)
        poses = pp.pose_at(a, frame)
    qs = er.quads2(sh, poses)
    qs = [(f, [np.array(p) * scale / 16.0 for p in pts], n, uv, name, rot, plane) for f, pts, n, uv, name, rot, plane in qs]
    R, U, D = er.camera(view)
    pts = np.array([p for q in qs for p in q[1]])
    sx = pts @ R
    c = (sx.min() + sx.max()) / 2 if cx is None else cx
    W, H = win
    if y0 is None:
        y0 = -0.08 * H if view in ("side", "front", "rear") else (pts @ U).min() - 0.1 * H
    return er.render2(qs, sh, tex, R, U, D, ppb, (c - W / 2, c + W / 2, y0, y0 + H), BG)


def vload(p):
    import vsjson
    return vsjson.load(str(p))


def row(ims, gap=4, label=None):
    o = Image.new("RGBA", (sum(i.width + gap for i in ims), max(i.height for i in ims)), (40, 44, 40, 255))
    x = 0
    for i in ims:
        o.alpha_composite(i, (x, 0)); x += i.width + gap
    if label:
        ImageDraw.Draw(o).text((6, 4), label, fill=(255, 255, 255, 255))
    return o


def col(ims, gap=4):
    o = Image.new("RGBA", (max(i.width for i in ims), sum(i.height + gap for i in ims)), (40, 44, 40, 255))
    y = 0
    for i in ims:
        o.alpha_composite(i, (0, y)); y += i.height + gap
    return o


def views():
    ppb = 170
    elk = (vload(ELK[0]), Image.open(ELK[1]).convert("RGBA"))
    rows = [row([render(*elk, v, ppb, (3.0, 2.5)) for v in ("side", "three", "front")], label="vanilla elk")]
    for kind, coat, foal in (("horse", "bay", False), ("horse", "grey", False), ("burro", "grey", False), ("horse", "bay", True), ("burro", "grey", True)):
        sh, tex = built(kind, coat, foal)
        sc = SIZE[kind]
        rows.append(row([render(sh, tex, v, ppb, (3.0, 2.5), sc) for v in ("side", "three", "front")],
                        label="%s %s%s" % (kind, coat, " foal" if foal else "")))
    return col(rows)


def coats():
    ppb = 150
    rows = []
    for kind in ("horse", "burro"):
        for coat in ME.COATS[kind]:
            ims = []
            for foal in (False, True):
                sh, tex = built(kind, coat, foal)
                ims += [render(sh, tex, v, ppb, (2.2, 1.9), SIZE[kind]) for v in ("side", "three")]
            rows.append(row(ims, label="%s %s" % (kind, coat)))
    return col(rows)


def flat():
    ppb = 200
    rows = []
    for kind, foal in (("horse", False), ("burro", False), ("horse", True)):
        sh = ME.baby_shape(kind) if foal else ME.adult_shape(kind)
        tw, th = sh["textureWidth"], sh["textureHeight"]
        img = np.zeros((th * 2, tw * 2, 4), np.uint8)
        for i, e in enumerate(ME.EP.walk(sh["elements"])):
            c = (np.array([(i * 67) % 200, (i * 131) % 200, (i * 29) % 200]) + 40).astype(np.uint8)
            for f in (e.get("faces") or {}).values():
                if "uv" in f and f.get("enabled", True) is not False:
                    u1, v1, u2, v2 = [int(round(v * 2)) for v in f["uv"]]
                    img[min(v1, v2):max(v1, v2), min(u1, u2):max(u1, u2), :3] = c
                    img[min(v1, v2):max(v1, v2), min(u1, u2):max(u1, u2), 3] = 255
        tex = Image.fromarray(img, "RGBA")
        rows.append(row([render(sh, tex, v, ppb, (3.0, 2.5), SIZE[kind]) for v in ("side", "three", "front")]))
    return col(rows)


def anim():
    ppb = 90
    rows = []
    sh, tex = built("horse", "bay")
    for code, frames in (("walk", 80), ("trot", 33), ("canter", 25), ("run", 25), ("eat", 220), ("sleep", 120), ("die", 60), ("jump", 31)):
        fs = np.linspace(0, frames - 1, 5).astype(int)
        rows.append(row([render(sh, tex, "side", ppb, (3.0, 2.4), 0.92, anim=code, frame=int(f)) for f in fs], label=code))
    return col(rows)


def tack():
    import make_equid_tackfit as TF
    ims = []
    for kind in ("horse", "burro"):
        sh, tex = built(kind, "bay" if kind == "horse" else "grey")
        s2, t2 = TF.hang(sh, tex)
        ims.append(row([TF.render(s2, t2, v, 16, (760, 600)) for v in ("side", "front", "three")]))
    return col(ims)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    whats = sys.argv[1:] or ["views"]
    for w in whats:
        im = {"views": views, "coats": coats, "flat": flat, "anim": anim, "tack": tack}[w]()
        p = OUT / (w + ".png")
        im.save(p)
        print("wrote", p)


if __name__ == "__main__":
    main()
