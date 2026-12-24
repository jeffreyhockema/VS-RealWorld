"""Offline sheets of make_snakes.py's snakes: ours (game camera, three-quarter, top, head) beside vanilla's hare at the same pixels a block
and beside photos (reference/photos/graphics/snakes/photos/, untracked), and an animation strip per adult.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_snakes_sheet.py OUTDIR
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from PIL import Image, ImageDraw  # noqa: E402
from make_lizards_sheet import A, REPO, VAN, render  # noqa: E402
import make_snakes_shapes as SH  # noqa: E402
import vsjson  # noqa: E402

PHOTOS = REPO / "reference" / "photos" / "graphics" / "snakes" / "photos"
SHEETS = {"gophersnake": ["gophersnake-5", "gophersnake-4", "gophersnake-head"], "gartersnake": ["gartersnake-2", "gartersnake-4"],
          "kingsnake-california": ["kingsnake-california-3", "kingsnake-california-1"],
          "kingsnake-mountain": ["kingsnake-mountain-1", "kingsnake-mountain-3"], "rosyboa": ["rosyboa-4", "rosyboa-1"]}
STRIP = [("idle", 45), ("walk", 0), ("walk", 8), ("walk", 16), ("run", 0), ("run", 6), ("bask", 0), ("defend", 6), ("attack", 5), ("attack", 8), ("die", 12), ("die", 23)]


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    R, T = A / "shapes/entity/animal/reptile", A / "textures/entity/animal/reptile"
    hare = (VAN / "shapes/entity/animal/mammal/hare/european-male.json", VAN / "textures/entity/animal/mammal/hare/european-male1.png")
    for sp, photos in SHEETS.items():
        size = SH.SPEC[sp]["size"]
        ppb = {"gophersnake": 560, "kingsnake-california": 720}.get(sp, 900)
        o = Image.new("RGB", (1860, 1240), (30, 30, 30))
        for i, v in enumerate(("game", "three", "top", "side")):
            o.paste(render(R / f"{sp}.json", T / f"{sp}.png", size, v, ppb, 615, 410), ((i % 3) * 620, (i // 3) * 415))
        o.paste(render(R / f"{sp}-baby.json", T / f"{sp}-baby.png", 0.1, "three", ppb * 2, 615, 410), (620, 415))
        o.paste(render(*hare, 1.0, "three", 480, 615, 410, "idle", 0), (1240, 415))
        for i, ph in enumerate(photos):
            im = Image.open(PHOTOS / f"{ph}.jpg").convert("RGB")
            im.thumbnail((1860 // len(photos) - 5, 405))
            o.paste(im, (i * 1860 // len(photos), 832))
        d = ImageDraw.Draw(o)
        d.text((8, 6), f"{sp}: game camera, three-quarter, top, side; {ppb} px a block", fill=(20, 20, 20))
        d.text((628, 421), f"hatchling, {ppb * 2} px a block", fill=(20, 20, 20))
        d.text((1248, 421), "vanilla hare, 480 px a block", fill=(20, 20, 20))
        o.save(out / f"{sp}.png")
        have = [a["code"] for a in vsjson.load(R / f"{sp}.json")["animations"]]
        fr = [s for s in STRIP if s[0] in have]
        o = Image.new("RGB", (1860, 300 * ((len(fr) + 3) // 4)), (30, 30, 30))
        for i, (a, f) in enumerate(fr):
            im = render(R / f"{sp}.json", T / f"{sp}.png", size, "game", ppb * 0.47, 462, 296, a, f)
            ImageDraw.Draw(im).text((6, 4), f"{a} {f}", fill=(20, 20, 20))
            o.paste(im, ((i % 4) * 465, (i // 4) * 300))
        o.save(out / f"anims-{sp}.png")
    print("sheets in", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
