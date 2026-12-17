"""Generates the treegen JSON of most species (realworldassets/assets/realworldassets/worldgen/treegen/<id>-{young,mature,old}.json) the way
vanilla Vintage Story builds its trees, scaled to our 1:1 heights (style pass "form", docs/vegetation/reviews/style-form-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/species/_form_treegen.py [species ...]     (no argument: all)

The files are generated: edit the table at the bottom, not the JSON. Afterwards run make_tree.py <id> --no-textures for each species
(it rewrites the <id>-sapling generator from the young one) and validate.py.

How vanilla builds its trees (read from G:/Games/Vintagestory/assets/survival/worldgen/treegen, measured with treepreview.py):
  * one 1 x 1 trunk of logs (log while its width is 0.3 or more), thinning to branchy leaves and leaves at the top;
  * the crown is ONE tier of limbs (conifers: fir, larch, scotspine) or a limb tier with a second tier of twigs on every limb
    (oak, maple, birch): a limb is a short run of logs at the trunk, then branchy leaves, then leaves, so most of a crown is
    leaves and branchy leaves with only a few log stubs inside it;
  * conifer whorls are dense (spacing 0.01, 8 limbs a whorl) and start low (fir: foliage to 0.11 of the height), so the crown is
    a solid cone; the crown is wider than half the height; the silhouette edge is ragged by a few single blocks;
  * oak crowns are solid domes (1 to 4% holes); logs are 1 to 3 per layer.
Our trees keep each species' height and crown width (docs/vegetation/species/<id>.md) but are built from these archetypes:
  fir   vanilla fir (dense whorls of limbs, drooping a little): spruces, firs, hemlocks, cedars, Douglas-fir
  larch vanilla larch (fir with upturned limb tips)
  pine  vanilla scotspine (layered whorls of thicker limbs with bare gaps): the pines
  oak   vanilla englishoak (a dome: limbs from a third of the height, each with a tier of twigs)
  maple vanilla sugarmaple and silverbirch (oval crown, limbs steeply up)
The limb length (its widthLoss) is fitted so the crown reaches the species' width W.
"""
import json
import math
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import treepreview as tp  # noqa: E402
from mods import CONTENT  # noqa: E402

OUT = CONTENT / "worldgen" / "treegen"


def nat(avg, var=0.0, dist=None):
    d = {}
    if dist:
        d["dist"] = dist
    d["avg"] = round(avg, 4)
    d["var"] = round(var, 4)
    return d


def lin(f):
    return {"transform": "linear", "factor": round(f, 4)}


# ------------------------------------------------------------------------------------------------------------ archetypes
def _trunk(wl, p):
    t = {"widthloss": round(wl, 4), "dieAt": nat(p.get("die", 0.001), p.get("dievar", 0))}
    t["branchStart"] = nat(p["bs"], p.get("bsv", 0.05), "gaussian")
    sp = p["spabs"] / p["H"] if "spabs" in p else p["sp"]  # spabs: a whorl every spabs blocks of height
    t["branchSpacing"] = nat(sp, p.get("spv", sp / 4))
    t["branchVerticalAngle"] = nat(p["ang"], p.get("angv", 0.3), "gaussian")
    # hvar: limbs only within +-hvar of the trunk's own (random) heading, which a lean also follows: a windswept, one-sided
    # crown (shore pine on the coast); default all round
    t["branchHorizontalAngle"] = {"avg": 0, "var": round(p.get("hvar", 3.1415), 4)}
    t["branchWidthMultiplier"] = nat(p["bwm"], p.get("bwmv", 0))  # bwmv: limb length jitter (needs bwe 0: an evolve fixes it per tree)
    if p.get("bwe"):
        # bwet: another evolve transform for the limb width share (e.g. "quadratic": the longest limbs high in the crown, a
        # dome or oval rather than the cone a linear share gives tall maples); default linear, other species unchanged
        t["branchWidthMultiplierEvolve"] = lin(p["bwe"]) if "bwet" not in p else \
            {"transform": p["bwet"], "factor": round(p["bwe"], 4)}
    t["branchQuantity"] = nat(p["bq"], p.get("bqv", 0))
    if p.get("bqe"):
        t["branchQuantityEvolve"] = lin(p["bqe"])
    if p.get("bwlmul"):
        t["branchWidthLossMul"] = p["bwlmul"]
    if p.get("lean"):
        t["angleVert"] = nat(p["lean"], p.get("leanv", 0.1))
    if p.get("nod"):  # a nodding leader: the trunk bends over only near its top (quadratic in the share of its length)
        t["angleVertEvolve"] = {"transform": "quadratic", "factor": round(p["nod"], 4)}
    return t


