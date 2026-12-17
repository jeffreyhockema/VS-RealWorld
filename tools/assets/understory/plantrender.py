"""Offline render of ONE plant block (ours or vanilla) with its real shape, textures, shape scale and colour maps, and the
graphics-push triptych sheets built from it (ours | nearest vanilla at the same scale and light | a reference photo).

    tools/.venv/Scripts/python.exe tools/assets/understory/plantrender.py block realworldassets:shrub-sagebrush --out x.png
    tools/.venv/Scripts/python.exe tools/assets/understory/plantrender.py sheet OUT_DIR [--only code,code]  # the shrubs family

Uses shaperender.py's rasteriser and tint (template_for, Tinter, render). What it adds: a lookup of any blocktype by code in
our blocktypes/ and vanilla's survival/blocktypes/ (variant groups filled, ByType resolved), the shape's own scale (about
0.5, 0, 0.5, as the game scales a plant), its alternates, drawtype cross, and the fruiting bush's block-entity texture mapping
(attributes.textureMapping with {type}, {healthstate}, {berrystage}; berries shown ripe, or hidden with --stage empty).
Not drawn: randomSizeAdjust, random draw offsets, wind. Several blocks of one code can be drawn in a row (--count) to judge
how a patch reads.
"""
import argparse
import copy
import fnmatch
import glob
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import shaperender as sr  # noqa: E402
import treerender as trr  # noqa: E402
import treepreview as tp  # noqa: E402
from vsjson import load  # noqa: E402

REPO = HERE.parent.parent.parent
PHOTOS = REPO / "reference" / "photos"

_index = None


def block_index():
    """code -> [(json path, domain)] for every blocktype of ours and vanilla's survival."""
    global _index
    if _index is None:
        _index = {}
        roots = [(d / "blocktypes", dom) for dom, d in tp.OWN.items()] + [(trr.VSROOT / "survival" / "blocktypes", "game")]
        for root, dom in roots:
            for p in glob.glob(str(root / "**" / "*.json"), recursive=True):
                try:
                    d = load(p)
                except Exception:
                    continue
                if isinstance(d, dict) and "code" in d:
                    _index.setdefault((dom, d["code"]), []).append((p, d))
    return _index


def variant_of(d, name):
    """Fill the variant groups from a full code name (state names without dashes): -> {group: state} or None."""
    parts = name.split("-")
    groups = d.get("variantgroups") or []
    if len(parts) - 1 != len(groups):
        return None
    v = {}
    for g, s in zip(groups, parts[1:]):
        states = g.get("states") or []
        if states and s not in states:
            return None
        v[g.get("code") or g.get("loadFromProperties", "x").split("/")[-1]] = s
    return v


def fill(x, v):
    if isinstance(x, str):
        for k, s in v.items():
            x = x.replace("{" + k + "}", s)
        return x
    if isinstance(x, dict):
        return {k: fill(y, v) for k, y in x.items()}
    if isinstance(x, list):
        return [fill(y, v) for y in x]
    return x


def by_type(d, key, name):
    """VS order: the first ByType pattern that matches, "*" included, in file order."""
    if key in d:
        return d[key]
    bt = d.get(key + "ByType")
    if bt:
        for pat, val in bt.items():
            if fnmatch.fnmatch(name, pat):
                return val
    return None


def dom_ref(ref, dom):
    return ref if ":" in ref else f"{dom}:{ref}"


def expand_shape(ref):
    """A shape reference with a wildcard -> every matching shape (the game makes them alternates)."""
    if "*" not in ref:
        return [ref]
    dom, _, path = ref.partition(":")
    roots = [d / "shapes" for d in tp.OWN_DIRS] if dom in tp.OWN else [trr.VSROOT / "survival" / "shapes", trr.VSROOT / "game" / "shapes"]
    for r in roots:
        hits = sorted(glob.glob(str(r / (path + ".json"))))
        if hits:
            return [f"{dom}:" + Path(h).relative_to(r).as_posix()[:-5] for h in hits]
    return [ref]


