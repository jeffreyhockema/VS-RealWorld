"""Comparison sheets: generated side view next to the curated side-profile reference photos, scaled to the same
bill-tip-to-tail-tip length (landmarks in refmarks.json), mirrored so both face left. Also shows the front 3/4 render.

Run after `node tools/shapepreview/preview.js` (it writes out/<code>-<form>-side.png/.json).
Usage: python -P tools/shapepreview/compare.py [species-code ...]   -> tools/shapepreview/out/compare/<code>.png
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REFS = os.path.join(ROOT, "reference", "photos", "birds")  # git-ignored reference photos
OUT = os.path.join(HERE, "out")
L = 420  # bill-to-tail length in the sheet, px
CELL_W, CELL_H = int(L * 1.5), int(L * 1.25)


def crop_cell(img, bill, tail, flip):
    """Scale img so |bill-tail| = L, mirror if needed, and cut a CELL around the segment."""
    d = math.dist(bill, tail)
    s = L / d
    im = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
    b = (bill[0] * s, bill[1] * s)
    t = (tail[0] * s, tail[1] * s)
    if flip:
        im = ImageOps.mirror(im)
        b = (im.width - b[0], b[1])
        t = (im.width - t[0], t[1])
    cx, cy = (b[0] + t[0]) / 2, (b[1] + t[1]) / 2
    box = (round(cx - CELL_W / 2), round(cy - CELL_H * 0.5), round(cx + CELL_W / 2), round(cy + CELL_H * 0.5))
    cell = Image.new("RGB", (CELL_W, CELL_H), (255, 255, 255))
    cell.paste(im, (-box[0], -box[1]))
    dr = ImageDraw.Draw(cell)
    for p in (b, t):  # landmark ticks
        x, y = p[0] - box[0], p[1] - box[1]
        dr.ellipse((x - 4, y - 4, x + 4, y + 4), outline=(255, 0, 255), width=2)
    return cell


def sheet(code):
    marks = json.load(open(os.path.join(HERE, "refmarks.json"), encoding="utf8")).get(code, [])
    refs = {r["file"]: r for r in json.load(open(os.path.join(REFS, code, "refs.json"), encoding="utf8"))}
    forms = []
    for f in sorted(os.listdir(OUT)):
        if f.startswith(code + "-") and f.endswith("-side.png"):
            forms.append(f[len(code) + 1:-len("-side.png")])
    rows = []
    for form in forms:
        side = Image.open(os.path.join(OUT, f"{code}-{form}-side.png")).convert("RGB")
        meta = json.load(open(os.path.join(OUT, f"{code}-{form}-side.json")))
        cells = [(crop_cell(side, meta["bill"], meta["tail"], meta["bill"][0] > meta["tail"][0]), f"render: {form} (side, rest pose)")]
        for m in [m for m in marks if m["form"] == form]:
            img = Image.open(os.path.join(REFS, code, m["file"])).convert("RGB")
            r = refs.get(m["file"], {})
            note = (" - " + m["note"]) if m.get("note") else ""
            cells.append((crop_cell(img, m["bill"], m["tail"], m["bill"][0] > m["tail"][0]),
                          f"{m['file']}{note}  ({r.get('author', '?')}, {r.get('license', '?')})"))
        three = os.path.join(OUT, f"{code}-{form}.png")
        rows.append((form, cells, three))
    if not rows:
        print("no renders for", code)
        return None
    ncol = max(len(c) for _, c, _ in rows)
    W = CELL_W * ncol + 10 * (ncol + 1)
    H = sum(CELL_H + 40 for _ in rows) + 40
    out = Image.new("RGB", (W, H), (245, 245, 245))
    dr = ImageDraw.Draw(out)
    dr.text((10, 10), f"{code}: render vs reference photos (same bill-tail length; photos mirrored to face left)", fill=(0, 0, 0))
    y = 40
    for form, cells, _ in rows:
        for i, (cell, label) in enumerate(cells):
            x = 10 + i * (CELL_W + 10)
            out.paste(cell, (x, y + 18))
            dr.text((x, y + 2), label[:95], fill=(0, 0, 0))
        y += CELL_H + 40
    os.makedirs(os.path.join(OUT, "compare"), exist_ok=True)
    path = os.path.join(OUT, "compare", f"{code}.png")
    out.save(path)
    print("compare", path)
    return path


if __name__ == "__main__":
    codes = sys.argv[1:] or sorted(json.load(open(os.path.join(HERE, "refmarks.json"), encoding="utf8")).keys() - {"_doc"})
    for c in codes:
        sheet(c)
