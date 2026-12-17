"""Grading crops for a rig run: each shot cropped to its subject at FULL resolution (no scaling), optionally beside the
previous run's same-named shot (LEFT = previous, RIGHT = new).

    python tools/clientrig/gradesheet.py <run out dir> [--prev <previous run out dir>] [--plate-suffix -plate]

Crop: the plate-diff box padded 15% (see shotlib.subject_box) when X-plate.png exists, else a centred 60% x 70% crop. The
previous shot is cut with the same rectangle (so the framing is comparable; a subject that moved shows). Writes
<out>/grade/<shot>.png and <out>/grade/index.md. Plate shots are skipped.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shotlib  # noqa: E402

BAR = 22


def font():
    for p in ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/arial.ttf", "DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(p, 14)
        except OSError:
            continue
    return ImageFont.load_default()


def crop_rect(plate, path, size):
    """(rect, how): the subject box padded 15%, or the centred 60% x 70% fallback."""
    W, H = size
    if plate:
        try:
            box, _ = shotlib.subject_box(plate, path)
        except ValueError:
            box = None
        if box:
            x0, y0, x1, y1 = box
            px, py = 0.15 * (x1 - x0), 0.15 * (y1 - y0)
            return (max(0, int(x0 - px)), max(0, int(y0 - py)), min(W, int(x1 + px)), min(H, int(y1 + py))), "plate box +15%"
    w, h = int(W * 0.6), int(H * 0.7)
    return ((W - w) // 2, (H - h) // 2, (W - w) // 2 + w, (H - h) // 2 + h), "centre 60x70%"


def label(img, text, f):
    bar = Image.new("RGB", (img.width, BAR), (24, 24, 24))
    ImageDraw.Draw(bar).text((6, 3), text, fill=(235, 235, 235), font=f)
    out = Image.new("RGB", (img.width, img.height + BAR))
    out.paste(bar, (0, 0))
    out.paste(img, (0, BAR))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--prev", help="previous run's out dir")
    ap.add_argument("--plate-suffix", default="-plate")
    a = ap.parse_args()
    shots, plates = shotlib.list_shots(a.out, a.plate_suffix)
    if not shots:
        print(f"no shots under {shotlib.bot_dir(a.out)}", file=sys.stderr)
        return 2
    prev = shotlib.list_shots(a.prev, a.plate_suffix)[0] if a.prev else {}
    run, prun = os.path.basename(os.path.abspath(a.out)), os.path.basename(os.path.abspath(a.prev)) if a.prev else ""
    gd = os.path.join(a.out, "grade")
    os.makedirs(gd, exist_ok=True)
    f = font()
    rows = [f"# grade sheet: {run}" + (f" (left = {prun}, right = {run})" if a.prev else ""), ""]
    for name, path in shots.items():
        im = Image.open(path).convert("RGB")
        rect, how = crop_rect(plates.get(name), path, im.size)
        new = label(im.crop(rect), f"{run} / {name}", f)
        note = how
        if a.prev:
            if name in prev:
                pim = Image.open(prev[name]).convert("RGB")
                if pim.size != im.size:
                    pim = pim.resize(im.size)
                    note += "; prev resized to match"
                old = label(pim.crop(rect), f"{prun} / {name}", f)
                sheet = Image.new("RGB", (old.width + new.width + 4, new.height), (255, 0, 255))
                sheet.paste(old, (0, 0))
                sheet.paste(new, (old.width + 4, 0))
            else:
                sheet, note = new, note + "; not in prev run"
        else:
            sheet = new
        sheet.save(os.path.join(gd, name + ".png"))
        rows.append(f"- [{name}]({name}.png) {sheet.width}x{sheet.height}, {note}, rect {rect}")
    with open(os.path.join(gd, "index.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    print(f"{len(shots)} crops in {gd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