def build(arch, H, p, bwl):
    arch_ = arch
    """The generator dict for height H (blocks at size 1) with limb widthLoss bwl."""
    S0 = H * p["wl"] if "wl" in p else max(H * 0.044, p.get("smin", 0.7))
    # a thinner trunk: its limbs start below 0.3 wide, so they are branchy leaves and leaves, not bare logs poking out of the crown
    S0 = min(S0, p.get("smax", 1.15 if arch in ("fir", "larch", "pine") else (0.65 if arch == "maple" else 0.8)))
    wl = S0 / H
    S = S0 * p.get("hs", 1.0)
    cfg = {"sizeMultiplier": round(S, 4)}
    if p.get("yoff"):
        cfg["yOffset"] = p["yoff"]
    t = _trunk(wl, dict(p, H=H))
    trunks = [t]
    if p.get("quad"):  # a 2 x 2 bole, as vanilla's oldenglishoak and redwoodpine: three stems that stop lower and have no limbs
        qw = p["quad"]
        if p.get("quadtop") is not None:
            # the game gives every trunk the FIRST trunk's dieAt (VSEssentials TreeGen.GrowTree), so a thinner stem runs on as
            # branchy leaves and leaves for 0.3 / widthloss blocks after its logs end: a leaf sleeve round a bare bole. quadtop
            # (a fraction of the height, the crown base) sets the stems' width so their logs reach it and the leafy tail
            # hides inside the crown. Off (None) by default: other species' generators are unchanged.
            qw = round(min(1.0, p["quadtop"] + 0.3 / S), 4)
        for dx, dz in ((1.5, 0.5), (0.5, 1.5), (1.5, 1.5)):
            trunks.append({"inherit": {"from": 0, "skip": ["dx", "dz", "widthMultiplier", "branchQuantity", "dieAt"]},
                           "dx": dx, "dz": dz, "widthMultiplier": qw, "branchQuantity": {"avg": 0, "var": 0},
                           "dieAt": nat(p.get("quaddie", 0.002))})
        t["dx"] = 0.5
        t["dz"] = 0.5
    for st in p.get("stems", ()):  # multi-stem trees (vanilla's acacia style): (dx, dz, widthMultiplier, lean, horizontal angle)
        dx, dz, wm, lean, ah = st
        trunks.append({"inherit": {"from": 0, "skip": ["dx", "dz", "widthMultiplier", "angleVert", "angleHori", "dieAt"]},
                       "dx": dx, "dz": dz, "widthMultiplier": wm, "angleVert": nat(lean, 0.05), "angleHori": nat(ah, 0.4),
                       "dieAt": nat(p.get("die", 0.001) + 0.02, 0)})
    if p.get("stems"):
        t["dx"] = 0.5
        t["dz"] = 0.5
        t["angleVert"] = nat(p.get("lean0", 0.1), 0.04)
        # ah0: the first stem's lean direction (radians), so a multi-stem tree's stems can all lean apart from the base and
        # never cross into a loop; off by default (the game then picks it at random), other species unchanged
        if p.get("ah0") is not None:
            t["angleHori"] = nat(p["ah0"], p.get("ah0v", 0.3))
    # twin (a distance in blocks, e.g. 0.5): a leaning 1-wide stem steps sideways a block at a time and its blocks meet only
    # at the edges (a floating staircase). Each leaning stem, the first trunk too (with ah0), gets a limbless twin this far
    # behind it along its lean, with the same width, lean and a fixed heading, so the steps join face to face (as the
    # conifer-pine agent did by hand for gray pine). Off by default: other species unchanged
    if p.get("twin") and p.get("stems"):
        tw = p["twin"]
        leaners = [(0.5, 0.5, 1.0, p.get("lean0", 0.1), p.get("ah0"))] + list(p["stems"])
        for k, (dx, dz, wm, lean, ah) in enumerate(leaners):
            if ah is None:
                continue
            if k == 0:
                t["angleHori"] = nat(ah, 0)
                t["angleVert"] = nat(lean, 0)
            else:
                trunks[k + (3 if p.get("quad") else 0)]["angleHori"] = nat(ah, 0)
                trunks[k + (3 if p.get("quad") else 0)]["angleVert"] = nat(lean, 0)
            trunks.append({"inherit": {"from": 0, "skip": ["dx", "dz", "widthMultiplier", "angleVert", "angleHori", "branchQuantity",
                                                           "dieAt"]},
                           "dx": round(dx - tw * math.cos(ah), 4), "dz": round(dz - tw * math.sin(ah), 4), "widthMultiplier": wm,
                           "angleVert": nat(lean, 0), "angleHori": nat(ah, 0), "branchQuantity": {"avg": 0, "var": 0},
                           "dieAt": nat(p.get("die", 0.001) + 0.02, 0)})
    # lstems [(widthMultiplier, heading, bend), ...]: limb stems for a trunk whose logs would otherwise end as a bare post inside
    # the crown (shore pine). Each is a trunk from the bole's own spot, upright at first and bending out on a fixed heading
    # (quadratic angleVertEvolve: the angle from vertical is (bend * share of its length)^2), so it shares the bole and leaves
    # it in the top third; a widthMultiplier above 1 runs its logs past the bole's log top, so the bole ends in a fork of short
    # limb logs, each tapering on to branchy leaves and leaves. Each has a limbless twin 0.45 behind it along its heading so
    # its sideways steps join face to face, and lsq limbs (from lsbs of its length, every lssp). Off by default
    if p.get("lstems"):
        t["dx"] = 0.5
        t["dz"] = 0.5
        # lscap: the bend stops at this angle (the game clamps an evolve's result to its maxvalue), so past the fork a stem
        # steps sideways at most once per 1 / tan(lscap) blocks; lsa: each stem's base sits this far out along its heading,
        # lstw its twin's distance behind (default 0.45), and lslt adds a leaf twin (NoLogs) that far behind: it lags a level
        # more at every step and leaves a leaf on the step's open log top; lsld one ahead (below). All off by default
        a, tw = p.get("lsa", 0.0), p.get("lstw", 0.45)
        for wm, ah, f in p["lstems"]:
            ev = {"transform": "quadratic", "factor": f}
            if p.get("lscap") is not None:
                ev["maxvalue"] = p["lscap"]
            parts = [(round(0.5 + a * math.cos(ah), 4) if a else 0.5, round(0.5 + a * math.sin(ah), 4) if a else 0.5, p.get("lsq", 1.5), False),
                     (round(0.5 + (a - tw) * math.cos(ah), 4), round(0.5 + (a - tw) * math.sin(ah), 4), 0, False)]
            if p.get("lslt"):
                parts.append((round(0.5 + (a - p["lslt"]) * math.cos(ah), 4), round(0.5 + (a - p["lslt"]) * math.sin(ah), 4), 0, True))
            if p.get("lsld"):  # a leaf twin that far AHEAD: it steps a level early and leaves a leaf under each step's log
                parts.append((round(0.5 + (a + p["lsld"]) * math.cos(ah), 4), round(0.5 + (a + p["lsld"]) * math.sin(ah), 4), 0, True))
            for ddx, ddz, bq, leafy in parts:
                st = {"inherit": {"from": 0, "skip": ["dx", "dz", "widthMultiplier", "angleVert", "angleHori", "angleVertEvolve",
                                                      "branchQuantity", "branchStart", "branchSpacing"]},
                      "dx": ddx, "dz": ddz, "widthMultiplier": wm, "angleVert": nat(0), "angleHori": nat(ah),
                      "angleVertEvolve": ev, "branchQuantity": nat(bq, 0.4 if bq else 0),
                      "branchStart": nat(p.get("lsbs", 0.55), 0.05), "branchSpacing": nat(p.get("lssp", 0.15), 0.04)}
                if bq and p.get("lsang") is not None:  # lsang: the stems' own limb angle (rising, so a limb off a leaning stem touches it)
                    st["inherit"]["skip"].append("branchVerticalAngle")
                    st["branchVerticalAngle"] = nat(p["lsang"], 0.1, "gaussian")
                if leafy:  # (the game's inherit copies every field not skipped, NoLogs too)
                    st["inherit"]["skip"].append("NoLogs")
                    st["NoLogs"] = True
                trunks.append(st)
    cfg["trunks"] = trunks
    if arch in ("fir", "larch", "pine"):
        cfg["branches"] = [{
            "widthLoss": round(bwl, 4), "gravityDrag": p.get("drag", 0.08),
            "branchStart": nat(1.25, 0.1), "branchSpacing": nat(0, 0),
            "branchVerticalAngle": nat(1.57, 0.5), "branchHorizontalAngle": {"avg": 0, "var": 3.1415},
            "branchQuantity": nat(1, 0), "branchWidthMultiplier": nat(0.4, 0)}]
        # (TreeGen measures a branch's progress from the tree's origin, not the limb's base, so every limb high in the crown
        # passes its branchStart (1.25) at once and sprouts twigs; the options below steer those twigs)
        if p.get("thv") is not None:
            # thv: twigs point back along their limb (heading pi +- thv) instead of anywhere round it. A twig starts up to 0.5
            # block OUT along its limb, so stepping back toward the trunk keeps it within a block per axis of the limb (it
            # always touches it), with the twigs still level, as vanilla's layered pads. Off by default
            cfg["branches"][0]["branchHorizontalAngle"] = {"avg": 3.1416, "var": round(p["thv"], 4)}
        if p.get("tip"):
            cfg["branches"][0]["angleVertEvolve"] = lin(p["tip"])
    elif arch == "oak":
        cfg["branches"] = [{
            "widthLoss": round(bwl, 4), "gravityDrag": p.get("drag", 0.0),
            "branchStart": nat(p.get("sbs", 0.0), 0), "branchSpacing": nat(p.get("ssp", 0.01), 0),
            "branchVerticalAngle": nat(p.get("sang", 1.1), 0.2), "branchHorizontalAngle": {"avg": 0, "var": 3.1415},
            "branchQuantity": nat(p.get("sbq", 1), 0), "branchWidthMultiplier": nat(p.get("sbw", 0.5), 0)},
            {"widthLoss": round(p.get("twig", 0.1), 4), "branchStart": nat(2, 0)}]
    elif arch == "maple":
        cfg["branches"] = [{
            "widthLoss": round(bwl, 4), "gravityDrag": p.get("drag", 0.1), "dieAt": nat(0.001, 0),
            "branchStart": nat(p.get("sbs", 0.1), 0.01), "branchSpacing": nat(p.get("ssp", 0.1), 0),
            "branchVerticalAngle": nat(p.get("sang", 0.5), 0.2, "inversegaussian"),
            "branchHorizontalAngle": {"avg": 0, "var": 3.1415},
            "branchQuantity": nat(p.get("sbq", 1), 0), "branchWidthMultiplier": nat(p.get("sbw", 0.6), 0)}]
    return cfg


