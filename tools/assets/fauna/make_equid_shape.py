"""Shapes for the feral horse and the feral burro: vanilla's elk shapes, re-proportioned (see make_equid.py).

The elements keep their names and hierarchy, so the elk's animations (idle, walk, trot, canter, run, eat, hurt, die, the
wounded set, and the rider's gaits) still drive them. A child element's from/to/rotationOrigin are relative to its parent's `from`;
resize() therefore moves the children along with the part it changes.
"""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from vsjson import load  # noqa: E402
import equid_paint as EP  # noqa: E402

VANILLA = os.environ.get("VS_ASSETS") or r"G:\Games\Vintagestory\assets\survival"
ELK = os.path.join(VANILLA, "shapes", "entity", "animal", "mammal", "hooved", "deer", "elk")

def find(els, name):
    for e in els:
        if e["name"] == name: return e
        r = find(e.get("children") or [], name)
        if r: return r
    return None


def walk(els):
    for e in els:
        yield e
        yield from walk(e.get("children") or [])


def _add(a, b): return [x + y for x, y in zip(a, b)]


def resize(e, s=(1, 1, 1), a=(0, 0, 0), child_size=1.0, shift=(0, 0, 0)):
    """Scales the part's box by s about the fraction a of the box (0 = its `from` side, 1 = its `to` side, per axis), and moves its
    children (positions, not sizes, unless child_size) the same way, so a neck that grows longer carries its head with it.
    The rotation origin keeps its place in the box. shift moves the whole part in its parent's frame."""
    f, t = e["from"], e["to"]
    size = [t[i] - f[i] for i in range(3)]
    A = [a[i] * size[i] for i in range(3)]
    M = lambda p: [A[i] + (p[i] - A[i]) * s[i] for i in range(3)]       # a point of the part's own frame (box = 0..size)
    m0 = M([0, 0, 0]); m1 = M(size)
    ro = e.get("rotationOrigin")
    if ro is not None:
        lo = [ro[i] - f[i] for i in range(3)]
        e["rotationOrigin"] = [round(f[i] + M(lo)[i] + shift[i], 4) for i in range(3)]
    for ap in e.get("attachmentpoints") or []:     # attachment points are in the part's own frame
        pos = [float(ap["posX"]), float(ap["posY"]), float(ap["posZ"])]
        mp = M(pos)
        ap["posX"], ap["posY"], ap["posZ"] = [str(round(mp[i] - m0[i], 4)) for i in range(3)]
    e["from"] = [round(f[i] + m0[i] + shift[i], 4) for i in range(3)]
    e["to"] = [round(f[i] + m1[i] + shift[i], 4) for i in range(3)]
    for c in e.get("children") or []:
        cf, ct = c["from"], c["to"]
        cc = [(cf[i] + ct[i]) / 2 for i in range(3)]
        d = [M(cc)[i] - cc[i] - m0[i] for i in range(3)]               # the centre's move, then re-expressed against the new `from`
        hs = [(ct[i] - cf[i]) / 2 * child_size for i in range(3)]
        mc = [M(cc)[i] - m0[i] for i in range(3)]
        oldro = c.get("rotationOrigin")
        if oldro is not None:
            c["rotationOrigin"] = [round(oldro[i] + d[i], 4) for i in range(3)]
        c["from"] = [round(mc[i] - hs[i], 4) for i in range(3)]
        c["to"] = [round(mc[i] + hs[i], 4) for i in range(3)]


def box(name, frm, to, rot=(0, 0, 0), origin=None, uv=None, faces=("north", "east", "south", "west", "up"), tex="#skin"):
    """A new cuboid with every side mapped to one small texture rectangle uv = [u1, v1, u2, v2] (hair, markings)."""
    e = {"name": name, "from": list(frm), "to": list(to), "unwrapMode": -1}
    if any(rot):
        e["rotationX"], e["rotationY"], e["rotationZ"] = rot
        e = {k: v for k, v in e.items()}
    e["rotationOrigin"] = list(origin if origin else [(frm[i] + to[i]) / 2 for i in range(3)])
    fc = {}
    for fn in ("north", "east", "south", "west", "up", "down"):
        if fn in faces: fc[fn] = {"texture": tex, "uv": list(uv)}
        else: fc[fn] = {"texture": "#null", "uv": list(uv), "enabled": False}
    e["faces"] = fc
    e["children"] = []
    return e


def hoof_solid(e_names, root, uvfull=None, k=1.0, wide=1.0):
    """Elk's cloven hoof (two small boxes) becomes one horse hoof: Hoof1 widens to a block, Hoof2 becomes a thin coronet band.
    k scales the added margins (the foal's legs are a third as thick: the adult margins made slippers of its hooves)."""
    for n in e_names:
        h1 = find(root, n + "1"); h2 = find(root, n + "2")
        if h1 is None or h2 is None: continue
        if k < 1:                                   # the calf: its steep toe box read as a hook; one block (the old heel box, grown)
            f, t = h2["from"], h2["to"]
            h1["from"] = [f[0] - 0.15, f[1] - 0.1, f[2] - 0.08]; h1["to"] = [t[0] + 0.1, t[1] + 0.05, t[2] + 0.08]
            h1["rotationOrigin"] = list(h2.get("rotationOrigin") or h2["from"]); h1["rotationZ"] = h2.get("rotationZ", 0)
            h2["from"] = [f[0] - 0.05, t[1] - 0.05, f[2] - 0.0]; h2["to"] = [t[0], t[1] + 0.12, t[2]]
            continue
        f, t = h1["from"], h1["to"]
        h1["from"] = [f[0] - 0.35 * k * wide, f[1] - 0.15 * k, f[2] - 0.45 * k * wide]; h1["to"] = [t[0] + 0.15 * k * wide, t[1] + 0.1 * k, t[2] + 0.45 * k * wide]
        h2["from"] = [h1["from"][0] + 0.2 * k, h1["to"][1] - 0.05 * k, h1["from"][2] + 0.1 * k]
        h2["to"] = [h1["to"][0] - 0.2 * k, h1["to"][1] + 0.35 * k, h1["to"][2] - 0.1 * k]


def hoof_block(e_names, root, wide=1.9, tall=1.6, slope=-10.0):
    """The adult's hoof, rebuilt: the elk's toe box sat at ~45 degrees and read as a slipper. One upright block under the
    pastern, about as long as it is tall and wider than the pastern, its front wall sloping back a little (slope, degrees about
    the sole's centre); Hoof2 is the coronet band over it. The Hoof frame is level with the ground in the rest pose (the leg
    chain's angles sum to ~0), so the block is laid out in it directly."""
    for n in e_names:
        hoof = find(root, n); h1 = find(root, n + "1"); h2 = find(root, n + "2")
        if hoof is None or h1 is None or h2 is None: continue
        pas = find(root, n.replace(" Hoof", " Pastern"))
        ps = [pas["to"][i] - pas["from"][i] for i in range(3)]
        hp = hoof["from"]
        cx, cz = ps[0] / 2 - hp[0] - 0.1, ps[2] / 2 - hp[2]       # the pastern's centre line, in the hoof's frame
        yb = -hp[1] - tall + 0.25                                    # the sole, below the pastern's foot
        h1["from"] = [cx - wide / 2, yb, cz - wide / 2]; h1["to"] = [cx + wide / 2, yb + tall, cz + wide / 2]
        h1["rotationOrigin"] = [cx, yb, cz]; h1["rotationX"], h1["rotationY"], h1["rotationZ"] = 0, 0, slope
        h2["from"] = [cx - wide / 2 + 0.15, yb + tall - 0.05, cz - wide / 2 + 0.1]; h2["to"] = [cx + wide / 2 - 0.15, yb + tall + 0.3, cz + wide / 2 - 0.1]
        h2["rotationOrigin"] = [cx, yb, cz]; h2["rotationX"], h2["rotationY"], h2["rotationZ"] = 0, 0, slope


# ---------------------------------------------------------------------------- adult

