"""Compares our textures with vanilla's, kind by kind: the numbers that make a texture read as Vintage Story pixel art,
and side-by-side sheets to look at. A yardstick for the style passes (docs/VEGETATION.md, "Quality bar").

    tools/.venv/Scripts/python.exe tools/assets/stylecheck.py                    # every kind, every species
    tools/.venv/Scripts/python.exe tools/assets/stylecheck.py bark douglasfir    # one kind, some species
    tools/.venv/Scripts/python.exe tools/assets/stylecheck.py bark --sheet OUT   # also write OUT/bark.png

Kinds: bark, treetrunk, debarked, planks, leaves, plant (the understory, against all of vanilla's plant textures),
gravel (pumice and cinders, against vanilla's gravel textures).
Graphics-push kinds (each prints a 0-100 "vd" vanilla distance, 0 = indistinguishable from vanilla, higher = further off):
  soil    our soil/playa/saltcrust/wet sand/forest floor/volcanic soils vs vanilla soil, forest soil, sand, clay, gravel
  stone   our rock and boulder textures vs vanilla rock/cobblestone
  flower  our forbs and wildflowers (plant/herb, plant/flower petals and stems) vs vanilla plant/flower textures
  shrub   our shrubs, bushes, fruiting bushes, desert plants vs vanilla berrybush, cactus, barrelcactus, croton
  entity  our mammal skins (animal, equid, pinniped) vs vanilla animal/mammal skins; adds "dens" (texels per model unit,
          from the entity's shape JSON) and divides loc by it, so the detail number is per box, not per atlas pixel
  bird    our bird skins vs vanilla animal/bird skins (same density normalisation)
  wood    wood products: planks, debarked, treetrunk-debarked vs vanilla planks, debarked, wood/*.png
Options for every kind:
  --score       also print vd for the older kinds
  --json OUT    write every number (stats, per-stat distance, vd, inside/outside the band) for the run to OUT

For each kind the vanilla textures set the band (their min..max, a little widened) of each number:

    std     lightness spread (0..255)
    loc     mean lightness step between neighbouring pixels: fine detail. Low = blurry or flat fills
    flat    share of horizontal neighbours that differ by < 2 in lightness. High = flat fills, posterized bands
    ncol    distinct colours per opaque pixel. Vanilla's hand-painted textures: nearly every pixel its own colour (0.65+)
    p2/p98  2nd and 98th percentile of lightness: the darkest darks and lightest lights. p2 near 0 = black lines
    sat     mean and 98th percentile of saturation (HSV)

A number outside the band is printed with a mark (<< below, >> above). Being inside every band does not make a texture
right (look at the sheet), but a texture outside them nearly always looks off next to vanilla's.

--sheet writes, per kind, vanilla's textures on the first rows and ours below, each at 3x3 tiles (seams show) and 4x.
"""
import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mods import MOD_ROOTS, assets_of  # noqa: E402
from texlib import VANILLA  # noqa: E402

VT = os.path.join(VANILLA, "textures", "block")
# every mod's block textures that exist: the base mod (assets/realworld) has none of its own, the trees and plants are Real World -
# Oregon's (realworldassets/assets/realworldassets)
OURS = [d for d in (assets_of(r) / "textures" / "block" for r in MOD_ROOTS) if d.exists()]


def _v(*pats):
    out = []
    for p in pats:
        out += glob.glob(os.path.join(VT, *p.split("/")))
    return sorted(f for f in out if not os.path.basename(f).endswith("-h.png") and "2x2" not in f and "resin" not in f)


