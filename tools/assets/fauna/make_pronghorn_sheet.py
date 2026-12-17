"""Offline review sheets for the pronghorn (docs/reviews/graphics/pronghorn-r<N>.md): ours | vanilla's Thomson's gazelle and
white-tailed deer at the same pixels per block, light and camera | a real photo (reference/photos/graphics/pronghorn/photos/,
untracked, sources.txt there), as sheet.py triptychs; plus an animation strip (walk, run with the rump flare, eat, sit) and a
head close-up. Renders through tools/assets/entityrender.py.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pronghorn_sheet.py [--round 1] [--sub b1]

Writes reference/photos/graphics/pronghorn/r<N>[/<sub>]/ (render/, one sheet per form, _contact, anims.png, heads.png).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PY = sys.executable
ER = str(HERE.parent / "entityrender.py")
OURS = "realworldassets:entity/animal/pronghorn/"
G = "game:entity/animal/mammal/hooved/"
PHOTO = "reference/photos/graphics/pronghorn/photos/"
SIZE = {"adult-male": 0.88, "adult-female": 0.82, "baby": 0.75}   # = the entity's client.size
GAZ = {"male": (G + "gazelle/thomson/thomson-male", G + "gazelle/thomson-male", 1.0),
       "female": (G + "gazelle/thomson/thomson-female", G + "gazelle/thomson-female", 1.0),
       "baby": (G + "gazelle/thomson/thomson-baby", G + "gazelle/thomson-baby", 1.0)}
DEER = (G + "deer/whitetail/adult", G + "deer/whitetail-adult", 1.0)
DEERBABY = (G + "deer/whitetail/baby", G + "deer/whitetail-baby", 1.0)
FORMS = [("pronghorn-buck", "adult-male", [GAZ["male"], DEER], "pronghorn-male.jpg", "2.4x2.0"),
         ("pronghorn-doe", "adult-female", [GAZ["female"], DEER], "pronghorn-female-fawn.jpg", "2.4x2.0"),
         ("pronghorn-fawn", "baby", [GAZ["baby"], DEERBABY], "pronghorn-fawn.jpg", "1.6x1.3")]


def panel(shape, tex, size, win, out, views):
    """Two rows (side + three-quarter, rear + front) in one near-square image, so the sheet's panels stay readable."""
    a, b = out.with_suffix(".a.png"), out.with_suffix(".b.png")
    render(shape, tex, size, win, a, "side,three")
    render(shape, tex, size, win, b, "rear,front")
    strip([a, b], out)
    a.unlink(); b.unlink()


def render(shape, tex, size, win, out, views, anim=None, frame=0, ppb=200):
    cmd = [PY, ER, "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win, "--views", views, "--ppb", str(ppb), "--out", str(out)]
    if anim:
        cmd += ["--anim", anim, "--frame", str(frame)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, r.stderr.strip().splitlines()[-1:])


def strip(paths, out):
    ims = [Image.open(p) for p in paths]
    W = max(i.width for i in ims)
    sheet = Image.new("RGBA", (W, sum(i.height for i in ims)), (92, 96, 102, 255))
    y = 0
    for i in ims:
        sheet.alpha_composite(i.convert("RGBA"), (0, y)); y += i.height
    sheet.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--sub", default="")
    ap.add_argument("--views", default="side,three,rear,front")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "pronghorn" / f"r{a.round}" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    spec = {"family": "pronghorn", "round": a.round, "panel": 640, "fit_height": True,
            "labels": ["ours", "vanilla (1 Thomson's gazelle, 2 white-tailed deer; same px/block)", "reference photo"], "assets": []}
    for name, form, vans, photo, win in FORMS:
        ours = rd / f"{name}-ours.png"
        panel(OURS + form, OURS + form, SIZE[form], win, ours, a.views)
        vs = []
        for vshape, vskin, vsize in vans:
            vp = rd / f"{name}-vs-{Path(vshape).name}.png"
            panel(vshape, vskin, vsize, win, vp, a.views)
            vs.append(str(vp))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTO + photo})
    if a.sub:
        spec["family"], spec["round"] = f"pronghorn/r{a.round}/{a.sub}", None
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp)], check=False)
    # animation strip: the buck in walk, run (rump flare out), eat, sit; vanilla gazelle's run below for the gait
    frames = [("walk", 8), ("run", 4), ("run", 18), ("eat", 20), ("sit", 15)]
    paths = []
    for an, fr in frames:
        p = rd / f"anim-buck-{an}-{fr}.png"
        render(OURS + "adult-male", OURS + "adult-male", SIZE["adult-male"], "2.4x2.0", p, "side,rear", an, fr)
        paths.append(p)
    p = rd / "anim-gazelle-run-4.png"
    render(GAZ["male"][0], GAZ["male"][1], 1.0, "2.4x2.0", p, "side,rear", "run", 4)
    paths.append(p)
    strip(paths, base / "anims.png")
    # head close-ups (buck, doe, fawn): three-quarter and front, high px/block; cropped to the top of the frame
    heads = []
    for form in ("adult-male", "adult-female", "baby"):
        p = rd / f"head-{form}.png"
        render(OURS + form, OURS + form, SIZE[form], "1.6x1.6" if form != "baby" else "1.1x1.1", p, "side,three,front", ppb=600)
        im = Image.open(p)
        im.crop((0, 0, im.width, int(im.height * 0.5))).save(p)
        heads.append(p)
    strip(heads, base / "heads.png")
    print("sheets in", base)


if __name__ == "__main__":
    main()
