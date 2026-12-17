"""Previews tree generators without the game: a port of vanilla's TreeGen (VSEssentials, 1.22) that grows a tree from a
worldgen/treegen JSON into a set of blocks and draws side and top views (logs brown, branchy leaves dark green, leaves
green), with a 1 m grid and the height printed. For tuning crowns before a rig run (docs/VEGETATION.md, "Adding a tree").

    tools/.venv/Scripts/python.exe tools/assets/treepreview.py <out.png> <generator> [size] [<generator> [size] ...]
    tools/.venv/Scripts/python.exe tools/assets/treepreview.py --check <generator> [lo,hi] [n] [quant] [skymin]

--check grows n trees (default 24) over the size range and reports exposed log end grain, floaters, edge-only logs, the
crown's sky share and the clear trunk share; quant (e.g. 0.0625) emulates the game's float block coordinates far out.

A generator is a path to a treegen JSON, "realworldassets:<name>" (realworldassets/assets/realworldassets/worldgen/treegen; "realworld:<name>"
looks there too, then in assets/realworld/worldgen/treegen) or "game:<name>" (vanilla's). Size defaults to 1. Placement is into empty air (no terrain, no other trees), as /rwtree grow on flat ground.
"""
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vsjson import load  # noqa: E402
from mods import BASE, BASE_DOMAIN, CONTENT, CONTENT_DOMAIN, REPO  # noqa: E402

