"""Shared leaf-texture style for every tree species (leaves-large 64 x 64, leaves-small1 and -small2 32 x 32).

The style is vanilla Vintage Story's (assets/survival/textures/block/plant/leaves/large and small), read pixel by pixel
off its pine/baldcypress, oak, maple, birch, kapok and walnut leaves:

- grey only: the game tints leaves by the climate and season maps, so no baked colour;
- small sprites of one motif, the same size all over the texture, repeated with variation (mirrored, sometimes a
  quarter turn; never freely rotated, so pixel teeth stay crisp);
- two depths: a back layer in mid greys and a front layer in light greys; dark shadow pixels (45-75) under a lit twig
  or at the lower right of a leaf instead of outlines;
- conifers in vanilla pine's grammar: a twig drawn column by column with needle teeth as fixed pixel offsets, one
  pixel apart (diagonal teeth only where they stay three apart: two apart reads as a checkerboard);
- broad leaves as small hand-drawn stencils (oak, maple, aspen, cottonwood, alder) or small outlines (lanceolate and
  elliptic leaves), two-toned: lit face, a darker rim on the lower right, 1 px notches in the outline.

Each species picks a motif and its numbers in SPECIES (accuracy: leaf or needle type from docs/vegetation/species/
<id>.md). The conifer groups have distinct motifs: firs a flat two-ranked ladder (`fir`; grand fir level with
opposite teeth, noble fir upswept hockey-stick needles on a J-curved twig, `noble`), spruces stiff shoots (`sitka`:
long sharp flattened needles with silver points below; `spruce`: Engelmann's short soft dense bristles every way),
hemlocks (`hemlock`: western's flat two-ranked sprays with drooping tips; `star`: mountain's dense bright-hearted
radial tufts), pines long needles (`pine`: long comb, V-pairs, fine hanging), cedars and cypress branched flat scale
fronds (`cedar`), juniper forking scale cords, larch soft star tufts, yew flat dark two-pixel blades, redwood short
flat sprays stacked down a drooping branchlet. Blue-grey conifers carry a faint `cast` (inside validate.py's limit);
`large` overrides a species' numbers in the 64 px texture (bigger elements, as vanilla's large leaves).

make_tree.py calls write(out, id) after the species recipe (which writes only the wood, from _woodstyle.py), so the
three leaf textures of every species come from here. Leaf colour is the game's tint (climate and season colour maps,
set in the species spec; blue-grey conifers share tools/assets/colormaps/needlesblue.json): the grey here only
carries the pattern and its brightness.

    tools/.venv/Scripts/python.exe tools/assets/species/_leafstyle.py [id ...] --sheet file.png   # preview
    tools/.venv/Scripts/python.exe tools/assets/species/_leafstyle.py [id ...] --write            # leaf files only
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from texlib import save  # noqa: E402
from mods import CONTENT  # noqa: E402

# A sprite is a dict {(x, y): t}: t in 0..1 is the light of a leaf pixel (1 = lit), t < 0 marks a shadow pixel
# (vanilla's dark pixel under a lit twig or at the lower right of a leaf).

# ------------------------------------------------------------------------------------------------ conifer sprays
SH = -1.0   # shadow pixel


def twig(rng, L, slope=(0.1, 0.55), bend=(-0.9, 0.2)):
    """Twig pixels, one per column: y = slope*x + bend*x^2/L (an arc, like vanilla pine's twigs). Gaps of 2 rows are
    filled so the twig stays 8-connected."""
    s = rng.uniform(*slope) * (1 if rng.random() < 0.5 else -1)
    b = rng.uniform(*bend)
    L = int(round(L))
    pts = []
    for x in range(L):
        y = int(round(s * x + b * x * x / max(1, L)))
        if pts and abs(y - pts[-1][1]) > 1:
            step = 1 if y > pts[-1][1] else -1
            for yy in range(pts[-1][1] + step, y, step):
                pts.append((x - 1, yy))
        pts.append((x, y))
    return pts


def put(sp, x, y, t):
    k = (x, y)
    if k not in sp or sp[k] < 0 or (t >= 0 and sp[k] < t):
        sp[k] = t


def shadow(sp, x, y):
    if (x, y) not in sp:
        sp[(x, y)] = SH


def orient(sp, rng, quarter=0.0):
    """Mirrors at random; turns a quarter (either way) with probability `quarter`."""
    flip = rng.random() < 0.5
    q = (1 if rng.random() < 0.5 else 3) if rng.random() < float(quarter) else 0
    out = {}
    for (x, y), t in sp.items():
        if flip:
            x = -x
        for _ in range(q):
            x, y = -y, x
        out[(x, y)] = t
    return out


def comb_spray(rng, L, up, down, every=2, upt=0.76, dnt=0.52, rake_up=0, rake_dn=0, dark=0.8, taper=0.7,
               tw=(0.90, 0.70), slope=(0.1, 0.55), bend=(-0.9, 0.2), opp=False):
    """A twig with needle teeth above (`up` px) and below (`down` px) on every `every`-th column, staggered by one
    column between the two sides (opp: opposite, in the same column, a flat ladder), rake_* shifting each tooth pixel
    forward; between the lower teeth a dark pixel right under the twig (vanilla pine's dark notches, share `dark`).
    Teeth shorten after `taper` of the length."""
    sp = {}
    pts = twig(rng, L, slope, bend)
    n = len(pts)
    ph = int(rng.integers(every))
    for i, (x, y) in enumerate(pts):
        f = i / max(1, n - 1)
        put(sp, x, y, tw[0] + (tw[1] - tw[0]) * f + (rng.random() - 0.5) * 0.05)
    for i, (x, y) in enumerate(pts):
        if i and pts[i - 1][0] == x:
            continue   # the filler pixels of a steep step carry no teeth
        f = i / max(1, n - 1)
        k = 1.0 if f < taper else 0.5
        if (i + ph) % every == 0 and up:
            for j in range(1, max(1, int(round(up * k))) + 1):
                put(sp, x + int(rake_up * j), y - j, upt - 0.06 * (j - 1))
        if (i + ph) % every == (every // 2 if every > 1 and not opp else 0) and down:
            for j in range(1, max(1, int(round(down * k))) + 1):
                put(sp, x + int(rake_dn * j), y + j, dnt - 0.06 * (j - 1))
        elif rng.random() < dark:
            shadow(sp, x, y + 1)
    return sp, pts


def attach(sp, sub, x0, y0, dt=-0.06):
    for (x, y), t in sub.items():
        put(sp, x + x0, y + y0, t + dt if t >= 0 else t)


# ------------------------------------------------------------------------------------------------ the groups
def fir(rng, L, up=2, down=2, every=2, rake_up=0, rake_dn=0, sub=0, dark=0.7, slope=(0.05, 0.45), bend=(-0.6, 0.2),
        opp=False):
    """Flat two-ranked spray (grand, subalpine and Douglas-fir): teeth on both sides of the twig in one plane, a
    flat ladder; upper teeth lit, lower teeth darker. Grand fir: a level twig, opposite teeth (opp). Subalpine:
    teeth crowded upward (down=0)."""
    sp, pts = comb_spray(rng, L, up, down, every, rake_up=rake_up, rake_dn=rake_dn, dark=dark, slope=slope, bend=bend,
                         opp=opp)
    for _ in range(sub):
        j = int(rng.integers(len(pts) // 3, max(len(pts) // 3 + 1, 2 * len(pts) // 3)))
        x, y = pts[j]
        s2, _ = comb_spray(rng, L * rng.uniform(0.4, 0.55), up, max(0, down - 1), every, rake_up=rake_up,
                           rake_dn=rake_dn, dark=dark, slope=(0.7, 0.9), bend=(-0.2, 0.0))
        if rng.random() < 0.5:   # the side branchlet goes down-forward instead of up-forward
            s2 = {(a, -b if t >= 0 else -b + 0): t for (a, b), t in s2.items()}
        attach(sp, s2, x, y)
    return orient(sp, rng)


def spruce(rng, L, n=2, quarter=0.35, gap=0.75, tone=(0.92, 0.70), tip=0.44, core=0.62, ln2=0.6):
    """Engelmann spruce: a short soft bottlebrush, a straight twig with teeth on both sides at most pixels (a gap
    after a tooth with chance `gap`), each tooth 1 or `n` px with a darker tip (`tip` darker), dense and soft-toned;
    shoots point every way (quarter turns)."""
    sp = {}
    pts = twig(rng, L, slope=(0.0, 0.15), bend=(-0.1, 0.1))
    for i, (x, y) in enumerate(pts):
        put(sp, x, y, core + (rng.random() - 0.5) * 0.06)
    last = {-1: False, 1: False}
    for i, (x, y) in enumerate(pts[:-1]):
        if i and pts[i - 1][0] == x:
            continue
        for dy, lit in ((-1, tone[0]), (1, tone[1])):
            if last[dy] and rng.random() < gap:
                last[dy] = False      # a gap after a tooth: separate needles
                if dy > 0 and rng.random() < 0.5:
                    shadow(sp, x, y + 1)
                continue
            last[dy] = True
            ln = n if rng.random() < ln2 else 1
            for j in range(1, ln + 1):
                put(sp, x, y + dy * j, lit if j == 1 else lit - tip)
    x, y = pts[-1]
    put(sp, x + 1, y, tone[0] - 0.08)
    return orient(sp, rng, quarter)


def sitka(rng, L, n=3, every=3, quarter=0.15):
    """Sitka spruce: a stiff flattened shoot, long sharp needles spread in one plane, every `every`-th column on each
    side (staggered), each needle `n` px leaning forward above its base (a sharp point); the upper needles lit
    with a darker point, the lower ones mid with a bright silver point (the blue-silver underside); dark notches
    under the twig between them. Shoots mostly lie flat (few quarter turns)."""
    sp = {}
    pts = twig(rng, L, slope=(0.0, 0.25), bend=(-0.2, 0.1))
    for i, (x, y) in enumerate(pts):
        put(sp, x, y, 0.70 + (rng.random() - 0.5) * 0.06)
    ph = int(rng.integers(every))
    for i, (x, y) in enumerate(pts[:-1]):
        if i and pts[i - 1][0] == x:
            continue
        k = (i + ph) % every
        f = i / max(1, len(pts) - 1)
        m = n if f < 0.75 and rng.random() < 0.75 else n - 1
        lean = m >= 3   # a 3 px needle leans forward above its base pixel (stays 4-connected: no lone tip)
        if k == 0:
            for j in range(1, m + 1):
                put(sp, x + (1 if lean and j >= 2 else 0), y - j, 0.92 - (0.30 if j == m and m > 1 else 0.04 * j))
        elif k == 1:
            for j in range(1, m + 1):
                put(sp, x + (1 if lean and j >= 2 else 0), y + j, 0.92 if j == m and m > 1 else 0.58)
        else:
            shadow(sp, x, y + 1)
    x, y = pts[-1]
    put(sp, x + 1, y, 0.86)
    return orient(sp, rng, quarter)


def hemlock(rng, L, every=2, branches=(2, 3)):
    """Western hemlock: a flat two-ranked spray, a level twig with fine single-pixel teeth on both sides and short
    side branchlets raked forward in the same plane, alternately above and below; every tip droops (the last pixels
    of the twig and of each branchlet bend down and fade): fine drooping tips."""
    sp, pts = comb_spray(rng, L, 1, 1, every, upt=0.80, dnt=0.60, dark=0.55, tw=(0.86, 0.72),
                         slope=(0.0, 0.12), bend=(-0.05, 0.05))

    def tipdroop(x, y, t):
        put(sp, x + 1, y, t)
        put(sp, x + 2, y + 1, t - 0.08)
        if rng.random() < 0.6:
            put(sp, x + 2, y + 2, t - 0.16)

    x, y = pts[-1]
    tipdroop(x, y, 0.74)
    nb = int(rng.integers(branches[0], branches[1] + 1))
    up = rng.random() < 0.5
    for b in range(nb):
        j = int((b + 0.8) * len(pts) / (nb + 0.8))
        x, y = pts[min(j, len(pts) - 1)]
        s = -1 if up else 1
        up = not up
        ln = int(rng.integers(2, 4))
        t = 0.78 if s < 0 else 0.62
        for k in range(1, ln + 1):
            put(sp, x + k, y + s * k, t)
        tipdroop(x + ln, y + s * ln, t - 0.04)
        if s > 0:
            shadow(sp, x + 1, y + 2)
    return orient(sp, rng)


def star(rng, L, tufts=(2, 3)):
    """Mountain hemlock: dense star-like tufts, the needles radiating all round short upturned shoots: each tuft a lit
    heart with spokes up, up-diagonal and sideways (2 px), a short darker spoke or two below and a shadow under it,
    two or three tufts crowded along the shoot (bright-hearted and packed, unlike larch's sparse dark-hearted
    rosettes on a thin twig)."""
    sp = {}
    pts = twig(rng, L, slope=(0.2, 0.6), bend=(-0.6, -0.2))
    if pts[-1][1] > pts[0][1]:
        pts = [(x, -y) for (x, y) in pts]   # the shoot turns up
    for (x, y) in pts:
        put(sp, x, y, 0.60)
    nt = int(rng.integers(tufts[0], tufts[1] + 1))
    for k in range(nt):
        x, y = pts[min(len(pts) - 1, int((k + 1) * len(pts) / nt) - 1)]
        put(sp, x, y, 0.92)
        spokes = [((0, -1), 0.88), ((0, -2), 0.80), ((-1, -1), 0.84), ((1, -1), 0.84), ((-2, -2), 0.74),
                  ((2, -2), 0.74), ((-1, 0), 0.78), ((1, 0), 0.78), ((-2, 0), 0.68), ((2, 0), 0.68),
                  ((-1, 1), 0.58), ((1, 1), 0.58)]
        for (dx, dy), t in spokes:
            if (abs(dx) == 2 or abs(dy) == 2 or dy > 0) and rng.random() < 0.2:
                continue
            put(sp, x + dx, y + dy, t + (rng.random() - 0.5) * 0.04)
        shadow(sp, x, y + 1)
        shadow(sp, x + 1, y + 2)
    return orient(sp, rng)


def noble(rng, L, n=3, dark=0.85):
    """Noble fir: upswept, crowded hockey-stick needles. A J-curved twig (it dips, then turns up toward the tip);
    every needle on the upper side, close together, alternately tall (`n` px, the top pixel kinked forward: the
    hockey stick, its blade beside the top pixel) and short (1 px); under the twig only dark heels."""
    sp = {}
    for _ in range(12):
        pts = twig(rng, L, slope=(0.15, 0.35), bend=(-0.6, -0.35))
        if pts[min(2, len(pts) - 1)][1] >= 0:
            break   # it dips first, then curls up (not a straight steep rise)
    for i, (x, y) in enumerate(pts):
        put(sp, x, y, 0.70 + (rng.random() - 0.5) * 0.16)
    ph = int(rng.integers(2))
    tall = rng.random() < 0.5
    for i, (x, y) in enumerate(pts[:-1]):
        if i and pts[i - 1][0] == x:
            continue
        if (i + ph) % 2:
            if rng.random() < dark:
                shadow(sp, x, y + 1)
            continue
        f = i / max(1, len(pts) - 1)
        if tall:
            m = n if f < 0.8 else n - 1
            for j in range(1, m + 1):
                put(sp, x, y - j, 0.94 - 0.06 * j)
            put(sp, x + 1, y - m, 0.70)   # the blade: the needle's top turns forward
        else:
            put(sp, x, y - 1, 0.72)
        tall = not tall
    return orient(sp, rng)


def yew(rng, L, needle=2, every=3):
    """Pacific yew: flat dark needles, two-ranked and square to the twig, wide apart; each needle a flat blade two
    pixels wide (lit edge, dark edge)."""
    sp = {}
    pts = twig(rng, L, slope=(0.05, 0.4), bend=(-0.5, 0.1))
    ph = int(rng.integers(every))
    for i, (x, y) in enumerate(pts):
        put(sp, x, y, 0.66)
    for i, (x, y) in enumerate(pts):
        if (i + ph) % every:
            continue
        f = i / max(1, len(pts) - 1)
        nl = needle if f < 0.8 else 1
        for j in range(1, nl + 1):
            put(sp, x, y - j, 0.82); put(sp, x + 1, y - j, 0.56)
            put(sp, x, y + j, 0.62); put(sp, x + 1, y + j, 0.44)
    return orient(sp, rng)


def redwood(rng, L, needle=2, sprays=(3, 4)):
    """Redwood: a drooping branchlet carrying short flat sprays stacked alternately along it (vanilla baldcypress's
    flat comb, in short pieces): each spray a level twig with teeth above (lit, `needle` px) and below (1 px, darker)
    on alternate columns, shortest at both ends."""
    sp = {}
    pts = twig(rng, L * 0.6, slope=(0.7, 1.0), bend=(0.0, 0.3))
    for (x, y) in pts:
        put(sp, x, y, 0.54)
    ns = int(rng.integers(sprays[0], sprays[1] + 1))
    for k in range(ns):
        x0, y0 = pts[min(len(pts) - 1, int((k + 0.3) * len(pts) / ns))]
        back = k % 2 == 1
        m = int(rng.integers(4, 7))
        for i in range(m):
            x = x0 - i if back else x0 + i
            put(sp, x, y0, 0.86 - 0.03 * i)
            if i == 0:
                continue
            nl = 1 if i in (1, m - 1) else needle
            if i % 2:
                for j in range(1, nl + 1):
                    put(sp, x, y0 - j, 0.76 - 0.06 * (j - 1))
            else:
                put(sp, x, y0 + 1, 0.54)
                shadow(sp, x - 1 if not back else x + 1, y0 + 1)
    return orient(sp, rng)


def cedar(rng, L, every=3, blen=0.45, sub=0.6, droop=(-0.2, 0.6), slope=(0.0, 0.4), quarter=0.0, both=True):
    """Flat scale spray (western redcedar, incense-cedar, Port Orford): a fern-like frond in one plane, the axis and
    its branchlets drawn as continuous scale cords (no needle teeth), the scales alternating light and mid. The
    branchlets stand square to the axis, `every` columns apart on both sides, shortening toward the tip, and carry
    one-pixel scale nubs toward the tip (share `sub`): a branched comb, not a plain tooth row."""
    sp = {}
    pts = twig(rng, L, slope, droop)
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        put(sp, x, y, 0.90 - (0.12 if rng.random() < 0.45 else 0.0))
    ph = int(rng.integers(every))
    for i, (x, y) in enumerate(pts):
        if (i + ph) % every or i >= n - 1 or (i and pts[i - 1][0] == x):
            continue
        bl = max(1, int(round((n - i) * blen)))
        for side in ((-1, 1) if both else (-1 if (i // every) % 2 else 1,)):
            for j in range(1, bl + 1):
                bx, by = x, y + side * j
                put(sp, bx, by, (0.80 if side < 0 else 0.60) - (0.10 if rng.random() < 0.45 else 0.0))
                if j >= 1 and j % 2 == 1 and rng.random() < sub:
                    put(sp, bx + 1, by, (0.70 if side < 0 else 0.52))
            if side > 0:
                shadow(sp, x - 1, y + 1)
    return orient(sp, rng, quarter)


def juniper(rng, L):
    """Western juniper: short rope-like scale cords forking in Y's, scales alternating light and mid; a diagonal
    cord steps like a staircase (each step joined side by side), which makes it read as a twisted rope."""
    sp = {}

    def cord(x, y, dx, dy, n, depth, tone):
        for i in range(int(n)):
            if dx and dy:
                put(sp, x + dx, y, tone - 0.10)
            x += dx; y += dy
            put(sp, x, y, tone - (0.14 if rng.random() < 0.45 else 0.0))
        if depth < 2:
            # fork: the two 45-degree neighbours of the heading
            dirs = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
            k = dirs.index((dx, dy))
            for s in (-1, 1):
                if rng.random() < 0.65:
                    ex, ey = dirs[(k + s) % 8]
                    cord(x, y, ex, ey, n * 0.8, depth + 1, tone - 0.05)
                    if rng.random() < 0.3:
                        shadow(sp, x + ex + 1, y + ey + 1)
    d = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)][int(rng.integers(8))]
    cord(0, 0, d[0], d[1], L, 0, 0.88)
    return sp


def larch(rng, L, tufts=(2, 3), r=2):
    """Western larch: soft star tufts (spur shoots) along a thin twig, each a dark heart with single-pixel needles on
    the eight compass directions, `r` px long (a few shorter), so the spokes stay apart; soft tones."""
    sp = {}
    pts = twig(rng, L, slope=(0.0, 0.5), bend=(-0.3, 0.3))
    for (x, y) in pts:
        put(sp, x, y, 0.48)
    nt = int(rng.integers(tufts[0], tufts[1] + 1))
    for k in range(nt):
        x, y = pts[min(len(pts) - 1, int((k + 0.75) * len(pts) / nt))]
        sp[(x, y)] = 0.40
        for dx, dy in ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)):
            ln = r if rng.random() < (0.75 if not (dx and dy) else 0.35) else r - 1
            for j in range(1, ln + 1):
                put(sp, x + dx * j, y + dy * j, 0.82 - 0.10 * (j - 1) + (0.06 if dy < 0 else -0.10))
    return orient(sp, rng)


def pine(rng, L, up=4, down=5, every=3, brush=0, rake=0.0, thin=False, slope=(0.0, 0.4), bend=(-0.4, 0.2),
         pair=False):
    """Pine (ponderosa, lodgepole, shore, sugar, western white): long single-pixel needles off a short twig, `every`
    columns apart (vanilla pine's comb drawn long): `up` px upward and `down` px hanging, lengths varied, each lit at
    its base and dark at its tip; `brush` adds needles straight forward from the twig tip (the tufted shoot end);
    `rake` leans the needles forward; pair: each needle is a two-needle bundle opening into a V (lodgepole and
    shore pine). thin: fine, lighter needles (sugar and white pine)."""
    sp = {}
    pts = twig(rng, L, slope, bend)
    base = 0.88 - (0.06 if thin else 0.0)
    for i, (x, y) in enumerate(pts):
        put(sp, x, y, 0.56)

    def line(x, y, sy, n, t0):
        for j in range(1, n + 1):
            put(sp, x + int(rake * j), y + sy * j, t0 - 0.36 * (j - 1) / max(1, n - 1))
            if pair and j >= 2:
                put(sp, x + 1 + (j >= 3), y + sy * j, t0 - 0.10 - 0.36 * (j - 1) / max(1, n - 1))

    ph = int(rng.integers(every))
    for i, (x, y) in enumerate(pts):
        if i and pts[i - 1][0] == x:
            continue
        k = (i + ph) % every
        if k == 0 and up:
            line(x, y, -1, max(1, int(round(up * rng.uniform(0.6, 1.0)))), base)
        elif k == (every + 1) // 2 and down:
            line(x, y, 1, max(1, int(round(down * rng.uniform(0.6, 1.0)))), base - 0.16)
        elif rng.random() < 0.5:
            shadow(sp, x, y + 1)
    x, y = pts[-1]
    for r in range(brush):
        yy = y + (r - (brush - 1) / 2) * 2
        n = max(2, int(round(max(up, down) * rng.uniform(0.6, 0.9))))
        for j in range(1, n + 1):
            put(sp, x + j, int(round(yy)), base - 0.30 * (j - 1) / n)
    return orient(sp, rng)



# ------------------------------------------------------------------------------------------------ broad leaves
def _shadows(sp, rng, share=1.0, off=((1, 1),)):
    """Adds shadow pixels at the lower right of the lit pixels (where the sprite has none)."""
    lit = [(k, t) for k, t in sp.items() if t >= 0]
    for (x, y), t in lit:
        for dx, dy in off:
            k = (x + dx, y + dy)
            if k not in sp and rng.random() < share:
                sp[k] = -1.0
    return sp


# ------------------------------------------------------------------------------------------------ broad leaves
def _stencil(rows):
    """An ASCII leaf: X leaf, v vein, s stem, . empty. Base (stem) at the top, tip at the bottom."""
    m = {}
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                m[(x, y)] = c
    w = max(x for x, _ in m) + 1
    h = max(y for _, y in m) + 1
    return {(x - w // 2, y - h // 2): c for (x, y), c in m.items()}


def _scale(m, k):
    """Enlarges a stencil k times (nearest pixel), for the 64 px texture's bigger leaves; the outline notches and the
    shading are drawn afterwards at the new size, so the leaf stays crisp."""
    xs = [x for x, _ in m]; ys = [y for _, y in m]
    x0, y0 = min(xs), min(ys)
    w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
    W, H = int(round(w * k)), int(round(h * k))
    out = {}
    for Y in range(H):
        for X in range(W):
            c = m.get((x0 + int(X / k), y0 + int(Y / k)))
            if c is not None:
                out[(X - W // 2, Y - H // 2)] = c
    return out


def _turn(m, k, flip):
    """Rotates a stencil by k quarter turns and mirrors it."""
    out = {}
    for (x, y), c in m.items():
        if flip:
            x = -x
        for _ in range(k % 4):
            x, y = -y, x
        out[(x, y)] = c
    return out


def _outline(kind, L, W, ang):
    """A procedural leaf outline (elongated leaves at any angle): base at -L/2, tip at +L/2 along ang."""
    R = int(max(L, W) / 2 + 2)
    ca, sa = math.cos(ang), math.sin(ang)
    m = {}
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            lx = dx * ca + dy * sa
            ly = -dx * sa + dy * ca
            u = (lx + L / 2) / L
            if u < 0 or u > 1:
                continue
            if kind == "ellipse":
                hw = 0.5 * math.sqrt(max(0.0, 1 - (2 * u - 1) ** 2)) ** 0.8
            elif kind == "oblong":
                hw = 0.5 * min(1.0, 2.6 * math.sin(math.pi * u)) ** 0.8
            else:  # lance
                hw = 0.5 * max(0.0, math.sin(math.pi * u ** 0.9)) ** 0.8
            if abs(ly) <= hw * W + 0.2:
                m[(dx, dy)] = "v" if abs(ly) < 0.5 and 0.15 < u < 0.85 and W >= 3.5 else "X"
    # a short stem at the base
    m.setdefault((int(round(-ca * (L / 2 + 0.6))), int(round(-sa * (L / 2 + 0.6)))), "s")
    return m


def _shade_leaf(m, rng, notch=0.35, gloss=0.0, vein=0.0, flat=0.0, dome=False, shadow=None):
    """Vanilla's two-tone leaf: lit face, a darker 2 px band on the lower right, a shadow pixel outside it, 1 px
    notches cut into the outline (toothed, spiky edge)."""
    keys = set(m)
    # notches: drop every other outline pixel at random (never the stem)
    edge = [k for k in keys if m[k] != "s" and sum((k[0] + dx, k[1] + dy) not in keys
                                                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 1]
    for k in edge:
        if rng.random() < notch and (k[0] + k[1]) % 2 == 0:
            keys.discard(k)
    sp = {}
    # distance to the outline (4-neighbour rings), the lower-right ring darker: vanilla's lit dome with a dark rim
    dist = {}
    ring = {k for k in keys if any((k[0] + dx, k[1] + dy) not in keys for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    for k in ring:
        dist[k] = 1
    d = 1
    while len(dist) < len(keys):
        d += 1
        nxt = {k for k in keys if k not in dist and any(dist.get((k[0] + dx, k[1] + dy)) == d - 1
                                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
        if not nxt:
            break
        for k in nxt:
            dist[k] = d
    for (x, y) in keys:
        c = m[(x, y)]
        if c == "s":
            sp[(x, y)] = 0.40
            continue
        lr = (x + 1, y) not in keys or (x, y + 1) not in keys
        dd = dist.get((x, y), 3)
        if dd == 1:
            t = (0.50 if lr else 0.66 + flat) if dome else (0.70 if lr else 0.80 + flat)
        elif dome and dd == 2:
            t = 0.80 if not ((x + 2, y) not in keys or (x, y + 2) not in keys) else 0.72
        elif dome:
            t = 0.98
        else:
            t = rng.choice((0.88, 0.93, 0.98))
        t += (rng.random() - 0.5) * 0.05
        if c == "v" and rng.random() < vein:
            t = min(t, 0.62)
        sp[(x, y)] = t
    if gloss:
        # a glossy streak: the lit pixels next to the upper left rim get brighter
        for (x, y), t in list(sp.items()):
            if t >= 0.82 and ((x - 1, y) not in keys or (x, y - 1) not in keys) and rng.random() < gloss:
                sp[(x, y)] = 1.0
    # shadow pixels at the lower right (share `shadow`; 0 for leaves whose dome shading already darkens that rim)
    return _shadows(sp, rng, (0.45 if dome else 0.25) if shadow is None else shadow)


# hand stencils, base at the top
ST = {
    "aspen": [_stencil(r) for r in (
        ["..s..", "..s..", ".XXX.", "XXXXX", "XXXXX", "XXXXX", ".XXX."],
        ["..s...", "..s...", ".XXXX.", "XXXXXX", "XXXXXX", "XXXXXX", ".XXXX.", "..X..."],
    )],
    # the 64 px texture's aspen leaves: as big in pixels as vanilla's large birch leaves (round, a short point)
    "aspen_l": [_stencil(r) for r in (
        ["...s...", "...s...", ".XXXXX.", "XXXXXXX", "XXXXXXX", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."],
        ["..s....", "..s....", ".XXXX..", "XXXXXX.", "XXXXXXX", "XXXXXXX", ".XXXXXX", "..XXXX.", "...XX..", "...X..."],
    )],
    "cottonwood": [_stencil(r) for r in (
        ["...s...", "...s...", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "..XXX..", "...X..."],
        ["...s..", "..s...", "XXXXXX", "XXXXXX", ".XXXX.", ".XXX..", "..XX..", "..X..."],
    )],
    "redalder": [_stencil(r) for r in (
        ["..s..", ".XXX.", "XXXXX", "XXvXX", "XXvXX", "XXXXX", ".XXX.", "..X.."],
        [".s...", ".XX..", "XXXX.", "XXvXX", "XXvXX", ".XXXX", ".XXX.", "..X.."],
    )],
    "bigleafmaple": [_stencil(r) for r in (
        ["....X....", "...XXX...", "X..XXX..X", "XX.XXX.XX", ".XXXXXXX.", "XXXXXXXXX", "..XXXXX..", ".X..s..X.",
         "....s...."],
        ["...X...", "X.XXX.X", "XXXXXXX", ".XXXXX.", "XXXXXXX", ".XX.XX.", "...s...", "...s..."],
    )],
    "vinemaple": [_stencil(r) for r in (
        [".X.X.X.", "XXXXXXX", ".XXXXX.", "XXXXXXX", ".XXXXX.", "X.XXX.X", "...s..."],
        ["X..X..X", ".XXXXX.", "XXXXXXX", ".XXXXX.", "XXX.XXX", "...s..."],
    )],
    "whiteoak": [_stencil(r) for r in (
        ["....s...", "...XX...", ".XXXX...", "XXXXX.X.", ".XXXXXXX", "..XXXXX.", "XXXXXX..", ".XXXXXXX", "..XXXXX.",
         "...XX..."],
        ["...s...", "..XX...", "XXXX.X.", ".XXXXXX", "..XXXX.", "XXXXX..", ".XXXXXX", "..XXX..", "...X..."],
    )],
    "blackoak": [_stencil(r) for r in (
        ["...s....", "X..XX...", "XX.XX..X", ".XXXXXXX", "X.XXXXX.", "XXXXXXX.", "..XXXXXX", "...XXX..", "...X...."],
        ["...s...", "X..X...", "XX.XX.X", ".XXXXXX", "X.XXX..", "XXXXXXX", "..XXX.X", "...X..."],
    )],
}

def ash(rng, L=(7.0, 10.0), big=False):
    """Oregon ash: a pinnate leaf (vanilla walnut's small branchy sprite): a rachis with pairs of small leaflet blades
    raked forward on both sides every third pixel (big: larger blades every fourth, for the 64 px texture) and one at
    its tip; quarter turns."""
    sp = {}
    pts = twig(rng, rng.uniform(*L), slope=(0.0, 0.3), bend=(-0.3, 0.3))
    for (x, y) in pts:
        put(sp, x, y, 0.62)
    every = 4 if big else 3
    blade = ((1, 1), (2, 2), (2, 1), (3, 2), (3, 3)) if big else ((1, 1), (2, 2), (2, 1))
    ph = int(rng.integers(every))
    for i, (x, y) in enumerate(pts[:-1]):
        if (i + ph) % every or i == 0:
            continue
        for s, t0 in ((-1, 0.94), (1, 0.76)):
            for (dx, dy) in blade:
                put(sp, x + dx, y + s * dy, t0 - (0.08 if dx > dy else 0.0))
        shadow(sp, x + every, y + every)
    x, y = pts[-1]
    for dx in (1, 2):
        put(sp, x + dx, y, 0.90)
    return orient(sp, rng, 0.5)


def broad(rng, S):
    k = S["shape"]
    sc = rng.uniform(0.9, 1.1)
    if k in ST:
        m = ST[k][int(rng.integers(len(ST[k])))]
        if S.get("hang"):
            q = 0 if rng.random() < 0.8 else (1 if rng.random() < 0.5 else 3)
        else:
            q = int(rng.integers(4))
        if S.get("scale"):
            m = _scale(m, S["scale"])
        m = _turn(m, q, rng.random() < 0.5)
    else:
        L, W = S["size"]
        if S.get("hang"):
            ang = math.pi / 2 + math.radians(rng.uniform(-S["hang"], S["hang"]))
        else:
            ang = rng.uniform(0, 2 * math.pi)
        m = _outline(k, L * sc, W * sc, ang)
    return _shade_leaf(m, rng, notch=S.get("notch", 0.35), gloss=S.get("gloss", 0.0), vein=S.get("vein", 0.0),
                       flat=S.get("flat", 0.0), dome=S.get("dome", False), shadow=S.get("shadow"))


MOTIFS = {"fir": fir, "noble": noble, "spruce": spruce, "sitka": sitka, "hemlock": hemlock, "star": star,
          "pine": pine, "cedar": cedar, "juniper": juniper, "larch": larch, "yew": yew, "redwood": redwood}



# ------------------------------------------------------------------------------------------------ the texture
def element(rng, S):
    m = S["motif"]
    if m == "broad":
        return broad(rng, S)
    if m == "ash":
        return ash(rng, **S.get("kw", {}))
    kw = dict(S.get("kw", {}))
    for k, v in list(kw.items()):
        if k == "L":
            kw[k] = rng.uniform(*v)
    return MOTIFS[m](rng, **kw)


# grey levels, vanilla's: front leaves 140-205 (lit) with mid greys at their shaded rim, back leaves 85-135,
# shadow pixels 45-75.
S_FRONT = (100, 108)


def _grey(t, layer, rng, S=None):
    """The grey of a sprite pixel of light t (t < 0: shadow) in the front (layer 1) or back layer, per species
    `front`, `backg` (offset, span) and `shade` (shadow range, front layer; the back layer's is 10 darker)."""
    S = S or {}
    f = S.get("front", S_FRONT)
    b = S.get("backg", (74, 72))
    if t < 0:
        lo, hi = S.get("shade", (52, 74))
        return rng.uniform(lo, hi) if layer else rng.uniform(lo - 8, hi - 12)
    if layer:
        return f[0] + f[1] * t
    return b[0] + b[1] * t


def paint(size, seed, S, density):
    rng = np.random.default_rng(seed)
    G = np.zeros((size, size)); A = np.zeros((size, size), bool); Ly = np.zeros((size, size), int)
    for layer, share in ((0, S.get("back", 0.5)), (1, 1.0)):
        n = max(1, int(round(S["n"] * (size / 32) ** 2 * density * share)))
        g = int(math.ceil(math.sqrt(n)))
        cells = [(i, j) for i in range(g) for j in range(g)]
        rng.shuffle(cells)
        for (i, j) in cells[:n]:
            sp = element(rng, S)
            best = None
            for _ in range(S.get("tries", 6)):
                x0 = int((i + rng.random()) * size / g); y0 = int((j + rng.random()) * size / g)
                ov = sum(1 for (dx, dy), t in sp.items() if t >= 0 and Ly[(y0 + dy) % size, (x0 + dx) % size] == layer
                         and A[(y0 + dy) % size, (x0 + dx) % size])
                if best is None or ov < best[0]:
                    best = (ov, x0, y0)
                if ov == 0:
                    break
            _, x0, y0 = best
            # shadows first, so the leaf pixels of the same sprite always win
            for (dx, dy), t in sorted(sp.items(), key=lambda kv: kv[1]):
                x = (x0 + dx) % size; y = (y0 + dy) % size
                v = _grey(t, layer, rng, S)
                if t < 0:
                    if A[y, x] and (Ly[y, x] == layer and G[y, x] > 80):
                        continue      # a shadow never covers a leaf pixel of its own layer
                    if A[y, x]:
                        v = min(v, G[y, x])
                j = S.get("jit", 3)
                G[y, x] = v + rng.uniform(-j, j); A[y, x] = True; Ly[y, x] = layer
    return G, A


def clean(G, A):
    """Drops pixels with no neighbour at all, and dark pixels (shadows, back layer) touching others only at a corner;
    a lit pixel touching at a corner stays (a needle tip, as in vanilla's pine)."""
    for _ in range(2):
        n = np.roll(A, 1, 0).astype(int) + np.roll(A, -1, 0) + np.roll(A, 1, 1) + np.roll(A, -1, 1)
        n8 = n + np.roll(np.roll(A, 1, 0), 1, 1) + np.roll(np.roll(A, 1, 0), -1, 1) + np.roll(np.roll(A, -1, 0), 1, 1) \
            + np.roll(np.roll(A, -1, 0), -1, 1)
        A = A & (n8 > 0) & ~((n == 0) & (G < 120))
    return G, A


def texture(size, seed, S):
    if size > 32 and "large" in S:
        S = dict(S, **S["large"])   # the 64 px texture: bigger elements, as vanilla's large leaves have
    lo, hi = S.get("cover", (0.46, 0.56))
    tgt = (lo + hi) / 2
    best = None
    dens = 1.0
    for _ in range(14):
        G, A = paint(size, seed, S, dens)
        G, A = clean(G, A)
        c = A.mean()
        if best is None or abs(c - tgt) < abs(best[2] - tgt):
            best = (G, A, c)
        if lo <= c <= hi:
            break
        dens = min(3.0, dens * (1.0 + (tgt - c) * 2.0))
    G, A, c = best
    # mean shift only (keeps vanilla's absolute contrast), clamp to vanilla's range
    m = S.get("mean")
    if m is not None:
        G = np.where(A, G + (m - G[A].mean()), G)
    tone = S.get("tone")   # optional (mean, std) per size: the light spread of vanilla's own texture of that size
    if tone:
        tm, ts = tone["large"] if size > 32 else tone["small"]
        G = np.where(A, tm + (G - G[A].mean()) * (ts / max(G[A].std(), 1e-6)), G)
    G = np.clip(G, 42, 215)
    q = S.get("quant", 1)
    G = np.minimum(np.round(G / q) * q, 215)   # vanilla's greys repeat (a painter's palette), not every pixel its own
    out = np.zeros((size, size, 4))
    out[..., 0] = out[..., 1] = out[..., 2] = np.where(A, G, 0)
    c = S.get("cast")
    if c:
        # a faint blue cast (blue-grey conifers), well inside validate.py's limit (channels within 24 of each other)
        for k in range(3):
            out[..., k] = np.where(A, np.round(G * c[k]), 0)
    out[..., 3] = A * 255
    return out



# ------------------------------------------------------------------------------------------------ species
CON = dict(cover=(0.44, 0.54), mean=126, back=0.55, front=(78, 132), backg=(66, 76), shade=(70, 90), jit=5, quant=3)
BRD = dict(motif="broad", cover=(0.58, 0.68), mean=146, back=0.5, backg=(56, 72), jit=4, quant=2)
SPECIES = {
    # firs: flat two-ranked sprays
    "douglasfir": dict(CON, motif="fir", n=7, kw=dict(L=(10.0, 14.0), up=2, down=1, every=2, sub=1, dark=0.45),
                       large=dict(n=4, mean=138, shade=(76, 94),
                                  kw=dict(L=(16.0, 21.0), up=2, down=1, every=2, sub=2, dark=0.45))),
    "grandfir": dict(CON, motif="fir", n=8, tries=12, front=(84, 120), shade=(78, 96),
                     kw=dict(L=(10.0, 13.0), up=2, down=2, every=2, slope=(0.0, 0.1), bend=(-0.08, 0.08), opp=True,
                             dark=0.9),
                     large=dict(n=5, kw=dict(L=(14.0, 18.0), up=2, down=2, every=2, slope=(0.0, 0.1),
                                             bend=(-0.08, 0.08), opp=True, dark=0.9))),
    "noblefir": dict(CON, motif="noble", n=11, front=(84, 120), shade=(78, 96), cast=(0.97, 1.0, 1.03), quant=2,
                     jit=6, kw=dict(L=(8.0, 11.0), n=3), large=dict(n=7, mean=138, kw=dict(L=(11.0, 15.0), n=3))),
    "subalpinefir": dict(CON, motif="fir", n=9, kw=dict(L=(7.0, 10.0), up=2, down=0, every=2, rake_up=0.0, dark=0.3,
                                                        slope=(0.1, 0.45))),
    # spruces: stiff bristly shoots
    "sitkaspruce": dict(CON, motif="sitka", n=8, front=(86, 116), shade=(80, 98), cast=(0.97, 1.0, 1.03),
                        kw=dict(L=(8.0, 11.0), n=3, every=3, quarter=0.0),
                        large=dict(n=5, kw=dict(L=(11.0, 15.0), n=3, every=3, quarter=0.0))),
    "engelmannspruce": dict(CON, motif="spruce", n=16, cover=(0.50, 0.58), cast=(0.97, 1.0, 1.03),
                            kw=dict(L=(5.0, 7.0), n=2, gap=0.9, tone=(0.80, 0.68), tip=0.22, core=0.66, ln2=0.7,
                                    quarter=0.5),
                            large=dict(n=10, kw=dict(L=(7.0, 9.0), n=2, gap=0.9, tone=(0.80, 0.68), tip=0.22, core=0.66,
                                                     ln2=0.7, quarter=0.5))),
    # hemlocks: western flat drooping sprays, mountain star tufts
    "westernhemlock": dict(CON, motif="hemlock", n=7, kw=dict(L=(10.0, 14.0), branches=(2, 3)),
                           large=dict(n=4, kw=dict(L=(14.0, 19.0), branches=(3, 4)))),
    "mountainhemlock": dict(CON, motif="star", n=12, shade=(78, 96), cover=(0.50, 0.58), cast=(0.97, 1.0, 1.03),
                            kw=dict(L=(5.0, 8.0), tufts=(2, 2)), large=dict(n=8, kw=dict(L=(7.0, 10.0), tufts=(2, 3)))),
    # pines: needle bundles
    "ponderosapine": dict(CON, motif="pine", n=7, kw=dict(L=(8.0, 12.0), up=4, down=5, every=3)),
    "lodgepolepine": dict(CON, motif="pine", n=10, kw=dict(L=(6.0, 9.0), up=3, down=3, every=4, pair=True)),
    "shorepine": dict(CON, motif="pine", n=12, kw=dict(L=(5.0, 8.0), up=2, down=3, every=4, pair=True,
                                                       slope=(0.3, 0.7))),
    "sugarpine": dict(CON, motif="pine", n=8, kw=dict(L=(7.0, 10.0), up=0, down=5, every=2, brush=0, thin=True),
                      mean=134),
    "westernwhitepine": dict(CON, motif="pine", n=9, kw=dict(L=(6.0, 9.0), up=1, down=4, every=2, brush=0,
                                                             thin=True), mean=134),
    # cedars and cypress: flat scale sprays
    "redcedar": dict(CON, motif="cedar", n=7, kw=dict(L=(10.0, 13.0), every=3, blen=0.4, sub=0.5, droop=(0.3, 0.9))),
    "incensecedar": dict(CON, motif="cedar", n=9, kw=dict(L=(8.0, 11.0), every=2, blen=0.25, sub=0.2,
                                                          droop=(-0.2, 0.2), slope=(0.3, 0.7), quarter=0.5)),
    "portorfordcedar": dict(CON, motif="cedar", n=8, kw=dict(L=(9.0, 12.0), every=3, blen=0.45, sub=1.0,
                                                             droop=(-0.3, 0.4))),
    "westernjuniper": dict(CON, motif="juniper", n=9, jit=4, kw=dict(L=(3.0, 4.0))),
    "westernlarch": dict(CON, motif="larch", n=8, cover=(0.40, 0.48), kw=dict(L=(10.0, 13.0), tufts=(2, 2), r=2),
                         mean=134),
    "pacificyew": dict(CON, motif="yew", n=8, kw=dict(L=(10.0, 13.0), needle=2, every=3), mean=112),
    "redwood": dict(CON, motif="redwood", n=6, kw=dict(L=(9.0, 12.0), needle=2, sprays=(3, 4))),
    # broadleaves (large: the 64 px texture's leaves, about as many pixels across as vanilla's large leaves)
    "aspen": dict(BRD, shape="aspen", n=14, back=0.9, hang=True, notch=0.2, dome=True, front=(92, 122), shadow=0.0,
                  large=dict(shape="aspen_l", n=8, back=0.7, front=(94, 118), shade=(62, 80))),
    "cottonwood": dict(BRD, shape="cottonwood", n=12, back=0.9, hang=True, notch=0.3, dome=True, front=(92, 122),
                       large=dict(n=7, scale=1.35, back=0.7)),
    "redalder": dict(BRD, shape="redalder", n=13, back=0.9, hang=True, notch=0.3, vein=0.6, dome=True, jit=2, quant=4,
                     front=(92, 122), large=dict(quant=2.5, n=8, scale=1.35, back=0.7)),
    "bigleafmaple": dict(BRD, shape="bigleafmaple", n=10, notch=0.15, large=dict(n=5, scale=1.5)),
    "vinemaple": dict(BRD, shape="vinemaple", n=15, notch=0.12, large=dict(n=8, scale=1.4)),
    "whiteoak": dict(BRD, shape="whiteoak", n=13, notch=0.15, large=dict(n=7, scale=1.4)),
    "blackoak": dict(BRD, shape="blackoak", n=14, notch=0.1, large=dict(n=7, scale=1.4)),
    "willow": dict(BRD, shape="lance", n=26, size=(8.5, 2.6), hang=30, notch=0.2, jit=2, quant=4,
                   large=dict(quant=2.5, n=14, size=(12.0, 3.4))),
    "tanoak": dict(BRD, shape="oblong", n=18, size=(8.0, 4.0), notch=0.45, vein=0.7, large=dict(n=10, size=(11.0, 5.4))),
    "myrtle": dict(BRD, shape="lance", n=20, size=(8.0, 3.4), notch=0.1, gloss=0.8, large=dict(n=11, size=(11.0, 4.6))),
    "chinquapin": dict(BRD, shape="lance", n=24, size=(7.0, 3.0), notch=0.15, gloss=0.5, flat=0.1, mean=136,
                       large=dict(n=11, size=(11.0, 4.4))),
    "madrone": dict(BRD, shape="ellipse", n=14, back=0.8, size=(8.0, 4.4), notch=0.08, gloss=0.9, vein=0.5, dome=True,
                    front=(92, 122), large=dict(n=8, size=(11.0, 6.0), back=0.7)),
    "oregonash": dict(BRD, motif="ash", n=12, notch=0.15, cover=(0.5, 0.6),
                      large=dict(n=7, kw=dict(L=(10.0, 14.0), big=True))),
}


# California pines (graypine: long drooping grey-green needles, sparse; giantsequoia: blue-green scale-like sprays)
SPECIES["graypine"] = dict(CON, motif="pine", n=7, cover=(0.34, 0.42), front=(104, 130), shade=(80, 98),
                           cast=(0.97, 1.0, 1.03), kw=dict(L=(11.0, 15.0), up=0, down=7, every=2, brush=0, thin=True),
                           mean=136)
SPECIES["giantsequoia"] = dict(CON, motif="juniper", n=9, jit=4, cast=(0.97, 1.0, 1.03), kw=dict(L=(4.0, 5.5)),
                              large=dict(n=7, kw=dict(L=(5.0, 6.5))))


# ---- California invasives and desert (own block, so other species' edits do not collide)
SPECIES["eucalyptus"] = dict(BRD, shape="lance", n=16, size=(12.0, 3.0), hang=22, notch=0.2, flat=0.15, jit=2, quant=3, cover=(0.40, 0.50),
                             mean=132, shade=(56, 78), large=dict(quant=2.5, n=9, size=(17.0, 4.0)))


# ---- California oaks (own block)
# blue oak: small, oblong, shallowly wavy-edged leaves; valley oak: deeply cut lobes on a longer leaf; live oak: small
# glossy elliptic holly-like leaves with spiny teeth (evergreen, tinted dark by its colour maps)
ST["valleyoak"] = [_stencil(r) for r in (
    ["....s....", ".X..XX...", ".XX.XXX..", "..XXXXXXX", "XX.XXXX..", "XXXXXX.XX", "..XXXXXX.", ".XX.XXX..", "..XXXXX.X",
     "...XX.XX.", "....X...."],
    ["...s....", "X..XX...", "XX.XXX.X", ".XXXXXXX", "XXXXXX..", "XX.XXXXX", ".XXXXX..", "..XXX.XX", "..XXXXX.", "...X.X.."],
)]
SPECIES["blueoak"] = dict(BRD, shape="oblong", n=21, size=(6.5, 3.2), notch=0.5, vein=0.5, flat=0.05,
                          large=dict(n=11, size=(9.5, 4.6)))
SPECIES["valleyoak"] = dict(BRD, shape="valleyoak", n=12, notch=0.15, large=dict(n=7, scale=1.5))
SPECIES["liveoak"] = dict(BRD, shape="ellipse", n=19, back=0.8, size=(6.5, 3.8), notch=0.4, gloss=0.9, vein=0.4, dome=True,
                          front=(92, 122), mean=132, large=dict(n=10, size=(9.5, 5.4), back=0.7))


# ---- Yucca rosettes (Joshua tree; meant for the Mojave yucca too). The leaf texture is not a tile of small leaves: it is one
# star of stiff dagger leaves radiating from the centre, and the leaf block's shape (shapes/block/tree/yucca/rosette.json)
# crosses planes of it, so a clump of these blocks is a spiky pom-pom.
def rosette(size, seed, S):
    rng = np.random.default_rng(seed)
    k = size / 32.0
    G = np.zeros((size, size)); A = np.zeros((size, size), bool); Ly = np.zeros((size, size), int)
    c = size / 2.0 - 0.5
    # optional (default off, other rosettes unchanged): `upfan` (min, max angle in degrees, image space, -90 = up) keeps the
    # live leaves to an upward fan; `hub` (x, y fractions) moves where they meet; `skirt` (count) adds dead leaves hanging
    # down from the hub, darker and drooping, as on a Joshua tree head
    fan = S.get("upfan"); hx, hy = S.get("hub", (0.5, 0.5))
    ox, oy = int(round(size * hx)), int(round(size * hy))
    for layer, share, (l0, l1) in ((0, S.get("back", 0.6), (0.5, 0.78)), (1, 1.0, (0.78, 1.0))):
        n = int(round(S["n"] * share))
        base = rng.uniform(0, 2 * math.pi)
        for i in range(n):
            ang = base + (i + rng.uniform(-0.3, 0.3)) * 2 * math.pi / n
            if fan:
                ang = math.radians(fan[0] + (fan[1] - fan[0]) * (i + rng.uniform(0.1, 0.9)) / n)
            L = rng.uniform(l0, l1) * (size / 2 - 1.0) * S.get("lenk", 1.0)
            w0 = S.get("w0", 2.6)                    # width at the base, px
            bend = rng.uniform(-0.15, 0.15)          # a gentle curve along the leaf
            ca, sa = math.cos(ang), math.sin(ang)
            R = int(L) + 2
            for dy in range(-R, R + 1):
                for dx in range(-R, R + 1):
                    u = dx * ca + dy * sa
                    v = -dx * sa + dy * ca
                    if u < 1.5 or u > L:
                        continue
                    t = u / L
                    v -= bend * u * t
                    hw = (w0 * (1 - t) + 0.5 * t) / 2 + 0.15
                    if abs(v) > hw:
                        continue
                    x = ox + dx; y = oy + dy
                    if not (0 <= x < size and 0 <= y < size):
                        continue
                    if layer == 0 and A[y, x] and Ly[y, x] == 1:
                        continue
                    # light: the base dark, the tip lit; the lower-right edge of a leaf shaded (vanilla's two tones)
                    lit = 0.45 + 0.55 * t
                    if v * (ca - sa) > 0.3 * hw and hw > 0.9:
                        lit -= 0.22
                    G[y, x] = _grey(lit, layer, rng, S) + rng.uniform(-S.get("jit", 3), S.get("jit", 3))
                    A[y, x] = True; Ly[y, x] = layer
    # the skirt: dead leaves hanging from the hub, behind the live ones, dark and drooping
    for i in range(S.get("skirt", 0)):
        ang = math.radians(90 + rng.uniform(-55, 55))
        L = rng.uniform(0.3, 0.5) * (size / 2 - 1.0)
        ca, sa = math.cos(ang), math.sin(ang)
        for s in np.linspace(1.0, L, int(L * 3)):
            x = int(round(ox + ca * s)); y = int(round(oy + sa * s + 0.02 * s * s))
            for wx in ((0,) if s > L * 0.6 else (0, 1)):
                xx = x + wx
                if 0 <= xx < size and 0 <= y < size and not A[y, xx]:
                    G[y, xx] = rng.uniform(84, 118); A[y, xx] = True; Ly[y, xx] = 0
    # the hub: a small dark heart where the leaves meet
    r = 1.2 * k ** 0.5
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            if dx * dx + dy * dy <= r * r:
                x = ox + dx; y = oy + dy
                G[y, x] = rng.uniform(70, 88); A[y, x] = True; Ly[y, x] = 1
    return clean(G, A)


_texture_plain = texture


def texture(size, seed, S):  # noqa: F811  (a rosette species is drawn by rosette(); every other species as before)
    if not S.get("rosette"):
        return _texture_plain(size, seed, S)
    if size > 32 and "large" in S:
        S = dict(S, **S["large"])
    G, A = rosette(size, seed, S)
    m = S.get("mean")
    if m is not None:
        G = np.where(A, G + (m - G[A].mean()), G)
    tone = S.get("tone")   # optional (mean, std) per size: the light spread of vanilla's own texture of that size
    if tone:
        tm, ts = tone["large"] if size > 32 else tone["small"]
        G = np.where(A, tm + (G - G[A].mean()) * (ts / max(G[A].std(), 1e-6)), G)
    G = np.clip(G, 42, 215)
    q = S.get("quant", 1)
    G = np.minimum(np.round(G / q) * q, 215)
    out = np.zeros((size, size, 4))
    out[..., 0] = out[..., 1] = out[..., 2] = np.where(A, G, 0)
    c = S.get("cast")
    if c:  # r3: a rosette species' cast was ignored here (only the Joshua tree draws rosettes)
        for k in range(3):
            out[..., k] = np.where(A, np.round(G * c[k]), 0)
    out[..., 3] = A * 255
    return out


SPECIES["joshuatree"] = dict(CON, rosette=True, motif="broad", n=18, back=0.8, w0=3.8, cover=(0.3, 0.4), mean=128, jit=6, quant=3,
                             front=(60, 150), backg=(50, 80), shade=(56, 78), large=dict(n=26, w0=5.2))


# ---- Fan palm fronds (California fan palm). The leaf texture is one whole frond: a pleated fan blade on a long toothed
# petiole, the petiole running up from the bottom edge to the hastula at mid-height, the blade radiating from there through
# about 210 degrees. The inner blade is solid with its pleats as radiating light and dark folds (lit left face, shaded right
# face, a dark valley between); the outer part splits into drooping segment tips with pale threads (the filaments of
# Washingtonia filifera) hanging from the clefts. The leaf block's shape (shapes/block/tree/fanpalm/crown.json) sets planes
# of it around the block's centre, so a clump of crown blocks is a ball of fans on stalks.
def fan(size, seed, S):
    rng = np.random.default_rng(seed)
    k = size / 64.0
    G = np.zeros((size, size)); A = np.zeros((size, size), bool); Ly = np.zeros((size, size), int)
    cx = size / 2.0 - 0.5
    hy = S.get("hub", 0.52) * size                 # the hastula
    R = S.get("radius", 0.48) * size               # blade radius
    rj = S.get("joined", 0.58)                     # the blade is joined to this share of the radius, split beyond
    span = math.radians(S.get("span", 212))
    n = int(S.get("segs", 26))
    dphi = span / n
    droop = S.get("droop", 7.0) * k

    def px(x, y, v, layer=1, over=True):
        xi, yi = int(round(x)), int(round(y))
        if 0 <= xi < size and 0 <= yi < size:
            if over or not A[yi, xi]:
                G[yi, xi] = v; A[yi, xi] = True; Ly[yi, xi] = layer

    # the petiole: from the bottom edge to the hub, wider at its foot, lit left column and shaded right
    top = int(hy) + 1
    for y in range(size - 1, top - 1, -1):
        f = (y - top) / max(1, size - 1 - top)     # 0 at the hub, 1 at the foot
        w = 1.0 + 1.2 * f * k
        x0 = cx + rng.uniform(-0.15, 0.15)
        for i in range(int(math.ceil(w)) + 1):
            xx = x0 - w / 2 + i
            lit = 0.72 if i == 0 else (0.5 if i < w else 0.34)
            px(xx, y, _grey(lit, 1, rng, S) + rng.uniform(-3, 3))
        if f > 0.25 and rng.random() < S.get("teeth", 0.22):   # hooked marginal teeth on the lower petiole
            side = -1 if rng.random() < 0.5 else 1
            px(x0 + side * (w / 2 + 1.0), y, _grey(0.42, 1, rng, S))
    # the joined inner blade, pixel by pixel: which pleat a pixel is on (its angle) and where across it: the lit left face,
    # the shaded right face, a 1 px dark valley; near the hub the pleats are too narrow to show, one mid tone
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    dx, dy = xx - cx, yy - hy
    rr = np.hypot(dx, dy)
    ph = np.arctan2(dx, -dy)                         # 0 straight up, positive to the right
    inner = (rr <= rj * R + 0.5) & (np.abs(ph) <= span / 2) & (rr >= 1.0)
    fold = 2 * dphi                                  # a fold of the joined blade spans two segments (at 1 px a pleat would not show)
    seg = (ph + span / 2) / fold
    u = seg - np.floor(seg)
    tr = np.clip(rr / R, 0, 1)
    wpx = rr * fold                                  # fold width in pixels at this radius
    lit = np.where(u < 0.45, 0.6 + 0.4 * tr, 0.3 + 0.28 * tr)
    lit = np.where((u >= 0.86) & (wpx >= 3.0), -1.0, lit)
    lit = np.where(wpx < 1.6, 0.44 + 0.2 * tr, lit)
    for y, x in zip(*np.nonzero(inner)):
        G[y, x] = _grey(float(lit[y, x]), 1, rng, S) + rng.uniform(-S.get("jit", 3), S.get("jit", 3))
        A[y, x] = True; Ly[y, x] = 1
    # the split tips: one strip per pleat beyond the joined blade, drooping more toward the sides, narrowing to a point
    for i in range(n):
        phi = -span / 2 + (i + 0.5) * dphi
        side = abs(math.sin(phi))
        L = R * rng.uniform(0.82, 1.0)
        r0 = rj * R
        if L <= r0 + 1:
            continue
        sx, sy = math.sin(phi), -math.cos(phi)
        nx, ny = -sy, sx
        r = r0
        while r <= L:
            f = (r - r0) / (L - r0)
            dd = droop * f * f * (0.3 + 0.7 * side)
            x = cx + sx * r; y = hy + sy * r + dd
            hw = max(0.5, (r0 * dphi / 2) * (1 - 0.75 * f))
            v = -hw
            while v <= hw + 1e-6:
                lt = 0.62 + 0.3 * f if v < 0 else 0.4 + 0.2 * f
                px(x + nx * v, y + ny * v, _grey(lt, 1, rng, S) + rng.uniform(-S.get("jit", 3), S.get("jit", 3)))
                v += 0.5
            r += 0.4
        # a filament hanging from the cleft on the pleat's right, now and then
        if rng.random() < S.get("threads", 0.45):
            r1 = rng.uniform(r0 + 1, L * 0.9)
            f = (r1 - r0) / (L - r0)
            dd = droop * f * f * (0.3 + 0.7 * side)
            x = cx + sx * r1 + nx * (r1 * dphi / 2); y = hy + sy * r1 + dd
            ln = max(2, int(rng.integers(3, 8) * k))
            curl = rng.uniform(-0.35, 0.35)
            for j in range(ln):
                px(x + curl * j, y + 1 + j, _grey(rng.uniform(0.9, 1.0), 1, rng, S), over=False)
    # the hastula: a small dark wedge where the petiole meets the blade
    for dy in range(-1, 2):
        for dx in range(-1, 2):
            if abs(dx) + abs(dy) <= 1:
                px(cx + dx, hy + dy, rng.uniform(66, 82))
    return clean(G, A)


_texture_rosette = texture


def texture(size, seed, S):  # noqa: F811  (a fan species is drawn by fan(); every other species as before)
    if not S.get("fan"):
        return _texture_rosette(size, seed, S)
    if size > 32 and "large" in S:
        S = dict(S, **S["large"])
    G, A = fan(size, seed, S)
    m = S.get("mean")
    if m is not None:
        G = np.where(A, G + (m - G[A].mean()), G)
    tone = S.get("tone")   # optional (mean, std) per size: the light spread of vanilla's own texture of that size
    if tone:
        tm, ts = tone["large"] if size > 32 else tone["small"]
        G = np.where(A, tm + (G - G[A].mean()) * (ts / max(G[A].std(), 1e-6)), G)
    G = np.clip(G, 42, 215)
    q = S.get("quant", 1)
    G = np.minimum(np.round(G / q) * q, 215)
    out = np.zeros((size, size, 4))
    out[..., 0] = out[..., 1] = out[..., 2] = np.where(A, G, 0)
    out[..., 3] = A * 255
    return out


SPECIES["fanpalm"] = dict(CON, fan=True, motif="broad", front=(84, 120), shade=(56, 74), mean=108, jit=6, quant=3,
                          segs=18, droop=5.0, large=dict(segs=26, droop=7.0))

# Pacific dogwood: opposite, oval leaves 8-12 cm with a short point, a smooth (untoothed) edge and deep curved veins,
# held level in flat sprays; the colour map does the season (pale green in spring, red-pink and burgundy in autumn)
SPECIES["pacificdogwood"] = dict(BRD, shape="ellipse", n=15, back=0.85, size=(8.0, 4.6), notch=0.06, vein=0.7, dome=True,
                                 front=(92, 124), large=dict(n=8, size=(11.0, 6.2), back=0.7))


# ---- Washington and California P2 trees (cloned from their parent species)
def _lclone(parent, **kw):
    import copy
    d = copy.deepcopy(SPECIES[parent])
    d.update(kw)
    return d


SPECIES["pacificsilverfir"] = _lclone("grandfir", mean=112, front=(74, 110), shade=(70, 90))  # dark, glossy, flat sprays
SPECIES["alaskacedar"] = _lclone("redcedar", kw=dict(L=(11.0, 14.0), every=3, blen=0.5, sub=0.6, droop=(0.7, 1.4)))  # hangs limp
SPECIES["subalpinelarch"] = _lclone("westernlarch", cover=(0.46, 0.54), kw=dict(L=(7.0, 10.0), tufts=(2, 3), r=2))  # stubby tufts
SPECIES["jeffreypine"] = _lclone("ponderosapine", kw=dict(L=(10.0, 14.0), up=4, down=5, every=3), mean=130)
SPECIES["whitefir"] = _lclone("grandfir", kw=dict(L=(11.0, 14.0), up=2, down=2, every=2, slope=(0.0, 0.1), bend=(-0.08, 0.08),
                                                   opp=True, dark=0.9), mean=130, front=(88, 124))
SPECIES["redfir"] = _lclone("noblefir", kw=dict(L=(7.0, 10.0), n=3), large=dict(n=7, mean=136, kw=dict(L=(10.0, 13.0), n=3)))
SPECIES["pinyon"] = dict(CON, motif="pine", n=11, cover=(0.50, 0.58), kw=dict(L=(5.0, 7.0), up=2, down=3, every=3, pair=True))
SPECIES["sycamore"] = _lclone("bigleafmaple", n=11, mean=154, large=dict(n=6, scale=1.5))

# graphics push r1 (docs/reviews/graphics/conifers-fir-r1.md): the true firs, spruces, hemlocks and larches take vanilla
# pine's light spread (large: mean 131, std 27, shadows from 83; small: mean 120, std 39, lights to 188). Ours were
# darker-shadowed and duller-lit (large std 32-36, p2 48-63; small p98 about 171), so they read murkier than vanilla's pine.
for _sid in ("douglasfir", "grandfir", "noblefir", "pacificsilverfir", "redfir", "whitefir", "subalpinefir", "engelmannspruce",
             "sitkaspruce", "mountainhemlock", "westernhemlock", "subalpinelarch", "westernlarch"):
    SPECIES[_sid] = dict(SPECIES[_sid], tone={"large": (131, 28), "small": (120, 37)}, quant=2)
# batch 2: the larches' spur-shoot rosettes were drawn two or three to a twig and packed where twigs met, so the textures
# were clumps with big holes; now one rosette on a short stub, more of them, each placed where it overlaps least (an
# even scatter of soft tufts, more of them in the back layer)
for _sid, _L in (("westernlarch", (4.0, 6.0)), ("subalpinelarch", (4.5, 6.5))):
    SPECIES[_sid] = dict(SPECIES[_sid], n=18, tries=16, back=0.8, kw=dict(L=_L, tufts=(1, 1), r=2))
# mountain hemlock and Engelmann spruce: pure grey like vanilla's leaves; their blue comes only from their shared season map
# (needlescool, pulled towards vanilla's needle colour); hemlock's darker, denser blue-green and Engelmann's lighter
# blue-grey are the textures' brightness (one map for both: the colour map budget)
SPECIES["mountainhemlock"] = dict(SPECIES["mountainhemlock"], cast=None, tone={"large": (116, 28), "small": (106, 36)})
SPECIES["engelmannspruce"] = dict(SPECIES["engelmannspruce"], cast=None, tone={"large": (140, 26), "small": (130, 35)})
# batch 4: noble fir and Pacific silver fir apart in value: noble's needles lighter (its blue is its season map's), silver
# fir's a darker green with more contrast between the lit needle tops and the shade under them (it reads glossier)
SPECIES["noblefir"] = dict(SPECIES["noblefir"], tone={"large": (140, 27), "small": (130, 36)})
SPECIES["pacificsilverfir"] = dict(SPECIES["pacificsilverfir"], tone={"large": (112, 34), "small": (102, 42)})
# batch 6: subalpine larch in summer is a sparse, soft blue-green: fewer tufts, in clumps of two or three on a twig, so sky
# shows through (cover 0.34-0.42), the greys darker than western larch's (its crown sits under vanilla larch's value) and a
# faint cool cast (the season map is shared with western larch: the colour map budget)
SPECIES["subalpinelarch"] = dict(SPECIES["subalpinelarch"], n=10, back=0.6, cover=(0.34, 0.42),
                                 kw=dict(L=(4.5, 6.5), tufts=(2, 3), r=2), tone={"large": (128, 28), "small": (116, 36)},
                                 cast=(1.02, 1.0, 1.06))
# batch 7 (coordinator on r1 game 8: the July crown a dense dark blue-green column, the spruce's value): sparser still,
# tufts with gaps between (cover 0.30-0.36, the least validate allows), lighter greys and a warm cast towards yellow-green
# (the season map is larchgold, shared with western larch, whose July is accepted, so only the texture moves)
SPECIES["subalpinelarch"] = dict(SPECIES["subalpinelarch"], n=8, cover=(0.30, 0.36), tone={"large": (140, 26), "small": (128, 34)},
                                 cast=(1.07, 1.03, 0.93))
# (r1 game 6: in July it read darker and bluer than the spruces and firs round it; a subalpine larch in summer is a soft, light
# blue-green, lighter than spruce or fir: the greys 16 % lighter and the cast evened out (red and blue a little up), towards
# grey-green; October's gold, lighter with it, comes nearer vanilla larch's)

# graphics push r1, conifers-pine (own block; docs/reviews/graphics/conifers-pine-r1.md): gray pine's hanging needles were a
# comb (a level twig with seven-pixel teeth straight down, every other column); now drooping sprays raked forward on a
# sloping twig, vanilla pine's grammar drawn long. Giant sequoia's forking cords tiled into a maze of thin lines; now
# short stubby scale sprigs (cedar fronds without nubs, shorter than the cedars'), cord-like and not flat. Both
# take vanilla pine's light spread (std about 27-31, not 34-38) and pure grey like vanilla's leaves: their blue comes
# from the needlesBlue season map, the baked cast only pushed them off vanilla's saturation.
SPECIES["graypine"] = dict(SPECIES["graypine"], cover=(0.40, 0.48), front=(100, 104), shade=(82, 98), cast=None,
                           kw=dict(L=(9.0, 12.0), up=1, down=5, every=2, rake=0.5, thin=True, slope=(0.2, 0.6)))
# (b15/b16 verdicts: it read dark, saturated blue-teal) gray pine is the palest conifer, grey-green not teal: greys a clear
# step lighter (mean 136 to 146, p2 still inside vanilla's band), no cast, and the season map is western juniper's dusty
# grey-green (juniperdusty, graypine.json) instead of needlesBlue. No own season map: the client caps colour maps at 40.
SPECIES["graypine"] = dict(SPECIES["graypine"], mean=146)
SPECIES["giantsequoia"] = dict(SPECIES["giantsequoia"], motif="cedar", n=10, front=(88, 104), shade=(78, 96), mean=128, cast=None,
                               kw=dict(L=(6.0, 9.0), every=2, blen=0.25, sub=0.0, droop=(0.2, 0.7), slope=(0.1, 0.5)),
                               large=dict(n=8, kw=dict(L=(8.0, 11.0), every=2, blen=0.25, sub=0.0, droop=(0.2, 0.7),
                                                       slope=(0.1, 0.5))))
# (batch 2) Alaska yellow-cedar: fewer, wider flat sprays that hang a little (were busy vertical threads)
SPECIES["alaskacedar"] = dict(SPECIES["alaskacedar"], kw=dict(SPECIES["alaskacedar"]["kw"], L=(9.0, 12.0), every=2, blen=0.4,
                                                              sub=0.7, droop=(0.4, 0.9)))
# (r1 batch 5, game b3c: the dense side shoots (every 2, sub 0.7) made a ladder of small square holes that repeated block after
# block) longer, limp sprays hanging down with few side shoots, so the gaps between them vary in size and place
SPECIES["alaskacedar"] = dict(SPECIES["alaskacedar"], kw=dict(SPECIES["alaskacedar"]["kw"], every=3, sub=0.3, droop=(0.8, 1.4),
                                                              blen=0.55))
# (batch 3) shore pine: a dense, dark-green coastal crown (darker grey, fuller cover)
SPECIES["shorepine"] = dict(SPECIES["shorepine"], mean=118, cover=(0.48, 0.56))
# (batch 3) single-leaf pinyon: fewer, longer upturned shoots of short stiff single needles (was a busy speckle of paired
# needles), so the crown shows vanilla-sized combs
SPECIES["pinyon"] = dict(SPECIES["pinyon"], n=6, kw=dict(L=(8.0, 11.0), up=3, down=2, every=2, pair=False, rake=0.4, brush=2,
                                                         slope=(0.2, 0.7)))


def write(out, sid):
    S = SPECIES[sid]
    save(texture(64, 701, S), Path(out) / "leaves-large.png")
    save(texture(32, 702, S), Path(out) / "leaves-small1.png")
    save(texture(32, 703, S), Path(out) / "leaves-small2.png")


def main():
    import argparse
    from PIL import Image
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--sheet")
    ap.add_argument("--write", action="store_true", help="write the three leaf textures of each species into realworldassets/assets/realworldassets/")
    a = ap.parse_args()
    ids = a.ids or list(SPECIES)
    if a.write:
        for sid in ids:
            write(CONTENT / "textures" / "block" / "tree" / sid, sid)
        return
    tiles = []
    for sid in ids:
        im = texture(64, 701, SPECIES[sid])
        bg = np.full((64, 64, 4), (90, 110, 90, 255), np.float64)
        al = im[..., 3:4] / 255.0
        bg[..., :3] = bg[..., :3] * (1 - al) + im[..., :3] * al
        t = Image.fromarray(bg.astype(np.uint8), "RGBA").convert("RGB")
        w = Image.new("RGB", (192, 192))
        for i in range(3):
            for j in range(3):
                w.paste(t, (i * 64, j * 64))
        tiles.append((sid, w.resize((384, 384), Image.NEAREST)))
    if a.sheet:
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        sh = Image.new("RGB", (cols * 390, rows * 390), (30, 30, 30))
        for k, (sid, t) in enumerate(tiles):
            sh.paste(t, ((k % cols) * 390, (k // cols) * 390))
        sh.save(a.sheet)


# ---- graphics push r2, broadleaf family (docs/reviews/graphics/broadleaf-r1.md): own block. The colour-map slots are full,
# so species colour goes into the grey: a lower mean darkens the tinted crown, a faint cast (inside validate.py's limit)
# cools a lime crown toward green or blue-grey. Black oak was pale mint, sycamore and valley oak acid lime at the
# California climate, blue oak washed out, madrone grey-olive, the Joshua tree rosettes yellow-green.
# (tone = mean and spread per size: a darker mean with a narrower spread keeps the darkest greys inside vanilla's band)
for _sid, _kw in {
    # casts raise green and blue rather than lower red, so the floor greys (42) stay inside vanilla's darkest band
    "blackoak": dict(tone={"large": (118, 28), "small": (118, 26)}, cast=(1.0, 1.03, 0.98)),
    "sycamore": dict(mean=128, cast=(1.0, 1.03, 1.06)),
    "valleyoak": dict(tone={"large": (122, 32), "small": (120, 33)}, cast=(1.0, 1.04, 1.06)),
    "blueoak": dict(tone={"large": (122, 28), "small": (120, 30)}, cast=(1.0, 1.06, 1.12)),
    "madrone": dict(tone={"large": (112, 30), "small": (110, 32)}, cast=(1.0, 1.06, 1.04)),
    # r3: tanoak read yellow-olive in game (the darker climate tint on a mid-grey); darker and a touch cooler, a glossy dark green
    "tanoak": dict(tone={"large": (112, 30), "small": (110, 32)}, cast=(1.0, 1.04, 1.05)),
    "joshuatree": dict(mean=94, cast=(0.92, 1.06, 1.17)),
    # r3: the heads were spiky balls (pom-poms) in game. The large texture (the four upright planes of the rosette shape) is
    # now an upward fan of daggers from a hub low in the plane with dead leaves hanging below it; the small texture (the
    # flat plane, seen from above) stays a full star
    
    # r3: brighter, less dark speckle, so October reads the clear yellow of vanilla birch's autumn
    "cottonwood": dict(tone={"large": (166, 38), "small": (166, 44)}),
}.items():
    SPECIES[_sid] = dict(SPECIES[_sid], **_kw)
    if "large" in SPECIES[_sid]:
        SPECIES[_sid]["large"] = dict(SPECIES[_sid]["large"], **{k: v for k, v in _kw.items() if k == "mean"})
# willow: the long hanging strips read as a weeping curtain and the crown as pale mint; shorter leaves held out at an angle,
# darker grey-green
# r3: more, narrower, longer lance leaves hanging in streaks, so the willow crown reads as strands rather than a block
SPECIES["willow"] = dict(SPECIES["willow"], hang=22, n=34, size=(8.0, 1.9), tone={"large": (124, 28), "small": (122, 32)},
                         large=dict(SPECIES["willow"]["large"], n=18, size=(11.0, 2.4), quant=1.5))
SPECIES["joshuatree"]["large"] = dict(SPECIES["joshuatree"]["large"], upfan=(-168, -12), hub=(0.5, 0.7), skirt=22, n=23, w0=4.6, jit=12, lenk=1.4)
# r3e (coordinator): stiffer, spikier rosettes: more, narrower, longer daggers


if __name__ == "__main__":
    main()
