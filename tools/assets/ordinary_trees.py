#!/usr/bin/env python3
"""Checks the climate envelopes the Flora & Fauna pack gives its trees in ordinary (vanilla) worlds.

Every worldgen/rw-trees/<species>.json has an `ordinary` object (weight, minTemp/maxTemp, minRain/maxRain, minForest/maxForest,
minHeight/maxHeight, sizeWeights) next to the `trial` one. In an ordinary world the pack adds those to vanilla's own tree list
(worldgen/treengenproperties.json), one variant per size class with the species' weight split by the size weights, the way
TreeRoster.MakeVariant does. This script evaluates the pick the game makes (WgenTreeSupplier.GetRandomGenForClimate) over a grid
of climates, so the weights and envelopes can be tuned in seconds:

    python tools/assets/ordinary_trees.py            share matrix, coverage and the verdict
    python tools/assets/ordinary_trees.py --detail   also the top species of every climate

The game picks by a fitness per variant (1 minus the mean of five distances to the middle of the variant's ranges, times the
weight / 100) after a random rejection of variants whose distance is over the edge of a range; the script uses the expected
value of that pick instead of random draws. Temperature and rain are the values at the spot (Climate.GetScaledAdjustedTemperature
and GetRainFall: the sea-level climate lowered by 1 degree per 6.4 blocks above the sea (110) and raised by half a unit of rain
per block), height is y / world height (256).

Fails (exit 1) when a species is nowhere picked, when our trees are more than 65 % of the picks in a climate where vanilla has
trees of its own, or when redwood and giant sequoia together are more than 3 % of the picks anywhere.
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vsjson  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ROSTER = ROOT / "realworldassets" / "assets" / "realworldassets" / "worldgen" / "rw-trees"
sys.path.append(str(Path(__file__).resolve().parents[1]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
VANILLA = vs_root() / "assets/survival/worldgen/treengenproperties.json"

SEA, WORLD_HEIGHT = 110, 256
TEMPS = list(range(-15, 36, 5))
RAINS = list(range(20, 241, 20))
GROUNDS = {"low": 118, "high": 170}  # y of the pick: a beach or lowland, and a hill
FORESTS = (80, 150, 220)
MAX_SHARE = 0.65
MAX_SEQUOIA = 0.03
MIN_VANILLA = 1.0  # vanilla's total fitness below which a climate has no real vanilla tree population (a fraction of the 2-3 it has in temperate land)
RARE = ("redwood", "giantsequoia")
MIN_PICK = 0.002  # a species is picked in a climate when it has at least this share of the picks


class Variant:
    def __init__(self, name, weight, t0, t1, r0, r1, f0, f1, h0, h1, ft0=0, ft1=255):
        self.name, self.weight = name, weight
        # the same mid and range (half the width, 1 when empty) as TreeVariant.AfterDeserialization
        self.t = ((t0 + t1) // 2, (t1 - t0) / 2 or 1.0)
        self.r = ((r0 + r1) // 2, (r1 - r0) / 2 or 1.0)
        self.f = ((f0 + f1) // 2, (f1 - f0) / 2 or 1.0)
        self.ft = ((ft0 + ft1) // 2, (ft1 - ft0) / 2 or 1.0)
        self.h = ((h0 + h1) / 2, (h1 - h0) / 2 or 1.0)


def load_vanilla():
    out = []
    for g in vsjson.load(VANILLA)["treegens"]:
        out.append(Variant(g["Generator"].split(":")[-1], g.get("Weight", 0), g.get("MinTemp", -40), g.get("MaxTemp", 40),
                           g.get("MinRain", 0), g.get("MaxRain", 255), g.get("MinForest", 0), g.get("MaxForest", 255),
                           g.get("MinHeight", 0.0), g.get("MaxHeight", 1.0), g.get("MinFert", 0), g.get("MaxFert", 255)))
    return out


def load_ours():
    """[Variant], one per size class with a weight, and the problems found in the files."""
    out, problems, species = [], [], []
    for f in sorted(ROSTER.glob("*.json")):
        d = vsjson.load(f)
        o = d.get("ordinary")
        species.append(f.stem)
        if o is None:
            problems.append(f"{f.name}: no `ordinary` climate")
            continue
        sw = {k: v for k, v in (o.get("sizeWeights") or {}).items() if k in d["sizes"] and v > 0}
        total = sum(sw.values())
        if total <= 0 or o.get("weight", 0) <= 0:
            problems.append(f"{f.name}: ordinary has no weight or no size weights")
            continue
        for size, w in sw.items():
            out.append(Variant(f.stem, o["weight"] * w / total, o.get("minTemp", -40), o.get("maxTemp", 40), o.get("minRain", 0),
                               o.get("maxRain", 255), o.get("minForest", 0), o.get("maxForest", 255), o.get("minHeight", 0.0),
                               o.get("maxHeight", 1.0)))
    return out, problems, species


def rain_at(rain, y):
    return max(0, min(255, rain + (y - SEA) // 2 + 5 * max(0, min(8, 8 + SEA - y))))


def temp_at(temp, y):
    """The sea-level climate temperature (degrees) as the game's int climate value, cooled by the height, back in degrees."""
    unscaled = max(0, min(255, int((temp + 20) * 4.25)))
    return max(-20, min(40, int((unscaled - (y - SEA) / 1.5) / 4.25) - 20))


