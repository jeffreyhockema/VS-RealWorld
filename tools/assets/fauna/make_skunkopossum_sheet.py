"""Offline sheets for the skunks and the opossum (docs/reviews/graphics/skunkopossum-r1.md): ours | vanilla raccoon at the same pixels
per block and light | a real photo (reference/photos/graphics/skunkopossum/photos/, untracked). Renders through entityrender.py,
triptychs through sheet.py, like mammals_sheet.py.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_skunkopossum_sheet.py [--round 1] [--sub before] [--anim idle]

Writes reference/photos/graphics/skunkopossum/r<N>/[<sub>/]: render/, one sheet per asset, _contact.png; plus anims.png (every
animation of ours in a side view grid), closeups.png (each of ours filling its panel: side, three-quarter, front).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_skunkopossum_shape as SH  # noqa: E402

REPO = HERE.parents[2]
PY = sys.executable
OURS = "realworldassets:entity/animal/"
G = "game:entity/animal/mammal/"
PHOTO = "reference/photos/graphics/skunkopossum/photos/"
RACCOON = (G + "raccoon/common-male", G + "raccoon/common-male1", 1.0)
RACCOONBABY = (G + "raccoon/common-baby", G + "raccoon/common-baby1", 0.9)
WIN = "1.15x0.5"

# name, our shape, our skin, size, vanilla, photo
ASSETS = [
    ("skunk-striped", "skunk/adult", "skunk/striped-adult1", SH.size("skunk"), RACCOON, "stripedskunk.jpg"),
    ("skunk-striped-broad", "skunk/adult", "skunk/striped-adult2", SH.size("skunk"), RACCOON, "stripedskunk2.jpg"),
    ("skunk-spotted", "skunk/spotted-adult", "skunk/spotted-adult", round(SH.size("skunk") * 0.66, 4), RACCOON, "spottedskunk2.jpg"),
    ("skunk-kit", "skunk/baby", "skunk/striped-baby", SH.size("skunk", True), RACCOONBABY, "stripedskunk3.jpg"),
    ("skunk-spotted-kit", "skunk/spotted-baby", "skunk/spotted-baby", round(SH.size("skunk", True) * 0.66, 4), RACCOONBABY, "spottedskunk.jpg"),
    ("opossum", "opossum/adult", "opossum/adult", SH.size("opossum"), RACCOON, "opossum3.jpg"),
    ("opossum-joey", "opossum/baby", "opossum/baby", SH.size("opossum", True), RACCOONBABY, "opossum2.jpg"),
]
ANIMS = {"skunk": ["idle", "walk", "warnwalk", "run", "spray", "handstand", "sit", "sleep", "eat", "death"],
         "opossum": ["idle", "walk", "run", "hiss", "playdead", "sit", "sleep", "eat", "death"]}


def render(shape, tex, size, out, views, anim=None, frame=0, ppb=300, win=WIN):
    cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", shape, "--tex", tex, "--scale", str(size), "--win", win,
           "--views", views, "--ppb", str(ppb), "--out", str(out)]
    if anim:
        cmd += ["--anim", anim, "--frame", str(frame)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAILED", shape, tex, anim, (r.stderr.strip().splitlines() or [r.stdout])[-1])


def anim_grid(base):
    from PIL import Image, ImageDraw
    rd = base / "render"
    tiles = []
    for kind, skin in (("skunk", "striped-adult1"), ("opossum", "adult")):
        sh = json.loads((REPO / "realworldassets/assets/realworldassets/shapes/entity/animal" / kind / "adult.json").read_text())
        q = {a["code"]: a["quantityframes"] for a in sh["animations"]}
        for code in ANIMS[kind]:
            f = q[code] * (0.95 if code in ("death", "playdead") else 0.4)
            if code == "spray":
                f = 32
            p = rd / f"anim-{kind}-{code}.png"
            render(OURS + kind + "/adult", OURS + kind + "/" + skin, SH.size(kind), p, "side,three", code, round(f, 1), ppb=300, win="1.1x0.75")
            tiles.append((f"{kind} {code} f{round(f)}", p))
    ims = [(t, Image.open(p)) for t, p in tiles if p.exists()]
    w, h = ims[0][1].size
    cols = 2
    out = Image.new("RGBA", (w * cols, h * ((len(ims) + cols - 1) // cols)), (92, 96, 102, 255))
    d = ImageDraw.Draw(out)
    for i, (t, im) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * h
        out.paste(im, (x, y))
        d.text((x + 8, y + h - 18), t, fill=(255, 232, 140))
    out.save(base / "anims.png")


def closeups(base):
    """Each of ours filling its panel (entityrender --fit): side, three-quarter, front; one image per asset plus a stack."""
    from PIL import Image
    rd = base / "render"
    ims = []
    for name, shape, skin, size, _, _ in ASSETS:
        p = rd / f"{name}-close.png"
        cmd = [PY, str(HERE.parent / "entityrender.py"), "--shape", OURS + shape, "--tex", OURS + skin, "--views", "side,three,front",
               "--fit", "--ppb", "300", "--win", "1.5x1.0", "--out", str(p)]
        subprocess.run(cmd, capture_output=True, text=True)
        if p.exists():
            ims.append(Image.open(p))
    out = Image.new("RGBA", (max(i.width for i in ims), sum(i.height for i in ims)), (92, 96, 102, 255))
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height
    out.save(base / "closeups.png")


# Side photos with landmarks (pixels in the photo as stored; flip: the animal faces right, so the photo is mirrored to face left
# as our renders do): the nose tip, the tail's root on the rump, and the ground line under the feet (None: crouched, the nose's
# height is matched instead). Measured by hand on the photos (methodology review 5: overlay the silhouette before painting).
OVERLAYS = [
    ("skunk-striped", "skunk/adult", "stripedskunk.jpg", True, (792, 485), (350, 380), 545),
    ("opossum", "opossum/adult", "opossum.jpg", False, (292, 348), (690, 388), None),
]


def overlay(base):
    """Flat-colour side silhouette of our shape (rest pose, every faced box projected on x-y) laid over a side photo, fitted by
    a similarity transform on the nose and the tail root, half transparent: the outline check before painting."""
    from PIL import Image, ImageDraw
    sys.path.insert(0, str(HERE))
    from make_coyote_cougar_lib import boxes
    out = []
    for name, shape, photo, flip, nose_p, root_p, ground in OVERLAYS:
        sh = json.loads((REPO / "realworldassets/assets/realworldassets/shapes/entity/animal" / (shape + ".json")).read_text())
        bx = [(n, pts) for n, pts, _, el in boxes(sh) if el.get("faces")]
        P = {n: pts for n, pts in bx}
        nose = min(P["nose"], key=lambda q: q[0])
        nose = (nose[0], sum(q[1] for q in P["nose"]) / 8)
        tail = sorted(P["tail"], key=lambda q: q[0])[:4]
        root = (sum(q[0] for q in tail) / 4, sum(q[1] for q in tail) / 4)
        im = Image.open(REPO / PHOTO / photo).convert("RGB")
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            nose_p, root_p = (im.width - nose_p[0], nose_p[1]), (im.width - root_p[0], root_p[1])
        # model (x, y up) -> photo (u, v down), no rotation: the scale from the nose-to-tail-root run along x, the nose on the
        # photo's nose in x, the feet (y = 0) on the ground line (or the nose on the nose when there is none), so heights over
        # the ground compare directly (batch 10: a fit through both points tilted the model with its own back line)
        k = (root_p[0] - nose_p[0]) / (root[0] - nose[0])
        v0 = ground if ground is not None else nose_p[1] + k * nose[1]
        a = complex(k, 0)
        b = complex(nose_p[0] - k * nose[0], v0)
        sil = Image.new("L", im.size, 0)
        d = ImageDraw.Draw(sil)
        for n, pts in bx:
            q = [a * complex(x, -y) + b for x, y, _ in pts]
            q = [(c.real, c.imag) for c in q]
            hull = _hull(q)
            d.polygon(hull, fill=255)
        tint = Image.new("RGB", im.size, (255, 60, 200))
        mask = sil.point(lambda v: 120 if v else 0)
        comp = Image.composite(tint, im, mask)
        edge = ImageDraw.Draw(comp)
        for c in (nose_p, root_p):
            edge.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], outline=(0, 255, 0), width=2)
        o = base / f"overlay-{name}.png"
        comp.save(o)
        out.append(o)
    return out


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--sub", default="")
    ap.add_argument("--views", default="side")
    ap.add_argument("--ppb", type=int, default=480)
    ap.add_argument("--overlay-only", action="store_true", help="only the silhouette overlays (the first step of a shape change)")
    a = ap.parse_args()
    base = REPO / "reference" / "photos" / "graphics" / "skunkopossum" / f"r{a.round}" / a.sub
    rd = base / "render"
    rd.mkdir(parents=True, exist_ok=True)
    if a.overlay_only:
        print("\n".join(str(o) for o in overlay(base)))
        return
    spec = {"family": "skunkopossum", "round": a.round, "panel": 560,
            "labels": ["ours (real size)", "vanilla raccoon (same px/block)", "reference photo"], "assets": []}
    for name, shape, skin, size, (vshape, vskin, vsize), photo in ASSETS:
        ours = rd / f"{name}-ours.png"
        render(OURS + shape, OURS + skin, size, ours, a.views, ppb=a.ppb)
        vp = rd / f"{name}-vs-{Path(vshape).name}.png"
        render(vshape, vskin, vsize, vp, a.views, ppb=a.ppb)
        spec["assets"].append({"name": name, "ours": str(ours), "vanilla": [str(vp)], "photo": PHOTO + photo})
    if a.sub:
        spec["family"], spec["round"] = f"skunkopossum/r{a.round}/{a.sub}", None
    sp = base / "spec.json"
    sp.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    subprocess.run([PY, str(HERE.parent / "sheet.py"), "spec", str(sp), "--fit-height"], check=False)
    anim_grid(base)
    closeups(base)
    overlay(base)
    print("sheets in", base)


if __name__ == "__main__":
    main()
