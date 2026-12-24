"""Offline sheets of the reworked rodents (make_rodents_f3.py; docs/reviews/graphics/rodents-f3.md), drawn with the badger family's renderer
(make_badger_sheet.py) from files on disk (the repository's, or a scratch folder written by make_rodents_f3.py --to DIR).

    make_rodents_f3_sheet.py <name|all> [views,yard,film,flat] [--wc DIR] [--out DIR]

views: side, 3/4 front, front, rear 3/4, top at one scale; yard: ours beside the vanilla yardstick (hare or raccoon) at the same pixels a
block, side, 3/4 front, front; film: filmstrips of every animation; flat: the side and 3/4 in one flat colour per part (to find a slab).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_badger_sheet as S  # noqa: E402
import make_pinniped as mp  # noqa: E402
import make_pinniped_preview as pp  # noqa: E402
import entityrender as er  # noqa: E402
import vsjson  # noqa: E402
import make_rodents_f3 as F  # noqa: E402

VAN = S.VAN
VTX = S.VTX
YARD = {  # the vanilla animal of the nearest size, and its client size
    "marmot": ("raccoon/common-male", "raccoon/common-male1", 1.0), "pika": ("hare/european-male", "hare/european-male1", 1.0),
    "groundsquirrel": ("hare/european-male", "hare/european-male1", 1.0), "beaver": ("raccoon/common-male", "raccoon/common-male1", 1.0),
    "mountainbeaver": ("raccoon/common-male", "raccoon/common-male1", 1.0),
}


def files(name, wc=None):
    _, shp, skins, size = F.SPECIES[name]
    root = Path(wc) if wc else None
    s = (root / f"{shp}.json") if root else F.SHP / f"{shp}.json"
    t = (root / f"{skins[0]}.png") if root else F.TEX / f"{skins[0]}.png"
    return s, t, size


def one(s, t, view, ppv, anim=None, frame=0, win=None, flat=False, center=None):
    return S.one(s, t, view, ppv, anim, frame, win, flat, S.BGC, center)


def views(name, wc, out, ppv=32):
    """Model units at one scale for every animal (ppv pixels a unit), so the young and the adults compare in proportion, not in size."""
    s, t, z = files(name, wc)
    big = [one(s, t, v, ppv, win=(int(27 * ppv), int(13 * ppv))) for v in ("side", "three")]
    sm = [one(s, t, v, ppv, win=(int(14 * ppv), int(13 * ppv))) for v in ("front", "rear", "top")]
    S.col([S.row(big), S.row(sm)]).save(out / f"views-{name}.png")


def yard(name, wc, out, ppb=640):
    s, t, z = files(name, wc)
    base = name.split("-")[0]
    vs, vt, vz = YARD[base]
    young = any(k in name for k in ("pup", "kit"))
    if young:
        vs, vt = vs.replace("common-male", "common-baby").replace("european-male", "baby"), vt.replace("common-male1", "common-baby1").replace("european-male1", "european-baby")
        vz = 1.0
    rows = []
    win = (int(1.1 * ppb), int(0.55 * ppb))
    for a, b, k in ((s, t, z), (VAN / f"{vs}.json", VTX / f"{vt}.png", vz)):
        rows.append(S.row([one(a, b, v, ppb / 16 * k, win=win if v != "front" else (int(win[0] * 0.55), win[1])) for v in ("side", "three", "front")]))
    S.col(rows).save(out / f"yard-{name}.png")


def film(name, wc, out, ppv=12):
    s, t, z = files(name, wc)
    sh = vsjson.load(s)
    rows = []
    for a in sh["animations"]:
        n = 8
        last = a["keyframes"][-1]["frame"]
        fr = [round(i * a["quantityframes"] / n, 1) for i in range(n)] if a["onAnimationEnd"] == "Repeat" else [round(i * last / (n - 1), 1) for i in range(n)]
        r = S.row([one(s, t, "side", ppv, a["code"], f, win=(int(26 * ppv), int(16 * ppv)), center=8) for f in fr], 2)
        ImageDraw.Draw(r).text((4, 2), f"{a['code']}  {a['quantityframes']} frames", fill=(255, 255, 255, 255))
        rows.append(r)
    S.col(rows, 2).save(out / f"anim-{name}.png")


def flat(name, wc, out):
    """One colour per part (shaded by the light), to see which box makes an edge."""
    s, t, z = files(name, wc)
    sh = vsjson.load(s)
    names = []

    def walk(es):
        for e in es:
            names.append(e["name"])
            walk(e.get("children", []))
    walk(sh["elements"])
    im = Image.open(t).convert("RGBA")
    a = np.asarray(im).copy()
    rng = np.random.default_rng(3)
    W = sh["textureWidth"]
    k = im.width / W

    def recolour(es):
        for e in es:
            c = rng.integers(60, 240, 3)
            for f in e["faces"].values():
                u1, v1, u2, v2 = (int(round(x * k)) for x in f["uv"])
                a[min(v1, v2):max(v1, v2) + 0, min(u1, u2):max(u1, u2), :3] = c
            recolour(e.get("children", []))
    recolour(sh["elements"])
    tmp = out / f"_flat-{name}.png"
    Image.fromarray(a).save(tmp)
    ppv = 32
    S.row([one(s, tmp, v, ppv, win=(int(27 * ppv), int(13 * ppv))) for v in ("side", "three")]).save(out / f"flat-{name}.png")
    tmp.unlink()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    wc = out = None
    if "--wc" in args:
        i = args.index("--wc")
        wc = args[i + 1]
        del args[i:i + 2]
    if "--out" in args:
        i = args.index("--out")
        out = Path(args[i + 1])
        del args[i:i + 2]
    out = out or HERE.parents[2] / "reference/photos/graphics/rodents/f3-offline"
    out.mkdir(parents=True, exist_ok=True)
    names = list(F.SPECIES) if args[0] == "all" else args[0].split(",")
    what = args[1].split(",") if len(args) > 1 else ["views", "yard", "film"]
    for nm in names:
        for w in what:
            globals()[w](nm, wc, out)
        print("sheets of", nm, "in", out)
