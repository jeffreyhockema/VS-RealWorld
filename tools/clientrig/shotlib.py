"""Shared helpers for shotcheck.py and gradesheet.py: shot discovery and the plate diff (subject bounding box)."""
import os

import numpy as np
from PIL import Image, ImageFilter

SCALE = 4          # the diff runs on a 1/4 size image (box average): lighting noise and grass sway average out
THRESH = 30        # per-pixel max channel difference (0-255) that counts as changed, on the reduced image


def bot_dir(out):
    """<out>/bot when it holds shots (the rig's layout), else <out> itself. rig-locked.sh now copies the ShotBot log.txt
    into <out>/<scenario>/bot/ after every run, so a bot folder with no PNGs in it is not where the shots are."""
    b = os.path.join(out, "bot")
    if os.path.isdir(b) and any(f.lower().endswith(".png") for f in os.listdir(b)):
        return b
    return out


def list_shots(out, plate_suffix="-plate"):
    """{name: path} of every non-plate shot, and {name: path} of plates by the shot name they belong to."""
    d, shots, plates = bot_dir(out), {}, {}
    for f in sorted(os.listdir(d)):
        if not f.lower().endswith(".png"):
            continue
        n = f[:-4]
        if n.endswith(plate_suffix):
            plates[n[: -len(plate_suffix)]] = os.path.join(d, f)
        else:
            shots[n] = os.path.join(d, f)
    return shots, plates


def plate_for(name, plates):
    """A shot's own plate (X-plate for X); failing that, the plate of the same name minus a trailing -side/-34front style
    suffix is NOT guessed: only exact matches count."""
    return plates.get(name)


def subject_box(plate_path, shot_path, thresh=THRESH):
    """Bounding box (x0, y0, x1, y1 in full-res pixels, x1/y1 exclusive) of what changed between plate and shot, or None
    when nothing did. Returns (box, (W, H))."""
    a, b = Image.open(plate_path).convert("RGB"), Image.open(shot_path).convert("RGB")
    W, H = b.size
    if a.size != b.size:
        raise ValueError(f"plate {a.size} and shot {b.size} differ in size")
    sw, sh = W // SCALE, H // SCALE
    A = np.asarray(a.resize((sw, sh), Image.BOX), dtype=np.int16)
    B = np.asarray(b.resize((sw, sh), Image.BOX), dtype=np.int16)
    mask = (np.abs(A - B).max(axis=2) > thresh).astype(np.uint8) * 255
    m = Image.fromarray(mask)
    m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))   # opening: drops specks and thin sway lines
    m = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))   # closing: joins the subject's parts
    mask = np.asarray(m) > 0
    try:
        from scipy import ndimage
        lab, n = ndimage.label(mask)
        if n == 0:
            return None, (W, H)
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        keep = [i + 1 for i, s in enumerate(sizes) if s >= max(0.2 * sizes.max(), 6)]
        mask = np.isin(lab, keep)
    except ImportError:
        pass
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None, (W, H)
    return (int(xs.min()) * SCALE, int(ys.min()) * SCALE, min(W, (int(xs.max()) + 1) * SCALE), min(H, (int(ys.max()) + 1) * SCALE)), (W, H)