KINDS = {
    "bark": (lambda: _v("wood/bark/*.png"), ["bark.png", "bark2.png"]),
    "treetrunk": (lambda: _v("wood/treetrunk/*.png"), ["treetrunk.png"]),
    "debarked": (lambda: _v("wood/debarked/*.png"), ["debarked.png"]),
    "planks": (lambda: _v("wood/planks/*[1-4].png"), ["planks1.png", "planks2.png", "planks3.png", "planks4.png"]),
    "leaves": (lambda: _v("plant/leaves/large/*1.png", "plant/leaves/small/*.png"),
               ["leaves-large.png", "leaves-small1.png", "leaves-small2.png"]),
    "gravel": (lambda: _v("stone/gravel/*.png"), ["stone/pumice.png", "stone/cinder-red.png", "stone/cinder-black.png"]),
    "plant": (lambda: _v("plant/fern/*.png", "plant/flower/**/*.png", "plant/tallgrass/**/*.png", "plant/herb/**/*.png",
                         "plant/berrybush/**/*.png"), None),
}

# --- graphics-push kinds: (vanilla files, our files, uses entity texel density) -------------------------------------------
VTEX = os.path.join(VANILLA, "textures")
OTEX = [assets_of(r) / "textures" for r in MOD_ROOTS if (assets_of(r) / "textures").exists()]
OSHAPES = [assets_of(r) / "shapes" for r in MOD_ROOTS if (assets_of(r) / "shapes").exists()]
VSHAPES = os.path.join(VANILLA, "shapes")


def _vt(*pats):
    out = []
    for p in pats:
        out += glob.glob(os.path.join(VTEX, *p.split("/")), recursive=True)
    return sorted(f for f in set(out) if not os.path.basename(f).endswith("-h.png") and "2x2" not in f)


def _ot(*pats, skip=()):
    out = []
    for root in OTEX:
        for p in pats:
            for f in sorted(glob.glob(str(root / p), recursive=True)):
                rel = Path(f).relative_to(root).as_posix()
                if not any(k in rel for k in skip) and not rel.endswith("-h.png"):
                    out.append((rel[:-4], f))
    return out


NEW_KINDS = {
    "soil": (lambda: [f for f in _vt("block/soil/*.png", "block/soil/forest/forestsoil*.png", "block/soil/bony/normal*.png",
                                      "block/stone/sand/*.png", "block/stone/gravel/*.png", "block/clay/*.png",
                                      "block/stone/dirtygravel/*.png") if not any(k in f for k in ("fert", "bones"))],
             lambda: _ot("block/soil/**/*.png", "block/stone/cinder*.png", "block/stone/pumice*.png", "block/stone/wetsand/*.png",
                         "block/forest*/**/*.png", "block/ground/**/*.png", "block/volcanic/**/*.png"),
             False),
    "stone": (lambda: _vt("block/stone/rock/*.png", "block/stone/cobblestone/*.png", "block/stone/rubble/*.png"),
              lambda: _ot("block/rock/**/*.png", "block/boulder/**/*.png", "block/stone/**/*.png", skip=("cinder", "pumice", "wetsand")),
              False),
    "flower": (lambda: _vt("block/plant/flower/**/*.png"),
               lambda: _ot("block/plant/herb/**/*.png", "block/plant/flower/**/*.png", skip=("moss", "ivy", "beargrass")), False),
    "shrub": (lambda: _vt("block/plant/berrybush/**/*.png", "block/plant/cactus/*.png", "block/plant/barrelcactus/*.png",
                          "block/plant/croton/**/*.png"),
              lambda: _ot("block/plant/shrub/**/*.png", "block/plant/berrybush/**/*.png", "block/plant/desert/**/*.png"), False),
    "entity": (lambda: _vt("entity/animal/mammal/**/*.png"),
               lambda: _ot("entity/animal/**/*.png", "entity/equid/**/*.png", "entity/pinniped/**/*.png"), True),
    "bird": (lambda: _vt("entity/animal/bird/**/*.png"), lambda: _ot("entity/bird/**/*.png"), True),
    "wood": (lambda: _vt("block/wood/planks/*[1-4].png", "block/wood/debarked/*.png", "block/wood/*.png", "block/wood/treetrunk/*.png"),
             lambda: [(f"{Path(f).parent.name}/{Path(f).stem}", f) for f in
                      sorted(glob.glob(str(OURS[-1] / "tree" / "*" / "planks1.png"))
                             + glob.glob(str(OURS[-1] / "tree" / "*" / "debarked.png"))
                             + glob.glob(str(OURS[-1] / "tree" / "*" / "treetrunk-debarked.png")))] if OURS else [], False),
}