# per species: (element, scale (x, y, z), anchor) in order; x = along the body for the trunk, y = up. Neck, Neck2 and the head run
# along their local y, the muzzle (MouthUp, Nose) along x.
# legs: length factors (y) per fore/hind; thick: x/z factor per leg segment (vanilla's large animals carry stout legs: the elk's
# slim cannons read as dark sticks under a horse's deep barrel, run 43895).
# inset: how far the shoulder and haunch slabs are pulled in toward the body (voxels), so they round the trunk instead of
# standing off it as plates.
# mane: crest = height above the neck's crest, drape = how far the hair falls down the off (right) side, wide = overhang.
# tail: dock (length, thickness), hair (length, thickness, width), tip (length, factor), tilt of the dock (degrees).
HORSE = dict(
    ops=[
        ("Midsection", (1.0, 1.05, 1.15), (0.5, 0.5, 0.5)),     # a deep barrel, as wide as chest and rump (no step at either end)
        ("Chest", (1.0, 1.10, 1.06), (0.5, 0.5, 0.5)),
        ("Rear", (1.0, 1.04, 1.06), (0.5, 0.5, 0.5)),
        ("Neck", (1.0, 1.36, 1.08), (1.0, 0.0, 0.5)),            # deep at the base (grown toward the throat, the crest stays), and
                                                                  # narrower than deep: z 1.22 read as a wide flat board from the front (62048),
                                                                  # 1.06 still as a yoke (9333): about 56 % of the chest at the base
        ("Neck2", (1.12, 1.04, 1.0), (0.7, 0.0, 0.5)),          # and 37 % at the throat (0.86 still read as a slab head-on, 15093)
        # run 24052 reversed that: from the three-quarter view the neck read as a thin plank. Now about 70 % of the chest's width at
        # the base, as wide as the head at the throat, and 9 voxels deep at the base (70 % of the trunk's depth)
        # run 47882: the two neck boxes one cross-section (match_neck: 6.5 deep, 5.4 wide, 65 % of the chest), no ledge where they
        # meet; the taper is the step to the head. run 38676: no collar; the head 2.7
        # wide (57 % of run 38676's square face slab), deeper and shorter: about 1.45 times as long as deep with the jowl
        ("Head", (1.4, 1.2, 0.68), (0.5, 1.0, 0.5)),
        ("MouthUp", (1.12, 1.2, 1.05), (1.0, 0.5, 0.5)),
        ("Nose", (1.3, 1.45, 1.05), (1.0, 0.5, 0.5)),
        ("Jaw", (1.25, 1.2, 0.95), (0.5, 0.5, 0.5)),
        ("Hump", (1.0, 0.5, 1.0), (0.5, 0.0, 0.5)),
    ],
    # run 31603: tall upright ears read as a mule's; small pointed ears about a third of the burro's, tipped a little forward
    ears=dict(len=1.6, wide=1.2, thick=0.6, tip=0.6, x=0.5, fwd=-8, splay=10),
    # run 27986: one tapered wedge (wedge_head): the muzzle 0.7 of the head's depth and width, its tip narrower again
    # run 38676: the cheek and jowl the widest point (a box at the head's top and back, 0.8 wider than the face), the bridge
    # narrower, the nostrils a little wider again (tip width negative: wider than the muzzle)
    # run 7193: the muzzle's underside stepped up twice at an odd angle; now the muzzle and its tip one depth (a straight jaw
    # line) and the jowl a clear step behind it
    wedge_head=dict(muzzle=(0.72, 0.9), len=3.6, tip=(1.0, -0.4, 1.4), tilt=-40.0,
                    cheek=dict(wide=0.9, x=(0.45, 1.1), y=(0.15, 0.6))),
    legs=dict(fore=1.06, hind=1.04, cannon=1.1),   # run 20197: the legs short for the barrel (about 0.87 of its depth): the cannons
                                                    # 10 % longer and the belly slab gone (barrel_drop): elbow to ground 1.15 x withers to elbow
    # the legs taper: a heavy forearm and gaskin over slim cannons and pasterns
    thick={"ArmMid": 1.25, "ArmLow": 1.15, "Front Pastern": 1.05, "LegUp": 1.4, "LegLow": 1.15, "Hind Pastern": 1.05, "LegUp Taper": 1.35},
    hoof=dict(wide=1.95, tall=1.6, slope=-10.0),
    inset=dict(shoulder=0.45, haunch=0.75),
    # inset (voxels) and inward lean of the top (degrees): the slabs' outer faces sit just inside the chest and croup sides, so no
    # strip of their top faces shows beside the box above them (run 60314)
    slab=dict(shoulder=0.85, haunch=0.9, tilt_s=4.0, tilt_h=4.0, arm=0.25),
    neck_rot=(55.0, 0.0, -43.0),                                       # run 47882: one straight neck at 44 degrees (the two boxes in line,
                                                                       # match_neck); the head turned 14 further, so it hangs as before                                     # an arched neck, the head carried at about 45 degrees; the upper
                                                                       # neck leans 30 degrees forward of vertical (21 stood as an upright
                                                                       # post in run 15093), the head turned back by as much, so it hangs as before
    neck_lift=1.0,
    barrel_drop=0.6,                                                    # one barrel box, a little deeper, no belly slab under it (run 20197)
    no_hump=True,                                                       # the withers boxes stood above the back as a raised plate
    croup=dict(cut=2.6, slope=12.0, lift=0.5),
    rump=dict(k=0.42, bend=16.0),                   # run 24052: the rump rounds over into the tail root
    # a deeper girth, the belly and then the loin tucked up, the loin a texel narrower a side (runs 24052, 27986, 31603); no rib
    # spring (barrel and chest match at their joint)
    girth=dict(girth=0.4, tuck_up=0.4, loin=dict(at=0.5, up=1.0, **{"in": 0.03})),
    flush_trunk=0.03,
    # user review of run 53583 (docs/reviews/graphics/equids-r1.md, "Conformation"): measured against four side-on photos the
    # knee and hock sat too high (long cannons, short forearm and gaskin), the body was short for its height (0.85 of the
    # withers' height, real about 1.05), the chest front a flat vertical face, the neck too upright and the head small
    knee=dict(fore=3.0, hind=2.9, hind_up=2.5),
    body=3.0,                                       # run 14240: 4.5 read 10-15 % long for the withers in the grey side view
    chest_slope=dict(back=2.0, tilt=10.0, lo=0.12, hi=0.62, depth=6.0, inset=0.5),
    # run 7193: the neck joined the body as a thin tube at the top front corner; a wedge under the lower neck makes it deepest
    # at its base, its underline meeting the chest about a third of the way down
    neck_root=dict(deep=3.2, up=0.6, down=0.5),                               # run 47882: rump, croup and barrel sides 0.03 apart (the croup stood 0.06 proud)
    match_neck=True,
    mid_up=0.5,
    # run 20197: the drape strands floated along the neck as thin strips; one continuous slab 0.8 voxel (1.6 px) proud of the
    # crest from the withers to the poll, and the forelock
    # run 38676: a thin strip on the crest, 1.4 wide, lying 0.5 toward the off side; no side plates
    mane=dict(crest=0.7, wide=1.4, drape=0, crest2=0.6, drape2=0, full=True, side=-0.5),
    forelock=dict(len=1.9, wide=0.9),
    # run 20197: a short flat plate at the rump; the hair now hangs in two full segments from the dock to about the hock
    tail=dict(dock=(3.2, 1.6), hair=(9.8, 1.9, 2.0), tip=(3.0, 0.8), tilt=46),
)
BURRO = dict(
    caps=dict(lower=0.14, cap=0.23, inset=1.0 / 6.0),   # checklist item 10: the barrel and chest under narrower top caps
    ops=[
        ("Midsection", (1.0, 1.12, 1.12), (0.5, 0.5, 0.5)),
        ("Chest", (1.0, 1.12, 1.12), (0.5, 0.5, 0.5)),
        # run 27986: the head sat on the chest front with almost no neck; a short thick neck now carries it forward
        ("Neck", (1.2, 1.3, 1.2), (1.0, 0.0, 0.5)),
        ("Neck2", (1.1, 1.05, 1.18), (0.5, 0.0, 0.5)),
        ("Head", (1.25, 1.50, 1.2), (0.5, 1.0, 0.5)),             # a big head on a small animal (user review of run 53583: about
                                                                  # 0.45 of the withers' height, was 0.41)
        ("MouthUp", (1.2, 1.35, 1.15), (1.0, 0.5, 0.5)),
        ("Nose", (1.35, 1.25, 1.15), (1.0, 0.5, 0.5)),
        ("Jaw", (1.2, 1.2, 1.15), (0.5, 0.5, 0.5)),
        ("Hump", (1.0, 0.4, 1.0), (0.5, 0.0, 0.5)),
    ],
    neck_rot=(60.0, -26.0, -34.0),                  # the neck rises about 30 degrees from level (run 27986)
    ears=dict(len=5.0, wide=1.8, thick=1.0, tip=1.2, x=0.45, fwd=-28, splay=20),   # the long ears (20 % longer after run 20197)
    legs=dict(fore=0.92, hind=0.92),
    # user review of run 53583: the chest 0.60 of the withers' height deep, the legs 0.40 (a donkey: about 0.5 each). The
    # forearm and gaskin longer, the cannons kept (knees), the belly no deeper than the girth
    knee=dict(fore=2.2, hind=2.6, hind_up=0.0, fore_cut=0.0),
    thick={"ArmMid": 1.3, "ArmLow": 1.12, "Front Pastern": 1.05, "LegUp": 1.3, "LegLow": 1.12, "Hind Pastern": 1.05, "LegUp Taper": 1.2},
    hoof=dict(wide=1.6, tall=1.5, slope=-8.0),             # small, upright hooves
    inset=dict(shoulder=0.4, haunch=0.7),
    slab=dict(shoulder=0.85, haunch=0.9, tilt_s=4.0, tilt_h=4.0, arm=0.3),
    barrel_drop=0.3,                                    # the belly slab merged into the barrel: the barrel itself a little deeper
    croup=dict(cut=2.2, slope=10.0, lift=0.4),
    rump=dict(k=0.4, bend=14.0),
    girth=dict(girth=0.4, tuck_up=0.4),
    mid_up=0.4,
    mane=dict(crest=1.0, drape=0, crest2=0.9, drape2=0, brush=1.8),   # a short upright brush in tufts, no fall
    forelock=None,
    tail=dict(dock=(3.4, 1.0), hair=(5.4, 0.8, 0.9), tip=(2.6, 1.9), tilt=22),   # a cow-like tail with a dark tuft
)
PPU = 2          # texels per voxel: the elk's density (160 px over 80 uv units)


def shift(e, d):
    """Moves an element (and its pivot) by d in its parent's frame; children follow (they are relative to its `from`)."""
    for k in ("from", "to", "rotationOrigin"):
        if e.get(k) is not None:
            e[k] = [round(e[k][i] + d[i], 4) for i in range(3)]


