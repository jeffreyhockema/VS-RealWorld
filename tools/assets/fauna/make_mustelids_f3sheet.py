"""Offline sheets of the reworked weasels (fisher, marten, wolverine, river otter, sea otter; weasels-f3.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_mustelids_f3sheet.py <kind>[,<kind>...] [views|yard|film] [--dir DIR] [--out DIR]

kinds: fisher, fisher-kit, marten, marten-kit, wolverine, wolverine-kit, riverotter, riverotter-pup, seaotter, seaotter-pup.
--dir reads shapes and skins from a scratch folder (WEASELS_OUT of the generators) instead of the tree.
Writes views-<kind>.png (side, 3/4, front, top, rear), yard-<kind>.png (ours over the vanilla yardstick, same pixels a block),
anim-<kind>.png (filmstrips) into reference/photos/graphics/<family>/f3-offline/ (or --out).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_badger_sheet as BS  # noqa: E402
import vsjson  # noqa: E402
from make_badger_lib import VANILLA, WC  # noqa: E402

VAN = VANILLA / "shapes/entity/animal/mammal"
VTX = VANILLA / "textures/entity/animal/mammal"
# kind: family folder, shape, skin, client size, vanilla yardstick (shape, skin, size)
KINDS = {
    "fisher": ("mustelids", "mustelid/fisher-adult", "mustelid/fisher-adult", 0.72, ("fox/fox-male", "fox/red-male", 1.0)),
    "fisher-kit": ("mustelids", "mustelid/fisher-baby", "mustelid/fisher-baby", 0.396, ("fox/fox-baby", "fox/red-baby", 1.0)),
    "marten": ("mustelids", "mustelid/marten-adult", "mustelid/marten-adult", 0.55, ("fox/fox-male", "fox/red-male", 1.0)),
    "marten-kit": ("mustelids", "mustelid/marten-baby", "mustelid/marten-baby", 0.33, ("fox/fox-baby", "fox/red-baby", 1.0)),
    "wolverine": ("mustelids", "mustelid/wolverine-adult", "mustelid/wolverine-adult", 0.8, ("raccoon/common-male", "raccoon/common-male1", 1.0)),
    "wolverine-kit": ("mustelids", "mustelid/wolverine-baby", "mustelid/wolverine-baby", 0.44, ("raccoon/common-baby", "raccoon/common-baby1", 1.0)),
    "riverotter": ("otters", "otter/riverotter-adult", "otter/riverotter-adult", 0.924, ("fox/fox-male", "fox/red-male", 1.0)),
    "riverotter-pup": ("otters", "otter/riverotter-pup", "otter/riverotter-pup", 0.529, ("fox/fox-baby", "fox/red-baby", 1.0)),
    "seaotter": ("otters", "otter/seaotter-adult", "otter/seaotter-male", 1.032, ("raccoon/common-male", "raccoon/common-male1", 1.0)),
    "seaotter-f": ("otters", "otter/seaotter-adult", "otter/seaotter-female", 0.912, ("raccoon/common-male", "raccoon/common-male1", 1.0)),
    "seaotter-pup": ("otters", "otter/seaotter-pup", "otter/seaotter-pup", 0.487, ("raccoon/common-baby", "raccoon/common-baby1", 1.0)),
}
REFS = HERE.parents[2] / "reference/photos/graphics"
SRC = None
OUTDIR = None


def files(kind):
    fam, s, t, z, van = KINDS[kind]
    if SRC:
        return SRC / f"{s.split('/')[1]}.json", SRC / f"{t.split('/')[1]}.png", z
    return WC / f"shapes/entity/animal/{s}.json", WC / f"textures/entity/animal/{t}.png", z


def out(kind):
    o = OUTDIR or REFS / KINDS[kind][0] / "f3-offline"
    o.mkdir(parents=True, exist_ok=True)
    return o


def views(kind, ppv=36):
    s, t, z = files(kind)
    sh = vsjson.load(s)
    import entityrender as er
    pts = np.array([p for q in er.quads2(sh, None) for p in q[1]])
    L = float(np.ptp(pts[:, 0])) + 4
    big = [BS.one(s, t, v, ppv, win=(int(L * ppv), int(L * 0.5 * ppv))) for v in ("side", "three")]
    sm = [BS.one(s, t, v, ppv, win=(int(L * 0.66 * ppv), int(L * 0.5 * ppv))) for v in ("front", "top", "rear")]
    BS.col([BS.row(big), BS.row(sm)]).save(out(kind) / f"views-{kind}.png")


def yard(kind, ppb=520):
    s, t, z = files(kind)
    van = KINDS[kind][4]
    win = (int(1.5 * ppb), int(0.62 * ppb)) if "kit" not in kind and "pup" not in kind else (int(0.9 * ppb), int(0.45 * ppb))
    rows = []
    for a, b, k in ((s, t, z), (VAN / f"{van[0]}.json", VTX / f"{van[1]}.png", van[2])):
        rows.append(BS.row([BS.one(a, b, v, ppb / 16 * k, win=win if v != "front" else (int(win[0] * 0.5), win[1])) for v in ("side", "three", "front")]))
    BS.col(rows).save(out(kind) / f"yard-{kind}.png")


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
        r = BS.row([BS.one(s, t, view, ppv, a["code"], f, win=(int(26 * ppv), int(16 * ppv)), center=8) for f in fr], 2)
        ImageDraw.Draw(r).text((4, 2), f"{a['code']}  {a['quantityframes']} frames", fill=(255, 255, 255, 255))
        rows.append(r)
    BS.col(rows, 2).save(out(kind) / f"anim-{kind}.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--dir" in args:
        i = args.index("--dir")
        SRC = Path(args[i + 1])
        del args[i:i + 2]
    if "--out" in args:
        i = args.index("--out")
        OUTDIR = Path(args[i + 1])
        del args[i:i + 2]
    kinds = args[0].split(",")
    what = args[1].split(",") if len(args) > 1 else ["views", "yard"]
    for k in kinds:
        for w in what:
            globals()[w](k)
