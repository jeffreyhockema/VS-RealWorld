"""Offline review sheets for the turtles (docs/reviews/graphics/WORKFLOW.md, step 1): each form as ours at its real size beside the nearest
vanilla animals at the same pixels per block and light (hare, raccoon, a bass for the swimmer, the chick for the hatchlings), ours
close up (fit, every view), and a reference photo (reference/photos/graphics/turtles/photos/, untracked).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_turtles_sheet.py [--round 1] [--sub batch1] [--anim idle]

Writes reference/photos/graphics/turtles/r<N>/<sub>/ (renders in render/, one sheet per form and a contact grid; never git add).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_turtles_entity as te  # noqa: E402

REPO = HERE.parents[2]
PY = sys.executable
R = "realworldassets:entity/animal/reptile/"
G = "game:entity/animal/"
PHOTO = "reference/photos/graphics/turtles/photos/"
HARE = (G + "mammal/hare/european-male", G + "mammal/hare/european-male1", 1.0, "hare")
RACCOON = (G + "mammal/raccoon/common-male", G + "mammal/raccoon/common-male1", 1.0, "raccoon")
BASS = (G + "fish/freshwater/bass-adult", G + "fish/freshwater/bass-largemouth-adult", 1.0, "bass")
CHICK = (G + "bird/chicken/chicken-baby", G + "bird/chicken/babychick1", 1.0, "chick")

# name, kind, gender, vanilla yardsticks, photo, window (blocks) at the shared ppb, ppb
FORMS = [
    ("deserttortoise-male", "deserttortoise-adult", "male", [HARE, RACCOON], "deserttortoise.jpg", "0.95x0.42", 640),
    ("deserttortoise-female", "deserttortoise-adult", "female", [HARE], "deserttortoise3.jpg", "0.95x0.42", 640),
    ("deserttortoise-hatchling", "deserttortoise-baby", "male", [CHICK], "deserttortoise2.jpg", "0.36x0.16", 1700),
    ("pondturtle-male", "pondturtle-adult", "male", [HARE, BASS], "pondturtle5.jpg", "0.95x0.42", 640),
    ("pondturtle-female", "pondturtle-adult", "female", [BASS], "pondturtle6.jpg", "0.95x0.42", 640),
    ("pondturtle-hatchling", "pondturtle-baby", "male", [CHICK], "pondturtle3.jpg", "0.36x0.16", 1700),
]


def render(shape, tex, size, win, out, views, anim, ppb, fit=False):
    cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win,
           "--views", views, "--ppb", str(ppb), "--out", str(out)]
    if fit:
        cmd.append("--fit")
    if anim:
        cmd += ["--anim", anim, "--frame", "0"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, tex, (r.stderr.strip().splitlines() or [r.stdout])[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--sub", default="batch1")
    ap.add_argument("--anim")
    ap.add_argument("--only")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "turtles" / f"r{a.round}" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    spec = {"family": f"turtles/r{a.round}/{a.sub}", "round": None, "panel": 520,
            "labels": ["ours, real size (same px/block as vanilla)", "nearest vanilla", "reference photo", "ours close up (fit)"], "assets": []}
    for name, kind, g, vans, photo, win, ppb in FORMS:
        if only and name not in only:
            continue
        sp, age = kind.rsplit("-", 1)
        size = te.size_of(sp, age, g)
        ours = rd / f"{name}-ours.png"
        render(R + kind, R + kind, size, win, ours, "side,three", a.anim, ppb)
        close = rd / f"{name}-close.png"
        render(R + kind, R + kind, 1.0, "1.0x0.6", close, "three,front", a.anim, 400, fit=True)
        vs = []
        for vshape, vskin, vsize, vname in vans:
            vp = rd / f"{name}-vs-{vname}.png"
            render(vshape, vskin, vsize, win, vp, "side,three", None, ppb)
            vs.append(str(vp))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTO + photo, "extra": [str(close)],
                               "note": f"size {size} (carapace {round(size * te.shell_len(kind) / 16 * 100, 1)} cm), {kind}"})
    sp_ = base / "spec.json"
    sp_.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp_)], check=False)


if __name__ == "__main__":
    main()
