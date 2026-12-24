"""Offline sheets for the whales of round 3 (whales-f3.md): each form, under it the round-2 bottlenose dolphin (4.5 in game, the
yardstick) at the same pixels per block, light and camera, and a photo at the right; then the moments frozen at their peak.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales_f3_sheet.py [--out f3-offline] [--only orca-male,...]
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from PIL import Image  # noqa: E402
from make_whales_sheet import REPO, render  # noqa: E402

OURS = "realworldassets:entity/animal/whale/"
DOLPHIN = ("realworldassets:entity/animal/dolphin/bottlenosedolphin-male",) * 2
PHOTO = "reference/photos/graphics/whales/photos/"
V4 = "side,three,front,top"
# name, model, photo, window, animation, frame, views, px a block
ASSETS = [
    ("orca-male", "orca-male", "orca-male.jpg", "8.6x3.4", None, 0, V4, 64),
    ("orca-female", "orca-female", "orca-female.jpg", "7.2x2.6", None, 0, V4, 76),
    ("orca-calf", "orca-calf", "orca-pod.jpg", "3.2x1.4", None, 0, V4, 150),
    ("graywhale-adult", "graywhale-adult", "graywhale.jpg", "15x4.2", None, 0, V4, 36),
    ("graywhale-calf", "graywhale-calf", "graywhale-sea.jpg", "5.6x1.8", None, 0, V4, 96),
    ("humpback-adult", "humpback-adult", "humpback.jpg", "16x6", None, 0, V4, 34),
    ("humpback-calf", "humpback-calf", "humpback.jpg", "5.4x2.2", None, 0, V4, 100),
    ("graywhale-blow", "graywhale-adult", "graywhale-blow.jpg", "15x9", "blow", 30, "side,front", 30),
    ("humpback-breach", "humpback-adult", "humpback-lunge.jpg", "16x16", "breach", 36, "side", 30),
    ("humpback-pecslap", "humpback-adult", "humpback.jpg", "16x8", "pecslap", 30, "front,three", 34),
    ("orca-blow", "orca-male", "orca-pod.jpg", "9x6", "blow", 30, "side", 60),
    ("orca-dive", "orca-male", "orca-pod.jpg", "9x6", "dive", 50, "side", 60),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="f3-offline")
    ap.add_argument("--only")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "whales" / a.out
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    for name, model, photo, win, anim, frame, views, ppb in ASSETS:
        if a.only and name not in a.only.split(","):
            continue
        rows = []
        whos = [("ours", OURS + model, OURS + model, anim)]
        if not anim:
            whos.append(("dolphin", DOLPHIN[0], DOLPHIN[1], None))
        for who, shape, tex, an in whos:
            r = rd / f"{name}-{who}.png"
            render(shape, tex, 1.0, win, r, views, an, frame if an else 0, ppb)
            rows.append(Image.open(r).convert("RGB"))
        w, h = max(r.width for r in rows), sum(r.height for r in rows)
        ph = Image.open(REPO / PHOTO / photo).convert("RGB")
        pw = 700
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
