"""Texel density check: one animal, one pixel grid, no finer than vanilla's finest.

Vanilla entity art keeps one texel density across a model (UV span / box size = 1 in shape units, PNG at
2x textureWidth, so 2 px per voxel). Only thin faces shrink a little (down to about 0.5).
At render size 1 that is 32 texels per block, the same grid as a block texture. The finest vanilla creature is the
butterfly: 160 texels per block (2 per shape unit, PNG 2x, size 0.4).

Reports, per shape:
  * mixed density: elements whose faces (both sides >= 3 PNG pixels) sit outside 0.6-1.35x the model's median;
  * per entity variant: effective texels per block = 16 * median * (PNG width / textureWidth) / render size,
    against MAX_TPB (160, the butterfly). Young animals get YOUNG_TPB (320): on a 1:1 world a hatchling is a few
    centimetres long.
Usage: densitycheck.py [names ...]  (substring filter on shape paths; exit 1 on any finding)
       densitycheck.py --vanilla      (the same uniformity test on vanilla's animals, to calibrate)
"""
import json
import pathlib
import re
import statistics
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2] / "realworldassets/assets/realworldassets"
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
VANILLA = vs_root() / "assets/survival"
LO, HI = 0.6, 1.35  # 1.35: a 3 px face rounds to +-1/3
MAX_TPB, YOUNG_TPB = 160, 320
YOUNG = re.compile(r"baby|pup|calf|kit|joey|hatchling|foal|weaner|leveret|kitten|juvenile", re.I)


def load(p):
    t = p.read_text(encoding="utf-8-sig")
    try:
        return json.loads(t)
    except Exception:
        t = re.sub(r"//[^\n]*", "", t)
        t = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', t)
        t = re.sub(r",(\s*[}\]])", r"\1", t)
        return json.loads(t)


def faces(els, out, ratio=1.0):
    for e in els or []:
        f, t = e.get("from"), e.get("to")
        if f and t:
            dx, dy, dz = (abs(t[i] - f[i]) for i in range(3))
            dims = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
            for fn, fc in (e.get("faces") or {}).items():
                if not isinstance(fc, dict) or "uv" not in fc or fc.get("enabled") is False or fn not in dims:
                    continue
                u = fc["uv"]
                w, h = dims[fn]
                if fc.get("rotation", 0) in (90, 270):
                    w, h = h, w
                uw, vh = abs(u[2] - u[0]), abs(u[3] - u[1])
                if w > 0 and h > 0 and uw * ratio >= 3 and vh * ratio >= 3:
                    out.append((abs(u[2] - u[0]) / w, e.get("name", "?")))
                    out.append((abs(u[3] - u[1]) / h, e.get("name", "?")))
        faces(e.get("children"), out, ratio)


def shape_density(d, ratio=1.0):
    out = []
    faces(d.get("elements"), out, ratio)
    if not out:
        return None, []
    med = statistics.median(x for x, _ in out)
    odd = {}
    for x, n in out:
        r = x / med
        if r < LO or r > HI:
            odd.setdefault(n, []).append(r)
    return med, sorted((n, min(v), max(v)) for n, v in odd.items())


def png_ratio(d, shape_path, base):
    tw = d.get("textureWidth")
    for v in (d.get("textures") or {}).values():
        q = base / "textures" / (v.split(":")[-1] + ".png")
        if tw and q.exists():
            return Image.open(q).size[0] / tw
    return None


def compatible(a, b):
    """Can one variant code match both wildcard patterns? (a shape for *-coast-* pairs only with sizes that can be coast)"""
    from fnmatch import fnmatchcase
    return fnmatchcase(a.replace("*", "x"), b) or fnmatchcase(b.replace("*", "x"), a) or a == "*" or b == "*"


def sizes_by_shape(base):
    """shape path (no domain, no .json) -> [(entity file, variant pattern, size)]"""
    res = {}
    for f in (base / "entities").rglob("*.json"):
        try:
            d = load(f)
        except Exception:
            continue
        c = d.get("client") or {}
        sz = c.get("sizeByType") or {"*": c.get("size", 1)}
        shapes = []
        if isinstance(c.get("shape"), dict) and c["shape"].get("base"):
            shapes.append(("*", c["shape"]["base"]))
        for k, v in (c.get("shapeByType") or {}).items():
            if isinstance(v, dict) and v.get("base"):
                shapes.append((k, v["base"]))
        for k, s in shapes:
            others = [k2 for k2, _ in shapes if k2 != k and k2 != "*"]
            for pat, val in sz.items():
                if k == "*" and pat != "*" and any(compatible(k2, pat) for k2 in others):
                    continue  # that variant takes a more specific shape
                if isinstance(val, (int, float)) and compatible(k, pat):
                    res.setdefault(s.split(":")[-1], []).append((f.stem, pat, val))
    return res


def main():
    args = sys.argv[1:]
    vanilla = "--vanilla" in args
    args = [a for a in args if a != "--vanilla"]
    base = VANILLA if vanilla else ROOT
    sroot = base / "shapes/entity"
    sizes = {} if vanilla else sizes_by_shape(base)
    findings = 0
    for p in sorted(sroot.rglob("*.json")):
        rel = p.relative_to(base / "shapes").with_suffix("").as_posix()
        if vanilla and "/animal/" not in "/" + rel + "/":
            continue
        if args and not any(a in rel for a in args):
            continue
        try:
            d = load(p)
        except Exception:
            continue
        pr = None if vanilla else png_ratio(d, p, base)
        med, odd = shape_density(d, pr or 2.0)
        if med is None:
            continue
        if odd:
            findings += 1
            print(f"{rel}: mixed density (median {med:.2f} per unit): " +
                  ", ".join(f"{n} {a:.2f}-{b:.2f}x" for n, a, b in odd[:8]) + (" ..." if len(odd) > 8 else ""))
        if vanilla:
            continue
        for ent, pat, s in sizes.get(rel.split("shapes/")[-1], []):
            # templated shape paths ({type}) are not resolved; those variants go unchecked
            if not pr or not s:
                continue
            tpb = 16 * med * pr / s
            cap = YOUNG_TPB if YOUNG.search(ent + pat + rel) else MAX_TPB
            if tpb > cap:
                findings += 1
                print(f"{rel}: {ent} {pat} size {s}: {tpb:.0f} texels per block (cap {cap}; vanilla 32 at size 1, butterfly 160)")
    print(f"densitycheck: {findings} finding(s)")
    sys.exit(1 if findings else 0)


main()
