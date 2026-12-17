"""Graphics-push sheets for the mammals family (docs/reviews/graphics/WORKFLOW.md): every mammal of ours beside the nearest vanilla
animal at the same pixels per block, light and camera, plus a real reference photo (reference/photos/graphics/mammals/photos/,
untracked), as sheet.py triptychs.

    tools/.venv/Scripts/python.exe tools/assets/fauna/mammals_sheet.py [--round 1] [--only cougar,horse-bay] [--anim idle]

Writes renders to reference/photos/graphics/mammals/r<N>/render/ and the sheets (one per asset plus a contact grid) beside them.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import entityrender as er  # noqa: E402

REPO = HERE.parents[2]
PY = sys.executable
OURS = "realworldassets:entity/"
G = "game:entity/animal/mammal/"
PHOTO = "reference/photos/graphics/mammals/photos/"

# name, our shape, our skin, our size, [(vanilla shape, vanilla skin, size)], photo, window (blocks), anim
WOLF = (G + "wolf/eurasian-adult", G + "wolf/eurasian-adult8", 1.05)
WOLFPUP = (G + "wolf/eurasian-baby", G + "wolf/eurasian-baby2", 1.0)
FOX = (G + "fox/fox-male", G + "fox/red-male", 1.0)
FOXPUP = (G + "fox/fox-baby", G + "fox/red-baby", 1.0)
HARE = (G + "hare/european-male", G + "hare/european-male1", 1.0)
HAREBABY = (G + "hare/baby", G + "hare/european-baby", 1.0)
ELK = (G + "hooved/deer/elk/female", G + "hooved/deer/elk-adult", 1.0)
ELKBABY = (G + "hooved/deer/elk/baby", G + "hooved/deer/elk-baby", 1.0)
BEAR = (G + "bear/brown-adult", G + "bear/brown-adult1", 1.05)
RACCOON = (G + "raccoon/common-male", G + "raccoon/common-male1", 1.0)

ASSETS = [
    ("cougar-male", "animal/cougar/adult", "animal/cougar/adult", 1.0, [WOLF], "cougar.jpg", "3.2x1.4"),
    ("cougar-kitten", "animal/cougar/baby", "animal/cougar/baby", 0.85, [WOLFPUP], "cougar.jpg", "3.2x1.4"),
    ("coyote-male", "animal/coyote/adult", "animal/coyote/adult1", 0.74, [WOLF, FOX], "coyote.jpg", "2.0x1.1"),
    ("coyote-pup", "animal/coyote/baby", "animal/coyote/baby", 0.8, [FOXPUP], "coyote.jpg", "2.0x1.1"),
    ("marmot-hoary", "animal/rodent/marmot-adult", "animal/rodent/marmot-hoary-adult", 1.25, [HARE, RACCOON], "hoarymarmot.jpg", "1.8x0.9"),
    ("marmot-pup", "animal/rodent/marmot-baby", "animal/rodent/marmot-hoary-baby", 1.25, [HAREBABY], "hoarymarmot.jpg", "1.8x0.9"),
    ("pika", "animal/rodent/pika-adult", "animal/rodent/pika-american-adult", 0.42, [HARE], "pika.jpg", "1.0x0.6"),
    ("pika-baby", "animal/rodent/pika-baby", "animal/rodent/pika-american-baby", 0.42, [HAREBABY], "pika.jpg", "1.0x0.6"),
]
for c in ("bay", "black", "chestnut", "dun", "grey", "palomino"):
    ASSETS.append((f"horse-{c}", "equid/horse/adult", f"equid/horse/{c}-adult", 1.02, [ELK], "mustang.jpg", "3.2x2.2"))
    ASSETS.append((f"horse-{c}-foal", "equid/horse/baby", f"equid/horse/{c}-baby", 0.95, [ELKBABY], "mustang.jpg", "3.2x2.2"))
for c in ("grey", "brown"):
    ASSETS.append((f"burro-{c}", "equid/burro/adult", f"equid/burro/{c}-adult", 0.62, [ELK], "burro.jpg", "3.2x2.2"))
    ASSETS.append((f"burro-{c}-foal", "equid/burro/baby", f"equid/burro/{c}-baby", 0.6, [ELKBABY], "burro.jpg", "3.2x2.2"))
PIN = {  # skin: (shape, size, photo)
    "harborseal-male": ("seal", 0.895, "harborseal.jpg"), "harborseal-female": ("seal", 0.783, "harborseal.jpg"),
    "harborseal-pup": ("seal", 0.476, "harborseal.jpg"),
    "californiasealion-male": ("sealionmale", 1.1, "californiasealion-male.jpg"),
    "californiasealion-female": ("sealion", 0.85, "californiasealion-female.jpg"),
    "californiasealion-pup": ("sealion", 0.4, "californiasealion-female.jpg"),
    "stellersealion-male": ("sealionstellermale", 1.5, "stellersealion-male.jpg"),
    "stellersealion-female": ("sealion", 1.2, "stellersealion-male.jpg"),
    "stellersealion-pup": ("sealion", 0.5, "stellersealion-male.jpg"),
    "elephantseal-male": ("sealmale", 2.238, "elephantseal-male.jpg"),
    "elephantseal-female": ("seal", 1.566, "elephantseal-female.jpg"),
    "elephantseal-pup": ("seal", 0.699, "elephantseal-female.jpg"),
}
for skin, (shape, size, photo) in PIN.items():
    ASSETS.append((skin, f"pinniped/{shape}", f"pinniped/{skin}", size, [BEAR, WOLF], photo, "5.0x2.4" if size > 1.4 else "3.0x1.4"))


def render(shape, tex, size, win, out, views, anim, ppb):
    cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win,
           "--views", views, "--ppb", str(ppb), "--out", str(out)]
    if anim:
        cmd += ["--anim", anim, "--frame", "0"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, tex, r.stderr.strip().splitlines()[-1:] or r.stdout)
        if anim:  # vanilla shapes lack our animation codes: retry in the rest pose
            return render(shape, tex, size, win, out, views, None, ppb)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--only")
    ap.add_argument("--anim")
    ap.add_argument("--views", default="side,three")
    ap.add_argument("--ppb", type=int, default=200)
    ap.add_argument("--no-vanilla", action="store_true", help="reuse the vanilla renders already on disk")
    ap.add_argument("--sub", default="", help="subfolder of r<N>/ (before, after, ...)")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "mammals" / f"r{a.round}" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    spec = {"family": "mammals", "round": a.round, "panel": 560, "labels": ["ours", "nearest vanilla (same px/block)", "reference photo"],
            "assets": []}
    for name, shape, skin, size, vans, photo, win in ASSETS:
        if only and name not in only:
            continue
        ours = rd / f"{name}-ours.png"
        render(OURS + shape, OURS + skin, size, win, ours, a.views, a.anim, a.ppb)
        vs = []
        for vshape, vskin, vsize in vans:
            vp = rd / f"{name}-vs-{Path(vshape).name}.png"
            if not (a.no_vanilla and vp.exists()):
                render(vshape, vskin, vsize, win, vp, a.views, None, a.ppb)
            vs.append(str(vp))
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": vs, "photo": PHOTO + photo})
    if a.sub:  # sheet.py writes to graphics/<family>/[r<N>]: put the subfolder into the family
        spec["family"], spec["round"] = f"mammals/r{a.round}/{a.sub}", None
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp)], check=False)


if __name__ == "__main__":
    main()
