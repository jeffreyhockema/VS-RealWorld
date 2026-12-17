"""Suggests the 1-3 vanilla assets closest to one of ours, to compare against in a graphics sheet (docs/reviews/graphics/WORKFLOW.md).

    tools/.venv/Scripts/python.exe tools/assets/vanilla_nearest.py <code> [--n 3] [--json]
    tools/.venv/Scripts/python.exe tools/assets/vanilla_nearest.py coyote douglasfir fireweed pumice   # several at once

<code> is any of: an entity code (coyote, coyote-adult-male, realworldassets:mallard-drake), a tree species id (douglasfir,
realworldassets:leaves-grown-douglasfir), a plant (fireweed, lupine, salal, bitterbrush, pricklypear), a ground/rock block
(playa, saltcrust, pumice, cinder-red, wetsand). Resolution order: entity, tree, plant texture folder, soil/stone texture.

How it picks:
  entity  a curated taxon table first (coyote -> wolf, fox; owls and eagles -> redtail hawk; small perching birds -> tree sparrow;
          fowl and waterfowl -> chicken; horses -> vanilla's hooved animals ...), then whatever vanilla animal skins are closest to
          ours in mean colour, lightness spread and saturation. Reports the vanilla entity texture and shape to render.
  tree    vanilla wood families of the same kind (conifer / broadleaf / palm), ranked by leaf + bark colour; the vanilla treegen
          to use as `shaperender.py --compare game:<treegen>` is included.
  plant   vanilla texture of the same kind (flower petals and stems, bushes and cacti, ferns, grasses), ranked by colour and
          saturation (a red forb gets vanilla's red flowers, a yellow one the yellow).
  ground  vanilla soil, sand, gravel, rock textures ranked by colour and texture statistics.

Output per suggestion: vanilla id/path, distance (0 = same colour and statistics), the reason. --json prints a list of
{asset, kind, suggestions:[{vanilla, texture, shape, treegen, distance, why}]} for scripts (sheet.py family specs).
"""
import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mods import MOD_ROOTS, assets_of  # noqa: E402
from texlib import VANILLA  # noqa: E402

VTEX = Path(VANILLA) / "textures"
VSHAPES = Path(VANILLA) / "shapes"
OTEX = [assets_of(r) / "textures" for r in MOD_ROOTS if (assets_of(r) / "textures").exists()]
OENT = [assets_of(r) / "entities" for r in MOD_ROOTS if (assets_of(r) / "entities").exists()]
OSHAPES = [assets_of(r) / "shapes" for r in MOD_ROOTS if (assets_of(r) / "shapes").exists()]

# curated entity pairings: our code word -> vanilla (entity texture glob under textures/entity/animal, label, why)
TAXA = [
    (("coyote", "wolf", "dog", "fox"), [("mammal/wolf/*adult1.png", "game:wolf", "same family, similar build"),
                                         ("mammal/fox/red-male.png", "game:fox", "smaller canid, same palette family")]),
    (("cougar", "bobcat", "lynx", "panther"), [("mammal/hyena/*adult*.png", "game:hyena", "closest vanilla feline-sized predator"),
                                                ("mammal/wolf/*adult1.png", "game:wolf", "predator body and gait")]),
    (("marmot", "pika", "squirrel", "rabbit", "hare", "chipmunk", "rodent", "vole", "mouse"),
     [("mammal/hare/european-male1.png", "game:hare", "small ground mammal"),
      ("mammal/raccoon/*adult*.png", "game:raccoon", "stocky small mammal")]),
    (("horse", "burro", "donkey", "mule", "elk", "deer"), [("mammal/hooved/deer/elk-adult.png", "game:elk", "hooved, vanilla's tall style"),
                                                          ("mammal/hooved/*/*adult*.png", "game:hooved", "hooved animal skin style")]),
    (("seal", "sealion", "elephantseal", "pinniped"), [("mammal/bear/brown-adult1.png", "game:bear", "heavy, short-furred mammal body"),
                                                       ("mammal/raccoon/*adult*.png", "game:raccoon", "dense short fur skin style")]),
]
BIRD_TAXA = [
    (("owl", "eagle", "hawk", "kestrel", "vulture", "falcon", "osprey", "harrier", "condor", "raptor"), "raptor/hawk/hawk-redtail-male1.png", "game:hawk-redtail"),
    (("quail", "turkey", "chicken", "grouse", "pheasant", "goose", "duck", "mallard", "pelican", "gull", "heron", "roadrunner", "dove"), "chicken/hen1.png", "game:chicken"),
]
BIRD_SMALL = ("passerine/treesparrow-adult-male.png", "game:treesparrow")
TREEGEN = {"pine": "scotspine", "larch": "larch", "oak": "englishoak", "maple": "sugarmaple", "birch": "silverbirch", "walnut": "walnut",
           "acacia": "acacia", "kapok": "kapok", "ebony": "ebony", "purpleheart": "purpleheart", "baldcypress": "baldcypress",
           "greenspirecypress": "greenspirecypress"}
