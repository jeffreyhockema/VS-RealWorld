"""Contact sheet of every image in a folder, each tile labelled with its file name, for quick visual curation.

Usage: python -I tools/refs/sheet.py <folder> [--out <png>] [--tile 320] [--cols 5]
Default output: tools/refs/out/<folder name>-sheet.png (git-ignored). Prints the output path.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--out")
    ap.add_argument("--tile", type=int, default=320)
    ap.add_argument("--cols", type=int, default=5)
    a = ap.parse_args()
    files = sorted(f for f in os.listdir(a.folder) if f.lower().endswith((".jpg", ".jpeg", ".png")))
    if not files:
        print("no images")
        return 1
    t = a.tile
    rows = (len(files) + a.cols - 1) // a.cols
    sheet = Image.new("RGB", (a.cols * t, rows * (t + 18)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(os.path.join(a.folder, f)).convert("RGB")
        im.thumbnail((t, t))
        x, y = (i % a.cols) * t, (i // a.cols) * (t + 18)
        sheet.paste(im, (x + (t - im.width) // 2, y + 18 + (t - im.height) // 2))
        d.text((x + 3, y + 3), f[:44], fill=(255, 255, 120))
    out = a.out or os.path.join(os.path.dirname(__file__), "out", os.path.basename(os.path.normpath(os.path.dirname(a.folder.rstrip("/\\")) if os.path.basename(os.path.normpath(a.folder)) == "candidates" else a.folder)) + "-sheet.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
