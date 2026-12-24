"""The desert tortoise and the western pond turtle rebuilt the round-2 way (fauna rework 2026-12-21, docs/reviews/graphics/reptiles-f3.md).

The shell (f3-4): a faceted dome of rolled slabs over one flared skirt: octagon outlines at four levels, one slab per edge between two
levels (the skirt leaning out, a steep first ring, a shallow second), a flat cap on top. The scutes are painted across the slabs
from the plan: seams one texel wide a few steps darker than the plate, soft growth rings round paler centres (the tortoise), fine
yellow flecks on olive-brown (the pond turtle). Legs: the tortoise's front legs flattened and scaled, its
hind legs elephant's columns; the pond turtle's thin, with webbed feet. Rig and packing: make_lizards_lib.py (imported, not changed).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_turtles_f3.py [--art-to DIR]

Writes shapes and textures entity/animal/reptile/{deserttortoise,pondturtle}-{adult,baby} and the client sizes of the four entity files
(nothing else in them). make_turtles.py calls build_art() from here.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from make_lizards_lib import Anim, Rig, dump  # noqa: E402
from make_lizards_paint import C, blend, rnd  # noqa: E402

D = "realworldassets"
WC = HERE.parents[2] / "realworldassets" / "assets" / D
SHP = WC / "shapes" / "entity" / "animal" / "reptile"
TEX = WC / "textures" / "entity" / "animal" / "reptile"
ENT = WC / "entities" / "reptile"
REF = f"{D}:entity/animal/reptile/"
KINDS = ("deserttortoise-adult", "deserttortoise-baby", "pondturtle-adult", "pondturtle-baby")
# real carapace lengths in metres (make_turtles_entity.REAL)
REAL = {("deserttortoise", "adult", "male"): 0.32, ("deserttortoise", "adult", "female"): 0.27, ("deserttortoise", "baby", "*"): 0.048,
        ("pondturtle", "adult", "male"): 0.17, ("pondturtle", "adult", "female"): 0.16, ("pondturtle", "baby", "*"): 0.028}


def half(v):
    return max(0.5, round(v * 2) / 2)


# per kind: SL shell length (units), SW width, Hd dome height over the rim, th slab thickness, roll of costal and marginal, their widths
# as shares of the half width, yb plastron's underside over the ground, head, neck, legs
SPEC = {
    "deserttortoise-adult": dict(skirt=2.5, flare=12, corner=3.0, pad=0.25, rings=((3.5, 45, 4.5), (2.25, 20, 2.75)),
                                 SL=20, SW=15.5, Hd=6.0, th=1.0, rc=50, rm=78, top=0.40, cost=0.86, marg=3.0, yb=1.5, plast=2.5,
                                 neck=(3.0, 2.5, 2.5), head=(3.0, 2.5, 2.5), snout=(1.0, 1.5, 2.0), fore=(2.5, 4.5, 2.0), hand=(3.0, 1.0, 3.0),
                                 hind=(3.0, 4.5, 3.0), foot=(3.5, 1.0, 3.5), tail=(2.0, 1.0, 1.0), front_open=1.0, rear_open=0.5),
    "deserttortoise-baby": dict(skirt=1.0, flare=12, corner=1.25, pad=0.1, rings=((1.25, 45, 1.5), (1.0, 25, 1.0)),
                                SL=7.5, SW=7.0, Hd=2.5, th=0.5, rc=44, rm=72, top=0.40, cost=0.84, marg=1.0, yb=0.5, plast=1.0,
                                neck=(1.5, 1.5, 1.5), head=(2.0, 2.0, 2.0), snout=(0.5, 1.0, 1.5), fore=(1.0, 1.5, 1.0), hand=(1.5, 0.5, 1.5),
                                hind=(1.5, 1.5, 1.5), foot=(1.5, 0.5, 1.5), tail=(0.5, 0.5, 0.5), front_open=0.5, rear_open=0.0),
    "pondturtle-adult": dict(skirt=1.0, flare=12, corner=1.75, pad=0.1, rings=((2.75, 22, 3.0), (1.0, 10, 1.75)),
                             SL=12.5, SW=9.5, Hd=2.5, th=0.5, rc=24, rm=52, top=0.44, cost=0.86, marg=1.0, yb=0.5, plast=1.5,
                             neck=(2.5, 1.5, 1.5), head=(2.0, 1.5, 1.5), snout=(0.5, 1.0, 1.0), fore=(1.0, 2.0, 1.0), hand=(2.0, 0.5, 2.0),
                             hind=(1.0, 2.0, 1.0), foot=(2.5, 0.5, 2.0), tail=(2.0, 0.5, 0.5), front_open=0.5, rear_open=0.0),
    "pondturtle-baby": dict(skirt=0.5, flare=12, corner=0.5, pad=0.1, rings=((0.75, 22, 0.75), (0.5, 10, 0.5)),
                            SL=4.0, SW=3.5, Hd=1.0, th=0.5, rc=22, rm=48, top=0.44, cost=0.86, marg=0.5, yb=0.25, plast=0.5,
                            neck=(1.0, 1.0, 1.0), head=(1.5, 1.0, 1.0), snout=(0.5, 0.5, 0.5), fore=(0.5, 1.0, 0.5), hand=(1.0, 0.5, 1.0),
                            hind=(0.5, 1.0, 0.5), foot=(1.0, 0.5, 1.0), tail=(1.5, 0.5, 0.5), front_open=0.0, rear_open=0.0),
}
FACES_ALL = ("north", "east", "south", "west", "up", "down")


def size_of(sp, age, g):
    """The entity's client size: the real carapace over the shape's."""
    real = REAL.get((sp, age, g)) or REAL[(sp, age, "*")]
    return round(real / (SPEC[f"{sp}-{age}"]["SL"] / 16.0), 4)


class Turtle(Rig):
    def __init__(self, kind):
        super().__init__()
        self.kind, self.c = kind, SPEC[kind]
        self.pond = kind.startswith("pond")
        self.baby = kind.endswith("baby")
        c = self.c
        SL, SW, Hd, th = c["SL"], c["SW"], c["Hd"], c["th"]
        Lb, Wb, Hb = half(SL * 0.8), half(SW * 0.72), c["plast"]
        self.box("body", None, (8.0, c["yb"], 8.0), (Lb, Hb, Wb), (Lb / 2, 0.0, Wb / 2), (0, 0, 0), "plastron")
        self.shell(Lb, Wb, Hb)
        self.limbs(Lb, Wb, Hb)

    def shell(self, Lb, Wb, Hb):
        """f3-4: a faceted dome of rolled slabs. Plan outlines are octagons (sides and 45-degree corners) at four levels: the skirt's
        flared lower edge, the rim, the first ring's top, the second ring's top. Between two levels each of the eight edges carries one
        slab lying in the plane through the lower and the upper edge (its outer face on it, its thickness inward): the skirt leaning
        out `flare` degrees, the first ring steep, the second shallow; a flat cap (two crossed boxes) closes the top. The scutes are
        painted across all of it from the plan (paint: shell_coords)."""
        c = self.c
        A, B = c["SL"] / 2, c["SW"] / 2
        cx, cz = Lb / 2, Wb / 2
        th = c["th"]
        y0 = half(Hb * 0.35) if Hb >= 1 else 0.0          # the skirt's lower edge, over the plastron's underside
        ys = y0 + c["skirt"]
        f = c["skirt"] * math.tan(math.radians(c["flare"]))
        levels = [(A + f, B + f, c["corner"] + f * (2 - math.sqrt(2)), y0), (A, B, c["corner"], ys)]
        ax, az, cc, y = A, B, c["corner"], ys
        for dz, ang, dx in c["rings"]:
            h = dz * math.tan(math.radians(ang))
            nax, naz = ax - dx, az - dz
            cc = min(cc * min(nax / ax, naz / az), 0.45 * min(nax, naz))
            ax, az, y = nax, naz, y + h
            levels.append((ax, az, cc, y))
        self.shellgeo = dict(A=A, B=B, c0=c["corner"], cx=cx, cz=cz, y0=y0, ys=ys, top=y, levels=levels)

        def octagon(ax, az, cc, y):
            v = [(-ax, -az + cc), (-ax, az - cc), (-ax + cc, az), (ax - cc, az), (ax, az - cc), (ax, -az + cc), (ax - cc, -az), (-ax + cc, -az)]
            return [np.array([cx + a, y, cz + b]) for a, b in v]

        from make_lizards_lib import euler
        for L in range(len(levels) - 1):
            lo, hi = octagon(*levels[L]), octagon(*levels[L + 1])
            for k in range(8):
                P0, P1, Q0, Q1 = lo[k], lo[(k + 1) % 8], hi[k], hi[(k + 1) % 8]
                mb, mt = (P0 + P1) / 2, (Q0 + Q1) / 2
                e = (P1 - P0) / np.linalg.norm(P1 - P0)
                run = mt - mb
                along = run @ e
                sv = run - along * e
                Ls = float(np.linalg.norm(sv))
                sv = sv / Ls
                n = np.cross(e, sv)
                out = np.array([mb[0] - cx, 0.0, mb[2] - cz])
                if n @ out < 0:
                    n = -n
                W = (np.linalg.norm(P1 - P0) + np.linalg.norm(Q1 - Q0)) / 2 + c["pad"]
                joint = mb + e * along / 2
                part = "skirt" if L == 0 else "shell"
                # the box's x along the slope, y out (its up face the outer one); or, where that turn has Y at 90 degrees (the
                # angles' gimbal lock: the left and right sides), x along the edge and z down the slope
                R = np.column_stack([sv, n, np.cross(sv, n)])
                size, at = (Ls, th, W), (0.0, th, W / 2)
                if abs(R[0, 2]) > 0.9:
                    R = np.column_stack([e, n, np.cross(e, n)])
                    down = np.cross(e, n) @ sv < 0             # the box's z runs down the slope: the lower edge at z = Ls
                    size, at = (W, th, Ls), (W / 2, th, Ls if down else 0.0)
                rot = euler(R)
                from make_lizards_lib import rx, ry, rz
                assert np.allclose(rx(rot[0]) @ ry(rot[1]) @ rz(rot[2]), R, atol=1e-6), (L, k)
                self.box(f"shell{L}_{k}", "body", tuple(joint), size, at, tuple(rot), part, level=L, edge=k)
        # the cap: two crossed boxes under the top outline, their tops on it (the short one 0.05 lower: no shared plane)
        ax, az, cc, y = levels[-1]
        hcap = th + 0.5
        for nm, lx, lz, drop in (("cap", 2 * ax, 2 * (az - cc), 0.0), ("capw", 2 * (ax - cc), 2 * az, 0.05)):
            self.box(nm, "body", (cx, y - drop, cz), (lx, hcap, lz), (lx / 2, hcap, lz / 2), (0, 0, 0), "shell", level=len(levels) - 1,
                     faces=("north", "east", "south", "west", "up"))

    def limbs(self, Lb, Wb, Hb):
        c = self.c
        ne, he, sn = c["neck"], c["head"], c["snout"]
        lift = 20 if not self.pond else 12
        self.box("neck", "body", (0.5, Hb * 0.55, Wb / 2), ne, (ne[0] - 0.4, ne[1] / 2, ne[2] / 2), (0, 0, -lift), "neck")
        self.box("head", "neck", (0.3, ne[1] / 2, ne[2] / 2), he, (he[0] - 0.4, he[1] * 0.45, he[2] / 2), (0, 0, lift - 6), "head")
        self.box("snout", "head", (0.2, he[1] * 0.3, he[2] / 2), sn, (sn[0], sn[1] * 0.5, sn[2] / 2), (0, 0, 6), "snout")
        self.box("jaw", "head", (0.4, 0.0, he[2] / 2), (half(he[0] * 0.8), 0.5, half(he[2] - 0.5)),
                 (0.0, 0.25, half(he[2] - 0.5) / 2), (0, 0, 0), "jaw")
        fo, ha, hi, fe = c["fore"], c["hand"], c["hind"], c["foot"]
        yb = c["yb"]
        for sd, s in (("L", 1), ("R", -1)):
            zf = Wb / 2 + s * (Wb / 2 - fo[2] * 0.6)
            out = 34 if not self.pond else 52
            # the foreleg: from under the shell's front edge, out and down, flattened; the hand on the ground
            self.box("arm" + sd, "body", (Lb * 0.18, Hb * 0.4, zf), fo, (fo[0] / 2, fo[1], fo[2] / 2), (s * out, s * 10, 8), "fore", side=s)
            self.box("hand" + sd, "arm" + sd, (fo[0] / 2, 0.0, fo[2] / 2), ha, (ha[0] * 0.55, 0.0, ha[2] / 2), (-s * out, 0, -8), "hand", side=s)
            # the hind leg: a column under the shell's back edge; the foot round
            self.box("leg" + sd, "body", (Lb * 0.8, Hb * 0.25, Wb / 2 + s * (Wb / 2 - hi[2] * 0.6)), hi, (hi[0] / 2, hi[1], hi[2] / 2),
                     (s * (out - 14), 0, -4), "hind", side=s)
            self.box("foot" + sd, "leg" + sd, (hi[0] / 2, 0.0, hi[2] / 2), fe, (fe[0] * 0.5, 0.0, fe[2] / 2), (-s * (out - 14), 0, 4), "foot", side=s)
        tl = c["tail"]
        self.box("tail", "body", (Lb - 0.3, Hb * 0.5, Wb / 2), tl, (0.3, tl[1] / 2, tl[2] / 2), (0, 0, -18), "tail")
        self.ground()

    def ground(self):
        """The plastron raised or lowered until the lowest foot stands on the ground (0.02 over it)."""
        low = min(c[:, 1].min() for n, c in self.corners().items() if n.startswith(("hand", "foot")))
        self.by["body"].origin[1] -= low - 0.02
        self.by["body"].frm[1] -= low - 0.02


# ------------------------------------------------------------------------------------------------ animations

def anims(m):
    pond, baby = m.pond, m.baby
    c = m.c
    out = []
    drop = c["yb"] * 0.9 + (0.3 if not baby else 0.1)
    pull = c["neck"][0] * 0.9
    legs = (("armL", "handL", 0.0), ("legR", "footR", 0.0), ("armR", "handR", 0.5), ("legL", "footL", 0.5))

    def gait(frames, amp, lift, code, bob=1.0):
        a = Anim(code, frames)
        for f in range(0, frames, 2):
            p = f / frames
            pose = {"neck": {"rz": bob * 3 * math.sin(4 * math.pi * p)}, "head": {"ry": 4 * math.sin(2 * math.pi * p)},
                    "body": {"oy": 0.08 * math.sin(4 * math.pi * p), "rx": 1.5 * math.sin(2 * math.pi * p)}}
            for limb, foot, ph in legs:
                q = (p + ph) % 1.0
                if q < 0.62:
                    sw, up = -amp + 2 * amp * q / 0.62, 0.0
                else:
                    u = (q - 0.62) / 0.38
                    sw, up = amp - 2 * amp * (u * u * (3 - 2 * u)), math.sin(math.pi * u)
                pose[limb] = {"ry": -sw if limb.endswith("L") else sw, "oy": lift * up}
                pose[foot] = {"ry": sw if limb.endswith("L") else -sw}
            pose["tail"] = {"ry": 6 * math.sin(2 * math.pi * p)}
            a.key(f, pose)
        return a

    out.append(gait(40, 18, 0.5 if not baby else 0.2, "walk"))
    out.append(gait(24, 24, 0.7 if not baby else 0.3, "run", 1.4))
    a = Anim("idle", 120, stopped="PlayTillEnd")
    for f, hy, hz, br in ((0, 0, 0, 0), (30, 18, 4, 0.06), (50, 18, -6, 0), (70, 0, 0, 0.06), (90, -16, 4, 0), (110, -16, 0, 0.06)):
        a.key(f, {"head": {"ry": hy, "rz": hz}, "neck": {"ry": hy * 0.4}, "body": {"oy": br}})
    out.append(a)

    def hidden(extra=0.0):
        p = {"body": {"oy": -drop}, "neck": {"ox": pull, "rz": 14}, "head": {"rz": -10}, "tail": {"ox": -0.5, "rz": 10}}
        for sd, s in (("L", 1), ("R", -1)):
            p["arm" + sd] = {"rx": -s * 22, "rz": -26, "oy": 0.6}
            p["leg" + sd] = {"rx": -s * 18, "rz": 18, "oy": 0.6}
        p["body"]["oy"] += extra
        return p

    a = Anim("hide", 20, end="Hold", stopped="EaseOut")
    a.key(0, {"body": {"oy": 0}})
    a.key(10, hidden())
    a.key(19, hidden())
    out.append(a)
    a = Anim("sleep", 60, stopped="PlayTillEnd")
    a.key(0, hidden())
    a.key(30, hidden(0.05))
    out.append(a)
    a = Anim("eat", 40)
    for f, z, j in ((0, 0, 0), (10, -26, 0), (16, -30, 12), (20, -30, 0), (26, -30, 12), (30, -26, 0), (39, 0, 0)):
        a.key(f, {"neck": {"rz": z * 0.6}, "head": {"rz": z * 0.5}, "jaw": {"rz": j}})
    out.append(a)

    def paddle(frames, amp, code):
        a = Anim(code, frames)
        for f in range(0, frames, 2):
            p = f / frames
            pose = {"neck": {"rz": 6}, "head": {"rz": -4}}
            for limb, foot, ph in legs:
                w = math.sin(2 * math.pi * (p + ph))
                pose[limb] = {"ry": (amp * w) * (-1 if limb.endswith("L") else 1), "rx": (12 if limb.endswith("L") else -12)}
                pose[foot] = {"rx": (20 * max(0, w)) * (1 if limb.endswith("L") else -1)}
            pose["tail"] = {"ry": 8 * math.sin(2 * math.pi * p)}
            a.key(f, pose)
        return a

    out.append(paddle(36, 30, "swim"))
    out.append(paddle(20, 38, "swimfast"))
    a = Anim("bask", 60, stopped="PlayTillEnd")
    b = {"neck": {"rz": -16}, "head": {"rz": 10}}
    for sd, s in (("L", 1), ("R", -1)):
        b["leg" + sd] = {"ry": s * 30, "rz": 30, "oy": 0.2}
        b["foot" + sd] = {"rz": -20}
    a.key(0, b)
    a.key(30, dict(b, body={"oy": 0.05}))
    out.append(a)
    a = Anim("hurt", 10, end="Stop", stopped="Stop")
    a.key(0, {"neck": {"ox": 0}})
    a.key(3, {"neck": {"ox": pull * 0.6, "rz": 8}, "body": {"rx": 4}})
    a.key(9, {"neck": {"ox": 0}})
    out.append(a)
    # die: on its back is too much for a tortoise; it slumps, the head out on the ground, the legs limp
    a = Anim("die", 24, end="Hold", stopped="Stop")
    dead = {"body": {"oy": -drop, "rx": 6}, "neck": {"rz": 18, "ry": 20}, "head": {"rz": 14, "ry": 10}, "jaw": {"rz": 10}}
    for sd, s in (("L", 1), ("R", -1)):
        dead["arm" + sd] = {"rx": s * 20, "oy": 0.3}
        dead["leg" + sd] = {"rx": s * 18, "oy": 0.3}
    a.key(0, {"body": {"oy": 0}})
    a.key(14, dead)
    a.key(23, dead)
    out.append(a)
    return out


# ------------------------------------------------------------------------------------------------ skins

PAL = {
    "deserttortoise": dict(plate=C(146, 118, 80), areola=C(190, 162, 112), ring=C(112, 90, 62), seam=C(80, 62, 44), rim=C(124, 100, 70),
                           skin=C(124, 108, 86), scale=C(156, 136, 102), outline=C(82, 68, 54), belly=C(178, 156, 108), eye=C(24, 20, 18),
                           iris=C(150, 118, 60), lip=C(150, 134, 108)),
    "pondturtle": dict(plate=C(124, 114, 80), areola=C(136, 126, 88), ring=C(84, 76, 54), seam=C(62, 56, 40), rim=C(100, 92, 64),
                       skin=C(104, 100, 72), scale=C(120, 116, 84), outline=C(58, 56, 42), belly=C(196, 182, 120), eye=C(20, 18, 16),
                       iris=C(150, 130, 70), lip=C(214, 204, 150), fleck=C(206, 188, 110)),
}


VERT = (-1.0, -0.62, -0.22, 0.2, 0.6, 1.0)          # the five vertebrals' edges along the shell (- the front)
COST = (-1.0, -0.42, 0.0, 0.42, 1.0)                # the four costals' a side, staggered against them
MARGS = 24                                          # marginals round the skirt (the nuchal at the front between two)


def shell_coords(F, m):
    """Per texel of a shell face: its place in the body's frame (from the box's own transform), (U, W) the plan scaled so the rim's
    octagon is the unit octagon, the octagonal radius Rn (1 on the rim), and the stretch of the face along the dome (1 / the up
    component of its normal: a steep face shows more texels per plan unit)."""
    g, b = m.shellgeo, F.b
    PPU = 2.0
    lx = np.where(F.f == "east", b.size[0], np.where(F.f == "west", 0.0, (F.ix + 0.5) / PPU))
    lz = np.where(F.f == "south", b.size[2], np.where(F.f == "north", 0.0, (F.iz + 0.5) / PPU))
    ly = np.where(F.f == "up", b.size[1], np.where(F.f == "down", 0.0, b.size[1] - (F.iy + 0.5) / PPU))
    R, t = m.world(b.name)
    _, t0 = m.world("body")
    P = np.stack([lx, ly, lz], 1) @ R.T + t - t0
    x, y, z = P[:, 0] - g["cx"], P[:, 1], P[:, 2] - g["cz"]
    A, B, c0 = g["A"], g["B"], g["c0"]
    U, W = x / A, z / B
    Rn = np.maximum(np.maximum(np.abs(U), np.abs(W)), (np.abs(x) + np.abs(z)) / (A + B - c0))
    nrm = R @ np.array({"up": (0, 1, 0), "down": (0, -1, 0), "east": (1, 0, 0), "west": (-1, 0, 0), "south": (0, 0, 1),
                        "north": (0, 0, -1)}[F.f], float)
    stretch = 1.0 / max(0.45, abs(nrm[1])) if F.f == "up" else 1.0
    return U, W, Rn, np.arctan2(W, U), y, stretch


def band(v, edges):
    k = np.clip(np.searchsorted(edges, v) - 1, 0, len(edges) - 2)
    lo, hi = np.asarray(edges)[k], np.asarray(edges)[k + 1]
    return k, np.minimum(v - lo, hi - v)


def shell_paint(F, m, p):
    """The scutes painted on the dome: seams one texel wide a few steps darker than the plate, soft growth rings round a paler
    centre (the tortoise), fine yellow flecks on olive-brown (the pond turtle); the skirt is one band of marginals."""
    n = len(F.ix)
    P = lambda c: np.repeat(np.asarray(c, float)[None], n, 0)
    if F.f == "down":
        return P(blend(p["belly"], p["seam"], 0.3))
    U, W, Rn, lam, y, stretch = shell_coords(F, m)
    g = m.shellgeo
    A, B = g["A"], g["B"]
    PPU = 2.0
    # distance (texels, along the dome) from each texel's centre to its scute's nearest seam
    wv = 0.24 + 0.08 * (1 - U ** 2)
    vert = np.abs(W) < wv
    kv, dv = band(U, VERT)
    kc, dc = band(U, COST)
    dR = (1 - Rn) * min(A, B)
    d = np.where(vert, np.minimum(np.minimum(dv * A, (wv - np.abs(W)) * B), dR), np.minimum(np.minimum(dc * A, (np.abs(W) - wv) * B), dR))
    d = d * PPU * stretch
    if F.b.part == "skirt":                               # the marginals: a band round the skirt, seams by angle round the shell
        step = 2 * math.pi / MARGS
        a = (lam + step / 2) % step
        dm = np.minimum(a, step - a) * (A + B) / 2 * PPU
        edge = np.minimum(y - g["y0"], g["ys"] - y) * PPU * 1.02
        d = np.minimum(dm, edge)
    col = P(p["plate"])
    if not m.pond:
        t = d
        centre = np.clip((t - 1.5) / 3.0, 0, 1)
        col = P(p["plate"]) * (1 - centre[:, None] * 0.85) + P(p["areola"]) * (centre[:, None] * 0.85)   # the paler centre
        ring = ((t >= 1.5) & (t < 2.5)) | ((t >= 3.5) & (t < 4.5) & (centre < 1))
        col[ring] = blend(col, P(p["ring"]), 0.22)[ring]
        if F.b.part == "skirt":
            col = blend(col, P(p["rim"]), 0.35)
    else:
        col = blend(col, P(p["ring"]), 0.12) * 1.0
        col[(d >= 1.5) & (d < 2.5)] = blend(col, P(p["ring"]), 0.15)[(d >= 1.5) & (d < 2.5)]
        seedf = np.full(n, 7 + sum(ord(ch) for ch in F.b.name))
        fl = (rnd(F.ix, F.iy * 3 + F.iz, seedf) > 0.945) & (d >= 1.0)
        col[fl] = blend(col, P(p["fleck"]), 0.55)[fl]
    seam = d < 0.5
    col[seam] = blend(col, P(p["seam"]), 0.42)[seam]
    return col


def edge_dist(F, a, b, na, nb):
    return np.minimum(np.minimum(a, na - 1 - a), np.minimum(b, nb - 1 - b))


def paint(F, m):
    p = PAL["pondturtle" if m.pond else "deserttortoise"]
    if m.baby and not m.pond:                         # the hatchling paler
        p = dict(p, plate=C(168, 142, 98), areola=C(208, 184, 132), ring=C(134, 110, 76), seam=C(98, 78, 54), rim=C(146, 122, 84))
    b, part = F.b, F.b.part
    n = len(F.ix)
    P = lambda c: np.repeat(np.asarray(c, float)[None], n, 0)
    seed = sum(ord(ch) for ch in b.name)
    jit = lambda col, amp=0.05: col * (1 + amp * np.where(rnd(F.ix, F.iy, F.iz, np.full(n, seed)) < 0.3, -1.0,
                                                          np.where(rnd(F.ix, F.iy, F.iz, np.full(n, seed + 1)) > 0.75, 1.0, 0.0)))[:, None]
    if part in ("shell", "skirt"):
        return jit(shell_paint(F, m, p), 0.03)
    if part == "plastron":
        col = P(p["belly"] if F.f == "down" else blend(p["seam"], p["skin"], 0.4))
        if F.f == "down":
            d = edge_dist(F, F.ix % max(2, F.nx // 3), F.iz, max(2, F.nx // 3), F.nz)
            col[d == 0] = p["seam"]
            if m.pond:
                col[rnd(F.ix // 2, F.iz // 2, np.full(n, 3)) > 0.7] = blend(p["belly"], p["seam"], 0.6)
        return jit(col, 0.04)
    if part in ("neck", "head", "snout", "jaw"):
        col = P(p["skin"])
        if m.pond:
            if F.f == "up":                               # a dark-flecked crown
                col[rnd(F.ix, F.iz, np.full(n, 11)) > 0.6] = blend(p["skin"], p["seam"], 0.6)
            if F.f in ("north", "south", "down") and part in ("neck", "jaw"):
                col[:] = p["lip"]                          # the pale throat and jaw
                if F.f != "down":
                    col[F.iy == 0] = blend(p["skin"], p["lip"], 0.4)
            if F.f in ("north", "south") and part in ("head", "snout"):
                col[F.iy >= F.ny - 1] = p["lip"]
                col[(F.iy < F.ny - 1) & (rnd(F.ix, F.iy, np.full(n, 13)) > 0.7)] = blend(p["skin"], p["seam"], 0.5)
        else:
            if F.f in ("north", "south", "up"):           # scaly: a net of darker lines
                net = ((F.ix % 2 == 0) & (F.iy % 2 == 1)) if F.f != "up" else ((F.ix + F.iz) % 3 == 0)
                col[net] = blend(p["skin"], p["outline"], 0.35)
            if F.f in ("north", "south", "down") and part in ("jaw", "neck"):
                col[:] = blend(p["skin"], p["lip"], 0.6) if part == "jaw" else col
        if part == "head" and F.f in ("north", "south"):
            r = max(0, F.ny // 2 - 1)
            col[(F.iy == r) & (F.ix == 1)] = p["eye"]
            col[(F.iy == r) & (F.ix == 2)] = blend(p["eye"], p["iris"], 0.5)
            col[(F.iy == r - 1) & (F.ix <= 2)] = blend(p["skin"], p["outline"], 0.5) if r >= 1 else col[(F.iy == r - 1) & (F.ix <= 2)]
        if part == "snout" and F.f == "west":
            col[(F.iy == 0) & ((F.iz == 0) | (F.iz == F.nz - 1))] = p["eye"]
        return jit(col, 0.05)
    if part in ("fore", "hand", "hind", "foot", "tail"):
        col = P(p["skin"])
        if not m.pond and part in ("fore", "hand"):
            # the forelegs' big overlapping scales: pale plates in a dark net
            sc = ((F.ix + (F.iy // 2) % 2) % 2 == 0) & (F.iy % 2 == 0)
            col[:] = blend(p["scale"], p["outline"], 0.45)
            col[sc | (F.f == "up")] = p["scale"]
        elif not m.pond:
            col[((F.ix + 2 * F.iy + F.iz) % 4 == 0)] = blend(p["skin"], p["outline"], 0.2)
            col[(F.f == "up")] = blend(p["skin"], p["scale"], 0.5)
        else:
            col[rnd(F.ix, F.iy, F.iz, np.full(n, 17)) > 0.75] = blend(p["skin"], p["seam"], 0.5)
            col[rnd(F.ix, F.iy, F.iz, np.full(n, 19)) > 0.9] = blend(p["skin"], C(200, 150, 70), 0.4)
        if part in ("hand", "foot") and F.f in ("west", "up") and F.ny <= 2:
            nails = (F.ix == 0) & ((F.iz % 2) == 0) if F.f == "up" else ((F.iz % 2) == 0)
            col[nails] = blend(p["outline"], p["lip"], 0.3)
        return jit(col, 0.05)
    raise KeyError(part)


# ------------------------------------------------------------------------------------------------ writing

def build_art(shp=None, tex=None):
    shp, tex = shp or SHP, tex or TEX
    for kind in KINDS:
        m = Turtle(kind)
        m.pack()
        dump(m.shape(anims(m), REF + kind, attach={"Center": tuple(float(v) for v in m.boxes[0].size / 2)}), shp / f"{kind}.json")
        tex.mkdir(parents=True, exist_ok=True)
        Image.fromarray(m.paint(lambda F: paint(F, m)).astype(np.uint8), "RGBA").save(tex / f"{kind}.png")


def set_sizes():
    for kind in KINDS:
        sp, age = kind.split("-")
        p = ENT / f"{kind}.json"
        e = json.loads(p.read_text(encoding="utf-8"))
        sizes = {f"*-{g}": size_of(sp, age, g) for g in ("male", "female")}
        assert set(e["client"]["sizeByType"]) == set(sizes)
        e["client"]["sizeByType"] = sizes
        p.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--art-to" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--art-to") + 1])
        build_art(out / "shapes", out / "textures")
        print("art written to", out)
        sys.exit(0)
    build_art()
    set_sizes()
    print("turtles (f3) done")
