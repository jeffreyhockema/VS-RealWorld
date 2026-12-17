"""Offline sheets for the squamates (docs/reviews/graphics/WORKFLOW.md step 1): ours | the nearest vanilla small creature at the
same pixels per block and light | a real photo (reference/photos/graphics/squamates/photos/, untracked), as sheet.py triptychs,
plus an animation strip per rig.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_squamates_sheet.py [--round 1] [--sub offline] [--only rattlesnake-mojave]

Writes renders to reference/photos/graphics/squamates/r<N>/<sub>/render/ and the sheets beside them (never git add).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PY = sys.executable
ER = str(HERE.parent / "entityrender.py")
O = "realworldassets:entity/animal/reptile/"
G = "game:entity/animal/"
PHOTO = "reference/photos/graphics/squamates/photos/"
HARE = (G + "mammal/hare/european-male", G + "mammal/hare/european-male1", 1.0, "hare")
HAREBABY = (G + "mammal/hare/baby", G + "mammal/hare/european-baby", 1.0, "hare kit")
GRUB = (G + "invertebrate/grub", G + "invertebrate/grub", 1.0, "grub")

# name, shape, skin, size, vanilla, photos, window (blocks), ppb
ASSETS = [
    ("rattlesnake-northernpacific", "rattlesnake", "rattlesnake-northernpacific", 0.95, HARE,
     ["rattlesnake-northernpacific-coiled.jpg", "rattlesnake-northernpacific.jpg"], "1.1x0.5", 900),
    ("rattlesnake-southernpacific", "rattlesnake", "rattlesnake-southernpacific", 1.02, HARE,
     ["rattlesnake-southernpacific.jpg", "rattlesnake-southernpacific-2.jpg"], "1.1x0.5", 900),
    ("rattlesnake-greatbasin", "rattlesnake", "rattlesnake-greatbasin", 1.08, HARE,
     ["rattlesnake-greatbasin.jpg", "rattlesnake-greatbasin-2.jpg"], "1.1x0.5", 900),
    ("rattlesnake-mojave", "rattlesnake", "rattlesnake-mojave", 0.92, HARE, ["rattlesnake-mojave.jpg"], "1.1x0.5", 900),
    ("rattlesnake-sidewinder", "rattlesnake-horned", "rattlesnake-sidewinder", 0.62, HARE, ["sidewinder.jpg"], "1.1x0.5", 900),
    ("fencelizard-male", "fencelizard", "fencelizard-male", 0.93, HAREBABY, ["fencelizard-male-dorsal.jpg", "fencelizard-male-belly.jpg"],
     "0.6x0.3", 2000),
    ("fencelizard-female", "fencelizard", "fencelizard-female", 0.93, HAREBABY, ["fencelizard-female.jpg"], "0.6x0.3", 2000),
    ("hornedlizard-coast", "hornedlizard-coast", "hornedlizard-coast", 0.88, GRUB, ["hornedlizard-coast.jpg", "hornedlizard-coast-top.jpg"],
     "0.5x0.25", 2400),
    ("hornedlizard-desert", "hornedlizard-desert", "hornedlizard-desert", 0.74, GRUB,
     ["hornedlizard-desert.jpg", "hornedlizard-desert-top.jpg"], "0.5x0.25", 2400),
    # juveniles (their own proportions: bigger head, button rattle, stub horns); the adult photos stand in
    ("rattlesnake-neonate", "rattlesnake-baby", "rattlesnake-northernpacific-baby", 0.29, HAREBABY,
     ["rattlesnake-northernpacific-coiled.jpg"], "0.6x0.3", 2000),
    ("fencelizard-hatchling", "fencelizard-baby", "fencelizard-female-baby", 0.372, GRUB, ["fencelizard-female.jpg"], "0.5x0.25", 2400),
    ("hornedlizard-coast-hatchling", "hornedlizard-coast-baby", "hornedlizard-coast-baby", 0.264, GRUB, ["hornedlizard-coast.jpg"],
     "0.5x0.25", 2400),
]
ANIMS = {"rattlesnake": ["idle:0", "rattle:0", "attack:4", "walk:0", "walk:20", "sleep:0", "die:19"],
         "fencelizard": ["idle:0", "walk:5", "pushup:6", "bask:0", "die:15"],
         "hornedlizard-coast": ["idle:0", "walk:5", "bask:0", "die:15"]}


def render(shape, tex, size, win, out, views, anim, ppb, fit=False):
    cmd = [PY, ER, "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win, "--views", views, "--ppb", str(ppb),
           "--out", str(out)]
    if fit:
        cmd.append("--fit")
    if anim:
        code, fr = anim.split(":")
        cmd += ["--anim", code, "--frame", fr]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, r.stderr.strip().splitlines()[-1:] or r.stdout)


def crop_subject(im, pad=16):
    """The render cropped to what differs from its background (the corner pixel), below the label line."""
    from PIL import Image
    im = im.convert("RGB")
    bg = im.getpixel((im.width - 1, im.height - 1))
    diff = Image.merge("RGB", [c.point(lambda v, b=b: 255 if abs(v - b) > 6 else 0) for c, b in zip(im.split(), bg)]).convert("L")
    box = diff.crop((0, 40, im.width, im.height)).getbbox()
    if not box:
        return im
    return im.crop((max(0, box[0] - pad), max(40, box[1] + 40 - pad), min(im.width, box[2] + pad), min(im.height, box[3] + 40 + pad)))


def fill(src, out, size=(1200, 900)):
    """The subject cropped and scaled (nearest) to fill a size-shaped panel, centred on the render's grey."""
    from PIL import Image
    im = crop_subject(Image.open(src))
    k = min(size[0] / im.width, size[1] / im.height)
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.NEAREST)
    o = Image.new("RGB", size, im.getpixel((0, 0)))
    o.paste(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2))
    o.save(out)
    return out


