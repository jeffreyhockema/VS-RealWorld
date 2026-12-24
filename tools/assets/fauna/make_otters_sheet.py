"""Offline sheets for the otters (docs/reviews/graphics/WORKFLOW.md, step 1; otters-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters_sheet.py sheet [--round 1] [--sub before]
        ours | nearest vanilla animal at the same pixels per block and light (raccoon, fox) | a real photo
        (reference/photos/graphics/otters/photos/, untracked), one triptych per form plus a contact grid, through sheet.py
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters_sheet.py poses [--out DIR]
        every form in its animations (rows) from the side, three-quarter and front (columns), for checking the rig offline

Renders go through tools/assets/entityrender.py (in process), which uses the game's element transforms.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import entityrender as er  # noqa: E402

REPO = HERE.parents[2]
PY = sys.executable
OURS = "realworldassets:entity/animal/otter/"
G = "game:entity/animal/mammal/"
PHOTO = "reference/photos/graphics/otters/photos/"
SCRATCH = Path(tempfile.gettempdir()) / "rw-preview" / "make_otters_sheet"

# the entity sizes (make_otters_entity.py SIZE) so the renders are at the animal's real size
sys.path.insert(0, str(HERE))
RACCOON = (G + "raccoon/common-male", G + "raccoon/common-male1", 1.0)
RACCOONBABY = (G + "raccoon/common-baby", G + "raccoon/common-baby1", 1.0)
FOX = (G + "fox/fox-male", G + "fox/red-male", 1.0)

FORMS = [  # name, shape, skin, entity size key, [vanilla], photo, window (blocks), anims to pose
    ("riverotter-adult", "riverotter-adult", "riverotter-adult", "riverotter-adult-male", [RACCOON, FOX], "riverotter.jpg", "1.7x0.8"),
    ("riverotter-pup", "riverotter-pup", "riverotter-pup", "riverotter-pup", [RACCOONBABY], "riverotter.jpg", "1.7x0.8"),
    ("seaotter-male", "seaotter-adult", "seaotter-male", "seaotter-adult-male", [RACCOON, FOX], "seaotter.jpg", "1.7x0.8"),
    ("seaotter-female", "seaotter-adult", "seaotter-female", "seaotter-adult-female", [RACCOON], "seaotter.jpg", "1.7x0.8"),
    ("seaotter-pup", "seaotter-pup", "seaotter-pup", "seaotter-pup", [RACCOONBABY], "seaotter-pup.jpg", "1.7x0.8"),
]


def sizes():
    import make_otters_entity as oe
    return oe.SIZE


def resolve(ref, sub, ext):
    return er.resolve(ref, sub, ext)


def panel(shape, tex, views, anim=None, frame=0, ppb=200, win=(1.7, 0.8), scale=1.0, fit=False):
    sp, tp = resolve(shape, "shapes", ".json"), resolve(tex, "textures", ".png")
    return er.build(sp, tp, views, anim, frame, ppb, win, scale, False, "grey", fit)


def label(im, text):
    d = ImageDraw.Draw(im)
    d.text((6, 4), text, fill=(255, 255, 255, 255))
    return im


POSES = {
    "riverotter-adult": [(None, 0), ("idle", 0), ("walk", 0), ("walk", 8), ("walk", 16), ("run", 5), ("swim", 0), ("swim", 8),
                         ("swimidle", 0), ("stand", 0), ("rest", 0), ("sleep", 0), ("sniff", 20), ("attack", 8), ("die", 29)],
    "seaotter-adult": [(None, 0), ("idle", 0), ("walk", 0), ("walk", 8), ("run", 5), ("swim", 0), ("swim", 8), ("floatback", 0),
                       ("floatback", 72), ("swimback", 9), ("stand", 0), ("rest", 0), ("sleep", 0), ("die", 29)],
}


def poses(out, only=None, views=("side", "three", "front")):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, shape, skin, _, _, _, win in FORMS:
        if only and name not in only:
            continue
        key = shape if shape in POSES else shape.replace("-pup", "-adult")
        rows = []
        for anim, fr in POSES[key]:
            if anim == "swimidle" and shape.startswith("sea"):
                continue
            im = panel(OURS + shape, OURS + skin, list(views), anim, fr, ppb=260, win=(1.5, 0.75))
            rows.append(label(im, f"{anim or 'rest pose'} {fr}"))
        W = max(r.width for r in rows)
        sheet = Image.new("RGBA", (W, sum(r.height for r in rows)), (92, 96, 102, 255))
        y = 0
        for r in rows:
            sheet.alpha_composite(r, (0, y))
            y += r.height
        p = out / f"{name}-poses.png"
        sheet.save(p)
        print("wrote", p)


def render_cli(shape, tex, size, win, out, views, ppb, anim=None):
    cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win,
           "--views", views, "--ppb", str(ppb), "--out", str(out)]
    if anim:
        cmd += ["--anim", anim, "--frame", "0"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, tex, r.stderr.strip().splitlines()[-1:] or r.stdout)


def sheet(rnd, sub, ppb=320):
    SZ = sizes()
    base = REPO / "reference" / "photos" / "graphics" / "otters" / f"r{rnd}" / sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    spec = {"family": "otters", "round": rnd, "panel": 560, "labels": ["ours", "nearest vanilla (same px/block)", "reference photo"],
            "assets": []}
    for name, shape, skin, szkey, vans, photo, win in FORMS:
        ours = rd / f"{name}-ours.png"
        render_cli(OURS + shape, OURS + skin, SZ[szkey], win, ours, "side,three", ppb)
        vs = []
        for vshape, vskin, vsize in vans:
            vp = rd / f"{name}-vs-{Path(vshape).name}.png"
            render_cli(vshape, vskin, vsize, win, vp, "side,three", ppb)
            vs.append(str(vp))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTO + photo})
        # the signature pose afloat, beside the rest pose
        if shape.startswith("seaotter"):
            fp = rd / f"{name}-floatback.png"
            render_cli(OURS + shape, OURS + skin, SZ[szkey], win, fp, "side,three", ppb, anim="floatback")
            spec["assets"].append({"name": name + "-floatback", "ours": str(fp), "vanilla": vs[:1], "photo": PHOTO + "seaotter-floating.jpg"})
    if sub:
        spec["family"], spec["round"] = f"otters/r{rnd}/{sub}", None
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp)], check=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["sheet", "poses"])
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--sub", default="")
    ap.add_argument("--only")
    ap.add_argument("--out", default=str(SCRATCH))
    a = ap.parse_args()
    if a.what == "poses":
        poses(a.out, a.only.split(",") if a.only else None)
    else:
        sheet(a.round, a.sub)


if __name__ == "__main__":
    main()