STATS = ["std", "loc", "flat", "ncol", "p2", "p98", "sat", "sat98"]


def stats(path):
    a = np.asarray(Image.open(path).convert("RGBA"), np.float64)
    m = a[..., 3] > 0
    if m.sum() < 8:
        return None
    rgb = a[..., :3]
    l = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    mh = m[:, 1:] & m[:, :-1]
    mv = m[1:, :] & m[:-1, :]
    dh = np.abs(np.diff(l, axis=1))[mh]
    dv = np.abs(np.diff(l, axis=0))[mv]
    d = np.concatenate([dh, dv]) if dh.size + dv.size else np.zeros(1)
    lm = l[m]
    return {
        "std": lm.std(), "loc": d.mean(), "flat": (dh < 2).mean() if dh.size else 0.0,
        "ncol": len(np.unique(rgb[m].astype(np.int32), axis=0)) / m.sum(),
        "p2": np.percentile(lm, 2), "p98": np.percentile(lm, 98),
        "sat": sat[m].mean(), "sat98": np.percentile(sat[m], 98),
    }


_SHAPE_DENS = {}


def shape_density(path):
    """Texels per model unit (16 per block) of a shape JSON: area-weighted mean of sqrt(uv texel area / face area)."""
    if path in _SHAPE_DENS:
        return _SHAPE_DENS[path]
    import vsjson
    num = den = 0.0
    try:
        d = vsjson.load(path)
    except Exception:
        _SHAPE_DENS[path] = None
        return None

    def walk(els):
        nonlocal num, den
        for e in els or []:
            f, t = e.get("from"), e.get("to")
            if f and t and e.get("faces"):
                dx, dy, dz = (abs(t[i] - f[i]) for i in range(3))
                dims = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
                for fn, fc in e["faces"].items():
                    uv = fc.get("uv")
                    if not uv or fn not in dims or fc.get("enabled") is False:
                        continue
                    area = dims[fn][0] * dims[fn][1]
                    tex = abs(uv[2] - uv[0]) * abs(uv[3] - uv[1])
                    if area > 0.01 and tex > 0:
                        num += (tex / area) ** 0.5 * area
                        den += area
            walk(e.get("children"))
    walk(d.get("elements"))
    r = num / den if den else None
    _SHAPE_DENS[path] = r
    return r


def entity_density(tex_path):
    """Density of the shape belonging to an entity texture: the shape in shapes/<texture dir>/ whose name shares most words
    with the texture's, else shapes/<texture dir>.json (birds: one shape per species)."""
    p = Path(tex_path)
    parts = p.parts
    try:
        i = parts.index("textures")
    except ValueError:
        return None
    rel = Path(*parts[i + 1:])
    roots = [Path(VSHAPES)] + OSHAPES
    toks = set(t for t in re.split(r"[-_]|\d+", p.stem) if t)
    best = None
    for r in roots:
        d = r / rel.parent
        cands = sorted(d.glob("*.json")) if d.is_dir() else []
        scored = sorted(cands, key=lambda c: -len(toks & set(t for t in re.split(r"[-_]", c.stem) if t)))
        if scored and (toks & set(re.split(r"[-_]", scored[0].stem)) or len(scored) == 1):
            best = scored[0]
            break
        up = r / (rel.parent.as_posix() + ".json")
        if up.exists():
            best = up
            break
        if scored:
            best = scored[0]
    return shape_density(str(best)) if best else None


