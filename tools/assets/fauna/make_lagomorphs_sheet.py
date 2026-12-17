"""Graphics-push sheets for the lagomorphs (docs/reviews/graphics/WORKFLOW.md, lagomorphs-r1.md): each animal at its real size
beside vanilla's hare at the same pixels per block, window and light, a real photo (reference/photos/graphics/lagomorphs/photos/,
untracked), and a close-up of ours (fitted to the panel) to judge the paint.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_lagomorphs_sheet.py [--round 1] [--sub a] [--anim idle] [--only brush]

Writes renders to reference/photos/graphics/lagomorphs/r<N>/<sub>/render/ and the sheets (one per animal plus a contact grid).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_lagomorphs as L  # noqa: E402

REPO = HERE.parents[2]
PY = sys.executable
R = "realworldassets:entity/animal/lagomorph/"
G = "game:entity/animal/mammal/hare/"
PHOTO = "reference/photos/graphics/lagomorphs/photos/"
HARE = (G + "european-male", G + "european-male1", 1.0)
JACK = (G + "european-male", G + "jackblack-male1", 1.0)
ARCTIC = (G + "european-male", G + "arctic-male1", 1.0)
HAREBABY = (G + "baby", G + "european-baby", 1.0)
PHOTOS = {"brush": "brushrabbit.jpg", "desert": "desertcottontail.jpg", "mountain": "mountaincottontail.jpg"}


def assets():
    out = []
    for k in L.KINDS:
        sz = L.size_of(k)
        photo = PHOTOS[k]
        out.append((f"cottontail-{k}", f"cottontail-{k}-adult", f"cottontail-{k}-adult", sz, [HARE], photo))
        out.append((f"cottontail-{k}-kit", f"cottontail-{k}-baby", f"cottontail-{k}-baby", sz, [HAREBABY], photo))
    sz = L.size_of("snowshoe")
    out.append(("snowshoehare-summer", "snowshoehare-adult", "snowshoehare-summer-adult", sz, [HARE, JACK], "snowshoehare-summer.jpg"))
    out.append(("snowshoehare-winter", "snowshoehare-adult", "snowshoehare-winter-adult", sz, [ARCTIC], "snowshoehare-winter.jpg"))
    out.append(("snowshoehare-leveret", "snowshoehare-baby", "snowshoehare-summer-baby", sz, [HAREBABY], "snowshoehare-summer.jpg"))
    return out


def render(shape, tex, size, win, out, views, anim, ppb=None, fit=False):
    if shape.startswith(R):  # ours as file paths, so LAGO_OUT (a scratch tree) renders too
        shape = str(L.SHAPE_DIR / (shape[len(R):] + ".json"))
        tex = str(L.TEX_DIR / (tex[len(R):] + ".png"))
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
    ap.add_argument("--ppb", type=int, default=600)
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "lagomorphs" / f"r{a.round}" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    spec = {"family": f"lagomorphs/r{a.round}/{a.sub}", "round": None, "panel": 520,
            "labels": ["ours (real size)", "vanilla hare (same px/block)", "reference photo", "ours, close"], "assets": []}
    win = "0.9x0.6"
    for name, shape, skin, size, vans, photo in assets():
        if a.only and not any(o in name for o in a.only.split(",")):
            continue
        kind = name.split("-")[1] if name.startswith("cottontail") else None
        ours = rd / f"{name}-ours.png"
        close = rd / f"{name}-close.png"
        render(R + shape, R + skin, size, win, ours, a.views, a.anim, a.ppb)
        render(R + shape, R + skin, size, "0.45x0.32", close, a.views, a.anim, ppb=1300)
        vs = []
        for vshape, vskin, vsize in vans:
            vp = rd / f"{name}-vs-{Path(vskin).name}.png"
            render(vshape, vskin, vsize, win, vp, a.views, None, a.ppb)
            vs.append(str(vp))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTO + photo if photo else None,
                               "extra": [str(close)], "note": f"size {size} (nose to tail {round(size * 100 * L.SH.length_m(L.SH.build(kind or 'snowshoe', 'baby' if name.endswith(('kit', 'leveret')) else 'adult'))) } cm)"})
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp)], check=False)


if __name__ == "__main__":
    main()