CONIFERS = {"pine", "larch", "baldcypress", "greenspirecypress"}


def feat(path):
    """Colour and texture statistics of one texture's opaque pixels: [r, g, b, lightness std, mean sat, mean sat of the 20% most saturated]."""
    a = np.asarray(Image.open(path).convert("RGBA"), np.float64)
    m = a[..., 3] > 16
    if m.sum() < 8:
        return None
    rgb = a[..., :3][m] / 255.0
    l = rgb @ np.array([0.299, 0.587, 0.114])
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    top = np.sort(sat)[-max(1, len(sat) // 5):].mean()
    # colour of the saturated/chromatic part dominates how a flower or bird reads: weight pixels by sat + small floor
    w = sat + 0.05
    col = (rgb * w[:, None]).sum(0) / w.sum()
    return np.array([*col, l.std() * 2, sat.mean(), top])


def dist(f, g):
    w = np.array([1.5, 1.5, 1.5, 0.8, 0.6, 0.6])
    return float(np.sqrt((w * (f - g) ** 2).sum()))


def rank(ours_files, vanilla_files, n, keep=None):
    fs = [f for f in (feat(p) for p in ours_files) if f is not None]
    if not fs:
        return []
    mine = np.mean(fs, 0)
    out = []
    for v in vanilla_files:
        g = feat(v)
        if g is not None:
            out.append((dist(mine, g), v))
    out.sort()
    res, seen = [], set()
    for d, v in out:
        key = keep(v) if keep else v
        if key in seen:
            continue
        seen.add(key)
        res.append((d, v))
        if len(res) == n:
            break
    return res


def vglob(*pats):
    out = []
    for p in pats:
        out += glob.glob(str(VTEX / p), recursive=True)
    return sorted(f for f in set(out) if not f.endswith("-h.png") and "2x2" not in f)


def rel(p):
    return Path(p).relative_to(VTEX).as_posix()


def vanilla_shape_for(tex):
    """The vanilla shape JSON belonging to an entity texture (same folder, best name overlap)."""
    p = Path(rel(tex))
    d = VSHAPES / p.parent
    toks = set(t for t in re.split(r"[-_]|\d+", p.stem) if t)
    c = sorted(d.glob("*.json")) if d.is_dir() else []
    if not c:
        up = VSHAPES / (p.parent.as_posix() + ".json")
        return up.relative_to(VSHAPES).as_posix() if up.exists() else None
    c.sort(key=lambda x: -len(toks & set(re.split(r"[-_]", x.stem))))
    return c[0].relative_to(VSHAPES).as_posix()


# ---------------------------------------------------------------------------------------------------------- resolvers
def strip_code(code):
    code = code.split(":")[-1].lower()
    return [t for t in re.split(r"[-_/]", code) if t]


def find_entity(tokens):
    for root in OENT:
        for f in sorted(root.rglob("*.json")):
            stem = f.stem.lower()
            for t in tokens:
                if stem == t or stem.startswith(t + "-"):
                    return t, f
    return None


def our_entity_textures(name):
    out = []
    for root in OTEX:
        for f in glob.glob(str(root / "entity" / "**" / f"*{name}*" / "*.png"), recursive=True) + \
                glob.glob(str(root / "entity" / "**" / f"{name}*.png"), recursive=True):
            out.append(f)
    return sorted(set(out))


def suggest_entity(name, tokens, n):
    ours = our_entity_textures(name)
    is_bird = any("/entity/bird/" in o.replace("\\", "/") for o in ours) or not ours
    sug = []
    if is_bird:
        hit = next((t for words, t, lab in [(w, t, l) for w, t, l in BIRD_TAXA] if name in words or any(k in name for k in words)), None)
        for words, t, lab in BIRD_TAXA:
            if any(k in name for k in words):
                sug.append((0.0, str(VTEX / "entity" / "animal" / "bird" / t), lab, "curated: same bird group"))
                break
        else:
            sug.append((0.0, str(VTEX / "entity" / "animal" / "bird" / BIRD_SMALL[0]), BIRD_SMALL[1], "curated: small perching bird"))
        pool = vglob("entity/animal/bird/**/*.png")
    else:
        for words, cands in TAXA:
            if any(k == name or k in name for k in words):
                for pat, lab, why in cands:
                    fs = vglob("entity/animal/" + pat)
                    if fs:
                        sug.append((0.0, fs[0], lab, "curated: " + why))
                break
        pool = vglob("entity/animal/mammal/**/*.png")
    for d, v in rank(ours, pool, n + 3, keep=lambda p: Path(p).parent.as_posix()):
        sug.append((d, v, "game:" + Path(v).parent.name, "closest skin by colour and contrast"))
    out, seen = [], set()
    for d, v, lab, why in sug:
        if lab in seen:
            continue
        seen.add(lab)
        if d == 0.0 and ours:
            g = feat(v)
            f = [x for x in (feat(o) for o in ours) if x is not None]
            d = dist(np.mean(f, 0), g) if g is not None and f else 0.0
        out.append({"vanilla": lab, "texture": rel(v), "shape": vanilla_shape_for(v), "distance": round(d, 3), "why": why})
        if len(out) == n:
            break
    return "bird" if is_bird else "mammal", out


def find_tree(tokens):
    for root in OTEX:
        for t in tokens:
            if (root / "block" / "tree" / t).is_dir():
                return t, root / "block" / "tree" / t
    return None


def species_kind(sid):
    f = HERE / "species" / f"{sid}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("kind", "")
    except Exception:
        return ""


def suggest_tree(sid, d, n):
    kind = species_kind(sid)
    ours = [str(d / x) for x in ("leaves-large.png", "bark.png") if (d / x).exists()]
    woods = sorted(set(re.sub(r"\d*\.png$", "", Path(f).name) for f in vglob("block/plant/leaves/large/*.png")))
    woods = [w for w in woods if w in TREEGEN]
    conifer = kind == "conifer"
    cands = [w for w in woods if (w in CONIFERS) == conifer] or woods
    fs = [f for f in (feat(p) for p in ours) if f is not None]
    mine = np.mean(fs, 0) if fs else None
    scored = []
    for w in cands:
        vf = vglob(f"block/plant/leaves/large/{w}1.png", f"block/wood/bark/{w}.png")
        g = [x for x in (feat(p) for p in vf) if x is not None]
        scored.append((dist(mine, np.mean(g, 0)) if g and mine is not None else 9.0, w, vf))
    scored.sort()
    out = [{"vanilla": f"game:{w}", "texture": rel(vf[0]) if vf else None, "shape": None, "treegen": f"game:{TREEGEN[w]}",
            "distance": round(dd, 3), "why": f"{'conifer' if conifer else kind or 'broadleaf'}: leaf and bark colour"} for dd, w, vf in scored[:n]]
    return kind or "tree", out


def our_plant_dirs(token):
    out = []
    for root in OTEX:
        pr = root / "block" / "plant"
        for f in glob.glob(str(pr / "**" / f"{token}*"), recursive=True):
            out.append(Path(f))
    return sorted(set(out))


def suggest_plant(token, n):
    hits = our_plant_dirs(token)
    if not hits:
        return None
    files = []
    for h in hits:
        files += [str(h)] if h.is_file() else [str(x) for x in sorted(h.rglob("*.png")) if not x.name.endswith("-h.png")]
    relp = Path(hits[0]).as_posix()
    sub = relp.split("block/plant/")[1].split("/")[0]
    petals = [f for f in files if "petal" in f or "bloom" in f] or files
    if sub in ("herb", "flower"):
        kind, pool = "flower", vglob("block/plant/flower/petal/*.png", "block/plant/flower/stem/*.png")
        mine_files = petals
    elif sub in ("shrub", "berrybush", "desert"):
        kind = "shrub"
        pool = vglob("block/plant/berrybush/**/*.png", "block/plant/cactus/*.png", "block/plant/barrelcactus/*.png", "block/plant/croton/**/*.png")
        mine_files = files
    elif sub == "fern":
        kind, pool, mine_files = "fern", vglob("block/plant/fern/*.png", "block/plant/ferntree/*.png"), files
    elif sub in ("grass", "reeds"):
        kind, pool, mine_files = "grass", vglob("block/plant/tallgrass/**/*.png", "block/plant/reeds/**/*.png"), files
    else:
        kind, pool, mine_files = "plant", vglob("block/plant/herb/**/*.png", "block/plant/flower/**/*.png", "block/plant/fern/*.png"), files
    res = rank(mine_files, pool, n, keep=lambda p: re.sub(r"\d+\.png$", "", rel(p)))
    return kind, [{"vanilla": "game:" + re.sub(r"\.png$", "", rel(v).replace("block/plant/", "")), "texture": rel(v), "shape": None,
                   "distance": round(d, 3), "why": "closest vanilla " + kind + " texture by colour and saturation"} for d, v in res]


def suggest_ground(token, n):
    files = []
    for root in OTEX:
        files += glob.glob(str(root / "block" / "**" / f"*{token}*.png"), recursive=True)
    files = [f for f in files if "/tree/" not in f.replace("\\", "/") and "/plant/" not in f.replace("\\", "/")]
    if not files:
        return None
    pool = vglob("block/soil/*.png", "block/soil/forest/forestsoil*.png", "block/stone/sand/*.png", "block/stone/gravel/*.png",
                 "block/clay/*.png", "block/stone/rock/*1.png", "block/stone/cobblestone/*.png", "block/stone/rubble/*.png")
    pool = [p for p in pool if not any(k in p for k in ("fert", "bones"))]
    res = rank(files, pool, n, keep=lambda p: re.sub(r"\d*\.png$", "", rel(p)))
    return "ground", [{"vanilla": "game:" + re.sub(r"\d*\.png$", "", rel(v).replace("block/", "")), "texture": rel(v), "shape": None,
                       "distance": round(d, 3), "why": "closest vanilla ground texture by colour and contrast"} for d, v in res]


def nearest(code, n=3):
    tokens = strip_code(code)
    e = find_entity(tokens)
    if e:
        kind, s = suggest_entity(e[0], tokens, n)
        return {"asset": code, "kind": "entity/" + kind, "suggestions": s}
    t = find_tree(tokens)
    if t:
        kind, s = suggest_tree(t[0], t[1], n)
        return {"asset": code, "kind": "tree/" + kind, "suggestions": s}
    for tok in tokens:
        r = suggest_plant(tok, n)
        if r:
            return {"asset": code, "kind": "plant/" + r[0], "suggestions": r[1]}
    for tok in reversed(tokens):
        r = suggest_ground(tok, n)
        if r:
            return {"asset": code, "kind": r[0], "suggestions": r[1]}
    return {"asset": code, "kind": "unknown", "suggestions": []}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("code", nargs="+")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    res = [nearest(c, a.n) for c in a.code]
    if a.json:
        print(json.dumps(res, indent=1))
        return
    for r in res:
        print(f"{r['asset']}  [{r['kind']}]")
        if not r["suggestions"]:
            print("   no match: not an entity, tree, plant or ground texture of ours")
        for i, s in enumerate(r["suggestions"], 1):
            extra = (f"  shape {s['shape']}" if s.get("shape") else "") + (f"  treegen {s['treegen']}" if s.get("treegen") else "")
            print(f"   {i}. {s['vanilla']:28s} d {s['distance']:.2f}  {s['texture']}{extra}\n      {s['why']}")


if __name__ == "__main__":
    main()
