"""Graphics-push sheets for the whales (docs/reviews/graphics/WORKFLOW.md): each whale beside vanilla's largest comparable
creatures (brown bear, Atlantic sturgeon) at the same pixels per block, light and camera, plus a real photo
(reference/photos/graphics/whales/photos/, untracked), as sheet.py triptychs. Extra rows show the moments (blow, dive, breach,
spyhop, flipper slap) frozen at their peak.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales_sheet.py [--round 1] [--only orca-male]

Writes renders to reference/photos/graphics/whales/r<N>/render/ and the sheets beside them.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PY = sys.executable
OURS = "realworldassets:entity/animal/whale/"
G = "game:entity/animal/"
PHOTO = "reference/photos/graphics/whales/photos/"
BEAR = (G + "mammal/bear/brown-adult", G + "mammal/bear/brown-adult1", 1.05)
STURGEON = (G + "fish/saltwater/sturgeon-adult", G + "fish/saltwater/sturgeon-atlantic-adult1", 1.0)

# name, our model, [vanilla], photo, window "WxH" blocks, anim, frame, views, px a block
ASSETS = [
    ("graywhale-adult", "graywhale-adult", [BEAR, STURGEON], "graywhale.jpg", "15x5.5", None, 0, "side,three", 48),
    ("graywhale-calf", "graywhale-calf", [BEAR, STURGEON], "graywhale-sea.jpg", "5.6x2.2", None, 0, "side,three", 110),
    ("humpback-adult", "humpback-adult", [BEAR, STURGEON], "humpback.jpg", "16x6", None, 0, "side,three", 46),
    ("humpback-calf", "humpback-calf", [BEAR, STURGEON], "humpback.jpg", "5.6x2.2", None, 0, "side,three", 110),
    ("orca-male", "orca-male", [BEAR, STURGEON], "orca-male.jpg", "8.5x4.2", None, 0, "side,three", 80),
    ("orca-female", "orca-female", [BEAR, STURGEON], "orca-female.jpg", "7.2x3.2", None, 0, "side,three", 90),
    ("orca-calf", "orca-calf", [BEAR, STURGEON], "orca-pod.jpg", "3.2x1.6", None, 0, "side,three", 160),
    ("graywhale-blow", "graywhale-adult", [], "graywhale-blow.jpg", "15x8", "blow", 30, "side,front", 40),
    ("graywhale-spyhop", "graywhale-adult", [], "graywhale.jpg", "12x12", "spyhop", 55, "side", 40),
    ("humpback-dive", "humpback-adult", [], "humpback-flukes.jpg", "16x8", "dive", 60, "side,three", 40),
    ("humpback-breach", "humpback-adult", [], "humpback-lunge.jpg", "16x16", "breach", 36, "side", 36),
    ("humpback-pecslap", "humpback-adult", [], "humpback.jpg", "16x8", "pecslap", 30, "front,three", 40),
    ("orca-breach", "orca-male", [], "orca-pod.jpg", "9x10", "breach", 36, "side", 60),
    ("orca-blow", "orca-male", [], "orca-pod.jpg", "9x5", "blow", 30, "side", 70),
    ("humpback-top", "humpback-adult", [], "humpback.jpg", "16x9", None, 0, "top", 40),
    ("orca-attack", "orca-female", [], "orca-pod.jpg", "8x5", "attack", 12, "side,three", 70),
]


def render(shape, tex, size, win, out, views, anim, frame, ppb):
    cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win,
           "--views", views, "--ppb", str(ppb), "--out", str(out)]
    if anim:
        cmd += ["--anim", anim, "--frame", str(frame)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, tex, (r.stderr.strip().splitlines() or [r.stdout])[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--only")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "whales" / f"r{a.round}"
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    spec = {"family": "whales", "round": a.round, "panel": 560,
            "labels": ["ours", "vanilla brown bear, Atlantic sturgeon (same px/block)", "reference photo"], "assets": []}
    for name, model, vans, photo, win, anim, frame, views, ppb in ASSETS:
        if only and name not in only:
            continue
        ours = rd / f"{name}-ours.png"
        render(OURS + model, OURS + model, 1.0, win, ours, views, anim, frame, ppb)
        vs = []
        for vshape, vskin, vsize in vans:
            vp = rd / f"{name}-vs-{Path(vshape).name}.png"
            render(vshape, vskin, vsize, win, vp, views, None, 0, ppb)
            vs.append(str(vp))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTO + photo})
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp)], check=False)


if __name__ == "__main__":
    main()