def measure(cfg, seeds=(1, 2, 3, 4)):
    ws, hs = [], []
    for sd in seeds:
        b, _ = tp.grow(cfg, 1.0, seed=sd)
        xs = [k[0] for k in b]
        zs = [k[2] for k in b]
        ws.append(max(max(xs) - min(xs), max(zs) - min(zs)) + 1)
        hs.append(max(k[1] for k in b) + 1)
    return statistics.mean(ws), statistics.mean(hs)


def fit(arch, H, W, p):
    """Bisects the limb widthLoss (log scale) until the crown width matches W."""
    lo, hi = 0.004, 0.4
    for _ in range(14):
        mid = math.sqrt(lo * hi)
        w, _h = measure(build(arch, H, p, mid))
        if w > W:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


# ------------------------------------------------------------------------------------------------------------ writing
def fmt(v, ind=1):
    pad = "\t" * ind
    if isinstance(v, dict):
        if all(not isinstance(x, (dict, list)) for x in v.values()):
            return "{ " + ", ".join(f"{k}: {fmt(x)}" for k, x in v.items()) + " }"
        items = [f"{pad}\t{k}: {fmt(x, ind + 1)}" for k, x in v.items()]
        return "{\n" + ",\n".join(items) + f"\n{pad}}}"
    if isinstance(v, list):
        if all(not isinstance(x, (dict, list)) for x in v):
            return "[" + ", ".join(fmt(x) for x in v) + "]"
        return "[" + ", ".join(fmt(x, ind) for x in v) + "]"
    if isinstance(v, str):
        return json.dumps(v)
    return json.dumps(v)


