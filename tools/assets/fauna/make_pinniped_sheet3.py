"""Offline sheets for the pinniped rework (pinnipeds-f3.md): each skin in the idle (frame 0) from the side, three quarters and the
front at its in-game size, over a row with the round-2 bottlenose dolphin (4.5) and vanilla's brown bear at the same pixels per block.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped_sheet3.py OUTDIR [--from BUILD_DIR] [--anim idle] [--frame 0] [--only name ...]

--from takes the folder make_pinniped3.py --out wrote (shapes/ and textures/); without it the tree's files.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import entityrender as er  # noqa: E402
import make_pinniped as mp  # noqa: E402
import make_pinniped_entity as me  # noqa: E402

VIEWS = "side,three,front"


def row(shape, tex, anim, frame, ppb, win, scale, label):
    im = er.build(shape, tex, VIEWS.split(","), anim, frame, ppb, win, scale, False, "grey")
    ImageDraw.Draw(im).text((6, 4), label, fill=(255, 255, 255, 255))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--from", dest="src")
    ap.add_argument("--anim", default="idle")
    ap.add_argument("--frame", type=float, default=0)
    ap.add_argument("--ppb", type=float, default=110)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sdir = Path(a.src) / "shapes" if a.src else mp.SHAPES_DIR
    tdir = Path(a.src) / "textures" if a.src else mp.TEX_DIR
    yard = [row(er.resolve("realworldassets:entity/animal/dolphin/bottlenosedolphin-female", "shapes", ".json"),
                er.resolve("realworldassets:entity/animal/dolphin/bottlenosedolphin-female", "textures", ".png"), None, 0, a.ppb, (3.4, 1.6), 1.0,
                "bottlenose dolphin cow (round 2, 4.5)"),
            row(er.resolve("game:entity/animal/mammal/bear/brown-adult", "shapes", ".json"),
                er.resolve("game:entity/animal/mammal/bear/brown-adult1", "textures", ".png"), None, 0, a.ppb, (3.4, 1.6), 1.0, "vanilla brown bear")]
    rows = []
    for s in me.SPECIES:
        for f in me.FORMS:
            name = f"{s}-{f}"
            if a.only and name not in a.only:
                continue
            kind = mp.SHAPE_OF[name]
            size = me.size_of(s, f)
            big = kind in ("sealmale", "sealionstellermale")
            win = (4.6, 2.4) if big else (3.4, 1.6) if f != "pup" else (1.8, 1.0)
            im = row(sdir / f"{kind}.json", tdir / f"{name}.png", a.anim, a.frame, a.ppb if f != "pup" else a.ppb * 1.8, win, size,
                     f"{name} ({kind}, size {size}) {a.anim} {a.frame:g}" + ("  [pup at 1.8x]" if f == "pup" else ""))
            im.save(out / f"{name}.png")
            rows.append(im)
    for im, nm in zip(yard, ("yard-dolphin", "yard-bear")):
        im.save(out / f"{nm}.png")
    allrows = rows + yard
    W = max(r.width for r in allrows)
    H = sum(r.height for r in allrows)
    sheet = Image.new("RGBA", (W, H), (92, 96, 102, 255))
    y = 0
    for r in allrows:
        sheet.alpha_composite(r, (0, y))
        y += r.height
    sheet.save(out / "_contact.png")
    print("wrote", out)


if __name__ == "__main__":
    main()