def vd_score(s, bands, med, keys, spread=None):
    """0-100 vanilla distance. 70%: how far outside each stat's band (in band widths, capped at 1); 30%: how far from vanilla's
    median (in 1.5 x vanilla's half 10th-90th percentile spread, capped at 1), so assets inside every band still rank."""
    out, mid = [], []
    for k in keys:
        lo, hi = bands[k]
        w = max(hi - lo, 1e-6)
        out.append(min(1.0, (max(lo - s[k], s[k] - hi, 0)) / w))
        sp = (spread[k] if spread else w / 2) * 1.5 + 1e-6
        mid.append(min(1.0, abs(s[k] - med[k]) / sp))
    return 100 * (0.7 * np.mean(out) + 0.3 * np.mean(mid))



def band(vals):
    lo, hi = min(vals), max(vals)
    w = (hi - lo) * 0.1 + 1e-6
    return lo - w, hi + w


def our_files(kind, species):
    names = KINDS[kind][1]
    out = []
    for root in OURS:
        if kind == "gravel":
            out += [(n[6:-4], str(root / n)) for n in names if (root / n).exists()]
            continue
        if names is None:
            fs = sorted(glob.glob(str(root / "plant" / "**" / "*.png"), recursive=True))
            out += [(Path(f).relative_to(root / "plant").as_posix()[:-4], f) for f in fs]
            continue
        for d in sorted((root / "tree").iterdir()) if (root / "tree").exists() else []:
            if species and d.name not in species:
                continue
            for n in names:
                if (d / n).exists():
                    out.append((f"{d.name}/{n[:-4]}", str(d / n)))
    return out