def ears(head, E):
    """Rebuilt ears (the elk's three-box ear at compound angles read as loose sticks once lengthened): a flat box rising from the
    poll, its opening forward (-x), tipped forward by `fwd` and splayed out by `splay` degrees, with a narrower tip box. The names
    stay "L Ear"/"R Ear" (the elk's ear flicks drive them) and "L Ear2"/"R Ear2" (the tip)."""
    hs = [head["to"][i] - head["from"][i] for i in range(3)]
    for side, sgn in (("L", 1), ("R", -1)):
        e = find([head], side + " Ear")
        w, t, ln = E["wide"], E["thick"], E["len"]
        x0 = hs[0] * E["x"]
        z0 = hs[2] - w - 0.15 if sgn > 0 else 0.15
        y0 = hs[1] - 0.9
        e["from"] = [x0, y0, z0]; e["to"] = [x0 + t, y0 + ln, z0 + w]
        e["rotationOrigin"] = [x0 + t / 2, y0, z0 + w / 2]
        e["rotationX"], e["rotationY"], e["rotationZ"] = sgn * E["splay"], 0, E["fwd"]
        tip = find([e], side + " Ear2")
        tip["from"] = [0.05, ln - 0.25, w * 0.22]; tip["to"] = [t - 0.05, ln + E["tip"], w * 0.78]
        tip["rotationOrigin"] = [t / 2, ln, w / 2]
        tip["rotationX"], tip["rotationY"], tip["rotationZ"] = 0, 0, 0
        e["children"] = [tip]


def bevel(slab, child, dz, tilt):
    """Moves a shoulder/haunch slab dz toward the trunk and sets its rest rotationX to `tilt` (top edge leaning in), while its
    leg child keeps its world place and angle: the child's pivot is carried back through the inverse of the change, and its
    rotationX takes the difference."""
    import math
    old = slab.get("rotationX", 0) or 0
    d = math.radians(tilt - old)
    o = slab["rotationOrigin"]; f = slab["from"]
    po = [o[i] - f[i] for i in range(3)]             # the slab's pivot in its own frame
    shift(slab, [0, 0, dz])
    c = child["rotationOrigin"]
    v = [c[1] - po[1], c[2] - po[2]]                 # (y, z) of the child's pivot about the slab's pivot
    cs, sn = math.cos(-d), math.sin(-d)
    nv = [v[0] * cs - v[1] * sn, v[0] * sn + v[1] * cs]
    shift(child, [0, nv[0] - v[0], nv[1] - v[1] - dz])
    slab["rotationX"] = tilt
    child["rotationX"] = round((child.get("rotationX", 0) or 0) - (tilt - old), 4)


def grow(e, lo, hi):
    """Grows a box by lo (subtracted from `from`) and hi (added to `to`) per axis; its children keep their places (they are relative
    to `from`) and so does its pivot."""
    e["from"] = [round(e["from"][i] - lo[i], 4) for i in range(3)]
    e["to"] = [round(e["to"][i] + hi[i], 4) for i in range(3)]
    for c in e.get("children") or []:
        shift(c, lo)


def scale_tree(e, s, a):
    """Scales a part and every child box with it (the elk's ear is three boxes: scaling only the base left the tip parts floating)."""
    resize(e, s, a)
    for c in e.get("children") or []:
        scale_tree(c, s, (0.5, 0.5, 0.5))


def belly(mid, drop=1.1, inset=0.9, girth=0.0):
    """Boxes under the barrel, so the belly rounds down instead of ending in a flat plank: a slightly narrower box, and under it a
    narrower, shorter one at the girth (just behind the elbow, the deepest point of a horse's barrel), so the underline steps down
    from the brisket and rises again toward the flank."""
    ms = [mid["to"][i] - mid["from"][i] for i in range(3)]
    mid["children"].append(box("Belly", [-1.4, -drop, inset], [ms[0] - 0.3, 3.0, ms[2] - inset], faces=("north", "east", "south", "west", "down"), uv=[0, 0, 1, 1]))
    if girth:
        g = inset + 1.2
        mid["children"].append(box("Belly2", [0.2, -drop - girth, g], [ms[0] * 0.7, -drop + 0.6, ms[2] - g], faces=("north", "east", "south", "west", "down"), uv=[0, 0, 1, 1]))


def croup(rear, C, hind=("L Haunch", "R Haunch")):
    """The rump slopes into the tail: the elk's Rear box (tilted, its front corner standing above the back as a ledge) is cut down
    and a croup box laid over it, falling toward the tail head. The haunch slabs are trimmed to sit under it. Returns the croup's
    rear-top point in the Rear's frame (where the tail leaves it)."""
    import math
    rs = [rear["to"][i] - rear["from"][i] for i in range(3)]
    top = rs[1]
    rear["to"][1] = round(rear["to"][1] - C["cut"], 4)
    th = C["cut"] + 0.8
    a = math.radians(C["slope"])
    ln = rs[0] + 0.3
    # the croup overhangs the Rear's sides a little: a narrower croup left a strip of the Rear's top face along each side, and VS
    # lights up-faces brightest (run 60314, a light line along the back); 0.15 showed as a step line along the side (run 9333), 0.06
    # still covers it. "lift" raises its front toward the barrel's top (run 9333: withers, back and croup read as three steps)
    tz = top - 0.6 + C.get("lift", 0.0)
    rear["children"].append(box("Croup", [-0.2, tz - th, -0.06], [ln - 0.2, tz, rs[2] + 0.06], rot=(0, 0, -C["slope"]),
                                origin=[-0.2, tz, rs[2] / 2], uv=[0, 0, 1, 1], faces=("north", "east", "south", "west", "up", "down")))
    for n in hind:
        h = S_find(rear, n)
        if h is not None:
            h["to"][1] = round(h["to"][1] - min(1.2, C["cut"] * 0.45), 4)
    st = S_find(rear, "RearStorage")
    if st is not None:                              # the pillion and bedroll ride on the lowered croup
        shift(st, [0, -C["cut"] * 0.7, 0])
    return [-0.2 + ln * math.cos(a), tz - ln * math.sin(a), rs[2] / 2]


def hair_box(name, frm, to, origin=None, rot=(0, 0, 0)):
    return box(name, frm, to, rot=rot, origin=origin, uv=[0, 0, 1, 1], faces=("north", "east", "south", "west", "up", "down"))


def mane(neck, neck2, head, m, forelock):
    """The mane lies on the crest and falls to the off side in strands: a narrow crest strip over each neck box, and for the horse
    a few thin slabs hanging down the right side (low z), offset in depth and length with gaps between them (one plank read as a
    board in run 52627). The burro's upright brush stands in tufts. The forelock hangs over the forehead."""
    for nk, name, crest, drape in ((neck, "Mane", m["crest"], m["drape"]), (neck2, "Mane2", m["crest2"], m["drape2"])):
        ns = [nk["to"][i] - nk["from"][i] for i in range(3)]
        zc = ns[2] / 2 + m.get("side", 0.0)        # side < 0: toward the off (right, low z) side
        y0, y1 = (0.3, ns[1] - 0.1) if name == "Mane" else (0.0, ns[1] - 0.5)      # Mane2 stops short of the poll
        if m.get("full"):                           # one slab from the withers to the poll, the two halves overlapping at the bend
            y0, y1 = (0.0, ns[1] - 0.2) if name == "Mane" else (-2.2, ns[1] - 0.1)
        if m.get("brush"):                          # the burro: upright tufts with small gaps
            bw = m["brush"] / 2
            n = 3
            seg = (y1 - y0) / n
            for i in range(n):
                hgt = crest * (1.0, 0.85, 0.95)[i]
                nm = name if i == 0 else "%sTuft%d" % (name, i)
                nk["children"].append(hair_box(nm, [ns[0] - 0.5, y0 + i * seg + 0.08, zc - bw], [ns[0] + hgt, y0 + (i + 1) * seg - 0.08, zc + bw]))
            continue
        # the crest strip lies flush along the top of the neck, at most `crest` proud, narrower than a hand (a wide, tall strip stood
        # up behind the ears as a board on the near-vertical Neck2)
        cw = m.get("wide", 1.1) / 2                 # centred and about a third of the neck's width: a narrow, off-centre strip read
        if m.get("full") and name == "Mane2":
            # the neck's upper box sits up to 2 voxels forward of the lower box's crest at the bend (the lower box runs on behind
            # it), so a slab square to Neck2 met the lower slab as an offset second bar (run 20197 review): this one runs from the
            # lower slab's end (carried into Neck2's frame) straight to the poll, tilted to the line between them, embedded in
            # both boxes, its back face `crest` proud all the way
            import math
            ns1 = [neck["to"][i] - neck["from"][i] for i in range(3)]
            th = math.radians(nk.get("rotationZ", 0) or 0)
            o, f = nk["rotationOrigin"], nk["from"]
            px, py = ns1[0] + m["crest"] - o[0], ns1[1] - 0.2 - o[1]          # the lower slab's top back corner, about the pivot
            ax = math.cos(-th) * px - math.sin(-th) * py + o[0] - f[0]
            ay = math.sin(-th) * px + math.cos(-th) * py + o[1] - f[1]
            bxp, byp = ns[0] + crest, ns[1] - 0.7                              # the poll end
            ln = math.hypot(bxp - ax, byp - ay) + 0.8
            ang = math.degrees(math.atan2(-(bxp - ax), byp - ay))
            tk = 2.3                                    # deep enough to fill the recess between the two crests
            nk["children"].append(hair_box(name, [ax - tk, ay - 0.8, zc - cw], [ax, ay - 0.8 + ln, zc + cw],
                                           origin=[ax, ay, zc], rot=(0, 0, ang)))
        else:
            nk["children"].append(hair_box(name, [ns[0] - 0.3, y0, zc - cw], [ns[0] + crest, y1, zc + cw]))   # as a second bar (62048)
        if drape:
            n = m.get("strands", 3)
            n = n if isinstance(n, int) else n[0 if name == "Mane" else 1]
            yd = y0 + (y1 - y0) * (m.get("drape_from", 0.0) if name == "Mane" else 0.0)   # base strands stood out of the chest
            seg = (y1 - yd) / n                                                          # top as flaps at the withers (9333)
            fall = m.get("fall", (0, 0))[0 if name == "Mane" else 1]
            for i in range(n):
                dl = drape * (1.0, 0.84, 0.94, 0.8)[i % 4]
                zo = (0.0, -0.15)[i % 2]                # every other strand lies a little further out
                ya, yb = yd + i * seg + 0.06, yd + (i + 1) * seg - 0.06
                # flat on the off side of the neck (parallel to its face), swung about the crest toward the ground: the hair falls with
                # gravity instead of standing square to the neck's axis
                nk["children"].append(hair_box("%sDrape%s" % (name, "" if i == 0 else str(i)), [ns[0] - dl, ya, -0.3 + zo], [ns[0] + 0.1, yb, 0.0 + zo],
                                               origin=[ns[0], ya, -0.15], rot=(0, 0, fall + (3, -2, 2, -2)[i % 4])))
    if forelock:
        hs = [head["to"][i] - head["from"][i] for i in range(3)]
        fw = forelock["wide"]
        head["children"].append(hair_box("Forelock", [-0.35, hs[1] - forelock["len"], hs[2] / 2 - fw / 2], [0.1, hs[1] + 0.3, hs[2] / 2 + fw / 2],
                                         origin=[0, hs[1], hs[2] / 2]))      # flat on the forehead


