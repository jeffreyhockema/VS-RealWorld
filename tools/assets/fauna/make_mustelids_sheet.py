"""Graphics-push sheets for the mustelids (docs/reviews/graphics/WORKFLOW.md, mustelids-r1.md): each animal at its real size beside
the nearest vanilla animals at the same pixels per block, window and light, a real photo (reference/photos/graphics/mustelids/photos/,
untracked), and a close-up of ours (fitted to the panel) to judge the paint.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_mustelids_sheet.py [--round 1] [--sub a] [--anim idle] [--only fisher]

Writes renders to reference/photos/graphics/mustelids/r<N>/<sub>/render/ and the sheets (one per animal plus a contact grid).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_mustelids as M  # noqa: E402
import make_mustelids_shape as SH  # noqa: E402

REPO = HERE.parents[2]
PY = sys.executable
R = "realworldassets:entity/animal/mustelid/"
G = "game:entity/animal/mammal/"
PHOTO = "reference/photos/graphics/mustelids/photos/"
FOX = (G + "fox/fox-male", G + "fox/red-male", 1.0)
FOXKIT = (G + "fox/fox-baby", G + "fox/red-baby", 1.0)
RACCOON = (G + "raccoon/common-male", G + "raccoon/common-male1", 1.0)
RACCOONKIT = (G + "raccoon/common-baby", G + "raccoon/common-baby1", 1.0)
WOLF = (G + "wolf/eurasian-adult", G + "wolf/eurasian-adult8", 1.05)

# name, shape, skin, size, vanilla, photo, window (blocks)
ASSETS = [
    ("fisher-male", "fisher-adult", "fisher-adult", 1.0, [FOX, RACCOON], "fisher.jpg", "1.4x0.7"),
    ("fisher-female", "fisher-adult", "fisher-adult", M.SIZE["fisher"]["female"], [FOX], "fisher2.jpg", "1.4x0.7"),
    ("fisher-kit", "fisher-baby", "fisher-baby", M.SIZE["fisher"]["baby"], [FOXKIT], "fisher.jpg", "1.4x0.7"),
    ("marten-male", "marten-adult", "marten-adult", 1.0, [FOX, RACCOON], "marten.jpg", "1.4x0.7"),
    ("marten-kit", "marten-baby", "marten-baby", M.SIZE["marten"]["baby"], [FOXKIT], "marten2.jpg", "1.4x0.7"),
    ("wolverine-male", "wolverine-adult", "wolverine-adult", 1.0, [RACCOON, WOLF], "wolverine.jpg", "2.4x1.3"),
    ("wolverine-kit", "wolverine-baby", "wolverine-baby", M.SIZE["wolverine"]["baby"], [RACCOONKIT], "wolverine2.jpg", "1.6x0.9"),
]


def render(shape, tex, size, win, out, views, anim, ppb=None, fit=False):
    cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win,
           "--views", views, "--out", str(out)]
    cmd += ["--fit"] if fit else ["--ppb", str(ppb)]
    if anim:
        cmd += ["--anim", anim, "--frame", "0"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, tex, (r.stderr.strip().splitlines() or [r.stdout])[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--sub", default="a")
    ap.add_argument("--only")
    ap.add_argument("--anim")
    ap.add_argument("--views", default="side,three")
    ap.add_argument("--ppb", type=int, default=420)
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "mustelids" / f"r{a.round}" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    spec = {"family": f"mustelids/r{a.round}/{a.sub}", "round": None, "panel": 520,
            "labels": ["ours (real size)", "vanilla (same px/block)", "reference photo", "ours, close"], "assets": []}
    for name, shape, skin, size, vans, photo, win in ASSETS:
        if a.only and not any(o in name for o in a.only.split(",")):
            continue
        ours = rd / f"{name}-ours.png"
        close = rd / f"{name}-close.png"
        render(R + shape, R + skin, size, win, ours, a.views, a.anim, a.ppb)
        w, h = (float(v) for v in win.split("x"))
        k = 0.62 if "marten" in name or "kit" in name else 0.85
        render(R + shape, R + skin, size, f"{round(w * k * size, 2)}x{round(h * k * size, 2)}", close, a.views, a.anim, ppb=int(a.ppb / (k * size)))
        vs = []
        for vshape, vskin, vsize in vans:
            vp = rd / f"{name}-vs-{Path(vskin).name}.png"
            render(vshape, vskin, vsize, win, vp, a.views, None, a.ppb)
            vs.append(str(vp))
        sp = name.split("-")[0]
        L = SH.length_m(SH.build(sp, "baby" if name.endswith("kit") else "adult"))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTO + photo,
                               "extra": [str(close)], "note": f"size {size}: nose to tail tip {round(size * 100 * L)} cm"})
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp)], check=False)


if __name__ == "__main__":
    main()
