"""Offline review sheets of the desert kangaroo rat and the northern flying squirrel (docs/reviews/graphics/{kangaroorat,flyingsquirrel}-f2.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_kangaroorat_sheet.py kangaroorat|flyingsquirrel [--out DIR]

Writes, by default to reference/photos/graphics/<family>/f2-offline/: views.png (every form from five sides), overlay.png (the side view over a
side photo at its scale), compare.png (photos, ours, vanilla's hare and raccoon filling the same window), scale.png (all at one scale),
anims-<form>.png (a filmstrip per animation, the ground line drawn), glide.png.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_treesquirrel as MT  # noqa: E402
import make_treesquirrel_sheet as MS  # noqa: E402

ER, REF = MS.ER, HERE.parents[2] / "reference" / "photos" / "graphics"
# overlay: photo, mirrored, nose and rump px (after mirroring), ground px, animation, frame; compare: photo and the view it matches
FAMILY = dict(
    kangaroorat=dict(size=(0.2, 0.16), win=(1.9, 1.3), overlay=[("Usfws-san-bernardino-kangaroo-rat-large.jpg", False, 28, 268, 275, "idle", 0),
                                                                ("Em-Dipodomys-ordii-1.jpg", False, 90, 292, 318, "drum", 0)],
                     compare=[("Usfws-san-bernardino-kangaroo-rat-large.jpg", "side"), ("Ord-s-kangaroo-rat.jpg", "side"), ("Pouches-full-11040357786.jpg", "front")],
                     film=dict(idle=[0, 5, 9, 30, 42, 52], wash=[0, 5, 10, 15, 20, 26, 32], eat=[0, 4, 24, 34], sniff=[0, 5, 22, 34], dig=[0, 4, 20, 25, 29, 34],
                               drum=[0, 2, 4, 22, 34], walk=[0, 2, 4, 6, 8, 12, 15, 17], run=[0, 1, 3, 5, 6, 9, 12, 13], sleep=[0, 30], hurt=[0, 8, 18],
                               death=[0, 5, 9, 14, 18, 29]), three=("wash", "run", "death")),
    flyingsquirrel=dict(size=(0.22, 0.17), win=(1.75, 1.2), overlay=[("Southern-Flying-Squirrel-27527-1.jpg", True, 40, 340, 265, "idle", 0),
                                                                     ("Southern-Flying-Squirrel-27527-3.jpg", True, 54, 362, 285, "eat", 0)],
                        compare=[("Southern-Flying-Squirrel-27527-1.jpg", "side"), ("Glaucomys-volans-0zz.jpg", "top"), ("Southern-Flying-Squirrel-27527-2.jpg", "front")],
                        film=dict(idle=[0, 5, 32, 46], eat=[0, 5, 15, 30, 47], sniff=[0, 6, 26, 36], dig=[0, 6, 12, 18], flatten=[0, 12, 24],
                                  walk=[0, 2, 4, 6, 8, 11, 13, 15], run=[0, 2, 4, 6, 7, 10, 12, 13], glide=[0, 6, 12, 18], sleep=[0, 30], hurt=[0, 8, 18],
                                  death=[0, 5, 9, 14, 18, 29]), three=("glide", "flatten", "run", "death")),
)


def main():
    fam = sys.argv[1]
    c = FAMILY[fam]
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else REF / fam / "f2-offline"
    out.mkdir(parents=True, exist_ok=True)
    photos = REF / fam / "photos"
    male, female, young = ((MT.SHP / f"{fam}-{a}.json", MT.TEX / f"{fam}-{t}.png") for a, t in (("adult", "adult-male"), ("adult", "adult-female"), ("baby", "baby")))
    fit = lambda form, views, win=c["win"], ppb=280, anim=None, fr=0: ER.build(*form, list(views), anim, fr, ppb, win, 1.0, False, "grey", True).convert("RGB")
    MS.stack([fit(f, ("side", "three", "front", "rear", "top"), anim="idle") for f in (male, female, young)]).save(out / "views.png")
    if c["overlay"]:
        MS.PHOTOS, MS.PH = c["overlay"], REF / fam
        MS.overlay(male).save(out / "overlay.png")
    rows = []
    for photo, view in c["compare"]:
        p = Image.open(photos / photo).convert("RGB")
        p.thumbnail((500, 380))
        cells = [fit(male, [view], anim="glide" if view == "top" else "idle"), fit(MS.HARE, [view], (1.4, 1.3), anim="idle"), fit(MS.RACCOON, [view], (1.4, 1.3), anim="idle")]
        row = Image.new("RGB", (500 + sum(x.width for x in cells), max([p.height] + [x.height for x in cells])), MS.BG[:3])
        row.paste(p, (0, 0))
        x0 = 500
        for x in cells:
            row.paste(x, (x0, 0))
            x0 += x.width
        rows.append(row)
    if "glide" in c["film"]:                                               # the kite: from above, from the front corner, from the front, from the side
        MS.stack([fit(f, ("top", "three", "front", "side"), anim="glide") for f in (male, young)]).save(out / "glide.png")
    if rows:
        MS.stack(rows).save(out / "compare.png")
    row = [ER.build(*f, ["side"], "idle", 0, 420, (1.0, 0.62), k, False, "grey").convert("RGB") for f, k in ((MS.HARE, 1.0), (male, c["size"][0]), (young, c["size"][1]))]
    o = Image.new("RGB", (sum(r.width for r in row), row[0].height))
    x0 = 0
    for r in row:
        o.paste(r, (x0, 0))
        x0 += r.width
    o.save(out / "scale.png")
    for n, form in (("adult", male), ("young", young)):
        MS.stack([MS.film(form, k, v, span=30) for k, v in c["film"].items()] + [MS.film(form, k, c["film"][k], "three", span=30) for k in c["three"]]).save(out / f"anims-{n}.png")
    pts = np.array([p for q in MS.quads(*male, "idle", 0)[0] if not q[4].startswith("Tail") for p in q[1]])
    print(f"{fam} adult: nose to rump {np.ptp(pts[:, 0]) * c['size'][0] / 16 * 100:.1f} cm, height {pts[:, 1].max() * c['size'][0] / 16 * 100:.1f} cm; sheets in {out}")


if __name__ == "__main__":
    main()