def tail(rear, T, at=None):
    """A dock angled back and down from the top of the rump, the hair falling from it (the elk's Tail element keeps its name, so
    the elk's tail flicks drive it); the burro's thin tail ends in a tuft."""
    rs = [rear["to"][i] - rear["from"][i] for i in range(3)]
    t = S_find(rear, "Tail")
    dl, dt = T["dock"]
    zc = rs[2] / 2
    top = rs[1] - 1.2
    x0 = rs[0] - 0.25                               # the dock leaves the croup behind the haunches
    if at is not None:                              # the croup's end (the tail head)
        x0, top = at[0] - T["dock"][1] * 0.6, at[1] - 0.2
    t["from"] = [x0, top - dl, zc - dt / 2]
    t["to"] = [x0 + dt, top, zc + dt / 2]
    t["rotationOrigin"] = [x0 + dt / 2, top - 0.2, zc]
    t["rotationX"], t["rotationY"], t["rotationZ"] = 0, 0, T["tilt"]
    for fn in ("north", "east", "south", "west", "up", "down"):
        t["faces"][fn] = {"texture": "#skin", "uv": [0, 0, 1, 1]}
    hl, ht, hw = T["hair"]
    pl, pk = T["tip"]
    h2 = hair_box("Tail2", [dt / 2 - ht / 2, -hl + 1.2, dt / 2 - hw / 2], [dt / 2 + ht / 2, dl - 0.2, dt / 2 + hw / 2],
                  origin=[dt / 2, dl - 0.4, dt / 2], rot=(0, 0, -T["tilt"] * 0.55))
    h3 = hair_box("Tail3", [ht / 2 - ht * pk / 2, -pl + 0.2, hw / 2 - hw * pk / 2], [ht / 2 + ht * pk / 2, 0.4, hw / 2 + hw * pk / 2],
                  origin=[ht / 2, 0.2, hw / 2], rot=(0, 0, -T["tilt"] * 0.3))
    h2["children"] = [h3]
    t["children"] = [h2]
    # thin side strands, offset in depth and length, splayed a little: the tail reads as hair, not one plank
    for i, (sl, sx, sz, zo, xo, sp) in enumerate(T.get("strands", ())):
        cx, cz = dt / 2 + xo, dt / 2 + zo
        t["children"].append(hair_box("TailS%d" % (i + 1), [cx - sx / 2, -sl + 1.2, cz - sz / 2], [cx + sx / 2, dl - 0.4, cz + sz / 2],
                                      origin=[dt / 2, dl - 0.4, dt / 2], rot=(sp, 0, -T["tilt"] * 0.5)))


def S_find(e, name):
    for c in e.get("children") or []:
        if c["name"] == name: return c
    return None


def tuck(sh, root, margin=0.15, mid_up=0.0):
    """Keeps the leg tops and slabs inside the trunk's sides. An outer face a hair proud of the barrel (run 62048: the gaskin 0.18,
    the forearm 0.12, the haunch 0.04) cut through the side as a wedge fin when the leg swung, and its top face showed as a light
    hairline; a face just inside is hidden. Each element is trimmed on its outer side only; its children and pivot stay put."""
    from make_equid_preview import boxes
    bx = {n: c for n, c, e in boxes(sh)}
    # the barrel's sides lay 0.02 off the chest's and rump's, close enough to z-fight into hairlines at range: it steps in a little
    # (0.12 read as a seam line at the joins in run 9333; 0.06 voxel is still well over the depth buffer's step at 50 blocks)
    hi0 = min(bx[n][:, 2].max() for n in ("Chest", "Rear"))
    lo0 = max(bx[n][:, 2].min() for n in ("Chest", "Rear"))
    dh, dl = bx["Midsection"][:, 2].max() - (hi0 - 0.06), (lo0 + 0.06) - bx["Midsection"][:, 2].min()
    grow(find(root, "Midsection"), (0, 0, -round(max(dl, 0), 4)), (0, mid_up, -round(max(dh, 0), 4)))   # mid_up: a gentler withers step
    bx = {n: c for n, c, e in boxes(sh)}
    hi = min(bx[n][:, 2].max() for n in ("Chest", "Midsection", "Rear"))
    lo = max(bx[n][:, 2].min() for n in ("Chest", "Midsection", "Rear"))
    for side in ("L", "R"):
        for part in ("Shoulder", "Haunch", "ArmUp", "ArmMid", "LegUp", "LegUp Taper"):
            n = "%s %s" % (side, part)
            if n not in bx: continue
            e = find(root, n)
            if side == "L":
                d = bx[n][:, 2].max() - (hi - margin)
                if d > 0: grow(e, (0, 0, 0), (0, 0, -round(d, 4)))
            else:
                d = (lo + margin) - bx[n][:, 2].min()
                if d > 0: grow(e, (0, 0, -round(d, 4)), (0, 0, 0))


def breast(sh, root, top=0.5):
    """Fills the chest forward between the shoulder slabs: the slabs and upper arms reach 1.5 voxels ahead of the elk's chest, and
    their front faces read as two diagonal plates across a recessed chest (run 62048). The box stops at the slabs' front less
    0.3, below the neck."""
    from make_equid_preview import boxes
    bx = {n: c for n, c, e in boxes(sh)}
    ch = find(root, "Chest")
    cs = [ch["to"][i] - ch["from"][i] for i in range(3)]
    front = min(bx[n][:, 0].min() for n in ("L ArmUp", "R ArmUp")) + 0.2
    d = bx["Chest"][:, 0].min() - front
    if d <= 0.25: return                            # the upper arms trimmed back to the chest front (trim_arms): nothing to fill
    # only as wide as the gap between the upper arms (a full-width box read as a yoke under the neck in run 9333)
    z0 = bx["R ArmUp"][:, 2].max() - 0.3 - bx["Chest"][:, 2].min()
    z1 = bx["L ArmUp"][:, 2].min() + 0.3 - bx["Chest"][:, 2].min()
    ch["children"].append(box("Breast", [-d, cs[1] * 0.14, z0], [0.5, cs[1] * top, z1],
                              faces=("north", "south", "west", "up", "down"), uv=[0, 0, 1, 1]))


def hide_slabs(root):
    """The shoulder and haunch slabs, once tucked inside the trunk, show nothing at rest, but the elk's walk and graze swing them
    up to 22 degrees, and their corners then cut out of the chest and croup as loose plates (run 62048, black and grey). They
    stay as bones (the legs hang from them) with no faces; the upper arm, the gaskin and the breast carry the form."""
    for side in ("L", "R"):
        for part in ("Shoulder", "Haunch"):
            for fc in find(root, "%s %s" % (side, part))["faces"].values():
                fc["enabled"] = False


SWAY = ("Chest", "Midsection", "Rear", "L Shoulder", "R Shoulder", "L Haunch", "R Haunch")


def damp_sway(sh, k=0.35):
    """The elk's gaits roll and yaw the trunk boxes against each other (walk: rear and barrel 5 degrees of yaw, 3 of roll; trot:
    10 of yaw). On the horse's longer, flush-sided trunk that opened steps between the boxes and swung the gaskins out through
    the croup's side as plates (run 62048). The gait sway is kept, at k of the elk's; the pitch (rotationZ) is untouched."""
    for a in sh.get("animations") or []:
        if not a["code"].startswith(("walk", "trot", "hurt")):
            continue
        for kf in a["keyframes"]:
            for name, v in kf["elements"].items():
                if name in SWAY:
                    for ax in ("rotationX", "rotationY"):
                        if v.get(ax):
                            v[ax] = round(v[ax] * k, 3)


def trim_arms(sh, root, proud=0.3):
    """The upper arms reached 1.45 voxels ahead of the chest front and read as a box stuck on the shoulder (run 15093, dun and
    bay). Their front is trimmed back to `proud` ahead of the chest (0.3 voxel, under a texel); the elbow end, the pivot and the
    forearm under it stay put. The arm is tilted, so the cut is repeated until the world front sits there."""
    import math
    from make_equid_preview import boxes
    for side in ("L", "R"):
        n = side + " ArmUp"
        for _ in range(6):
            bx = {k: c for k, c, e in boxes(sh)}
            d = (bx["Chest"][:, 0].min() - proud) - bx[n][:, 0].min()
            if d < 0.02: break
            grow(find(root, n), (-round(d / math.cos(math.radians(25)), 4), 0, 0), (0, 0, 0))


