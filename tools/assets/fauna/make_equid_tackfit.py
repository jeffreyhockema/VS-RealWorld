"""Offline tack fit: vanilla's elk tack (saddle, blanket, bridle, saddlebags) hung on an equid shape the way the game does it
(each tack element with a stepParentName becomes a child of our element of that name, its from/to relative to that element's
`from`), drawn in red over the textured animal, side and front.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_equid_tackfit.py <shape.json> <skin.png> <out.png> [--scale S] [--vanilla]

--vanilla draws the same tack on vanilla's elk (female.json, elk-adult.png) for comparison. Fauna rework 2026-12-21 (the round-2
tackfit.py was a scratch tool and is gone).
"""
import argparse
import copy
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import entityrender as er  # noqa: E402
import make_pinniped as mp  # noqa: E402
import vsjson  # noqa: E402

VAN = Path(r"G:\Games\Vintagestory\assets\survival")
TACK = ["item/wearable/hooved/saddle1-elk.json", "item/wearable/hooved/blanket1-elk.json", "item/wearable/hooved/bridle1-elk.json",
        "item/wearable/hooved/saddlebags1-elk.json"]


def walk(els):
    for e in els:
        yield e
        yield from walk(e.get("children") or [])


def hang(shape, tex):
    """Returns (shape with the tack inside, texture with a red tile appended)."""
    sh = copy.deepcopy(shape)
    tw, th = sh.get("textureWidth", 16), sh.get("textureHeight", 16)
    ppv = tex.width / float(tw)
    red = Image.new("RGBA", (tex.width, int(4 * ppv)), (205, 40, 40, 255))
    out = Image.new("RGBA", (tex.width, tex.height + red.height))
    out.paste(tex, (0, 0)); out.paste(red, (0, tex.height))
    sh["textureHeight"] = th + 4
    uv = [0.5, th + 0.5, 3.5, th + 3.5]
    by = {e["name"]: e for e in walk(sh["elements"])}
    n = 0
    for rel in TACK:
        t = vsjson.load(str(VAN / "shapes" / rel))
        for e in t["elements"]:
            par = e.get("stepParentName")
            if not par or par not in by:
                continue
            e = copy.deepcopy(e)
            for x in walk([e]):
                x["name"] = "tack%d-%s" % (n, x["name"])
                n += 1
                for f in (x.get("faces") or {}).values():
                    f["uv"] = list(uv); f.pop("rotation", None)
            by[par].setdefault("children", []).append(e)
    return sh, out


def render(sh, tex, view, ppv, win):
    mp.PPV = tex.width / float(sh.get("textureWidth", 16))
    qs = er.quads2(sh, None)
    R, U, D = er.camera(view)
    pts = np.array([p for q in qs for p in q[1]])
    sx = pts @ R
    cx = (sx.min() + sx.max()) / 2
    W, H = win[0] / ppv, win[1] / ppv
    y0 = -0.06 * H
    return er.render2(qs, sh, tex, R, U, D, ppv, (cx - W / 2, cx + W / 2, y0, y0 + H), (90, 96, 104, 255))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shape"); ap.add_argument("skin"); ap.add_argument("out")
    a = ap.parse_args()
    sh = vsjson.load(a.shape)
    tex = Image.open(a.skin).convert("RGBA")
    s2, t2 = hang(sh, tex)
    ims = [render(sh, tex, "side", 14, (700, 560)), render(s2, t2, "side", 14, (700, 560)), render(s2, t2, "front", 14, (420, 560)),
           render(s2, t2, "three", 14, (700, 560))]
    o = Image.new("RGBA", (sum(i.width for i in ims), max(i.height for i in ims)), (40, 40, 40, 255))
    x = 0
    for i in ims:
        o.alpha_composite(i, (x, 0)); x += i.width
    o.save(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
