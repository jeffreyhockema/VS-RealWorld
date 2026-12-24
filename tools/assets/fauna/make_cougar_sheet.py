"""Offline sheets of the cougar and the pronghorn (agent cats-pronghorn, docs/reviews/graphics/cats-pronghorn-f3.md):

    make_cougar_sheet.py <kind>[,<kind>...] [views,yard,film] [--out DIR]

kinds: cougar, cougar-kit, buck, doe, fawn. Writes, into reference/photos/graphics/<family>/f3-offline/ (or --out):
yard-<kind>.png (ours over the vanilla yardstick at one scale, side, 3/4 front, front, rear), views-<kind>.png (large side and 3/4),
anim-<kind>.png (filmstrips). Uses make_badger_sheet.one (the badger family's renderer, imported unchanged)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import vsjson  # noqa: E402
from make_badger_lib import VANILLA, WC  # noqa: E402
import os  # noqa: E402
WC = Path(os.environ["CP_WC"]) if os.environ.get("CP_WC") else WC
from make_badger_sheet import one, row, col, BGC as BG  # noqa: E402

REF = HERE.parents[2] / "reference/photos/graphics"
VS = VANILLA / "shapes/entity/animal/mammal"
VT = VANILLA / "textures/entity/animal/mammal"
OURS = WC / "shapes/entity/animal"
OT = WC / "textures/entity/animal"
KINDS = {  # kind: family, our shape, skin, size; vanilla shape, skin, size
    "cougar": ("cougar", OURS / "cougar/adult.json", OT / "cougar/adult.png", 0.8,
               VS / "wolf/eurasian-adult.json", VT / "wolf/eurasian-adult8.png", 1.0),
    "cougar-kit": ("cougar", OURS / "cougar/baby.json", OT / "cougar/baby.png", 0.85,
                   VS / "wolf/eurasian-baby.json", VT / "wolf/eurasian-baby1.png", 1.0),
    "buck": ("pronghorn", OURS / "pronghorn/adult-male.json", OT / "pronghorn/adult-male.png", 1.0,
             VS / "hooved/gazelle/thomson/thomson-male.json", VT / "hooved/gazelle/thomson-male.png", 1.0),
    "doe": ("pronghorn", OURS / "pronghorn/adult-female.json", OT / "pronghorn/adult-female.png", 1.0,
            VS / "hooved/deer/whitetail/adult.json", VT / "hooved/deer/whitetail-adult.png", 1.0),
    "fawn": ("pronghorn", OURS / "pronghorn/baby.json", OT / "pronghorn/baby.png", 1.0,
             VS / "hooved/deer/whitetail/baby.json", VT / "hooved/deer/whitetail-baby.png", 1.0),
}
OUT = None


def _size(kind, ours=True):
    k = KINDS[kind]
    if not ours:
        return k[6]
    if k[0] == "pronghorn":
        e = vsjson.load(WC / f"entities/animal/pronghorn-{'baby' if kind == 'fawn' else 'adult'}.json")
        c = e["client"]
        if "sizeByType" in c:
            for pat, v in c["sizeByType"].items():
                if ("male" in pat and kind == "buck" and "female" not in pat) or ("female" in pat and kind == "doe") or pat == "*":
                    return v
        return c.get("size", 1.0)
    return k[3]


def out_dir(kind):
    d = OUT or (REF / KINDS[kind][0] / "f3-offline")
    d.mkdir(parents=True, exist_ok=True)
    return d


def yard(kind, ppb=300):
    fam, s, t, z, vs_, vt, vz = KINDS[kind]
    zo = _size(kind)
    big = max(zo, vz)
    win = (int(2.9 * ppb * big), int(1.5 * ppb * big))
    rows = []
    for a, b, k, lab in ((s, t, zo, "ours"), (vs_, vt, vz, "vanilla " + vs_.stem)):
        r = row([one(a, b, v, ppb / 16 * k, win=win if v in ("side", "three") else (int(win[0] * 0.6), win[1])) for v in ("side", "three", "front", "rear")])
        ImageDraw.Draw(r).text((6, 4), f"{lab}  size {k}", fill=(255, 255, 255, 255))
        rows.append(r)
    col(rows).save(out_dir(kind) / f"yard-{kind}.png")


def head(s, t, ppv):
    """The head close up, three-quarter front: the camera centred on the head's box."""
    import entityrender as er
    import make_pinniped as mp
    from PIL import Image as I
    sh = vsjson.load(s)
    im = I.open(t).convert("RGBA")
    mp.PPV = im.width / float(sh.get("textureWidth", 16))
    qs = er.quads2(sh, None)
    R, U, D = er.camera("three")
    hn = {"Head", "head"}
    pts = [p for q in qs if q[4] in hn for p in q[1]] or [p for q in qs for p in q[1]]
    import numpy as np
    pts = np.array(pts)
    cx, cy = (pts @ R).mean(), (pts @ U).mean()
    W = 14
    return er.render2(qs, sh, im, R, U, D, ppv, (cx - W / 2, cx + W / 2, cy - W / 2.6, cy + W / 2.6), BG)


def views(kind, ppv=20):
    fam, s, t, *_ = KINDS[kind]
    span = {"cougar-kit": 0.45, "fawn": 0.75, "buck": 1.1, "doe": 1.1}.get(kind, 1.0)
    o = row([one(s, t, v, ppv / span, win=(int(48 * ppv), int(32 * ppv))) for v in ("side", "three")])
    k = 1.8 / span
    o2 = row([one(s, t, v, ppv * k, win=(int(20 * ppv * k), int(24 * ppv * k))) for v in ("front", "rear")] + [head(s, t, ppv * 4 * (1 if kind != "cougar-kit" else 0.75))])
    col([o, o2]).save(out_dir(kind) / f"views-{kind}.png")


def film(kind, codes=None, ppv=7, view="side"):
    fam, s, t, *_ = KINDS[kind]
    sh = vsjson.load(s)
    rows = []
    for a in sh["animations"]:
        if codes and a["code"] not in codes:
            continue
        n = 7
        last = a["keyframes"][-1]["frame"]
        fr = [round(i * a["quantityframes"] / n, 1) for i in range(n)] if a.get("onAnimationEnd") == "Repeat" else [round(i * last / (n - 1), 1) for i in range(n)]
        r = row([one(s, t, view, ppv, a["code"], f, win=(int(50 * ppv), int(30 * ppv)), center=8) for f in fr], 2)
        ImageDraw.Draw(r).text((4, 2), f"{a['code']}  {a['quantityframes']} frames", fill=(255, 255, 255, 255))
        rows.append(r)
    if rows:
        col(rows, 2).save(out_dir(kind) / f"anim-{kind}.png")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    if "--out" in args:
        i = args.index("--out")
        OUT = Path(args[i + 1])
        del args[i:i + 2]
    kinds = args[0].split(",")
    what = args[1].split(",") if len(args) > 1 else ["yard", "views"]
    for k in kinds:
        for w in what:
            globals()[w](k) if w != "film" else film(k, os.environ.get("CODES", "").split(",") if os.environ.get("CODES") else None)