def write(sid, size, comment, cfg, extra_blocks=None):
    blocks = {"logBlockCode": f"realworldassets:log-grown-{sid}-ud", "leavesBlockCode": f"realworldassets:leaves-grown-{sid}",
              "leavesBranchyBlockCode": f"realworldassets:leavesbranchy-grown-{sid}", "mossDecorCode": "game:attachingplant-spottymoss"}
    spec = json.loads((HERE / f"{sid}.json").read_text(encoding="utf-8"))
    if spec.get("resin"):  # resinous conifer: 1 log in 100 is a resin log, as vanilla's fir (make_tree.py makes the block)
        blocks["otherLogBlockCode"] = f"realworldassets:logresin-resin-{sid}-ud"
        blocks["otherLogChance"] = spec.get("resinChance", 0.01)
    cfg = dict(cfg)
    cfg["treeBlocks"] = blocks
    lines = ["{"] + ["\t// " + c for c in comment]
    keys = list(cfg.keys())
    for i, k in enumerate(keys):
        v = cfg[k]
        if k in ("trunks", "branches"):
            body = ",\n".join("\t\t" + fmt(x, 2) for x in v)
            lines.append(f"\t{k}: [\n{body}\n\t]" + ("," if i < len(keys) - 1 else ""))
        else:
            lines.append(f"\t{k}: {fmt(v)}" + ("," if i < len(keys) - 1 else ""))
    lines.append("}")
    (OUT / f"{sid}-{size}.json").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