class Plant:
    """A resolved plant block: shape variants [(shape dict, rotY, scale)], textures, maps."""

    def __init__(self, code, stage="ripe", health="healthy"):
        dom, _, name = code.partition(":") if ":" in code else ("game", "", code)
        self.code, self.dom, self.name = code, dom, name
        hits = block_index().get((dom, name.split("-")[0]), [])
        for p, d in hits:
            v = variant_of(d, name)
            if v is not None:
                break
        else:
            raise SystemExit(f"block not found: {code}")
        self.v = v
        sh = by_type(d, "shape", name)
        draw = (by_type(d, "drawtype", name) or "json").lower()
        if sh is None and draw == "cross":
            sh = {"base": "game:block/basic/cross"}
        if sh is None:
            raise SystemExit(f"{code}: no shape")
        sh = fill(sh, v)
        tex = {}
        for k in {kk[:-6] if kk.endswith("ByType") else kk for kk in (d.get("textures") or {})}:
            t = by_type(d["textures"], k, name)
            if t is not None:
                tex[k] = t
        tbt = d.get("texturesByType")
        if tbt:
            for pat, val in tbt.items():
                if fnmatch.fnmatch(name, pat):
                    for k, t in val.items():
                        tex.setdefault(k, t)
                    break
        attrs = d.get("attributes") or {}
        ignore = []
        if "textureMapping" in attrs and (d.get("entityClass") or "").endswith("FruitingBush"):
            # BEBehaviorFruitingBushMesh: the block entity's own mapping, berries at a stage
            for k, t in attrs["textureMapping"].items():
                t = copy.deepcopy(t)
                for e in [t] + list(t.get("alternates", [])):
                    e["base"] = e["base"].replace("{berrystage}", stage).replace("{healthstate}", health)
                tex[k] = t
            if stage == "empty":
                ignore = ["Berries"]
        self.tex = {k: fill(t, v) for k, t in tex.items()}
        self.climate = fill(by_type(d, "climateColorMap", name), v)
        self.season = fill(by_type(d, "seasonColorMap", name), v)
        self.variants = []
        sc0 = sh.get("scale", 1.0)
        for alt in [{}] + list(sh.get("alternates", [])):
            for base in expand_shape(dom_ref(alt.get("base", sh["base"]), dom)):
                shape = sr.load_shape(base)
                if shape is None:
                    continue
                if ignore:
                    shape = dict(shape, elements=[e for e in shape.get("elements", []) if e.get("name") not in ignore])
                self.variants.append((base, shape, alt.get("rotateY", sh.get("rotateY", 0)) if alt else sh.get("rotateY", 0),
                                      alt.get("scale", sc0) if alt else sc0))
        if not self.variants:
            raise SystemExit(f"{code}: no shape found ({sh.get('base')})")

    def records(self, rec, origin, h, tinter, vi=None):
        vi = (h % len(self.variants)) if vi is None else vi % len(self.variants)
        base, shape, roty, sc = self.variants[vi]
        tmpl = sr.template_for(shape, 0, roty, 0, key=(base, id(shape), roty))
        if sc != 1.0:
            t2 = copy.copy(tmpl)
            t2.pts = (tmpl.pts - np.array([0.5, 0, 0.5])) * sc + np.array([0.5, 0, 0.5])
            tmpl = t2
        dom = self.dom

        def tex_for(code):
            ref = self.tex.get(code) or self.tex.get("all") or tmpl.textures.get(code)
            if ref is None:
                sr.warn(f"{self.code}: texture #{code} undefined in {base}")
                return None
            if isinstance(ref, str):
                ref = {"base": ref}
            ref = dict(ref, base=dom_ref(ref["base"], dom), alternates=[dict(a, base=dom_ref(a["base"], dom)) for a in ref.get("alternates", [])])
            files, rot = sr.entry_files(ref)
            f = sr.pick(files, h)
            return (sr.Tex.get(f), rot) if f else None
        sr.add_template(rec, tmpl, origin, h, self, tinter, tex_for, 1.0)




def sky(W, H, p):
    top = np.array([0.62, 0.74, 0.92]); bot = np.array([0.86, 0.91, 0.97])
    f = (np.arange(H) / max(1, H - 1))[:, None, None]
    return np.broadcast_to(top * (1 - f) + bot * f, (H, W, 3)).astype(np.float32)


