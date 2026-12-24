"""Offline review sheets of the tree squirrels (make_treesquirrel.py; docs/reviews/graphics/treesquirrel-f2.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_treesquirrel_sheet.py [--art DIR] [--out DIR]

--art: a folder written by make_treesquirrel.py --art-to (default: the mod's own files). Writes, to --out (default
reference/photos/graphics/treesquirrel/f2-offline/): views.png (every form: side, 3/4 front, front, rear, top), overlay.png (the side view
over side photos at the photo's scale), compare.png (photo, ours, vanilla's hare and raccoon filling the same window), scale.png (all at one
scale), anims-<form>.png (a filmstrip per animation, the ground line drawn).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import entityrender as ER  # noqa: E402
import make_treesquirrel as MT  # noqa: E402
from texlib import VANILLA  # noqa: E402

PH = HERE.parents[2] / "reference" / "photos" / "graphics" / "treesquirrel"
BG = (92, 96, 102, 255)
SP = "douglassquirrel"
V = Path(VANILLA)
HARE = (V / "shapes/entity/animal/mammal/hare/european-male.json", V / "textures/entity/animal/mammal/hare/european-male1.png")
RACCOON = (V / "shapes/entity/animal/mammal/raccoon/common-male.json", V / "textures/entity/animal/mammal/raccoon/common-male1.png")
# side photos: file, mirrored, nose and rump in pixels (after mirroring), the ground, the animation it shows
PHOTOS = [("Douglas-squirrel-Sitka-Sedge-Oregon-2026-4-5.jpg", False, 137, 415, 287, "idle", 0),
          ("DouglasSquirrel-Tamiasciurusdouglasii-CVP2.jpg", True, 222, 425, 290, "eat", 0),
          ("Douglas-Squirrel-DSC3742vvc.jpg", False, 74, 312, 246, "sniff", 26)]


def stack(rows, pad=0):
    o = Image.new("RGB", (max(r.width for r in rows), sum(r.height + pad for r in rows)), BG[:3])
    y = 0
    for r in rows:
        o.paste(r, (0, y))
        y += r.height + pad
    return o


def quads(shape, tex, anim=None, frame=0):
    sh = json.loads(Path(shape).read_text(encoding="utf-8")) if str(shape).startswith(str(MT.WC)) or "game" not in str(shape).lower() else None
    if sh is None or "elements" not in sh:
        import vsjson
        sh = vsjson.load(shape)
    im = Image.open(tex).convert("RGBA")
    ER.mp.PPV = im.width / float(sh.get("textureWidth", 16))
    poses = None
    if anim:
        poses = ER.pp.pose_at(next(a for a in sh["animations"] if a["code"] == anim), frame)
    return ER.quads2(sh, poses), sh, im


def film(form, anim, frames, view="side", cell=260, span=25):
    R, U, Dv = ER.camera(view)
    out = Image.new("RGB", (cell * len(frames), int(cell * 0.8)), BG[:3])
    for i, f in enumerate(frames):
        qs, sh, tex = quads(*form, anim, f)
        c = np.array([11.0, 0, 8.0])
        cx, cy = c @ R, c @ U
        im = ER.render2(qs, sh, tex, R, U, Dv, cell / span, (cx - span / 2, cx + span / 2, cy - span * 0.12, cy + span * 0.68), BG).convert("RGB")
        im = im.resize((cell, int(cell * 0.8)))
        d = ImageDraw.Draw(im)
        if view == "side":
            gy = int(span * 0.68 * cell / span)
            d.line([(0, gy), (cell, gy)], fill=(150, 120, 60))
        d.text((3, 3), f"{anim} {f}", fill=(255, 255, 255))
        out.paste(im, (i * cell, 0))
    return out


def overlay(form):
    rows = []
    for name, flip, x0, x1, yg, anim, fr in PHOTOS:
        im = Image.open(PH / "photos" / name).convert("RGB")
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        qs, sh, tex = quads(*form, anim, fr)
        body = np.array([p for q in qs if not q[4].startswith("Tail") for p in q[1]])
        nose, rump = body[:, 0].min(), body[:, 0].max()
        ppv = (x1 - x0) / (rump - nose)
        X0, Y1 = nose - x0 / ppv, yg / ppv
        R, U, Dv = ER.camera("side")
        r = ER.render2(qs, sh, tex, R, U, Dv, ppv, (X0, X0 + im.width / ppv, Y1 - im.height / ppv, Y1), (0, 0, 0, 0)).resize(im.size)
        a, k = im.copy(), r.copy()
        k.putalpha(r.getchannel("A").point(lambda v: 150 if v else 0))
        a.paste(k, (0, 0), k)
        b = Image.new("RGB", im.size, BG[:3])
        b.paste(r, (0, 0), r)
        row = Image.new("RGB", (im.width * 3, im.height))
        for i, x in enumerate((im, a, b)):
            row.paste(x, (i * im.width, 0))
        rows.append(row)
    return stack(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--art", type=Path)
    ap.add_argument("--out", type=Path, default=PH / "f2-offline")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    s, t = (a.art, a.art) if a.art else (MT.SHP, MT.TEX)
    male, female, young = ((s / f"{SP}-adult.json", t / f"{SP}-adult-male.png"), (s / f"{SP}-adult.json", t / f"{SP}-adult-female.png"),
                           (s / f"{SP}-baby.json", t / f"{SP}-baby.png"))
    fit = lambda form, views, win=(1.4, 1.4), ppb=300, anim=None, fr=0: ER.build(*form, list(views), anim, fr, ppb, win, 1.0, False, "grey", True).convert("RGB")
    ALL = ("side", "three", "front", "rear", "top")
    stack([fit(f, ALL) for f in (male, female, young)]).save(a.out / "views.png")
    overlay(male).save(a.out / "overlay.png")
    rows = []
    for photo, view in (("Douglas-squirrel-Sitka-Sedge-Oregon-2026-4-5.jpg", "side"), ("Douglas-squirrel-Harstine-Island2.jpg", "three"),
                        ("Douglas-squirrel-Sitka-Sedge-Oregon-2026-4-12.jpg", "front")):
        p = Image.open(PH / "photos" / photo).convert("RGB")
        p.thumbnail((500, 420))
        cells = [p, fit(male, [view]), fit(HARE, [view], anim="idle"), fit(RACCOON, [view], anim="idle")]
        row = Image.new("RGB", (500 + 420 * 3, 420), BG[:3])
        row.paste(cells[0], (0, 0))
        for i, c in enumerate(cells[1:]):
            row.paste(c, (500 + 420 * i, 0))
        rows.append(row)
    stack(rows).save(a.out / "compare.png")
    row = [ER.build(*f, ["side"], "idle", 0, 420, (1.0, 0.62), k, False, "grey").convert("RGB")
           for f, k in ((HARE, 1.0), (male, MT.SPECIES[SP]["size"]["adult"]), (young, MT.SPECIES[SP]["size"]["baby"]))]
    o = Image.new("RGB", (sum(r.width for r in row), row[0].height))
    x = 0
    for r in row:
        o.paste(r, (x, 0))
        x += r.width
    o.save(a.out / "scale.png")
    F = dict(idle=[0, 6, 18, 22, 28, 40], eat=[0, 5, 15, 30, 47], alert=[0, 4, 8, 14], sniff=[0, 6, 26, 36], dig=[0, 6, 12, 18], walk=[0, 2, 4, 6, 8, 11, 13, 15],
             run=[0, 2, 4, 6, 7, 10, 12, 13], sleep=[0, 30], hurt=[0, 8, 18], death=[0, 5, 9, 14, 18, 29])
    for n, form in (("adult", male), ("young", young)):
        stack([film(form, k, v) for k, v in F.items()] + [film(form, "death", F["death"], "three"), film(form, "run", F["run"], "three")]).save(a.out / f"anims-{n}.png")
    print("sheets in", a.out)


if __name__ == "__main__":
    main()