def seal(sh, root):
    """Run 15093: a vertical seam line at each trunk join. The barrel sits 0.06 inside the chest's and rump's sides (flush, they
    z-fight), so a 0.06 strip of the chest's back face and of the rump's (and the croup's) front face stood exposed, lit as an end
    face: a thin light line down the barrel. Those end faces lie inside the barrel and are switched off; through the 0.06 gap one
    sees the barrel's side just behind, the same colour. The chest's top is brought down to the barrel's first (it stood 0.43 above
    it, so its back face showed there as a step)."""
    from make_equid_preview import boxes
    bx = {k: c for k, c, e in boxes(sh)}
    d = bx["Chest"][:, 1].max() - bx["Midsection"][:, 1].max()
    if d > 0:
        grow(find(root, "Chest"), (0, 0, 0), (0, -round(d, 4), 0))
    bx = {k: c for k, c, e in boxes(sh)}
    mz = bx["Midsection"][:, 2]
    for n, f in (("Chest", "east"), ("Rear", "west"), ("Croup", "west")):
        e = find(root, n)
        # only a hairline overhang: where the box stands well proud of the barrel (the burro's chest, 0.5), its end face is the
        # visible step and stays
        if e is not None and max(bx[n][:, 2].max() - mz.max(), mz.min() - bx[n][:, 2].min()) < 0.2:
            e["faces"][f]["enabled"] = False


def barrel(sh, root, drop=0.0):
    """One barrel, no belly slab: run 20197 showed the belly boxes under the barrel as a lower step along the whole underline.
    The chest's and the barrel's bottoms are brought level (the barrel 0.06 lower, so the two bottom faces don't z-fight), and
    `drop` deepens both together (the burro's belly)."""
    from make_equid_preview import boxes
    bx = {k: c for k, c, e in boxes(sh)}
    lo = min(bx["Chest"][:, 1].min(), bx["Midsection"][:, 1].min()) - drop
    for n, target in (("Midsection", lo), ("Chest", lo + 0.06)):
        d = bx[n][:, 1].min() - target
        if abs(d) > 1e-3:
            grow(find(root, n), (0, round(d, 4), 0), (0, 0, 0))


def topline(sh, root):
    """Run 20197: a split line across the back where the croup meets the barrel (the barrel's top stood 0.2 above the croup's
    front and ran on 2 voxels past it). The barrel has to reach back to the rump's slanted front face under the croup (else a
    notch opens there), so the croup's front is cut back to that point and the croup raised until its front top meets the
    barrel's top; the barrel ends just behind that corner. The back runs flat into the falling croup, and no strip of the croup's
    top shows beside the barrel."""
    import math
    import numpy as np
    from make_equid_preview import boxes
    cr = find(root, "Croup")
    dy = 0.0
    for _ in range(5):
        for _ in range(4):
            bx = {k: c for k, c, e in boxes(sh)}
            # the barrel's back top corner, not its highest one: the barrel tilts a degree nose-up, so matching its front corner left
            # the croup's front 0.11 above the barrel's end, and through that strip (its end face hidden) the sky showed as a line
            m = bx["Midsection"]
            mb = m[np.argsort(-m[:, 0])[:4]][:, 1].max()
            d = mb - bx["Croup"][:, 1].max()
            if abs(d) < 0.01: break
            shift(cr, [0, round(d, 4), 0]); dy += d
        bx = {k: c for k, c, e in boxes(sh)}
        c = bx["Croup"]
        ct = c[np.argmax(c[:, 1])]                   # the croup's front top corner
        # the rump's front face (world) at the height of the croup's front low end: the barrel must reach that far
        r = bx["Rear"]
        rf = r[np.argsort(r[:, 0])[:4]]
        cb = c[np.argsort(c[:, 0])[:4]][:, 1].min()
        ylo, yhi = rf[:, 1].min(), rf[:, 1].max()
        xlo, xhi = rf[np.argmin(rf[:, 1]), 0], rf[np.argmax(rf[:, 1]), 0]
        xr = xlo + (xhi - xlo) * (cb - ylo) / max(1e-6, yhi - ylo) + 0.15
        if ct[0] >= xr - 0.05: break
        grow(cr, (-round((xr - ct[0]) / math.cos(math.radians(21)), 4), 0, 0), (0, 0, 0))
    end = max(ct[0], xr) + 0.05
    m = bx["Midsection"]
    d = m[:, 0].max() - end
    if d > 0:
        grow(find(root, "Midsection"), (0, 0, 0), (-round(d, 4), 0, 0))
    return dy


def head_wedge(sh, head, k=0.66, jaw=None):
    """Run 20197: from the front three-quarter the muzzle and jaw boxes showed as separate stacked slabs (each a different width,
    off-centre by up to 0.2). They are re-centred on the head and given one width, k of the head's, each child 0.06 a side
    narrower than its parent box (flush, they would z-fight): the head reads as one wedge from the wide cheek to the muzzle."""
    hs = head["to"][2] - head["from"][2]
    w = round(hs * k, 4)

    def centre(e, pc, width):
        e["from"][2] = round(pc - width / 2, 4); e["to"][2] = round(pc + width / 2, 4)
        if e.get("rotationOrigin"): e["rotationOrigin"][2] = round(pc, 4)
    mu = find([head], "MouthUp")
    centre(mu, hs / 2, w)
    nose = find([mu], "Nose"); centre(nose, w / 2, w - 0.12)
    sn = find([nose], "Snout")
    if sn is not None: centre(sn, (w - 0.12) / 2, w - 0.6)
    # run 24052: no wedge read from the side; the jaw (the cheek under the head) now nearly the head's width, the muzzle k of it
    jw = w - 0.24 if jaw is None else round(hs * jaw, 4)
    centre(find([head], "Jaw"), hs / 2, jw)
    j2 = find([find([head], "Jaw")], "Jaw2")
    if j2 is not None: centre(j2, jw / 2, jw - 0.12)


def wedge_head(head, W):
    """Run 27986: the face read as a stack of three or four offset slabs (the elk's muzzle is a chain of boxes at 40, 18, 17 and
    26 degrees: MouthUp, Nose, Jaw, Jaw2), like a halter. Now one tapered wedge in the head's own frame, every box square to it,
    their front faces in one line: the head box (cheek and forehead), the muzzle under it (MouthUp: W["muzzle"] of the head's
    depth and width) and the muzzle's tip (Nose: a little narrower again); the nostrils and mouth are paint. The jaw boxes and
    the elk's snout keep their names (animations) without faces. W["tilt"] turns the head about the poll, nose forward."""
    hs = [head["to"][i] - head["from"][i] for i in range(3)]
    D, H, Wd = hs
    dm, wm, lm = D * W["muzzle"][0], Wd * W["muzzle"][1], W["len"]
    mu = find([head], "MouthUp")
    mu["from"] = [0.06, -lm, round(Wd / 2 - wm / 2, 4)]; mu["to"] = [round(dm, 4), 0.4, round(Wd / 2 + wm / 2, 4)]
    mu["rotationOrigin"] = [0.06, 0.4, round(Wd / 2, 4)]
    mu["rotationX"] = mu["rotationY"] = mu["rotationZ"] = 0
    nose = find([mu], "Nose")
    td, tw, tl = dm * W["tip"][0], wm - W["tip"][1], W["tip"][2]
    nose["from"] = [0.06, -tl, round(wm / 2 - tw / 2, 4)]; nose["to"] = [round(td, 4), 0.4, round(wm / 2 + tw / 2, 4)]
    nose["rotationOrigin"] = [0.06, 0.4, round(wm / 2, 4)]
    nose["rotationX"] = nose["rotationY"] = nose["rotationZ"] = 0
    for e, up in ((mu, wm > Wd), (nose, tw > wm)):  # every side but the top, which lies inside the box above unless this box
        for fn in ("north", "south", "west", "east", "down"):     # is the wider (the elk had some of these as #null)
            e["faces"][fn] = {"texture": "#skin", "uv": [0, 0, 1, 1]}
        e["faces"]["up"] = {"texture": "#skin", "uv": [0, 0, 1, 1]} if up else {"texture": "#skin", "uv": [0, 0, 1, 1], "enabled": False}
    if W.get("cheek"):                              # run 38676: the cheek and jowl, the head's widest point, at its top and back,
        C = W["cheek"]                              # standing out behind the jaw line (+x) by x[1]
        cw = Wd + C["wide"]
        head["children"].append(box("Cheek", [round(D * C["x"][0], 4), round(H * C["y"][0], 4), round(Wd / 2 - cw / 2, 4)],
                                    [round(D + C["x"][1], 4), round(H * C["y"][1], 4), round(Wd / 2 + cw / 2, 4)],
                                    faces=("north", "east", "south", "west", "up", "down"), uv=[0, 0, 1, 1]))
    for n in ("Snout", "Jaw", "Jaw2"):
        e = find([head], n)
        if e is not None:
            for fc in e["faces"].values(): fc["enabled"] = False
    head["rotationZ"] = round((head.get("rotationZ") or 0) + W.get("tilt", 0.0), 3)
    for side in ("L", "R"):                         # the ears keep their carriage
        e = find([head], side + " Ear")
        e["rotationZ"] = round((e.get("rotationZ") or 0) - W.get("tilt", 0.0), 3)


RIGID_SKIP = ("sleep", "sit", "die", "dead", "wounded", "hurt")


