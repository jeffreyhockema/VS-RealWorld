"""Comparison sheets for the graphics push: "ours | nearest vanilla | reference photo" triptychs, and labelled grids.

    # one triptych from three images (any number of panels works: 2 = ours | vanilla, 4 = add a second vanilla ...)
    tools/.venv/Scripts/python.exe tools/assets/sheet.py tri OURS.png VANILLA.png PHOTO.jpg --title coyote --family mammals --round 1
    # a family spec: one triptych per asset plus a contact grid of all of them
    tools/.venv/Scripts/python.exe tools/assets/sheet.py spec family.json
    # a grid of many images (checkpoint page); labels default to the file names
    tools/.venv/Scripts/python.exe tools/assets/sheet.py grid a.png b.png c.png --cols 4 --family trees --round 2 --name checkpoint
    tools/.venv/Scripts/python.exe tools/assets/sheet.py grid --dir some/folder --cols 5 --out OUT.jpg

Output: reference/photos/graphics/<family>/r<N>/<name>.png (git-ignored: never git add). --out overrides the path; .jpg gives a JPEG.

Family spec (JSON):
    {"family": "mammals", "round": 1, "panel": 560, "labels": ["ours", "nearest vanilla", "reference photo"],
     "assets": [{"name": "coyote", "ours": "path/ours.png", "vanilla": "path/vanilla.png", "photo": "reference/photos/x.jpg",
                 "note": "optional line under the title", "extra": ["optional more panel paths"]}, ...]}
  Paths are relative to the repository root (or absolute). "vanilla" may be a list: every entry becomes a panel. A missing file
  draws a "missing" panel instead of failing. Run vanilla_nearest.py --json to find vanilla candidates.

Same scale and background: every panel in a sheet is the same size on the same grey; each image keeps its aspect ratio and is
scaled to fill the panel (whole-number nearest-neighbour steps for small pixel-art textures so texels stay square, smooth for
photos and renders). Pass --fit-height to scale all panels of one triptych by the same factor instead (renders made at the same
camera and zoom, so relative size is preserved). Transparent pixels show the background.
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
OUTROOT = REPO / "reference" / "photos" / "graphics"
BG = (92, 96, 102)
BAR = (30, 32, 36)
LABEL_COL = [(255, 232, 140), (160, 215, 255), (190, 240, 170), (255, 190, 170), (220, 200, 255)]


def font(size):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def resolve(p):
    if p is None:
        return None
    q = Path(p)
    return q if q.is_absolute() else REPO / q


def load(p):
    q = resolve(p)
    if q is None or not q.exists():
        return None
    try:
        return Image.open(q).convert("RGBA")
    except Exception:
        return None


def trim(im, pad=4):
    """Crop transparent margins (renders on a transparent background); opaque images are kept whole."""
    a = im.getchannel("A")
    box = a.getbbox()
    if not box or a.getextrema()[0] == 255:
        return im
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def fit(im, w, h, scale=None):
    """Scale im into (w, h) keeping its aspect ratio, centred on the background. Pixel-art-sized images scale by whole steps."""
    s = scale if scale is not None else min(w / im.width, h / im.height)
    small = max(im.width, im.height) <= 160
    if small and s >= 1:
        s = max(1, int(s))
        im = im.resize((im.width * s, im.height * s), Image.NEAREST)
    else:
        nw, nh = max(1, round(im.width * s)), max(1, round(im.height * s))
        im = im.resize((nw, nh), Image.LANCZOS if s < 1 else Image.BICUBIC)
    if im.width > w or im.height > h:  # forced scale larger than the panel: crop around the centre
        l, t = (im.width - w) // 2, (im.height - h) // 2
        im = im.crop((max(0, l), max(0, t), max(0, l) + min(w, im.width), max(0, t) + min(h, im.height)))
    cell = Image.new("RGBA", (w, h), BG + (255,))
    cell.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return cell


def missing(w, h, what):
    cell = Image.new("RGBA", (w, h), BG + (255,))
    d = ImageDraw.Draw(cell)
    d.line([(0, 0), (w, h)], fill=(130, 70, 70), width=2)
    d.line([(0, h), (w, 0)], fill=(130, 70, 70), width=2)
    d.text((w // 2, h // 2), f"missing\n{what}"[:60], fill=(230, 200, 200), font=font(14), anchor="mm")
    return cell


def triptych(paths, labels, title, note=None, panel=560, fit_height=False):
    """paths: list of image paths (None or missing = placeholder). Returns an RGB image: title bar, label strip, panels."""
    n = len(paths)
    imgs = [load(p) for p in paths]
    imgs = [trim(i) if i is not None else None for i in imgs]
    scale = None
    if fit_height:
        have = [i for i in imgs if i is not None]
        if have:
            scale = min(panel / max(i.width, i.height) for i in have)
    gap, top = 6, 54 + (18 if note else 0)
    W, H = n * panel + (n + 1) * gap, panel + top + gap
    out = Image.new("RGB", (W, H), BAR)
    d = ImageDraw.Draw(out)
    d.text((gap + 4, 8), title, fill=(255, 255, 255), font=font(24))
    if note:
        d.text((gap + 4, 38), note, fill=(200, 200, 205), font=font(14))
    for k, im in enumerate(imgs):
        x = gap + k * (panel + gap)
        cell = fit(im, panel, panel, scale) if im is not None else missing(panel, panel, Path(paths[k]).name if paths[k] else "no path")
        out.paste(cell.convert("RGB"), (x, top))
        lab = labels[k] if k < len(labels) else f"panel {k + 1}"
        d.text((x + 6, top - 20), lab, fill=LABEL_COL[k % len(LABEL_COL)], font=font(15))
        if im is not None:
            d.text((x + panel - 6, top - 20), f"{im.width}x{im.height}", fill=(150, 150, 156), font=font(12), anchor="ra")
    return out


def grid(paths, labels, cols, cell=300, title=None):
    rows = (len(paths) + cols - 1) // cols
    gap, lab_h = 6, 22
    head = 34 if title else 0
    W, H = cols * cell + (cols + 1) * gap, head + rows * (cell + lab_h) + (rows + 1) * gap
    out = Image.new("RGB", (W, H), BAR)
    d = ImageDraw.Draw(out)
    if title:
        d.text((gap + 4, 6), title, fill=(255, 255, 255), font=font(20))
    for k, p in enumerate(paths):
        r, c = divmod(k, cols)
        x, y = gap + c * (cell + gap), head + gap + r * (cell + lab_h + gap)
        im = load(p)
        cellim = fit(trim(im), cell, cell) if im is not None else missing(cell, cell, Path(p).name)
        out.paste(cellim.convert("RGB"), (x, y + lab_h))
        d.text((x + 3, y + 3), (labels[k] if k < len(labels) else Path(p).stem)[: cell // 8], fill=(255, 232, 140), font=font(13))
    return out


def outpath(a, default_name):
    if a.out:
        p = Path(a.out)
        return p if p.is_absolute() else REPO / p
    d = OUTROOT / (a.family or "misc") / (f"r{a.round}" if a.round is not None else "")
    d.mkdir(parents=True, exist_ok=True)
    return d / (default_name if "." in default_name else default_name + ".png")


def save(im, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() in (".jpg", ".jpeg"):
        im.save(p, quality=90)
    else:
        im.save(p)
    print("wrote", p)
    return p


def run_spec(a):
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    a.family = a.family or spec.get("family")
    a.round = a.round if a.round is not None else spec.get("round")
    panel = a.panel or spec.get("panel", 560)
    labels = spec.get("labels", ["ours", "nearest vanilla", "reference photo"])
    made = []
    for it in spec["assets"]:
        v = it.get("vanilla")
        paths = [it.get("ours")] + (v if isinstance(v, list) else [v]) + [it.get("photo")] + list(it.get("extra", []))
        labs = list(labels)
        if isinstance(v, list) and len(v) > 1:
            labs = [labels[0]] + [f"vanilla {i + 1}" for i in range(len(v))] + labels[2:]
        im = triptych(paths, labs, it["name"], it.get("note"), panel, a.fit_height or spec.get("fit_height", False))
        a.out = None
        made.append(save(im, outpath(a, it["name"] + (".jpg" if a.jpg else ".png"))))
    if made and not a.no_grid:
        a.out = None
        im = grid([str(m) for m in made], [it["name"] for it in spec["assets"]], min(3, len(made)), 520,
                  f"{a.family} r{a.round}" if a.round is not None else str(a.family))
        save(im, outpath(a, "_contact" + (".jpg" if a.jpg else ".png")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["tri", "spec", "grid"])
    ap.add_argument("items", nargs="*", help="tri/grid: image paths; spec: the family JSON")
    ap.add_argument("--family")
    ap.add_argument("--round", type=int)
    ap.add_argument("--name")
    ap.add_argument("--title")
    ap.add_argument("--labels", help="comma list of panel labels")
    ap.add_argument("--note")
    ap.add_argument("--out")
    ap.add_argument("--panel", type=int, help="panel size px (tri/spec: 560, grid: 300)")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--dir", help="grid: every image in this folder")
    ap.add_argument("--fit-height", action="store_true")
    ap.add_argument("--jpg", action="store_true")
    ap.add_argument("--no-grid", action="store_true", help="spec: skip the contact grid")
    a = ap.parse_args()
    labels = a.labels.split(",") if a.labels else []
    if a.mode == "spec":
        if not a.items:
            ap.error("spec needs a JSON path")
        a.spec = a.items[0]
        return run_spec(a)
    if a.mode == "tri":
        if len(a.items) < 2:
            ap.error("tri needs at least two images")
        title = a.title or Path(a.items[0]).stem
        im = triptych(a.items, labels or ["ours", "nearest vanilla", "reference photo"], title, a.note, a.panel or 560, a.fit_height)
        save(im, outpath(a, a.name or title))
        return
    paths = list(a.items)
    if a.dir:
        paths += [str(p) for p in sorted(Path(a.dir).glob("*")) if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    if not paths:
        ap.error("grid needs images or --dir")
    im = grid(paths, labels, a.cols, a.panel or 300, a.title)
    save(im, outpath(a, a.name or "grid"))


if __name__ == "__main__":
    main()
