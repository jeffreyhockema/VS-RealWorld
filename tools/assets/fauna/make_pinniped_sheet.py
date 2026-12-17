"""Graphics-push sheets for the pinnipeds, round 2 (docs/reviews/graphics/pinnipeds-r2.md): every form of ours beside the vanilla
brown bear at the same pixels per block and light, plus real photos (reference/photos/graphics/pinnipeds/photos/, untracked).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped_sheet.py --sub before [--only harborseal-male] [--anim idle]

Writes renders to reference/photos/graphics/pinnipeds/r2/<sub>/render/ and one triptych per form (plus a contact grid) beside
them. Renders go through tools/assets/entityrender.py (the game's 90/270 face uv turn is the other way in game: confirm in game).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PY = sys.executable
OURS = "realworldassets:entity/pinniped/"
G = "game:entity/animal/mammal/"
BEAR = (G + "bear/brown-adult", G + "bear/brown-adult1", 1.05)
PHOTO = "reference/photos/graphics/pinnipeds/photos/"

# skin: (shape, size from the entity, [photos: a side view first, then a front / sitting one])
PIN = {
    "harborseal-male": ("seal", 0.895, ["harborseal-adult-side-1.jpg", "harborseal-adult-34front-1.jpg"]),
    "harborseal-female": ("seal", 0.783, ["harborseal-cow-side-1.jpg", "harborseal-adult-front-1.jpg"]),
    "harborseal-pup": ("sealpup", 0.476, ["harborseal-pup-side-2.jpg"]),
    "californiasealion-male": ("sealionmale", 1.1, ["californiasealion-bull-sitting-1.jpg", "californiasealion-bull-34front-1.jpg"]),
    "californiasealion-female": ("sealion", 0.85, ["californiasealion-cow-sitting-1.jpg", "californiasealion-cow-side-1.jpg"]),
    "californiasealion-pup": ("sealionpup", 0.4, ["californiasealion-pup-sitting-1.jpg", "californiasealion-pup-front-1.jpg"]),
    "stellersealion-male": ("sealionstellermale", 1.5, ["stellersealion-bull-sitting-1.jpg", "stellersealion-bull-34front-1.jpg"]),
    "stellersealion-female": ("sealion", 1.2, ["stellersealion-cow-34front-1.jpg", "stellersealion-cow-sitting-1.jpg"]),
    "stellersealion-pup": ("sealionpup", 0.5, ["stellersealion-cow-34front-2.jpg"]),
    "elephantseal-male": ("sealmale", 2.238, ["elephantseal-bull-side-1.jpg", "elephantseal-bull-34front-1.jpg"]),
    "elephantseal-female": ("seal", 1.566, ["elephantseal-cow-side-1.jpg", "elephantseal-adult-side-3.jpg"]),
    "elephantseal-pup": ("sealweaner", 0.699, ["elephantseal-cow-side-1.jpg", "elephantseal-pup-top-1.jpg"]),
}


def render(shape, tex, size, win, out, views, anim, ppb):
    cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win,
           "--views", views, "--ppb", str(ppb), "--out", str(out)]
    if anim:
        cmd += ["--anim", anim, "--frame", "0"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, tex, (r.stderr.strip().splitlines() or [r.stdout])[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sub", default="before")
    ap.add_argument("--only")
    ap.add_argument("--anim", default="idle")
    ap.add_argument("--views", default="side,three,front")
    ap.add_argument("--ppb", type=int, default=160)
    ap.add_argument("--from", dest="src", help="a scratch build (shapes/, textures/ from make_pinniped.build with its dirs redirected)")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "pinnipeds" / "r2" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    sheets = []
    for name, (shape, size, photos) in PIN.items():
        if only and name not in only:
            continue
        win = "5.6x2.6" if size > 1.4 else "3.4x1.6" if size > 0.7 else "2.0x1.0"
        views = a.views.split(",")
        ours = []
        for v in views:   # one panel per view, so each is big enough to judge
            ours.append(rd / f"{name}-ours-{v}.png")
            if a.src:
                render(str(Path(a.src) / "shapes" / f"{shape}.json"), str(Path(a.src) / "textures" / f"{name}.png"), size, win, ours[-1], v,
                       a.anim, a.ppb)
            else:
                render(OURS + shape, OURS + name, size, win, ours[-1], v, a.anim, a.ppb)
        vp = rd / f"bear-{win}.png"
        if not vp.exists():
            render(*BEAR[:2], BEAR[2], win, vp, "side", None, a.ppb)
        out = base / f"{name}.png"
        labels = [f"ours {v} ({a.anim})" for v in views] + ["vanilla brown bear (same px per block)"] + [f"photo {p}" for p in photos]
        subprocess.run([PY, str(HERE.parent / "sheet.py"), "tri", *map(str, ours), str(vp), *[str(REPO / PHOTO / p) for p in photos],
                        "--title", f"{name} ({shape}, size {size})", "--labels", ",".join(labels), "--panel", "420", "--out", str(out)],
                       check=False, capture_output=True)
        sheets.append(str(out))
    from PIL import Image   # the contact sheet: the triptychs stacked, each scaled to one width (sheet.py grid cells are square)
    ims = [Image.open(p).convert("RGB") for p in sheets if Path(p).exists()]
    if ims:
        w = 2400
        ims = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in ims]
        out = Image.new("RGB", (w, sum(i.height for i in ims)))
        y = 0
        for i in ims:
            out.paste(i, (0, y))
            y += i.height
        out.save(base / "_contact.jpg", quality=88)
    print("wrote", base)

if __name__ == "__main__":
    main()