def rigid_trunk(sh, carry=("Neck", "L Shoulder", "R Shoulder")):
    """Run 24052: a raised plate still showed along the back. The elk's idle lifts the barrel 0.2 and drops the chest 0.2, and its
    gaits pitch the chest and barrel against each other (walk: up to 7 degrees apart), so the chest's top fell 0.34 to 0.6 below
    the barrel's and the barrel stood above the back as a slab. In the standing and moving animations the chest and barrel now
    hold still against the rump (the trunk moves as one body); their pitch is carried on into the neck and the forelegs, so
    the head and the hooves keep their paths. Lying, sitting, dying and wounded poses keep the elk's motion."""
    import copy
    TR = ("Midsection", "Chest")
    CH = ("offsetX", "offsetY", "offsetZ", "rotationX", "rotationY", "rotationZ")

    def sample(kfs, n, ch, f, total):
        pts = [(k["frame"], k["elements"][n][ch]) for k in kfs if n in k["elements"] and k["elements"][n].get(ch) is not None]
        if not pts: return 0.0
        pts.sort()
        for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
            if f0 <= f <= f1:
                return v0 if f1 == f0 else v0 + (v1 - v0) * (f - f0) / (f1 - f0)
        # outside the keyed span: wrap from the last key to the first (the loop)
        (fl, vl), (ff, vf) = pts[-1], pts[0]
        span = (ff + total - fl) or 1
        t = ((f - fl) % total) / span
        return vl + (vf - vl) * t
    for a in sh.get("animations") or []:
        if a["code"].startswith(RIGID_SKIP): continue
        kfs0 = copy.deepcopy(a["keyframes"])
        total = a.get("quantityframes") or (max(k["frame"] for k in kfs0) + 1)
        for kf in a["keyframes"]:
            els = kf["elements"]
            if not any(n in els for n in TR + carry): continue
            f = kf["frame"]
            dz = sum(sample(kfs0, n, "rotationZ", f, total) for n in TR)
            for n in TR:
                if n in els:
                    for ch in CH:
                        if ch in els[n]: els[n][ch] = 0
            if abs(dz) < 1e-6: continue
            for n in carry:
                v = els.get(n)
                if v is None:
                    v = els[n] = {}
                if not any(v.get(c) is not None for c in ("rotationX", "rotationY", "rotationZ")):
                    v["rotationX"] = round(sample(kfs0, n, "rotationX", f, total), 3)
                    v["rotationY"] = round(sample(kfs0, n, "rotationY", f, total), 3)
                    v["rotationZ"] = round(sample(kfs0, n, "rotationZ", f, total), 3)
                v["rotationZ"] = round((v.get("rotationZ") or 0) + dz, 3)


def flush_barrel(sh, root, girth=0.5, tuck_up=0.5, spring=0.0, loin=None):
    """Run 24052: the body read as one plain rectangle with a seam along the back. The chest and the barrel no longer overlap: the
    barrel starts where the chest ends, both the same width (abutting, their sides don't z-fight), so the back is one flush top.
    The chest reaches `girth` deeper behind the forelegs and the barrel's underline tucks up `tuck_up` toward the flank: the
    underline steps once, at the girth, like vanilla's goat and wolf."""
    from make_equid_preview import boxes
    mid, ch = find(root, "Midsection"), find(root, "Chest")
    ms = [mid["to"][i] - mid["from"][i] for i in range(3)]
    ov = ch["to"][0]                                # the chest's back end, in the barrel's frame (relative to its front)
    if ov > 0:
        grow(mid, (-round(ov, 4), 0, 0), (0, 0, 0))
    # the chest to the barrel's exact width
    grow(ch, (0, 0, round(ch["from"][2], 4)), (0, 0, round(ms[2] - ch["to"][2], 4)))
    bx = {k: c for k, c, e in boxes(sh)}
    grow(ch, (0, round(girth + (bx["Chest"][:, 1].min() - bx["Midsection"][:, 1].min()), 4), 0), (0, 0, 0))
    grow(mid, (0, -tuck_up, 0), (0, 0, 0))
    ch["to"][1] = round(mid["to"][1] - mid["from"][1], 4)     # one top in their shared frame (seal matched only the highest corner)
    # the barrel's front face lies on the chest's back face (inside); the chest's back face shows below the barrel at the girth
    mid["faces"]["west"]["enabled"] = False
    ch["faces"]["east"]["enabled"] = True
    if spring:
        # run 27986: still a box from the front. The ribs spring out: the barrel `spring` wider a side than the chest and the rump,
        # so its front face shows as a narrow step behind the shoulder
        grow(mid, (0, 0, spring), (0, 0, spring))
        mid["faces"]["west"]["enabled"] = True
    if loin:
        # run 31603: still a flat-bottomed box. The barrel's back part is a separate loin box, flush on top, its underline
        # loin["up"] higher (the belly curves up toward the flank in three steps: girth, belly, flank) and loin["in"] narrower a
        # side (a whole texel: thinner steps read as seam lines). Its front face lies inside the barrel; the barrel's back face,
        # the rump's front face and the croup's front face show beside it as the steps they are, so they are switched on.
        ms = [mid["to"][i] - mid["from"][i] for i in range(3)]
        x0 = round(ms[0] * loin["at"], 4)
        li = loin["in"]
        mid.setdefault("children", []).append(box("Loin", [x0, loin["up"], li], [ms[0], ms[1], ms[2] - li],
                                                  faces=("north", "east", "south", "up", "down"), uv=[0, 0, 1, 1]))
        mid["to"][0] = round(mid["from"][0] + x0 + 0.0, 4)
        mid["faces"]["east"]["enabled"] = True
        for n in ("Rear", "Croup"):
            find(root, n)["faces"]["west"]["enabled"] = True


def knees(root, fore=3.0, hind=2.9, hind_up=2.5, fore_cut=None):
    """User review of run 53583: the knee and hock sat high (long cannons under a short forearm and gaskin), so the legs read
    short under a deep body. The forearm grows `fore` at its lower end and the cannon loses as much at its top: the knee goes
    down, the hoof stays. The gaskin grows `hind` along its slope (the hock goes down and back) and the hind cannon loses
    `hind_up` at its foot, so the hoof is on the ground again, under the point of the buttock. fore_cut (default `fore`) and
    hind_up below the growth lengthen the leg (the burro)."""
    fore_cut = fore if fore_cut is None else fore_cut
    for side in ("L", "R"):
        for up, low, g, cut in (("ArmMid", "ArmLow", fore, fore_cut), ("LegUp", "LegLow", hind, hind_up)):
            u, lo = find(root, "%s %s" % (side, up)), find(root, "%s %s" % (side, low))
            u["from"][1] = round(u["from"][1] - g, 4)           # the box grows down; its children ride along (relative to `from`)
            for c in u.get("children") or []:
                if c is not lo:
                    shift(c, [0.0, g, 0.0])                 # all but the lower leg stay where they were
            lo["from"][1] = round(lo["from"][1] + cut, 4)   # the lower leg shorter at its foot; the pastern rides up with it


def lengthen_barrel(root, dx):
    """User review of run 53583: the body 0.85 of the withers' height long (four photos: 1.07 to 1.24). The barrel grows `dx`
    forward; the chest, the neck and the forelegs (its children through the chest) go with its front, the loin stays."""
    mid = find(root, "Midsection")
    mid["from"][0] = round(mid["from"][0] - dx, 4)
    for c in mid.get("children") or []:
        if c["name"] != "Chest":
            shift(c, [dx, 0.0, 0.0])


def chest_slope(root, back=2.5, tilt=15.0, lo=0.12, hi=0.78, depth=6.0, inset=0.03):
    """User review of run 53583: the chest a flat vertical face. The chest's front goes back `back`, and a brisket box in front of
    it, tilted `tilt` degrees top-forward about its lower back edge, carries the front: the point of the shoulder forward under
    the neck, the chest sloping back from it to the forearm. 0.03 inside the chest's sides; `depth` deep and hinged at its lower
    front edge, so its back stays inside the chest (hinged at the back, a wedge of sky opened behind its top)."""
    ch = find(root, "Chest")
    grow(ch, (-back, 0.0, 0.0), (0.0, 0.0, 0.0))
    cs = [ch["to"][i] - ch["from"][i] for i in range(3)]
    y0, y1 = round(cs[1] * lo, 4), round(cs[1] * hi, 4)
    # run 7193: inset (a texel a side) so the breast reads as its own rounder step between the shoulders, and lower (hi), its
    # top no longer a plate standing out at the neck's base
    ch["children"].append(box("Brisket", [-back, y0, inset], [depth - back, y1, round(cs[2] - inset, 4)], rot=(0, 0, tilt),
                              origin=[-back, y0, round(cs[2] / 2, 4)], faces=("north", "south", "west", "up", "down"), uv=[0, 0, 1, 1]))


def neck_root(root, deep=4.5, up=0.6, down=4.0):
    """Run 7193: the neck met the body as a thin tube at the chest's top front corner. A wedge on the throat side of the lower
    neck, as wide as the neck (0.03 inside): its throat face runs from the neck's throat at `up` of the neck's length down to
    `deep` in front of the throat at the neck's foot, and on `down` into the chest. The neck is deepest at its base and its
    underline meets the chest well down the breast."""
    import math
    nk = find(root, "Neck")
    ns = [nk["to"][i] - nk["from"][i] for i in range(3)]
    ly = ns[1] * up                                 # where the wedge's throat face meets the neck's throat (x = 0)
    phi = math.degrees(math.atan2(deep, ly))
    ln = math.hypot(ly, deep) + down
    xb = ns[0] - 0.6                                # the box's crest side stays inside the neck after the turn
    nk["children"].append(box("NeckRoot", [0.0, ly - ln, 0.03], [xb, ly, round(ns[2] - 0.03, 4)], rot=(0, 0, -phi),
                              origin=[0.0, ly, round(ns[2] / 2, 4)], faces=("north", "south", "west", "down"), uv=[0, 0, 1, 1]))