def fertility(rain, temp, pos_rel):
    descaled = max(0, min(255, int((temp + 20) * 4.25)))
    n = min(255.0, rain / 2 + max(0.0, rain * descaled / 512))
    n2 = 1 - max(0.0, (80 - n) / 80)
    return int(max(0.0, n - max(0.0, 50 * (pos_rel - 0.5)) * n2))


def picks(variants, temp_sea, rain_sea, forest, y):
    """{species: expected weight in the pick} at one spot."""
    rain, temp = rain_at(rain_sea, y), temp_at(temp_sea, y)
    fert = fertility(rain, temp, (y - SEA) / (WORLD_HEIGHT - SEA))
    out = {}
    for v in variants:
        d = (abs(fert - v.ft[0]) / v.ft[1], abs(rain - v.r[0]) / v.r[1], abs(temp - v.t[0]) / v.t[1],
             abs(forest - v.f[0]) / v.f[1], abs(y / WORLD_HEIGHT - v.h[0]) / v.h[1])
        reject = sum(max(0.0, 1.2 * x * x - 1) for x in d)
        if reject >= 1:
            continue
        fit = max(0.0, min(1.0, 1 - sum(d) / 5)) * v.weight / 100
        out[v.name] = out.get(v.name, 0.0) + fit * (1 - reject)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--detail", action="store_true", help="print the top species of every climate")
    args = ap.parse_args()

    vanilla = load_vanilla()
    ours, problems, species = load_ours()
    best = {s: 0.0 for s in species}
    worst = (0.0, None)
    rare_worst = (0.0, None)
    cells = {}
    for ground, y in GROUNDS.items():
        for t in TEMPS:
            for r in RAINS:
                shares, tops = [], {}
                for forest in FORESTS:
                    o, v = picks(ours, t, r, forest, y), picks(vanilla, t, r, forest, y)
                    so, sv = sum(o.values()), sum(v.values())
                    for k, x in o.items():
                        tops[k] = tops.get(k, 0.0) + x
                        if so + sv > 0:
                            best[k] = max(best[k], x / (so + sv))
                    share = so / (so + sv) if so + sv > 0 else None
                    shares.append((share, sv, so))
                    if share is not None:
                        if sv >= MIN_VANILLA and share > worst[0]:
                            worst = (share, (ground, t, r, forest))
                        rare = sum(o.get(k, 0.0) for k in RARE) / (so + sv)
                        if rare > rare_worst[0]:
                            rare_worst = (rare, (ground, t, r, forest))
                cells[(ground, t, r)] = (shares, tops)

    for ground in GROUNDS:
        print(f"\nour share of the picks (%), {ground} ground (y {GROUNDS[ground]}), mean over forest {FORESTS}; . = no trees at all, "
              f"v = vanilla has none; columns = sea-level rain")
        print("temp  " + "".join(f"{r:>5}" for r in RAINS))
        for t in TEMPS:
            row = []
            for r in RAINS:
                shares, _ = cells[(ground, t, r)]
                tot_o = sum(s[2] for s in shares)
                tot_v = sum(s[1] for s in shares)
                if tot_o + tot_v <= 0:
                    row.append(f"{'.':>5}")
                elif tot_v / len(shares) < MIN_VANILLA:
                    row.append(f"{'v' + str(round(100 * tot_o / (tot_o + tot_v))):>5}")
                else:
                    row.append(f"{round(100 * tot_o / (tot_o + tot_v)):>5}")
            print(f"{t:>4}  " + "".join(row))
    if args.detail:
        for (ground, t, r), (shares, tops) in cells.items():
            if tops:
                top = sorted(tops.items(), key=lambda kv: -kv[1])[:4]
                tot = sum(tops.values())
                print(f"{ground:>4} {t:>3} C rain {r:>3}: " + ", ".join(f"{k} {round(100 * x / tot)}%" for k, x in top))

    # the temperate yardstick: where most of the West Coast species live
    temperate = [cells[("low", t, r)][0] for t in (5, 10, 15) for r in (100, 120, 140, 160, 180)]
    vals = [sum(s[2] for s in sh) / max(1e-9, sum(s[2] + s[1] for s in sh)) for sh in temperate]
    print(f"\ntemperate lowland (5-15 C, rain 100-180): our share {round(100 * min(vals))}-{round(100 * max(vals))} %, "
          f"mean {round(100 * sum(vals) / len(vals))} %")

    bad = list(problems)
    for s in species:
        if best[s] < MIN_PICK:
            bad.append(f"{s}: not picked in any climate (best share {100 * best[s]:.2f} %)")
    if worst[0] > MAX_SHARE:
        bad.append(f"ours are {100 * worst[0]:.0f} % of the picks at {worst[1]} (limit {100 * MAX_SHARE:.0f} %)")
    if rare_worst[0] > MAX_SEQUOIA:
        bad.append(f"redwood + giant sequoia are {100 * rare_worst[0]:.1f} % of the picks at {rare_worst[1]} (limit {100 * MAX_SEQUOIA:.0f} %)")
    print(f"most of ours anywhere vanilla has trees: {100 * worst[0]:.0f} % at {worst[1]}; redwood+sequoia at most {100 * rare_worst[0]:.1f} %")
    print("least picked species: " + ", ".join(f"{k} {100 * v:.1f}%" for k, v in sorted(best.items(), key=lambda kv: kv[1])[:8]))
    for b in bad:
        print("FAIL:", b)
    if bad:
        return 1
    print("ordinary_trees: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