# our two mods' asset folders by domain, the content mod first: a generator or texture reference to either of our domains is
# looked up in both (the content mod's species, the base mod's stand-ins)
OWN = {CONTENT_DOMAIN: CONTENT, BASE_DOMAIN: BASE}
OWN_DIRS = [CONTENT, BASE]
VS = Path(os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory") / "assets" / "survival"


class Nat:
    def __init__(self, d, default_avg=0.0, default_var=0.0):
        d = d or {}
        self.avg = float(d.get("avg", default_avg)); self.var = float(d.get("var", default_var))
        self.dist = (d.get("dist") or "uniform").lower(); self.offset = float(d.get("offset", 0))

    def next(self, mul, r):
        if self.dist == "gaussian":
            n = (r.random() + r.random() + r.random()) / 3 - 0.5
        elif self.dist == "narrowgaussian":
            n = sum(r.random() for _ in range(6)) / 6 - 0.5
        elif self.dist == "invexp":
            return self.offset + mul * (self.avg + r.random() * r.random() * self.var)
        else:
            n = r.random() - 0.5
        return self.offset + mul * (self.avg + n * 2 * self.var)


class Evo:
    def __init__(self, d):
        self.t = (d or {}).get("transform", "identical").lower() if d else None
        self.f = float((d or {}).get("factor", 0))
        mv = (d or {}).get("maxvalue", (d or {}).get("maxValue"))  # the game clamps every transform's result to maxvalue
        self.mx = None if mv is None else float(mv)

    def next(self, first, seq):
        v = self._next(first, seq)
        return v if self.mx is None else min(self.mx, v)

    def _next(self, first, seq):
        t, f = self.t, self.f
        if t == "linear": return first + f * seq
        if t == "linearnullify": return max(0.0, first + f * seq) if not f > 0 else min(0.0, first + f * seq)
        if t == "quadratic": return first + math.copysign(1, f) * (f * seq) ** 2
        if t == "linearreduce": return first - (first / abs(first) if first else 0) * f * seq
        if t == "linearincrease": return first + (first / abs(first) if first else 0) * f * seq
        if t == "inverselinear": return first + 1 / (1 + f * seq)
        if t == "root": return first + math.sqrt(max(0, f * seq))
        if t == "sinus": return first + math.sin(f * seq)
        if t == "cosinus": return first + math.cos(f * seq)
        return first


def ci(d, k, default=None):
    for kk, v in d.items():
        if kk.lower() == k.lower():
            return v
    return default


class Branch:
    def __init__(self, d, trunk):
        g = lambda k, dv=None: ci(d, k, dv)  # noqa: E731
        self.d = d
        self.widthMultiplier = float(g("widthMultiplier", 1))
        self.widthloss = float(g("widthloss", 0.05))
        self.randomWidthLoss = Nat(g("randomWidthLoss")) if g("randomWidthLoss") else None
        self.widthlossCurve = float(g("widthlossCurve", 1))
        self.dieAt = Nat(g("dieAt"), 0.0002)
        self.gravityDrag = float(g("gravityDrag", 0))
        self.angleVert = Nat(g("angleVert"), 0.0)
        self.angleHori = Nat(g("angleHori"), 0, math.pi)
        self.branchWidthLossMul = float(g("branchWidthLossMul", 1))
        self.angleVertEvolve = Evo(g("angleVertEvolve") or {"transform": "identical"})
        self.angleHoriEvolve = Evo(g("angleHoriEvolve") or {"transform": "identical"})
        self.NoLogs = bool(g("NoLogs", False))
        self.branchStart = Nat(g("branchStart"), 0.7)
        self.branchSpacing = Nat(g("branchSpacing"), 0.3)
        self.branchVerticalAngle = Nat(g("branchVerticalAngle"), 0, math.pi)
        self.branchHorizontalAngle = Nat(g("branchHorizontalAngle"), 0, math.pi)
        self.branchWidthMultiplier = Nat(g("branchWidthMultiplier"), 0, 0)
        e = g("branchWidthMultiplierEvolve"); self.bwmEvo = Evo(e) if e else None
        self.branchQuantity = Nat(g("branchQuantity"), 1)
        e = g("branchQuantityEvolve"); self.bqEvo = Evo(e) if e else None
        self.dx = float(g("dx", 0.5)); self.dz = float(g("dz", 0.5))
        self.probability = float(g("probability", 1)); self.segment = int(g("segment", 0))

    def width_loss(self, r):
        return self.randomWidthLoss.next(1, r) if self.randomWidthLoss else self.widthloss


def load_gen(spec):
    if os.path.exists(spec):
        return load(spec), Path(spec).stem
    dom, _, name = spec.partition(":") if ":" in spec else (CONTENT_DOMAIN, "", spec)
    for base in ([d / "worldgen" / "treegen" for d in OWN_DIRS] if dom in OWN else [VS / "worldgen" / "treegen"]):
        if (base / f"{name}.json").exists():
            break
    return load(base / f"{name}.json"), spec


def build(cfg):
    trunks_d = ci(cfg, "trunks", [])
    trunks = []
    for i, td in enumerate(trunks_d):
        if i > 0 and ci(td, "inherit"):
            inh = ci(td, "inherit"); src = dict(trunks_d[inh["from"]]); skip = set(k.lower() for k in inh.get("skip", []))
            merged = {k: v for k, v in src.items() if k.lower() not in skip and k.lower() != "inherit"}
            for k, v in td.items():
                if k.lower() in skip:
                    merged[k] = v
            td = merged
        trunks.append(Branch(td, True))
    branches = []
    for i, bd in enumerate(ci(cfg, "branches", [])):
        if i > 0 and ci(bd, "inherit"):
            inh = ci(bd, "inherit"); src = dict(ci(cfg, "branches")[inh["from"]]); skip = set(k.lower() for k in inh.get("skip", []))
            merged = {k: v for k, v in src.items() if k.lower() not in skip}
            for k, v in bd.items():
                if k.lower() in skip:
                    merged[k] = v
            bd = merged
        branches.append(Branch(bd, False))
    for t in trunks:  # vanilla trunks default angleVert to 0 (straight up)
        pass
    return trunks, branches


def grow(cfg, size=1.0, seed=1, axes=None, quant=None):
    """Returns (blocks, S). If `axes` is a dict it is filled with key -> 'ud'|'ns'|'we' (the dominant growth direction at
    that block, for log orientation) for every log block; treerender.py uses it. `quant` (optional) emulates the game's float
    block coordinates far from the origin: the game adds dx/dz to (float)basePos.X/Z, so at world X 524288-1048576 positions
    snap to multiples of 0.0625 (0.125 up to 2097152) before the block is chosen; None keeps exact positions."""
    r = random.Random(seed)
    trunks, branches = build(cfg)
    sizeMul = float(ci(cfg, "sizeMultiplier", 1)); sizeVar = Nat(ci(cfg, "sizeVar"), 0, 0)
    S = size * sizeMul + sizeVar.next(1, r)
    blocks = {}  # (x,y,z) -> 0 log, 1 branchy, 2 leaves
    depthlist = [None] + branches

    def block_for(br, width, is_trunk):
        if width >= 0.3 and not br.NoLogs:
            return 0
        idx = min(1, int(width * 5 + 0.5))
        return 1 if idx >= 1 else 2

    def growb(depth, dx, dy, dz, av, ah, cur, dieAt, twl):
        if depth > 30 or cur <= 0 or twl <= 0:
            return  # (vanilla's loop would not run; the port divides by cur)
        br = depthlist[min(depth, len(depthlist) - 1)]
        num = twl if depth == 0 else br.width_loss(r)
        spacing = br.branchSpacing.next(1, r); start = br.branchStart.next(1, r)
        qty0 = br.branchQuantity.next(1, r); bwm0 = br.branchWidthMultiplier.next(1, r)
        last = 0.0; total = cur / num; step = 0; inv = 1 / (cur / num)
        while cur > 0 and step < 5000:
            step += 1
            cur -= num
            if br.widthlossCurve + cur / 20 < 1:
                num *= br.widthlossCurve + cur / 20
            seq = inv * (step - 1)
            if cur < dieAt:
                break
            a = br.angleVertEvolve.next(av, seq); h = br.angleHoriEvolve.next(ah, seq)
            s, c, si = math.sin(a), math.cos(h), math.sin(h)
            ox = max(-0.5, min(0.5, 0.7 * s * c)); oz = max(-0.5, min(0.5, 0.7 * s * si))
            drag = br.gravityDrag * math.sqrt(dx * dx + dz * dz)
            ddx = s * c / max(1, abs(drag)); ddy = min(1, max(-1, math.cos(a) - drag)); ddz = s * si / max(1, abs(drag))
            dx += ddx; dy += ddy; dz += ddz
            b = block_for(br, cur, depth == 0)
            if quant:
                key = (math.floor(round(dx / quant) * quant), math.floor(dy), math.floor(round(dz / quant) * quant))
            else:
                key = (math.floor(0.0 + dx), math.floor(dy), math.floor(dz))
            if key not in blocks or blocks[key] > b:
                blocks[key] = b
                if axes is not None and b == 0:
                    m = max(abs(ddx), abs(ddy), abs(ddz))
                    axes[key] = "ud" if abs(ddy) == m else ("we" if abs(ddx) == m else "ns")
            frac = math.sqrt(dx * dx + dy * dy + dz * dz) / total
            if frac >= start and frac > last + spacing * (1 - frac):
                spacing = br.branchSpacing.next(1, r); last = frac
                q = br.bqEvo.next(qty0, seq) if br.bqEvo else br.branchQuantity.next(1, r)
                if r.random() < q % 1.0:
                    q += 1
                q = int(q)
                lastang = 0.0; first = True
                mindiff = min(math.pi / 5, br.branchHorizontalAngle.var / 5)
                while q > 0:
                    q -= 1
                    cur *= br.branchWidthLossMul
                    ang = h + br.branchHorizontalAngle.next(1, r)
                    tries = 10
                    while not first and abs(ang - lastang) < mindiff and tries > 0:
                        tries -= 1
                        a2 = h + br.branchHorizontalAngle.next(1, r)
                        if abs(ang - lastang) < abs(a2 - lastang):
                            ang = a2
                    w = cur * br.bwmEvo.next(bwm0, seq) if br.bwmEvo else br.branchWidthMultiplier.next(cur, r)
                    growb(depth + 1, dx + ox, dy, dz + oz, br.branchVerticalAngle.next(1, r), ang, w,
                          max(0, br.dieAt.next(1, r)), twl)
                    first = False
                    lastang = h + ang

    t0 = trunks[0]
    dieAt = max(0, t0.dieAt.next(1, r)); twl = t0.width_loss(r)
    for t in trunks:
        if r.random() <= t.probability:
            depthlist[0] = t
            growb(0, t.dx, 0, t.dz, t.angleVert.next(1, r), t.angleHori.next(1, r), S * t.widthMultiplier, dieAt, twl)
    return blocks, S


COLS = {0: (96, 56, 34), 1: (40, 78, 34), 2: (86, 140, 60)}


def draw(results, out):
    scale = 4
    panels = []
    for name, blocks, S, size in results:
        if not blocks:
            continue
        xs = [k[0] for k in blocks]; ys = [k[1] for k in blocks]; zs = [k[2] for k in blocks]
        top = max(ys) + 1
        w = max(40, max(max(xs), max(zs)) - min(min(xs), min(zs)) + 6)
        H = max(top, 20) + 12
        img = Image.new("RGB", ((w * 2 + 6) * scale, H * scale), (200, 220, 236))
        dr = ImageDraw.Draw(img)
        cx = w // 2
        for y in range(0, H, 10):
            yy = (H - 4 - y) * scale
            dr.line([(0, yy), (img.width, yy)], fill=(180, 200, 216))
        # side view (x, y): draw farthest first is not needed for a silhouette; logs on top
        for layer in (2, 1, 0):
            for (x, y, z), b in blocks.items():
                if b != layer:
                    continue
                px = (cx + x) * scale; py = (H - 4 - y - 1) * scale
                dr.rectangle([px, py, px + scale - 1, py + scale - 1], fill=COLS[b])
        # top view (x, z) beside it
        ox = (w + 6) * scale
        for layer in (2, 1, 0):
            for (x, y, z), b in blocks.items():
                if b != layer:
                    continue
                px = ox + (cx + x) * scale; py = (H // 2 + z) * scale
                dr.rectangle([px, py, px + scale - 1, py + scale - 1], fill=COLS[b])
        n = len(blocks); logs = sum(1 for b in blocks.values() if b == 0)
        dr.text((4, 4), f"{name} size {size}: {top} m, crown {max(xs)-min(xs)+1} m wide, {n} blocks ({logs} logs)", fill=(0, 0, 0))
        panels.append(img)
    W = sum(p.width + 8 for p in panels); Hh = max(p.height for p in panels)
    sheet = Image.new("RGB", (W, Hh), (255, 255, 255)); x = 0
    for p in panels:
        sheet.paste(p, (x, Hh - p.height)); x += p.width + 8
    sheet.save(out)


FACES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def check_tree(blocks):
    """Per-tree checks for the graphics push. Tree logs are always the upright (ud) log, so a log's end grain is its top
    and bottom face: `endgrain` counts log faces up or down that touch air (the trunk's foot on the ground excepted), so
    every limb or stem end must sit against a leaf or log. `sky`: side-on sky share of the crown's bounding box (from the
    lowest leaf to the top, mean of both axes). `bare`: the trunk's clear share below the lowest leaf. `floaters`: blocks
    not joined to the foot (any of the 26 neighbours). `edgelogs`: logs with no log on any face."""
    logs = {k for k, v in blocks.items() if v == 0}
    y_min = min(k[1] for k in (logs or blocks)); top = max(k[1] for k in blocks)  # y_min: the foot (leaves drooping lower would meet the ground)
    end = [(x, y, z) for (x, y, z) in logs if (x, y + 1, z) not in blocks] + \
          [(x, y, z) for (x, y, z) in logs if y > y_min and (x, y - 1, z) not in blocks]
    edge = [k for k in logs if k[1] > y_min and not any((k[0] + a, k[1] + b, k[2] + c) in logs for a, b, c in FACES)]
    leafy = [k for k, v in blocks.items() if v]
    y0 = min(k[1] for k in leafy) if leafy else top
    sky = []
    for ax in (0, 2):
        cols = {(k[ax], k[1]) for k in blocks if k[1] >= y0}; xs = [c[0] for c in cols]
        sky.append(1 - len(cols) / ((max(xs) - min(xs) + 1) * (top - y0 + 1)))
    s0 = min(blocks, key=lambda k: (k[1], k[0], k[2])); seen = {s0}; st = [s0]
    while st:
        x, y, z = st.pop()
        for q in ((x + a, y + b, z + c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)):
            if q in blocks and q not in seen:
                seen.add(q); st.append(q)
    return dict(endgrain=len(end), sky=sum(sky) / 2, bare=(y0 - y_min) / (top - y_min + 1), floaters=len(blocks) - len(seen),
                edgelogs=len(edge), height=top - y_min + 1, where=end[:6])


def check(spec, lo, hi, n=24, quant=None, sky_min=None):
    """Grows n trees of `spec` over sizes lo..hi and prints the worst case of every check_tree measure; returns True when
    there is no exposed end grain, no floater and no edge-only log anywhere (and the sky share is at least sky_min)."""
    cfg, name = load_gen(spec); rs = []
    for i in range(n):
        s = lo + (hi - lo) * i / max(1, n - 1)
        b, _ = grow(cfg, s, seed=i + 1, quant=quant); rs.append((s, i + 1, check_tree(b)))
    worst = max(rs, key=lambda r: r[2]["endgrain"])
    ok = all(r[2]["endgrain"] == 0 and r[2]["floaters"] == 0 and r[2]["edgelogs"] == 0 for r in rs) and \
        (sky_min is None or min(r[2]["sky"] for r in rs) >= sky_min)
    print(f"{name} sizes {lo}-{hi} x{n}{' quant ' + str(quant) if quant else ''}: end grain max {worst[2]['endgrain']}"
          f"{' (size %.3f seed %d at %s)' % (worst[0], worst[1], worst[2]['where']) if worst[2]['endgrain'] else ''}, "
          f"floaters {sum(r[2]['floaters'] for r in rs)}, edge-only logs {sum(r[2]['edgelogs'] for r in rs)}, "
          f"sky {min(r[2]['sky'] for r in rs):.2f}-{max(r[2]['sky'] for r in rs):.2f}, "
          f"bare trunk {min(r[2]['bare'] for r in rs):.2f}-{max(r[2]['bare'] for r in rs):.2f}, "
          f"height {min(r[2]['height'] for r in rs)}-{max(r[2]['height'] for r in rs)}: {'OK' if ok else 'FAIL'}")
    return ok


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        # treepreview.py --check <generator> [lo,hi] [n] [quant] [skymin]
        a = sys.argv[2:]; lo, hi = map(float, (a[1] if len(a) > 1 else "0.85,1.15").split(","))
        sys.exit(0 if check(a[0], lo, hi, int(a[2]) if len(a) > 2 else 24, float(a[3]) if len(a) > 3 and float(a[3]) else None,
                            float(a[4]) if len(a) > 4 else None) else 1)
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    out = sys.argv[1]; args = sys.argv[2:]; results = []
    i = 0
    while i < len(args):
        spec = args[i]; size = 1.0
        if i + 1 < len(args):
            try:
                size = float(args[i + 1]); i += 1
            except ValueError:
                pass
        cfg, name = load_gen(spec)
        blocks, S = grow(cfg, size, seed=7 + i)
        top = max(k[1] for k in blocks) + 1 if blocks else 0
        print(f"{name} size {size}: {top} m tall, {len(blocks)} blocks")
        results.append((name, blocks, S, size))
        i += 1
    draw(results, out)


if __name__ == "__main__":
    main()
