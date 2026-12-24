"""Offline sheets for Dall's porpoise and the bottlenose dolphin (docs/reviews/graphics/WORKFLOW.md): each form beside vanilla's wolf and
Atlantic sturgeon at the same pixels per block, light and camera, and a photo (reference/photos/graphics/dolphins/photos/, untracked); then the
moments frozen at their peak.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_dolphins_sheet.py [--out f2-offline] [--only dallsporpoise-male]
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from PIL import Image  # noqa: E402
from make_whales_sheet import G, REPO, STURGEON, render  # noqa: E402

OURS = "realworldassets:entity/animal/dolphin/"
PHOTO = "reference/photos/graphics/dolphins/photos/"
WOLF = (G + "mammal/wolf/eurasian-adult", G + "mammal/wolf/eurasian-adult1", 1.0)
DP, BD = "dallsporpoise-", "bottlenosedolphin-"
# name, model, vanilla, photo, window, animation, frame, views, px a block
ASSETS = [(DP + f, DP + f, [WOLF, STURGEON], p, "2.8x2.2", None, 0, "side,three,front,top", 200) for f, p in (("male", "dall-a.jpg"), ("female", "dall-b.jpg"), ("calf", "dall-uw.jpg"))]
ASSETS += [(BD + f, BD + f, [WOLF, STURGEON], p, "3.6x2.6", None, 0, "side,three,front,top", 170) for f, p in (("male", "bnd-side.jpg"), ("female", "bnd-b.jpg"), ("calf", "bnd-young.jpg"))]
ASSETS += [(m + "-" + a, m, [], p, w, a, f, "side,three", 170) for m, a, f, p, w in (
    (DP + "male", "blow", 17, "dall-a.jpg", "3x2.8"), (DP + "male", "dive", 28, "dall-c.jpg", "3x3"), (DP + "male", "swim", 8, "dall-uw.jpg", "3x2.4"),
    (BD + "male", "blow", 17, "bnd-b.jpg", "3.6x3.2"), (BD + "male", "breach", 24, "bnd-d.jpg", "3.8x6"), (BD + "male", "spyhop", 45, "bnd-c.jpg", "3.6x5"),
    (BD + "female", "swim", 8, "bnd-e.jpg", "3.6x2.6"))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="f2-offline")
    ap.add_argument("--only")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "dolphins" / a.out
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    for name, model, vans, photo, win, anim, frame, views, ppb in ASSETS:
        if a.only and name not in a.only.split(","):
            continue
        # two views a row; ours above, the vanilla animals under it at the same scale, the photo at the right
        rows = []
        for who, shape, tex, an in [("ours", OURS + model, OURS + model, anim)] + [(Path(v[0]).name, v[0], v[1], None) for v in vans]:
            r = rd / f"{name}-{who}.png"
            render(shape, tex, 1.0, win, r, views, an, frame if an else 0, ppb)
            rows.append(Image.open(r).convert("RGB"))
        w, h = max(r.width for r in rows), sum(r.height for r in rows)
        ph = Image.open(REPO / PHOTO / photo).convert("RGB")
        pw = 900
        ph = ph.resize((pw, round(ph.height * pw / ph.width)), Image.LANCZOS)
        out = Image.new("RGB", (w + pw + 10, max(h, ph.height)), (30, 32, 36))
        y = 0
        for r in rows:
            out.paste(r, (0, y))
            y += r.height
        out.paste(ph, (w + 10, 0))
        out.save(base / f"{name}.png")
        print("wrote", base / f"{name}.png", out.size)


if __name__ == "__main__":
    main()