def match_neck(root):
    """Run 47882: the upper neck box was narrower and shallower than the lower (4.0 on 6.8 wide, 5.6 on 7.5 deep) and sat 2.3
    below its crest: a diagonal ledge from throat to crest. Now Neck2 has the lower box's cross-section and lines up with it
    (crest on crest, throat on throat, side on side, 0.03 inside), in the Neck's frame; the head keeps its place. With Neck2's
    rotation 0 the two read as one straight box (a bend between them pokes a corner out at the crest and the throat)."""
    nk, n2 = find(root, "Neck"), find(root, "Neck2")
    ns = [nk["to"][i] - nk["from"][i] for i in range(3)]
    i = 0.03                                    # inside the lower box by 0.03 a side where they overlap: no z-fighting
    d = [i - n2["from"][0], 0.0, i - n2["from"][2]]
    n2["from"] = [i, n2["from"][1], i]; n2["to"] = [round(ns[0] - i, 4), n2["to"][1], round(ns[2] - i, 4)]
    for c in n2.get("children") or []:
        shift(c, [-d[0], 0.0, -d[2]])


def _set_z(e, z0, z1):
    """The element's z span set to z0..z1 in its parent's frame, its children kept where they are."""
    dz = z0 - e["from"][2]
    e["from"][2] = round(z0, 4); e["to"][2] = round(z1, 4)
    for c in e.get("children") or []:
        shift(c, [0.0, 0.0, -dz])


def flush_trunk(root, inset=0.03):
    """Run 47882: the rump box 8.48 wide, the barrel and chest 0.06 inside it a side, the croup 0.06 and its rounding a further
    0.06 outside it: ledges along the flank and the back line. Now the rump is 0.03 wider a side than the barrel, and the croup
    and its rounding 0.03 inside the rump, then the croup: no step anyone sees, none coplanar (z-fighting)."""
    rear, mid = find(root, "Rear"), find(root, "Midsection")
    rw = mid["to"][2] - mid["from"][2] + 2 * inset
    zc = mid["from"][2] + (mid["to"][2] - mid["from"][2]) / 2       # the barrel's centre in the rump's frame
    _set_z(rear, rear["from"][2] + zc - rw / 2, rear["from"][2] + zc + rw / 2)
    cr = find([rear], "Croup")
    _set_z(cr, inset, rw - inset)
    c2 = find([cr], "Croup2")
    if c2 is not None:
        _set_z(c2, inset, rw - 3 * inset)


def neck_base(root, k=0.92, length=3.2):
    """Run 31603: a step where the neck met the shoulder (the neck 6.0 wide on an 8.4-wide chest). A short collar at the neck's
    root, k of the chest's width, sunk a voxel into the chest: the neck flares into the shoulders, and the step moves up the
    neck, where it reads as the neck's own taper."""
    ch, nk = find(root, "Chest"), find(root, "Neck")
    cw = ch["to"][2] - ch["from"][2]
    ns = [nk["to"][i] - nk["from"][i] for i in range(3)]
    wb = cw * k
    nk.setdefault("children", []).append(box("NeckBase", [0.06, -1.0, ns[2] / 2 - wb / 2], [ns[0] - 0.06, length, ns[2] / 2 + wb / 2],
                                             faces=("north", "east", "south", "west", "up"), uv=[0, 0, 1, 1]))


def rump(sh, root, k=0.42, bend=16.0):
    """Run 24052: the croup ended square above the tail. Its back `k` is a second box hinged at the croup's top, falling `bend`
    degrees further, so the rump top rounds over into the tail root in two facets; the first box is cut back to the hinge."""
    import math
    cr = find(root, "Croup")
    cs = [cr["to"][i] - cr["from"][i] for i in range(3)]
    cut = round(cs[0] * k, 4)
    hx = cs[0] - cut
    cr["to"][0] = round(cr["to"][0] - cut, 4)
    # hinged on the top edge; reaches 0.4 back into the first box so the joint stays closed when it bends, its top 0.12 lower so
    # that overlap doesn't lift above the croup's top; 0.06 outside the croup's sides, so it sleeves the croup's end (an end face
    # strip beside a narrower box read as a light seam line in run 15093) and covers the rump's sides under it
    top, ext = cs[1] - 0.12, cut + 0.3
    cr.setdefault("children", []).append(box("Croup2", [hx - 0.4, 0.0, -0.06], [hx + ext, top, cs[2] + 0.06],
                                             rot=(0, 0, -bend), origin=[hx, top, cs[2] / 2], uv=[0, 0, 1, 1],
                                             faces=("north", "east", "south", "up", "down")))
    # the tail head: Croup2's back top corner, in the Rear's frame
    a, b = math.radians(-(cr.get("rotationZ") or 0)), math.radians(bend)
    hp = [cr["from"][0] + hx, cr["from"][1] + top]
    ex = [hp[0] + ext * math.cos(b), hp[1] - ext * math.sin(b)]
    o = cr["rotationOrigin"]
    dx, dy = ex[0] - o[0], ex[1] - o[1]
    return [o[0] + dx * math.cos(a) + dy * math.sin(a), o[1] - dx * math.sin(a) + dy * math.cos(a), (cr["from"][2] + cr["to"][2]) / 2]


def trunk_caps(root, lower=0.14, cap=0.23, inset=1.0 / 6.0):
    """Fauna checklist item 10 (burro-r2: "the barrel should not be a shoebox"): the barrel (Midsection) and the chest each
    become the wide box, its top lowered by `lower` of its height, under a narrower top cap (Loin, Hump2: names the coat
    painter paints as trunk) inset `inset` of the width per side and `cap` of the height deep. A child's from/to are relative
    to its parent's from, so the cap is placed in the box's own frame; the box's other children keep their places. The chest's
    hump is narrowed to the cap so it shows no ledge at its sides."""
    for name, cname in (("Midsection", "Loin"), ("Chest", "Hump2")):
        e = find(root, name)
        S = [e["to"][i] - e["from"][i] for i in range(3)]
        e["to"][1] = round(e["from"][1] + S[1] * (1 - lower), 4)
        dz = S[2] * inset
        c = box(cname, [0.0, round(S[1] * (1 - cap), 4), round(dz, 4)], [round(S[0], 4), round(S[1], 4), round(S[2] - dz, 4)],
                uv=[0, 0, 1, 1], faces=("north", "east", "south", "west", "up"))
        e.setdefault("children", []).append(c)
        if name == "Chest":
            h = find(root, "Hump")
            if h is not None:
                h["from"][2], h["to"][2] = round(max(h["from"][2], dz), 4), round(min(h["to"][2], S[2] - dz), 4)


def cap_fold(sh, cap=8.0, gaits=("walk", "trot")):
    """Run 15093: the bay's hind legs seemed to bend forward in the walk. The hock itself points backward in every frame (the
    gaits are the elk's, unchanged); what read as a forward joint was the fetlock: in the swing the elk folds the hind pastern up
    to 27 degrees behind the cannon, the hoof flipped back under the horse's longer leg. The hind pastern's keyframes are capped so
    it folds at most `cap` degrees past the cannon's line (its rest angle is 17 degrees forward of it)."""
    for side in ("L", "R"):
        e = find(sh["elements"], side + " Hind Pastern")
        lim = -e.get("rotationZ", 0) + cap
        for a in sh.get("animations") or []:
            if not a["code"].startswith(gaits): continue
            for kf in a["keyframes"]:
                v = kf["elements"].get(side + " Hind Pastern")
                if v and v.get("rotationZ", 0) > lim:
                    v["rotationZ"] = round(lim, 3)