def tile_view(path, cell):
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    t = Image.new("RGBA", (w * 3, h * 3))
    for i in range(3):
        for j in range(3):
            t.paste(im, (i * w, j * h))
    bg = Image.new("RGBA", t.size, (96, 96, 96, 255))
    bg.alpha_composite(t)
    return bg.convert("RGB").resize((cell * 3 // 2, cell * 3 // 2), Image.NEAREST), \
        Image.alpha_composite(Image.new("RGBA", im.size, (96, 96, 96, 255)), im).convert("RGB").resize((cell, cell), Image.NEAREST)


def sheet(kind, vanilla, ours, out):
    cell, cols = 96, 4
    entries = [("vanilla " + Path(f).stem, f) for f in vanilla] + [(n, f) for n, f in ours]
    pw, ph = cell * 5 // 2 + 12, cell * 3 // 2 + 18
    rows_v = (len(vanilla) + cols - 1) // cols
    rows_o = (len(ours) + cols - 1) // cols
    img = Image.new("RGB", (cols * pw, (rows_v + rows_o) * ph + 20), (36, 36, 36))
    d = ImageDraw.Draw(img)
    for k, (name, f) in enumerate(entries):
        if k < len(vanilla):
            r, c = divmod(k, cols)
            y0 = 0
        else:
            r, c = divmod(k - len(vanilla), cols)
            y0 = rows_v * ph + 20
        x, y = c * pw, y0 + r * ph
        t, s = tile_view(f, cell)
        img.paste(t, (x, y + 14))
        img.paste(s, (x + cell * 3 // 2 + 4, y + 14))
        d.text((x + 2, y + 2), name[:34], fill=(255, 220, 120) if k < len(vanilla) else (255, 255, 255))
    d.line([(0, rows_v * ph + 8), (img.width, rows_v * ph + 8)], fill=(200, 200, 200))
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, f"{kind}.png")
    img.save(p)
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", nargs="?", choices=list(KINDS) + list(NEW_KINDS), help="one kind (default: all)")
    ap.add_argument("species", nargs="*", help="only these species / names containing these words")
    ap.add_argument("--sheet", metavar="DIR", help="write a comparison sheet per kind into DIR")
    ap.add_argument("--json", metavar="OUT", help="write all numbers to OUT")
    ap.add_argument("--score", action="store_true", help="print the vd score for the older kinds too")
    a = ap.parse_args()
    kinds = [a.kind] if a.kind else list(KINDS) + list(NEW_KINDS)
    total_off = 0
    report = {}
    ranking = []
    for kind in kinds:
        new = kind in NEW_KINDS
        if new:
            vfiles = NEW_KINDS[kind][0]()
            dens = NEW_KINDS[kind][2]
            ours = NEW_KINDS[kind][1]()
            if a.species:
                ours = [(n, f) for n, f in ours if any(w in n for w in a.species)]
        else:
            vfiles = KINDS[kind][0]()
            dens = False
            ours = our_files(kind, set(a.species))
        keys = STATS + (["dens"] if dens else [])

        def st(f):
            x = stats(f)
            if x and dens:
                d = entity_density(f)
                x["dens"] = d if d else float("nan")
                if d:
                    x["loc"] = x["loc"] * 16.0 / d  # gradient per model unit (x16: per block), not per atlas pixel
            return x
        vst = [s for s in (st(f) for f in vfiles) if s]
        if dens:
            vst = [s for s in vst if s["dens"] == s["dens"]]
        bands = {k: band([s[k] for s in vst]) for k in keys}
        med = {k: float(np.median([s[k] for s in vst])) for k in keys}
        spread = {k: float((np.percentile([s[k] for s in vst], 90) - np.percentile([s[k] for s in vst], 10)) / 2) for k in keys}
        print(f"\n== {kind}: vanilla band from {len(vst)} textures")
        print("   " + "  ".join(f"{k} {bands[k][0]:.2f}..{bands[k][1]:.2f}" if bands[k][1] < 2 else
                                f"{k} {bands[k][0]:.0f}..{bands[k][1]:.0f}" for k in keys))
        krep = {"band": {k: list(bands[k]) for k in keys}, "median": med, "vanilla_count": len(vst), "assets": {}}
        for name, f in ours:
            s = st(f)
            if s is None:
                continue
            if dens and s["dens"] != s["dens"]:
                s["dens"] = med["dens"]  # no shape found: assume vanilla's median density
            parts, off, offkeys = [], 0, []
            for k in keys:
                lo, hi = bands[k]
                mark = "<<" if s[k] < lo else ">>" if s[k] > hi else "  "
                off += mark != "  "
                if mark != "  ":
                    offkeys.append(k)
                parts.append(f"{k} {s[k]:.2f}{mark}" if hi < 2 else f"{k} {s[k]:.0f}{mark}")
            total_off += off
            vd = vd_score(s, bands, med, keys, spread)
            tail = f"  vd {vd:5.1f}" if (new or a.score) else ""
            print(f"   {'OFF ' + str(off) if off else 'ok   '} {name:34s} " + "  ".join(parts) + tail)
            krep["assets"][name] = {"file": f, "stats": {k: float(s[k]) for k in keys}, "outside_band": offkeys,
                                    "inside_all_bands": not offkeys, "vd": round(float(vd), 2)}
            ranking.append((vd, kind, name))
        report[kind] = krep
        if a.sheet:
            print("   sheet:", sheet(kind, vfiles, ours, a.sheet))
    print(f"\n{total_off} numbers outside vanilla's bands")
    if (a.score or any(k in NEW_KINDS for k in kinds)) and ranking:
        ranking.sort(reverse=True)
        print("\nweakest 25 by vd (0 = vanilla, 100 = far off):")
        for vd, kind, name in ranking[:25]:
            print(f"   {vd:5.1f}  {kind:7s} {name}")
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"kinds": report, "ranking": [{"vd": round(float(v), 2), "kind": k, "name": n} for v, k, n in sorted(ranking, reverse=True)]},
                      fh, indent=1)
        print("json:", a.json)


if __name__ == "__main__":
    main()
