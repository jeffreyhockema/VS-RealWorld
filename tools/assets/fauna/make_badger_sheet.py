"""Offline sheets of the badger family (badger, ringtail): make_badger_sheet.py <kind> [name] writes, into
reference/photos/graphics/badger/offline/: views-<kind>.png (side, 3/4, front, top, rear, large), yard-<kind>.png (ours and vanilla's raccoon at one
scale), over-<kind>.png (the flat side silhouette on the side photo), anim-<kind>.png (filmstrips)."""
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
from make_badger_lib import VANILLA, WC  # noqa: E402

REF = HERE.parents[2] / "reference/photos/graphics/badger"
OUT = REF / "offline"
VAN = VANILLA / "shapes/entity/animal/mammal"
VTX = VANILLA / "textures/entity/animal/mammal"
KINDS = {  # kind: shape, skin, client size
    "badger": ("badger/adult", "badger/adult", 0.7), "badger-kit": ("badger/baby", "badger/baby", 0.4),
    "ringtail": ("ringtail/adult", "ringtail/adult", 0.6), "ringtail-kit": ("ringtail/baby", "ringtail/baby", 0.36),
}
BGC = (118, 128, 104, 255)


def files(kind):
    s, t, z = KINDS[kind]
    return WC / f"shapes/entity/animal/{s}.json", WC / f"textures/entity/animal/{t}.png", z


def one(shape, tex, view, ppv, anim=None, frame=0, win=None, flat=False, bg=BGC, center=None):
    """One view; ppv pixels a model unit; win (w, h) px with the ground 12 % above the lower edge."""
    sh = vsjson.load(shape)
    im = Image.open(tex).convert("RGBA")
    mp.PPV = im.width / float(sh.get("textureWidth", 16))
    if flat:
        a = np.asarray(im).copy()
        a[..., :3] = 255
        im = Image.fromarray(a)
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


def views(kind, ppv=36):
    s, t, z = files(kind)
    big = [one(s, t, v, ppv, win=(int(26 * ppv), int(13 * ppv))) for v in ("side", "three")]
    sm = [one(s, t, v, ppv, win=(int(17.3 * ppv), int(13 * ppv))) for v in ("front", "top", "rear")]
    o = col([row(big), row(sm)])
    o.save(OUT / f"views-{kind}.png")


def yard(kind, ppb=520):
    s, t, z = files(kind)
    van = ("raccoon/common-male", "raccoon/common-male1") if "kit" not in kind else ("raccoon/common-baby", "raccoon/common-baby1")
    vs = vsjson.load(VANILLA / ("entities/animal/mammal/raccoon-baby.json" if "kit" in kind else "entities/animal/mammal/raccoon-adult.json"))
    vz = vs["client"].get("size", 1) or 1
    win = (int(1.45 * ppb), int(0.72 * ppb)) if "kit" not in kind else (int(0.8 * ppb), int(0.45 * ppb))
    rows = []
    for a, b, k in ((s, t, z), (VAN / f"{van[0]}.json", VTX / f"{van[1]}.png", vz)):
        rows.append(row([one(a, b, v, ppb / 16 * k, win=win if v != "front" else (int(win[0] * 0.55), win[1])) for v in ("side", "three", "front")]))
    col(rows).save(OUT / f"yard-{kind}.png")


OVER = {  # kind: photo, px of nose x, rump x, ground y, back y, photo faces right?
    "badger": ("badger-70.jpg", 935, 150, 400, 52, True),
    "ringtail": ("ringtail-62.jpg", 942, 462, 285, 35, True),
}


def over(kind):
    ph, nose, rump, gy, by, right = OVER[kind]
    s, t, z = files(kind)
    im = Image.open(REF / "photos" / ph).convert("RGBA")
    if right:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        nose, rump = im.width - nose, im.width - rump
    import json
    from make_badger_lib import Rig  # noqa: F401
    sh = vsjson.load(s)
    qs = er.quads2(sh, None)
    end = "rump" if any(q[4] == "rump" for q in qs) else "abdomen"
    trunk = np.array([p for q in qs if q[4] == end for p in q[1]])
    nz = min(p[0] for q in qs if q[4] in ("nose", "mouth") for p in q[1])
    ppv = (rump - nose) / (trunk[:, 0].max() - nz)
    R, U, D = er.camera("side")
    x0 = nz - nose / ppv
    img = Image.open(t).convert("RGBA")
    mp.PPV = img.width / float(sh["textureWidth"])
    y0 = -(im.height - gy) / ppv
    r = er.render2(qs, sh, img, R, U, D, ppv, (x0, x0 + im.width / ppv, y0, y0 + im.height / ppv), (0, 0, 0, 0)).crop((0, 0, im.width, im.height))
    r2 = Image.new("RGBA", im.size)
    r2.paste(r, (0, 0))
    a = np.asarray(r2).astype(float)
    a[..., 3] *= 0.55
    m = im.copy()
    m.alpha_composite(Image.fromarray(a.astype(np.uint8)))
    p = Image.new("RGBA", im.size, BGC)
    p.alpha_composite(r2)
    row([im, m, p]).save(OUT / f"over-{kind}.png")
    print("model px per unit", round(ppv, 1), "model back y", max(p[1] for q in qs if q[4] in ("body", "abdomen") for p in q[1]), "photo back", round((gy - by) / ppv, 2))


def film(kind, codes=None, ppv=13, view="side"):
    s, t, z = files(kind)
    sh = vsjson.load(s)
    rows = []
    for a in sh["animations"]:
        if codes and a["code"] not in codes:
            continue
        n = 8
        last = a["keyframes"][-1]["frame"]
        fr = [round(i * a["quantityframes"] / n, 1) for i in range(n)] if a["onAnimationEnd"] == "Repeat" else [round(i * last / (n - 1), 1) for i in range(n)]
        r = row([one(s, t, view, ppv, a["code"], f, win=(int(24 * ppv), int(14 * ppv)), center=8) for f in fr], 2)
        ImageDraw.Draw(r).text((4, 2), f"{a['code']}  {a['quantityframes']} frames", fill=(255, 255, 255, 255))
        rows.append(r)
    if rows:
        col(rows, 2).save(OUT / f"anim-{kind}{'-' + view if view != 'side' else ''}.png")


if __name__ == "__main__":
    kind = sys.argv[1]
    what = sys.argv[2].split(",") if len(sys.argv) > 2 else ["views", "yard", "over", "film"]
    OUT.mkdir(parents=True, exist_ok=True)
    for w in what:
        if w == "over" and kind not in OVER:
            continue
        globals()[w](kind)