def pair(ours, vanilla, out, label):
    """Ours and the vanilla yardstick rendered at the same px/block, cropped and set side by side on one ground line, scaled
    together (the scale between them is kept)."""
    from PIL import Image, ImageDraw
    a, b = crop_subject(Image.open(ours)), crop_subject(Image.open(vanilla))
    gap = 40
    W, H = a.width + gap + b.width, max(a.height, b.height)
    o = Image.new("RGB", (W, H + 30), a.getpixel((0, 0)))
    o.paste(a, (0, 30 + H - a.height))
    o.paste(b, (a.width + gap, 30 + H - b.height))
    ImageDraw.Draw(o).text((6, 6), label, fill=(255, 232, 140))
    k = min(1.0, 1600 / o.width) if o.width > 1600 else max(1.0, 900 / max(o.width, 1))
    o = o.resize((int(o.width * k), int(o.height * k)), Image.NEAREST)
    o.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--sub", default="offline")
    ap.add_argument("--only")
    ap.add_argument("--art", help="render shapes and skins from this folder (make_squamates.py --art-to), not the tree")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "squamates" / f"r{a.round}" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    art = Path(a.art) if a.art else None

    def S(shape):
        return str(art / "shapes" / f"{shape}.json") if art else O + shape

    def T(skin):
        return str(art / "textures" / f"{skin}.png") if art else O + skin

    spec = {"family": f"squamates/r{a.round}/{a.sub}", "round": None, "panel": 700,
            "labels": ["ours, three-quarter (fitted)", "ours | vanilla yardstick, same px/block", "photo", "ours, top (fitted)",
                       "ours walking, from above (fitted)", "photo"],
            "assets": []}
    contact = []
    for name, shape, skin, size, van, photos, win, ppb in ASSETS:
        if only and name not in only:
            continue
        w, h = (float(v) for v in win.split("x"))
        fw = f"{w * 0.6:.3f}x{w * 0.45:.3f}"          # a 4:3 window for the fitted renders
        three = rd / f"{name}-three.png"
        render(S(shape), T(skin), size, fw, three, "three", "idle:0", 1200, fit=True)
        top = rd / f"{name}-top.png"
        render(S(shape), T(skin), size, fw, top, "top", "idle:0", 1200, fit=True)
        walk = rd / f"{name}-walk.png"
        render(S(shape), T(skin), size, f"{w * 0.8:.3f}x{w * 0.4:.3f}", walk, "top", "walk:5", 1200, fit=True)   # from above: the undulation
        o_same = rd / f"{name}-same.png"
        render(S(shape), T(skin), size, win, o_same, "three", "idle:0", ppb)
        v_same = rd / f"{name}-vs-{van[3].replace(' ', '')}.png"
        render(van[0], van[1], van[2], win, v_same, "three", None, ppb)
        pr = pair(o_same, v_same, rd / f"{name}-pair.png", f"ours (left) | vanilla {van[3]} (right), {ppb} px/block")
        f3 = fill(three, rd / f"{name}-three-fill.png")
        contact.append((f3, name))
        spec["assets"].append({"name": name, "ours": str(f3), "vanilla": str(pr), "photo": PHOTO + photos[0],
                               "extra": [str(fill(top, rd / f"{name}-top-fill.png")), str(fill(walk, rd / f"{name}-walk-fill.png", (1200, 500)))]
                               + [PHOTO + p for p in photos[1:]],
                               "note": f"size {size}; yardstick: vanilla {van[3]} at the same {ppb} px/block"})
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp), "--no-grid"], check=False)
    # the contact: one animal per panel, filling it (the coordinator could not read round 1's)
    if contact:
        subprocess.run([PY, str(HERE.parent / "sheet.py"), "grid", *[str(c[0]) for c in contact], "--cols", "4", "--panel", "560",
                        "--labels", ",".join(c[1] for c in contact), "--title", f"squamates r{a.round} {a.sub}",
                        "--out", str(base / "_contact.png")], check=False)
    # animation strips (one skin per rig), each frame fitted to its window (scales differ between frames)
    for rig, skin, size, win, ppb in (("rattlesnake", "rattlesnake-northernpacific", 0.95, "1.1x0.5", 700),
                                      ("fencelizard", "fencelizard-male", 0.93, "0.36x0.16", 2600),
                                      ("hornedlizard-coast", "hornedlizard-coast", 0.88, "0.24x0.12", 3600)):
        if only and not any(o.startswith(rig.split("-")[0]) for o in only):
            continue
        outs = []
        for an in ANIMS[rig]:
            p = rd / f"anim-{rig}-{an.replace(':', '')}.png"
            render(S(rig), T(skin), size, win, p, "top,side,three", an, ppb, fit=True)
            outs.append(str(p))
        strip(outs, base / f"anims-{rig}.png")


def strip(paths, out, width=1800):
    """The renders one above the other, each cropped to its subject (plus its label line) and scaled to `width`."""
    from PIL import Image, ImageDraw
    rows = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        bg = im.getpixel((im.width - 1, im.height - 1))
        diff = Image.eval(Image.merge("RGB", [c.point(lambda v, b=b: 255 if abs(v - b) > 6 else 0)
                                              for c, b in zip(im.split(), bg)]), lambda v: v).convert("L")
        box = diff.crop((0, 30, im.width, im.height)).getbbox()
        if box:
            im = im.crop((0, max(0, box[1] + 30 - 20), im.width, min(im.height, box[3] + 30 + 20)))
        k = width / im.width
        im = im.resize((width, max(1, int(im.height * k))), Image.NEAREST)
        lab = Image.new("RGB", (width, 26), (30, 31, 36))
        ImageDraw.Draw(lab).text((6, 6), Path(p).stem, fill=(255, 232, 140))
        rows += [lab, im]
    o = Image.new("RGB", (width, sum(r.height for r in rows)), (30, 31, 36))
    y = 0
    for r in rows:
        o.paste(r, (0, y))
        y += r.height
    o.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