def render_view(rec, yaw, pitch, ppb, W, H, centre, aa=2, exposure=1.35, ground=True):
    cam = trr.Camera(yaw, pitch, centre, W, H, ppb)
    img = sr.render(rec, cam, aa, exposure, sky, log=lambda *x: None)
    im = Image.fromarray((img * 255 + 0.5).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    if ground:   # ground line and a 1 m tick at the left
        y0 = H / 2 - (0 - centre[1]) * ppb
        dr.line([(0, y0), (W, y0)], fill=(90, 70, 50), width=2)
        dr.line([(6, y0), (6, y0 - ppb)], fill=(0, 0, 0), width=3)
    return im


def panel(codes, label, ppb, W, H, tinter, count=1, stage="ripe", views=((0, 0), (40, -25))):
    """One panel: the block(s) side on and at 3/4 from above, side by side, labelled. Several codes (growth stages) stand in a
    row, 1 block apart, and the panel widens to fit."""
    ims = []
    n = len(codes)
    Wp = W if n == 1 else int(ppb * (n + 0.6))
    for yaw, pitch in views:
        rec = sr.Records()
        for k, c in enumerate(codes):
            p = Plant(c, stage)
            for i in range(count):
                h = sr.bhash(3 + i * 7, 1, 2 + i)
                p.records(rec, (-0.5 + (k - (n - 1) / 2) + (i - (count - 1) / 2), 0, -0.5), h, tinter)
        rec.finish()
        centre = np.array([0.0, (H / 2 - 28) / ppb, 0.0])
        ims.append(render_view(rec, yaw, pitch, ppb, Wp, H, centre, ground=(pitch == 0)))
    out = Image.new("RGB", (Wp * len(ims), H + 22), (255, 255, 255))
    for i, im in enumerate(ims):
        out.paste(im, (i * Wp, 22))
    ImageDraw.Draw(out).text((4, 3), label, fill=(0, 0, 0), font=trr.font(15))
    return out


def photo_panel(key, W, H):
    out = Image.new("RGB", (W, H + 22), (235, 235, 235))
    ImageDraw.Draw(out).text((4, 3), f"photo: {key}" if key else "photo: none", fill=(0, 0, 0), font=trr.font(15))
    if not key:
        return out
    cands = sorted(glob.glob(str(PHOTOS / "plants" / key / "*.*"))) + sorted(glob.glob(str(PHOTOS / "graphics" / "shrubs" / "photos" / key / "*.*")))
    cands = [c for c in cands if c.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
    if not cands:
        return out
    im = Image.open(cands[0]).convert("RGB")
    im.thumbnail((W, H))
    out.paste(im, ((W - im.width) // 2, 22 + (H - im.height) // 2))
    return out


# the family: (our code, nearest vanilla code, photo folder, ppb: pixels per block, count drawn)
R, G = "realworldassets:", "game:"
FAMILY = [
    # grasses: every growth stage, shortest first, beside vanilla's tallgrass stages
    ([R + f"grass-{t}-{st}" for st in stages], [G + f"tallgrass-{st}-free" for st in ("veryshort", "short", "medium", "tall", "eaten")], t)
    for t, stages in (("bunchgrass", ("short", "medium", "tall", "eaten")), ("cheatgrass", ("veryshort", "short", "eaten")),
                      ("beachgrass", ("short", "medium", "tall", "eaten")), ("wildoats", ("short", "medium", "tall", "eaten")),
                      ("reedcanary", ("short", "medium", "tall", "eaten")), ("pampasgrass", ("short", "medium", "tall", "eaten")),
                      ("arundo", ("short", "medium", "tall", "eaten")))
] + [
    # ferns
    (R + "fern-swordfern", G + "tallfern", "swordfern"),
    (R + "fern-brackenfern", G + "fern-eaglefern", "brackenfern"),
    (R + "fern-ladyfern", G + "tallfern", "ladyfern"),
    # fruiting bushes
] + [(R + f"fruitingbush-wild-{t}", G + f"fruitingbush-wild-{v}-free", t) for t, v in (
    ("salal", "blueberry"), ("huckleberry", "blueberry"), ("evergreenhuckleberry", "blueberry"), ("salmonberry", "raspberry"),
    ("thimbleberry", "raspberry"), ("blackberry", "blackberry"), ("oregongrape", "blueberry"), ("mountainhuckleberry", "blueberry"),
    ("serviceberry", "blueberry"), ("toyon", "redcurrant"), ("elderberry", "blackcurrant"), ("wildgrape", "blackcurrant"))
] + [(R + f"shrub-{t}", G + "fruitingbush-wild-blueberry-free", t) for t in (
    "sagebrush", "bitterbrush", "rabbitbrush", "manzanita", "rhododendron", "oceanspray", "snowberry", "scotchbroom", "ceanothus",
    "devilsclub", "sitkaalder", "stiffsage", "wildrose", "ninebark", "saltbush", "creosote", "bursage", "chamise", "buckwheat",
    "brittlebush", "blackbrush", "coyotebrush", "casagebrush", "sage")
] + [
    (R + "englishivy", G + "flower-heather-free", "englishivy"),
    (R + "knotweed", G + "bamboo-grown-green-segment3", "knotweed"),
    (R + "desertplant-pricklypear", G + "barrelcactus-normal", "pricklypear"),
    (R + "desertplant-ocotillo", G + "silvertorchcactus", "ocotillo"),
    (R + "desertplant-mojaveyucca", G + "silvertorchcactus", "mojaveyucca"),
    (R + "desertplant-agave", G + "barrelcactus-normal", "agave"),
    (R + "cholla", G + "silvertorchcactus", "cholla"),
    (R + "heather-pink", G + "flower-heather-free", "pinkmountainheather"),
    (R + "heather-white", G + "flower-heather-free", "whitemountainheather"),
]


def resolve_code(code):
    """A family code may be a variant that does not exist (vanilla codes differ by version): first existing prefix match."""
    dom, _, name = code.partition(":")
    for (dm, c), hits in block_index().items():
        if dm != dom or c != name.split("-")[0]:
            continue
        if any(variant_of(d, name) is not None for _, d in hits):
            return code
        for _, d in hits:
            # try: fill missing groups with the first state
            groups = d.get("variantgroups") or []
            names = ["-".join([c] + [g["states"][0] for g in groups])]
            for g_states in [[g["states"] for g in groups]]:
                for parts in _combos(g_states):
                    n = "-".join([c] + parts)
                    if n.startswith(name):
                        return f"{dom}:{n}"
            return f"{dom}:{names[0]}"
    return code


def _combos(lists, limit=400):
    out = [[]]
    for l in lists:
        out = [o + [s] for o in out for s in l][:limit]
    return out


def make_sheet(out_dir, only=None, month="jul", temp=14.0, rain=0.55, ppb=96, W=260, H=300):
    tinter = sr.Tinter(month, temp, rain, True)
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for ours, van, photo in FAMILY:
        if only and not any(o in str(ours) for o in only):
            continue
        ours = ours if isinstance(ours, list) else [ours]
        van = van if isinstance(van, list) else [van]
        os_, vs_ = [resolve_code(c) for c in ours], [resolve_code(c) for c in van]
        o, vv = os_[-1], vs_[-1]
        try:
            a = panel(os_, o.replace("realworldassets:", "") + "  (ours)", ppb, W, H, tinter)
        except SystemExit as e:
            print("skip", ours, e); continue
        try:
            b = panel(vs_, vv + "  (vanilla)", ppb, W, H, tinter)
        except SystemExit as e:
            print("no vanilla", van, e); b = Image.new("RGB", a.size, (200, 200, 200))
        c = photo_panel(photo, W, H)
        row = Image.new("RGB", (a.width + b.width + c.width + 16, a.height), (255, 255, 255))
        row.paste(a, (0, 0)); row.paste(b, (a.width + 8, 0)); row.paste(c, (a.width + b.width + 16, 0))
        name = o.split(":")[1]
        row.save(os.path.join(out_dir, f"{name}.png"))
        rows.append(row)
        print("row", name)
    # contact sheets of 8 rows each
    for k in range(0, len(rows), 8):
        grp = rows[k:k + 8]
        sheet = Image.new("RGB", (max(r.width for r in grp), sum(r.height + 6 for r in grp)), (255, 255, 255))
        y = 0
        for r in grp:
            sheet.paste(r, (0, y)); y += r.height + 6
        sheet.save(os.path.join(out_dir, f"_sheet{k // 8 + 1:02d}.png"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("block")
    b.add_argument("code"); b.add_argument("--out", default="plant.png"); b.add_argument("--count", type=int, default=1)
    b.add_argument("--stage", default="ripe"); b.add_argument("--month", default="jul"); b.add_argument("--ppb", type=int, default=120)
    b.add_argument("--compare", action="append", default=[])
    s = sub.add_parser("sheet")
    s.add_argument("out"); s.add_argument("--only"); s.add_argument("--month", default="jul")
    a = ap.parse_args()
    if a.cmd == "block":
        tinter = sr.Tinter(a.month, 14.0, 0.55, True)
        ims = [panel([c], c, a.ppb, 300, 340, tinter, a.count, a.stage) for c in [a.code] + a.compare]
        out = Image.new("RGB", (sum(i.width for i in ims), ims[0].height), (255, 255, 255))
        x = 0
        for i in ims:
            out.paste(i, (x, 0)); x += i.width
        out.save(a.out)
        print("wrote", a.out)
    else:
        make_sheet(a.out, a.only.split(",") if a.only else None, a.month)


if __name__ == "__main__":
    main()