# ------------------------------------------------------------------------------------------------------------ the table
# per species: arch, doc line, and per size class (H blocks at size 1, W crown width, parameters). Parameters:
#   bs crown start (fraction of the height), sp whorl spacing, bq limbs a whorl, bwm/bwe limb width share (+ growth to the top),
#   ang limb angle (1.57 level), drag droop, tip limb tips turning up, quad 2 x 2 bole (width of the three extra stems)
CONIFER_SIZES = "0.8-1.2 / 0.85-1.15 / 0.95-1.2"
SPECIES = {}


def sp_(sid, arch, name, note, sizes):
    SPECIES[sid] = dict(arch=arch, name=name, note=note, sizes=sizes)


exec((HERE / "_form_table.py").read_text(encoding="utf-8"))


def make(sid):
    s = SPECIES[sid]
    for size, (H, W, p) in s["sizes"].items():
        p = dict(p)
        if p.pop("hand", False):  # a hand-built generator (its file says how): the table row is kept for the record only
            print(f"{sid}-{size}: hand-built, left alone")
            continue
        arch = p.pop("arch", s["arch"])  # a size class may use another archetype (e.g. a young juniper's cone); default the species'
        bwl = fit(arch, H, W, p)
        cfg = build(arch, H, p, bwl)
        w, h = measure(cfg)
        for _ in range(3):  # limbs that thin the trunk (branchWidthLossMul) shorten the tree: scale the trunk width up
            if abs(h - H) <= 0.6:
                break
            p["hs"] = p.get("hs", 1.0) * H / h
            bwl = fit(arch, H, W, p)
            cfg = build(arch, H, p, bwl)
            w, h = measure(cfg)
        label = {"young": "about 50 years", "mature": "about 100 years", "old": "old growth"}[size]
        comment = [f"{s['name']}, {label} (docs/vegetation/species/{sid}.md): {H} m at size 1, crown {W} m wide; {s['note']}",
                   "Built the vanilla way (tools/assets/species/_form_treegen.py, archetype " + arch + "): one 1 x 1 log trunk, one",
                   "dense tier of limbs fitted to the crown width, so most of the crown is leaves and branchy leaves.",
                   f"Height in blocks = size * sizeMultiplier / widthloss (size from the roster)."]
        write(sid, size, comment, cfg)
        print(f"{sid}-{size}: target {H} x {W}, got {h:.0f} x {w:.0f}, limb widthLoss {bwl:.4f}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--out" in args:  # write somewhere else (to compare before replacing the real files)
        i = args.index("--out")
        OUT = Path(args[i + 1])
        OUT.mkdir(parents=True, exist_ok=True)
        del args[i:i + 2]
    only = args or list(SPECIES)
    for sid in only:
        make(sid)
