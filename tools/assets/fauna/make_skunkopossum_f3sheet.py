"""Offline sheets of the skunks and the opossum (fauna rework 2026-12-21, docs/reviews/graphics/skunks-f3.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_skunkopossum_f3sheet.py [what ...] [--kinds a,b] [--out DIR]

what: views (side, 3/4, front, top, rear), yard (ours above vanilla's raccoon at one scale, in the rig's sun), film (animation strips),
over (the side silhouette over a side photo). Reads the written shapes and skins. Default out: reference/photos/graphics/skunkopossum/f3-offline.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import entityrender as er  # noqa: E402
import make_pinniped as mp  # noqa: E402
import make_pinniped_preview as pp  # noqa: E402
import vsjson  # noqa: E402
import os  # noqa: E402

from make_badger_lib import VANILLA, WC  # noqa: E402

WC = Path(os.environ["SKOP_SCRATCH"]) if os.environ.get("SKOP_SCRATCH") else WC

REF = HERE.parents[2] / "reference/photos/graphics/skunkopossum"
OUT = REF / "f3-offline"
VAN = VANILLA / "shapes/entity/animal/mammal"
VTX = VANILLA / "textures/entity/animal/mammal"
KINDS = {  # kind: shape, skin, client size
    "striped": ("skunk/adult", "skunk/striped-adult1", 0.8), "broad": ("skunk/adult", "skunk/striped-adult2", 0.8),
    "spotted": ("skunk/spotted-adult", "skunk/spotted-adult", 0.528), "kit": ("skunk/baby", "skunk/striped-baby", 0.625),
    "spotted-kit": ("skunk/spotted-baby", "skunk/spotted-baby", 0.4125),
    "opossum": ("opossum/adult", "opossum/adult", 0.8), "joey": ("opossum/baby", "opossum/baby", 0.625),
}
BGC = (196, 170, 128, 255)        # the rig's sand plate, roughly


def files(kind):
    s, t, z = KINDS[kind]
    return WC / f"shapes/entity/animal/{s}.json", WC / f"textures/entity/animal/{t}.png", z


def one(shape, tex, view, ppv, anim=None, frame=0, win=None, bg=BGC, center=None):
    sh = vsjson.load(shape)
    im = Image.open(tex).convert("RGBA")
    mp.PPV = im.width / float(sh.get("textureWidth", 16))
    poses = None
    if anim:
        poses = pp.pose_at(next(x for x in sh["animations"] if x["code"] == anim), frame)
    qs = er.quads2(sh, poses)
    pts = np.array([p for q in qs for p in q[1]])
    R, U, D = er.camera(view)
    sx, sy = pts @ R, pts @ U
    cx = (sx.min() + sx.max()) / 2 if center is None else center
    if win is None:
        win = (int(np.ptp(sx) * ppv + 40), int(np.ptp(sy) * ppv + 40))
    W, H = win[0] / ppv, win[1] / ppv
    y0 = -0.12 * H if view in ("side", "front", "rear") else (sy.min() + sy.max()) / 2 - H / 2
    return er.render2(qs, sh, im, R, U, D, ppv, (cx - W / 2, cx + W / 2, y0, y0 + H), bg)


def row(ims, gap=6):
    o = Image.new("RGBA", (sum(i.width + gap for i in ims), max(i.height for i in ims)), (40, 44, 40, 255))
    x = 0
    for i in ims:
        o.alpha_composite(i, (x, 0))
        x += i.width + gap
    return o


def col(ims, gap=6):
    o = Image.new("RGBA", (max(i.width for i in ims), sum(i.height + gap for i in ims)), (40, 44, 40, 255))
    y = 0
    for i in ims:
        o.alpha_composite(i, (0, y))
        y += i.height + gap
    return o


def views(kind, ppv=24):
    s, t, z = files(kind)
    big = [one(s, t, v, ppv, win=(int(22 * ppv), int(13 * ppv))) for v in ("side", "three")]
    sm = [one(s, t, v, ppv, win=(int(14.6 * ppv), int(13 * ppv))) for v in ("front", "top", "rear")]
    col([row(big), row(sm)]).save(OUT / f"views-{kind}.png")


def yard(kind, ppb=560):
    s, t, z = files(kind)
    kit = kind in ("kit", "spotted-kit", "joey")
    van = ("raccoon/common-baby", "raccoon/common-baby1") if kit else ("raccoon/common-male", "raccoon/common-male1")
    vs = vsjson.load(VANILLA / ("entities/animal/mammal/raccoon-baby.json" if kit else "entities/animal/mammal/raccoon-adult.json"))
    vz = vs["client"].get("size", 1) or 1
    win = (int(1.3 * ppb), int(0.75 * ppb)) if not kit else (int(0.8 * ppb), int(0.5 * ppb))
    rows = []
    for a, b, k in ((s, t, z), (VAN / f"{van[0]}.json", VTX / f"{van[1]}.png", vz)):
        rows.append(row([one(a, b, v, ppb / 16 * k, win=win if v != "front" else (int(win[0] * 0.55), win[1])) for v in ("side", "three", "front")]))
    col(rows).save(OUT / f"yard-{kind}.png")


OVER = {  # kind: photo, px of nose x, tail-root x, ground y, photo faces right?
    "striped": ("stripedskunk.jpg", 790, 365, 545, True),
    "spotted": ("spottedskunk2.jpg", 305, 520, 430, False),
    "opossum": ("opossum3.jpg", 150, 745, 420, False),
}


def over(kind):
    ph, nose, rump, gy, right = OVER[kind]
    s, t, z = files(kind)
    im = Image.open(REF / "photos" / ph).convert("RGBA")
    if right:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        nose, rump = im.width - nose, im.width - rump
    sh = vsjson.load(s)
    qs = er.quads2(sh, None)
    trunk = np.array([p for q in qs if q[4] == "rump" for p in q[1]])
    nz = min(p[0] for q in qs if q[4] in ("nose", "mouth", "snout") for p in q[1])
    ppv = (rump - nose) / (trunk[:, 0].max() - nz)
    R, U, D = er.camera("side")
    x0 = nz - nose / ppv
    img = Image.open(t).convert("RGBA")
    mp.PPV = img.width / float(sh["textureWidth"])
    y0 = -(im.height - gy) / ppv
    r = er.render2(qs, sh, img, R, U, D, ppv, (x0, x0 + im.width / ppv, y0, y0 + im.height / ppv), (0, 0, 0, 0)).crop((0, 0, im.width, im.height))
    a = np.asarray(r).astype(float)
    a[..., 3] *= 0.55
    m = im.copy()
    m.alpha_composite(Image.fromarray(a.astype(np.uint8)))
    row([m]).save(OUT / f"over-{kind}.png")


def film(kind, codes=None, ppv=12, view="side"):
    s, t, z = files(kind)
    sh = vsjson.load(s)
    rows = []
    for a in sh["animations"]:
        if codes and a["code"] not in codes:
            continue
        n = 8
        last = a["keyframes"][-1]["frame"]
        fr = [round(i * a["quantityframes"] / n, 1) for i in range(n)] if a["onAnimationEnd"] == "Repeat" else [round(i * last / (n - 1), 1) for i in range(n)]
        r = row([one(s, t, view, ppv, a["code"], f, win=(int(22 * ppv), int(15 * ppv)), center=7) for f in fr], 2)
        ImageDraw.Draw(r).text((4, 2), f"{a['code']}  {a['quantityframes']} frames", fill=(255, 255, 255, 255))
        rows.append(r)
    if rows:
        col(rows, 2).save(OUT / f"anim-{kind}{'-' + view if view != 'side' else ''}.png")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    kinds = list(KINDS)
    for i, a in enumerate(sys.argv):
        if a == "--kinds":
            kinds = sys.argv[i + 1].split(",")
        if a == "--out":
            OUT = Path(sys.argv[i + 1])
    args = [a for a in args if a not in sys.argv[sys.argv.index("--kinds") + 1:sys.argv.index("--kinds") + 2]] if "--kinds" in sys.argv else args
    args = [a for a in args if "--out" not in sys.argv or a != sys.argv[sys.argv.index("--out") + 1]]
    OUT.mkdir(parents=True, exist_ok=True)
    for w in args or ["views", "yard"]:
        for k in kinds:
            if w == "over" and k not in OVER:
                continue
            globals()[w](k)