def adult(kind):
    P = HORSE if kind == "horse" else BURRO
    sh = load(os.path.join(ELK, "female.json"))
    root = sh["elements"]
    for name, s, a in P["ops"]:
        resize(find(root, name), s, a)
    ears(find(root, "Head"), P["ears"])
    if "neck_rot" in P:
        find(root, "Neck")["rotationZ"], find(root, "Neck2")["rotationZ"], find(root, "Head")["rotationZ"] = P["neck_rot"]
    # legs: longer by the species' factor, stouter per segment (parent before child, so each child is re-centred first);
    # then the whole animal is lowered so the feet stand on the ground again
    L, T = P["legs"], P["thick"]
    for side in ("L", "R"):
        for n in ("ArmMid", "ArmLow", "Front Pastern"):
            k = T.get(n, 1.0)
            resize(find(root, "%s %s" % (side, n)), (k, L["fore"] * (L.get("cannon", 1.0) if n == "ArmLow" else 1.0), k), (0.5, 1.0, 0.5))
        for n in ("LegUp", "LegUp Taper", "LegLow", "Hind Pastern"):
            k = T.get(n, 1.0)
            resize(find(root, "%s %s" % (side, n)), (k, 1.0 if n == "LegUp Taper" else L["hind"] * (L.get("cannon", 1.0) if n == "LegLow" else 1.0), k), (0.5, 1.0, 0.5))
    if "knee" in P:
        knees(root, **P["knee"])
    # shoulder and haunch slabs pulled in toward the trunk (L is the +z side)
    ins = P["inset"]
    for side, sgn in (("L", -1), ("R", 1)):
        shift(find(root, side + " Shoulder"), [0, 0, sgn * ins["shoulder"]])
        shift(find(root, side + " Haunch"), [0, 0, sgn * ins["haunch"]])
    if "slab" in P:                                 # the slabs flush with the barrel and bevelled in at the top; the legs stay put
        sl = P["slab"]
        for side, sgn in (("L", -1), ("R", 1)):
            for slab, leg, extra, tilt in ((side + " Shoulder", side + " ArmUp", sl["shoulder"], sl["tilt_s"]),
                                           (side + " Haunch", side + " LegUp", sl["haunch"], sl["tilt_h"])):
                bevel(find(root, slab), find(root, leg), sgn * extra, sgn * tilt)
            if sl.get("arm"):                       # the upper arm (and the foreleg under it) a little in, flush with the chest side
                shift(find(root, side + " ArmUp"), [0, 0, sgn * sl["arm"]])
    hoof_block(["L Hind Hoof", "R Hind Hoof", "L Front Hoof", "R Front Hoof"], root, **P.get("hoof", {}))
    from make_equid_preview import boxes
    low = min(c[:, 1].min() for n, c, e in boxes(sh) if n.endswith("Hoof1"))
    org = find(root, "Origin")
    org["from"][1] -= low; org["to"][1] -= low; org["rotationOrigin"][1] -= low
    tuck(sh, root, mid_up=P.get("mid_up", 0.0))
    trim_arms(sh, root, proud=-0.1)
    breast(sh, root)
    hide_slabs(root)
    damp_sway(sh)
    if P.get("match_neck"):
        match_neck(root)
    if P.get("neck_lift"):                          # the neck leaves the chest higher up
        shift(find(root, "Neck"), [0, P["neck_lift"], 0])
    mane(find(root, "Neck"), find(root, "Neck2"), find(root, "Head"), P["mane"], P.get("forelock"))
    barrel(sh, root, P.get("barrel_drop", 0.0))
    if P.get("no_hump"):
        for n in ("Hump", "Hump2"):
            for fc in find(root, n)["faces"].values():
                fc["enabled"] = False
    if "wedge_head" in P:
        wedge_head(find(root, "Head"), P["wedge_head"])
    else:
        head_wedge(sh, find(root, "Head"), **P.get("wedge", {}))
    at = croup(find(root, "Rear"), P["croup"]) if "croup" in P else None
    if at is not None:
        at[1] += topline(sh, root)                  # the tail head rises with the croup
        if P.get("rump"):
            at = rump(sh, root, **P["rump"])
    seal(sh, root)
    flush_barrel(sh, root, **P.get("girth", {}))   # after seal: the chest is brought to the barrel's top first
    if P.get("body"):
        lengthen_barrel(root, P["body"])
    if "chest_slope" in P:
        chest_slope(root, **P["chest_slope"])
    if "neck_root" in P:
        neck_root(root, **P["neck_root"])
    if "neck_base" in P:
        neck_base(root, **P["neck_base"])
    if P.get("flush_trunk"):
        flush_trunk(root, P["flush_trunk"])
    tail(find(root, "Rear"), P["tail"], at)
    if P.get("caps"):
        trunk_caps(root, **P["caps"])
    rigid_trunk(sh)
    cap_fold(sh)
    # the male overlay (elk's neck fringe) is not used; size is set in the entity. A fresh uv atlas, painted by make_equid.py.
    EP.relayout(sh, PPU, texname="skin")
    sh["textures"] = {"skin": "realworldassets:entity/equid/%s/%s-adult" % (kind, "bay" if kind == "horse" else "grey")}
    sh["editor"] = {k: v for k, v in sh.get("editor", {}).items() if k != "collapsedPaths"}
    return sh


FOAL = dict(
    # a horse's long deep face and a longer neck on the calf rig (the deer calf's short pointed head read as a fawn)
    horse=dict(ops=[("Head", (1.15, 1.2, 1.15), (0.5, 1.0, 0.5)), ("MouthUp", (1.0, 1.45, 1.1), (1.0, 0.5, 0.5)), ("Nose", (1.1, 1.7, 1.2), (1.0, 0.5, 0.5)),
                    ("Jaw", (1.0, 1.4, 1.1), (0.5, 0.5, 0.5)), ("Neck", (1.0, 1.0, 1.15), (1.0, 0.0, 0.5)),
                    ("Neck2", (1.08, 1.18, 1.08), (0.5, 0.5, 0.5)),
                    ("Rear", (1.0, 1.05, 1.1), (0.5, 0.5, 0.5)), ("Chest", (1.0, 1.05, 1.1), (0.5, 0.5, 0.5))],
               ear=(0.9, 0.9, 0.9), thick=1.15, waist=0.28, mane=dict(crest=0.9, wide=0.1), tail=(0.7, 2.6, 0.8)),
    burro=dict(ops=[("Head", (1.15, 1.25, 1.15), (0.5, 1.0, 0.5)), ("Nose", (1.4, 1.3, 1.2), (1.0, 0.5, 0.5)), ("Neck", (1.0, 0.9, 1.1), (1.0, 0.0, 0.5))],
               ear=(1.0, 2.2, 1.2), thick=1.3, legs=0.88, waist=0.12, mane=dict(crest=0.8, wide=0.0), tail=(0.5, 2.4, 0.55)),
    # run 60314: the burro foal stood on the elk calf's long thin legs and read as a fawn; shorter, stouter legs
)


def baby(kind):
    """The foal: elk calf proportions (long legs, a short body), a short upright brush of a mane, a fluffy short tail, a longer
    head; burro foals have big ears."""
    P = FOAL[kind]
    sh = load(os.path.join(ELK, "baby.json"))
    root = sh["elements"]
    for name, s, a in P["ops"]:
        resize(find(root, name), s, a)
    for n in ("L Ear", "R Ear"):
        scale_tree(find(root, n), P["ear"], (0.5, 0.0, 0.5))
    # run 60314: the calf's barrel is a narrower, lower box between chest and rump (a pinched waist: the trunk read as separate
    # boxes); it grows to their width and height and a little deeper at the belly
    wz = P.get("waist", 0.13)
    grow(find(root, "Midsection"), (0, 0.45, wz), (0, 0.2, wz))
    k = P["thick"]
    ln = P.get("legs", 1.0)
    if ln != 1.0:
        from make_equid_preview import boxes
        low0 = min(c[:, 1].min() for n, c, e in boxes(sh) if "Hoof" in n)
    for side in ("L", "R"):
        for n in ("ArmMid", "ArmLow", "LegUp", "LegLow"):
            resize(find(root, "%s %s" % (side, n)), (k, ln if n in ("ArmLow", "LegLow", "ArmMid") else 1.0, k), (0.5, 1.0, 0.5))
    hoof_solid(["L Hind Hoof", "R Hind Hoof", "L Front Hoof", "R Front Hoof"], root, k=0.3)
    if ln != 1.0:                                   # back on the ground
        low = min(c[:, 1].min() for n, c, e in boxes(sh) if "Hoof" in n) - low0
        org = find(root, "Origin")
        org["from"][1] -= low; org["to"][1] -= low; org["rotationOrigin"][1] -= low
    tuck(sh, root)
    damp_sway(sh)
    seal(sh, root)
    cap_fold(sh)
    neck, head, tl = find(root, "Neck"), find(root, "Head"), find(root, "Tail")
    ns = [neck["to"][i] - neck["from"][i] for i in range(3)]
    m = P["mane"]
    neck["children"].append(hair_box("Mane", [ns[0] - 0.25, 0.2, -m["wide"]], [ns[0] + m["crest"], ns[1] - 0.1, ns[2] + m["wide"]]))
    n2 = find(root, "Neck2")
    n2s = [n2["to"][i] - n2["from"][i] for i in range(3)]
    n2["children"].append(hair_box("Mane2", [n2s[0] - 0.25, 0.0, -m["wide"]], [n2s[0] + m["crest"] * 0.9, n2s[1] + 0.2, n2s[2] + m["wide"]]))
    tw, tlen, tz = P["tail"]
    zc = (tl["from"][2] + tl["to"][2]) / 2
    top = tl["to"][1]
    tl["from"] = [tl["from"][0] + 0.1, top - tlen * 0.45, zc - tz / 2]
    tl["to"] = [tl["from"][0] + tw, top, zc + tz / 2]
    tl["rotationOrigin"] = [tl["from"][0] + tw / 2, top - 0.1, zc]
    tl["rotationZ"] = 26
    for fn in ("north", "east", "south", "west", "up", "down"):
        tl["faces"][fn] = {"texture": "#hide", "uv": [0, 0, 1, 1]}
    h2 = box("Tail2", [0.0, -tlen * 0.6, 0.0], [tw, 0.2, tz], origin=[tw / 2, 0.1, tz / 2], rot=(0, 0, -14),
             uv=[0, 0, 1, 1], faces=("north", "east", "south", "west", "up", "down"), tex="#hide")
    tl["children"] = [h2]
    for e in walk(root):
        for fc in (e.get("faces") or {}).values():
            if fc.get("texture") == "#skin": fc["texture"] = "#hide"
    for e in walk(root):
        if e["name"] in ("Mane", "Mane2"):
            for fc in e["faces"].values():
                if fc.get("texture") == "#skin": fc["texture"] = "#hide"
    EP.relayout(sh, PPU, texname="hide")
    sh["textures"] = {"hide": "realworldassets:entity/equid/%s/%s-baby" % (kind, "bay" if kind == "horse" else "grey")}
    sh["editor"] = {k: v for k, v in sh.get("editor", {}).items() if k != "collapsedPaths"}
    return sh


if __name__ == "__main__":
    import json
    for k in ("horse", "burro"):
        print(k, len(json.dumps(adult(k))))
