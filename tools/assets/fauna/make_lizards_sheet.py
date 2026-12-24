"""Offline sheets of make_lizards.py's lizards: ours (side, three-quarter, top) beside vanilla's hare at the same pixels a block and
beside photos (reference/photos/graphics/lizards/photos/, untracked), and an animation strip per rig.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_lizards_sheet.py OUTDIR
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import entityrender as er  # noqa: E402
import make_pinniped as mp  # noqa: E402
import make_pinniped_preview as pp  # noqa: E402
import vsjson  # noqa: E402

A = REPO / "realworldassets" / "assets" / "realworldassets"
PHOTOS = REPO / "reference" / "photos" / "graphics" / "lizards" / "photos"
sys.path.append(str(Path(__file__).resolve().parents[2]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
VAN = vs_root() / "assets/survival"
SAND = (198, 172, 132, 255)
CAMS = {"side": (0, 8), "game": (0, 34), "three": (48, 30), "front": (90, 15), "rear": (-40, 30)}
SHEETS = [("desertiguana", "desertiguana", 0.205, ["desertiguana-34", "desertiguana-sand"]),
          ("alligatorlizard", "alligatorlizard", 0.2, ["alligatorlizard-34b", "alligatorlizard-34"]),
          ("chuckwalla", "chuckwalla-male", 0.22, ["chuckwalla-male", "chuckwalla-male3"]),
          ("chuckwalla", "chuckwalla-female", 0.22, ["chuckwalla-female", "chuckwalla-top"]),
          ("desertiguana-baby", "desertiguana-baby", 0.1, []), ("alligatorlizard-baby", "alligatorlizard-baby", 0.1, []),
          ("chuckwalla-baby", "chuckwalla-baby", 0.105, ["chuckwalla-juvenile"])]


def cam(view):
    if view == "top":
        return np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, -1.0, 0])
    y, p = (math.radians(v) for v in CAMS[view])
    d = np.array([math.sin(y) * math.cos(p), -math.sin(p), -math.cos(y) * math.cos(p)])
    r = np.cross(d, [0, 1.0, 0])
    r /= np.linalg.norm(r)
    return r, np.cross(r, d), d


def render(shape_path, tex_path, size, view, ppb, W, H, anim=None, frame=0):
    shape = vsjson.load(shape_path)
    tex = Image.open(tex_path).convert("RGBA")
    mp.PPV = tex.width / float(shape.get("textureWidth", 16))
    poses = pp.pose_at(next(x for x in shape["animations"] if x["code"] == anim), frame) if anim else None
    qs = er.quads2(shape, poses)
    pts = np.array([p for q in qs for p in q[1]])
    r, u, d = cam(view)
    sx, sy = pts @ r, pts @ u
    k = ppb / 16 * size
    cx, cy = (sx.min() + sx.max()) / 2, (sy.min() + sy.max()) / 2
    return er.render2(qs, shape, tex, r, u, d, k, (cx - W / 2 / k, cx + W / 2 / k, cy - H / 2 / k, cy + H / 2 / k), SAND).convert("RGB")


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    R, T = A / "shapes/entity/animal/reptile", A / "textures/entity/animal/reptile"
    hare = (VAN / "shapes/entity/animal/mammal/hare/european-male.json", VAN / "textures/entity/animal/mammal/hare/european-male1.png")
    for shape, skin, size, photos in SHEETS:
        ppb = 1150 if size > 0.15 else 3300
        o = Image.new("RGB", (1860, 1240 if photos else 830), (30, 30, 30))
        for i, v in enumerate(("side", "game", "three", "top", "front")):
            o.paste(render(R / f"{shape}.json", T / f"{skin}.png", size, v, ppb, 615, 410), ((i % 3) * 620, (i // 3) * 415))
        o.paste(render(*hare, 1.0, "three", 480, 615, 410, "idle", 0), (1240, 415))
        for i, ph in enumerate(photos):
            im = Image.open(PHOTOS / f"{ph}.jpg").convert("RGB")
            im.thumbnail((925, 405))
            o.paste(im, (i * 930, 832))
        ImageDraw.Draw(o).text((8, 6), f"{skin}: side, game camera, three-quarter, top, front; {ppb} px a block; vanilla hare at 480", fill=(20, 20, 20))
        o.save(out / f"{skin}.png")
    strips = [("idle", 15), ("walk", 0), ("walk", 4), ("walk", 8), ("walk", 12), ("run", 0), ("run", 4), ("run", 8), ("pushup", 6), ("bask", 0), ("die", 19)]
    for shape, skin, size, _ in SHEETS[:3]:
        have = [a["code"] for a in vsjson.load(R / f"{shape}.json")["animations"]]
        fr = [s for s in strips if s[0] in have]
        o = Image.new("RGB", (1860, 300 * ((len(fr) + 3) // 4)), (30, 30, 30))
        for i, (a, f) in enumerate(fr):
            im = render(R / f"{shape}.json", T / f"{skin}.png", size, "game", 960, 462, 296, a, f)
            ImageDraw.Draw(im).text((6, 4), f"{a} {f}", fill=(20, 20, 20))
            o.paste(im, ((i % 4) * 465, (i // 4) * 300))
        o.save(out / f"anims-{shape}.png")
    print("sheets in", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
