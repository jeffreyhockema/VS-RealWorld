"""The equid coats, painted the way vanilla paints its hooved animals (fauna rework 2026-12-21, docs/reviews/graphics/equids-f3.md).

Round 2 painted one smooth world-space ramp over boxes made flush, so that "the colour and not the box edges carries the form";
in game that read as flat orange cardboard. Vanilla's elk and moose skins do the opposite (measured on moose-adult.png and
elk-adult.png): every face of every box is shaded as a volume, light in its middle and upper part and falling off hard toward
its lower and rear edges (to about half value), the belly and the legs far darker than the back, the slabs with a lit front
rim and a dark rear edge; over that, short one-texel fur strokes. This painter does that, per face, on top of a vertical ramp
over the whole animal, with the coat colours and marks of make_equid.COAT:

  fn = painter(kind, coat, shape, land, foal)      # for equid_paint.paint; returns RGBA (the mane's fall and the tail's end
                                                     # have ragged transparent strand ends)
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import equid_paint as EP  # noqa: E402

WHITE = (226, 222, 210)
TRUNK = ("BodyRear", "Loin", "Croup", "Barrel", "Belly", "Midbelly", "Flank", "BodyChest", "Breast", "Chest Bevel", "Breast Bevel", "Belly Bevel")
# (f3 run 6) the rolled long edges of a trunk box: its caps, its planks, its rolled front edge
ROLLS = (" Top", " Under", " Roof", " Bilge", " Point", " Front")


def root(base):
    """The trunk box a roll belongs to ("Barrel Roof" -> "Barrel"), else base."""
    for r in ROLLS:
        if base.endswith(r) and base[:-len(r)] in TRUNK:
            return base[:-len(r)]
    return base
SLAB = ("Scapula", "Hip", "Scapula Roll", "Scapula Foot", "Scapula Rear", "Hip Roll", "Hip Foot", "Hip Rear")
NECK = ("Neck", "Neck2", "Throat", "Neck Base")
HEADS = ("Skull", "Cheek", "Nose", "Snout", "Jaw")
MUZZLE = ("Nose", "Snout", "Jaw")


def _mix(a, b, t):
    t = np.asarray(t, float)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def ss(a, b, x):
    return EP.smoothstep(a, b, x)


def legset(name):
    if any(k in name for k in ("Arm", "Front")):
        return "Fore"
    if any(k in name for k in ("LegUp", "LegLow", "Hind")):
        return "Hind"
    return None


def painter(kind, coat, cd, shape, land, foal=False):
    cd = dict(cd)
    if foal and "foal" in cd:
        cd.update(cd["foal"])
    body = np.array(cd["body"], float)
    if foal:                                        # a foal's fuzzy coat: lighter, softer
        body = body * 0.9 + 22
    pts_col = np.array(cd["points"], float) if cd.get("points") is not None else None
    mane_col = np.array(cd["mane"], float)
    tail_col = np.array(cd.get("tail", cd["mane"]), float)
    if foal:
        mane_col = mane_col * 0.85 + body * 0.15 + 8
        tail_col = tail_col * 0.8 + body * 0.2 + 8
    seed0 = sum(map(ord, kind + coat)) % 997 + (500 if foal else 0)
    belly, top = land["belly"], land["top"]
    knee, hock = land["knee"], land["hock"]
    SH = np.array([8.0, 0.0])
    poll = np.array(land["head"]["poll"][:2]) + SH
    tip = np.array(land["head"]["tip"][:2]) + SH
    fax = (poll - tip) / np.linalg.norm(poll - tip)          # the face line, muzzle to poll
    hs, F = land["hs"], math.radians(land["face"])
    t0, t1 = np.array(land["throat"][0]) + SH, np.array(land["throat"][1]) + SH
    crest = [np.array(q) + SH for q in land["crest"]]
    zc = 8.0
    roofs = {e["name"][2:-5] for e in EP.walk(shape["elements"]) if e["name"].startswith("L ") and e["name"].endswith(" Roof")}
    dark_k = 1.0 if body.mean() > 70 else 0.6            # dark coats: shading as a smaller share (a black stays black, not soot)

    def line_d(P2, a, b):
        u = (b - a) / np.linalg.norm(b - a)
        return (P2[..., 0] - a[0]) * (-u[1]) + (P2[..., 1] - a[1]) * u[0]

    def neck_h(P2):
        """0 on the throat line, 1 on the crest chord"""
        dt = line_d(P2, t0, t1) * np.sign(line_d(crest[0][None], t0, t1)[0])
        dc = line_d(P2, crest[0], crest[-1]) * np.sign(line_d(t0[None], crest[0], crest[-1])[0])
        return np.clip(dt / np.maximum(dt + dc, 0.5), 0, 1)

    def fn(ctx):
        P, L, n, name, e = ctx["P"], ctx["L"], ctx["n"], ctx["name"], ctx["el"]
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        h, w = P.shape[:2]
        x1, y1, x2, y2 = ctx["rect"]
        size = np.array([e["to"][i] - e["from"][i] for i in range(3)], float)
        side = "L" if name.startswith("L ") else ("R" if name.startswith("R ") else None)
        base = name[2:] if side else name
        ls = legset(name)
        rbase = root(base)
        roll = base.endswith((" Roof", " Bilge")) and rbase != base
        roofed = rbase in roofs
        # in-face distances to the box's edges, in voxels (box frame: x fore (low) to aft, y up, z across)
        dbot, dtop = L[..., 1] * size[1], (1 - L[..., 1]) * size[1]
        dfr, dbk = L[..., 0] * size[0], (1 - L[..., 0]) * size[0]
        sidef = abs(n[2]) > 0.6
        upf, downf = n[1] > 0.6, n[1] < -0.6
        alpha = np.ones((h, w))
        # strands: 1-texel columns, 2-3 texels long, with a coarser 2x2 blotch under them (the wolf's and the elk's fur)
        grain = EP.stepped_grain((h, w), seed0 + 13 * x1 + 7 * y1, amp=0.075 if not foal else (0.07 if ls else 0.06), strand=2, spread=5.0)
        q = np.floor(P * 1.0).astype(int)
        blot = 1 + 0.05 * (EP.hash01(q[..., 0] + seed0, q[..., 1], q[..., 2]) - 0.5) * 2
        # ---------------------------------------------------------------- hair
        if base.startswith(("Mane", "Tail")) and not (kind == "burro" and base in ("Tail", "Tail2")):
            col = tail_col if base.startswith("Tail") else mane_col
            if kind == "burro" and base == "Tail3":           # the switch: the cord darkening into the tuft
                col = _mix(tail_col * 0.92, np.array(cd.get("tuft", cd["mane"]), float), ss(0.8, 0.3, L[..., 1]))
            if base.startswith("Mane"):
                sid = np.floor(L[..., 0] * size[0] * 2).astype(int)        # strands along the crest
            else:
                sid = np.floor(L[..., 2 if sidef else 0] * size[2 if sidef else 0] * 2).astype(int) * 7 + np.floor(L[..., 0] * size[0] * 2).astype(int)
            v = 0.84 + 0.30 * EP.hash01(sid + seed0, np.full_like(sid, len(name)), np.full_like(sid, 3))
            fine = EP.hash01(np.arange(w)[None, :].repeat(h, 0) + x1, np.arange(h)[:, None].repeat(w, 1) + y1, np.full((h, w), seed0))
            v = v + 0.10 * (fine - 0.5)
            if base.startswith("Mane") and "Fall" not in base:
                v = v * (0.80 + 0.30 * L[..., 1])                         # the crest's roots darker, its top lit
                if upf and col.mean() > 150:
                    v = v * 0.9
            if "Fall" in base:
                # the fall down the off side: strands of different lengths, ragged ends cut out, darker toward the roots' shadow
                strand = np.floor(L[..., 0] * size[0] * 2).astype(int)
                ln = 0.45 + 0.55 * EP.hash01(strand + seed0, np.full_like(strand, 11), np.full_like(strand, 5))
                alpha = (1 - L[..., 1] < ln).astype(float)
                v = v * (0.78 + 0.28 * (1 - L[..., 1]))
            if base.startswith("Tail"):
                # (f3 run 5: "thin sticks with a pale tip pixel"): the hank darkens toward its end, never lighter there
                if base == "Tail":
                    v = v * 0.88
                elif base == "Tail2":
                    v = v * (0.84 + 0.10 * L[..., 1])
                else:
                    v = v * (0.66 + 0.20 * L[..., 1])
                if base == "Tail3":                                   # the hair's end ragged, strand by strand
                    sidx = np.floor((L[..., 0] * size[0] + (L[..., 2] * size[2] if not sidef else 0)) * 2).astype(int)
                    cut = 0.36 * EP.hash01(sidx + seed0, np.full_like(sidx, 21), np.full_like(sidx, 2))
                    alpha = (L[..., 1] > cut).astype(float) if not downf else (EP.hash01(sidx + seed0, np.full_like(sidx, 4), np.full_like(sidx, 9)) > 0.4).astype(float)
            if downf:
                v = v * (0.62 if base == "Tail3" else 0.75)
            if kind == "burro" and base.startswith("Mane"):
                # (f3 run 5: "still a dark plank"): the short upright brush pale at the roots (the coat a step lighter), dark at
                # the tufts' tips; the base strip mostly pale, each tuft dark from a little above its foot
                pale_ = np.minimum(body * 1.12 + 6, 255)
                col = _mix(pale_, col, ss(0.15, 0.9, L[..., 1]) if "Tuft" not in base else ss(-0.3, 0.55, L[..., 1]))
            col = np.broadcast_to(col, (h, w, 3)) if np.asarray(col).ndim == 1 else col
            if foal:
                v = 0.9 + (v - 0.9) * 0.7
            out = np.clip(col * v[..., None] + (v - 0.9)[..., None] * np.maximum(60 - col, 0), 0, 255)
            return np.dstack([out, 1 + alpha * 254])          # 1: a cut strand end (made 0 after equid_paint.bleed)
        # ---------------------------------------------------------------- hooves
        if "Hoof" in name:
            hc = np.array(cd["hoof"], float)
            if (side or "") + " " + ("Fore" if "Front" in name else "Hind") in cd.get("socks", []):
                hc = np.array((150, 132, 112), float)
            k = 0.70 + 0.40 * L[..., 1] ** 0.7                     # the wall lit toward the coronet, dark at the ground
            if n[0] > 0.6 or downf:
                k = k * 0.75
            if upf:
                k = k * 0.8
            # vertical growth lines on the wall
            k = k * (1 + 0.06 * (EP.hash01(np.floor(L[..., 2 if not sidef else 0] * 6).astype(int) + seed0, np.zeros((h, w), int) + 3) - 0.5))
            return np.clip(hc * k[..., None], 0, 255)
        # ---------------------------------------------------------------- eyes
        if "Eye" in name:
            out = np.broadcast_to(np.array((22, 16, 13), float), (h, w, 3)).copy()
            if sidef and h > 1 and w > 1 and not foal:
                out[0, :] = (14, 10, 8)                               # the lid
                out[-1, -1] = (64, 46, 34)                            # a warm glint low in the iris
            return out
        # ---------------------------------------------------------------- coat
        col = np.broadcast_to(body, (h, w, 3)).copy()
        k = np.ones((h, w))
        hh = np.clip((y - belly) / max(1e-6, top - belly), -0.4, 1.3)
        P2 = P[..., :2]
        trunk = rbase in TRUNK
        slab = base in SLAB
        neck = base in NECK
        head = base in HEADS or "Ear" in name
        # -- the whole animal: light on the back, dark under (vanilla: the moose's belly near black, its back pale)
        if trunk or slab:
            k *= 0.58 + 0.76 * np.clip(hh, 0, 1) ** 1.3
        elif neck:
            nh = neck_h(P2)
            k *= 0.72 + 0.50 * nh ** 1.0
            # the neck base darker where it meets the chest and the shoulder
            k *= 1 - 0.10 * ss(2.5, -0.5, line_d(P2, crest[0] + np.array([-1.0, -2.0]), crest[0] + np.array([-6.0, -9.0])))
        elif ls:
            j = knee if ls == "Fore" else hock
            k *= 0.66 + 0.18 * ss(j - 4.0, belly + 1.0, y)          # legs: a step under the belly and darkening down
        # -- each face shaded as a volume (vanilla's per-box falloff)
        if slab and base.endswith((" Roll", " Foot", " Rear")):
            k *= 1 - 0.32 * np.exp(-np.maximum(y - (belly - 1.0), 0.0) / 1.8)   # a plate's rolled edge: the trunk's value
        elif roll and abs(n[0]) < 0.5:
            # (f3 run 6) a rolled edge: between the side and the back (lit, lighter toward the back) or the side and the belly
            if base.endswith(" Roof") and rbase in ("Belly", "Midbelly", "Flank"):
                k *= 0.96                                         # the spring of rib: the side's own value
            elif base.endswith(" Roof"):
                k *= 0.90 + 0.10 * L[..., 1]
            else:
                k *= 0.64 + 0.14 * L[..., 1]
        elif base.endswith(" Bevel") and abs(n[1]) < 0.5:
            k *= 0.93 - 0.14 * np.exp(-dbot / 1.2)                  # a rolled front corner: between the front and the side
        elif base.endswith(" Point") and rbase != base and abs(n[2]) < 0.5:
            k *= 0.70 + 0.12 * L[..., 1]
        elif sidef:
            if trunk:
                # vanilla's pillow: light in the middle of the face, falling off hard to the belly and toward every edge
                k *= 1 - 0.32 * np.exp(-dbot / 1.8) - (0.16 if base not in ("Belly", "Midbelly", "Flank") and not roofed else 0.0) * np.exp(-dtop / 0.9) - 0.16 * np.exp(-dbk / 1.2) - 0.12 * np.exp(-dfr / 1.2)
                k *= 1 + 0.08 * np.exp(-((L[..., 0] - 0.5) ** 2 / 0.09 + (L[..., 1] - 0.62) ** 2 / 0.05))
            elif slab:
                # (f3 run 7: "edges catch light as long pale diagonal lines"): the trunk's own value at that height, no rim and
                # no edge shadow: the trunk side's fall-off toward the belly, measured from the belly line, not the plate's edges
                k *= 1 - 0.32 * np.exp(-np.maximum(y - (belly - 1.0), 0.0) / 1.8)
            elif neck:
                k *= 1 - 0.30 * np.exp(-dbot / 1.5) - 0.10 * np.exp(-dbk / 1.0) - 0.08 * np.exp(-dfr / 1.0)
            elif ls:
                # (f3 run 8: "stacked segments with notches"): no shadow band at each box's top; the leg one continuous value,
                # darkening down (above), the back edge a little darker
                k *= 1 - 0.10 * np.exp(-dbk / 0.5) + 0.05 * np.exp(-dfr / 0.4)
            elif head:
                k *= 1 - 0.24 * np.exp(-dbot / 1.0) - 0.16 * np.exp(-dbk / 1.0) - 0.06 * np.exp(-dfr / 0.8)
        elif upf:
            if trunk or neck:
                # the back: lit along its middle, falling off to the edges (the round back), no bright ledge
                k *= 1.02 - 0.16 * ss(0.25, 0.5, np.abs(L[..., 2] - 0.5))
                if base in ("BodyRear", "Barrel", "BodyChest", "Belly", "Midbelly", "Flank", "Breast"):
                    k *= 0.86                                         # ledges beside a cap: read at the side's value
            elif slab:
                k *= 0.92                                             # the thin top edge at the side's value
            elif ls:
                k *= 0.70
            elif head:
                k *= 1.0
        elif downf:
            k *= 0.62 if (trunk or slab or neck) else 0.72
        else:                                                         # front (west) and back (east) faces
            fr = n[0] < -0.6
            if trunk:
                k *= (0.92 if fr else 0.84) - 0.14 * np.exp(-dbot / 1.2)
                k *= 1 - 0.18 * ss(0.3, 0.5, np.abs(L[..., 2] - 0.5))   # darker to the sides (the round chest, the round rump)
            elif slab:
                k *= 0.92 if fr else 0.84
            elif neck:
                k *= 0.95 if fr else 0.82
            elif ls:
                k *= 0.95 if fr else 0.78
            elif head:
                k *= 0.95 if fr else 0.84
        # the inner faces of the legs and slabs are shaded by the body
        if (ls or slab) and sidef:
            inward = -n[2] * np.sign(z - zc + 1e-6)
            k *= np.where(inward > 0.5, 0.72, 1.0)
        # ---- head: a lit forehead and face line, a round jowl darker at its back and under edge
        if head and not "Ear" in name:
            k *= cd.get("head_k", 1.0)
            if base == "Cheek" and sidef:
                d = np.sqrt((L[..., 0] - 0.45) ** 2 + (L[..., 1] - 0.55) ** 2)
                k *= 1.06 - 0.24 * ss(0.25, 0.62, d)
            if base == "Skull" and sidef:
                # the brow: a lit ridge over the eye, the hollow above it a little darker
                k *= 1 + 0.07 * np.exp(-((L[..., 0] - 0.62) ** 2 / 0.01 + (L[..., 1] - 0.66) ** 2 / 0.006))
        # ---- muzzle: soft dark skin, darkest at the nostrils and the lips
        if base in HEADS:
            dax = ((P2 - tip) * fax).sum(-1) / hs * 0.88
            if kind == "horse":
                m = ss(4.4, 0.9, dax) * 0.9
                col = _mix(col, cd["muzzle"], m)
            else:                                                     # the burro's mealy pale muzzle, a dark nose tip
                m = ss(5.8, 3.6, dax) * 0.96
                col = _mix(col, cd["muzzle"], m)
                k = k * (1 + (1 / np.maximum(k, 0.3) - 1) * m * 0.75)   # the pale muzzle keeps its light under the shading
                col = _mix(col, (44, 37, 34), ss(1.4, 0.2, dax) * 0.75)
            k *= 1 - 0.14 * ss(2.2, 0.2, dax)
            # nostrils: two dark slots on the muzzle's front corners
            if base == "Snout" and (n[0] < -0.5 or sidef):
                nz = np.abs(z - zc) / (size[2] / 2)
                nos = (L[..., 1] > 0.45) & (L[..., 1] < 0.85) & (nz > 0.35) & (nz < 0.95) & ((n[0] < -0.5) | (L[..., 0] < 0.22))
                k = np.where(nos, k * 0.45, k)
            if base == "Jaw" and sidef:
                k *= 1 - 0.18 * np.exp(-dtop / 0.6)                  # the mouth line
        # ---- ears: dark rims and tips, the inner face darker (burro: cream inside a dark rim)
        if "Ear" in name:
            tipk = ss(0.5, 1.0, L[..., 1])
            dark = cd.get("ear_tip", pts_col if pts_col is not None else body * 0.55)
            col = _mix(col, dark, tipk * 0.85)
            k *= 1.0 - 0.12 * np.exp(-dbot / 0.6)
            if n[0] < -0.3:
                if cd.get("ear_in") is not None:
                    rim = np.maximum(ss(0.3, 0.12, L[..., 2]), ss(0.7, 0.88, L[..., 2]))
                    col = _mix(col, cd["ear_in"], (1 - rim) * (1 - tipk) * 0.9)
                    col = _mix(col, cd["ear_tip"], rim * 0.75)
                else:
                    k *= 0.72
        # ---- the forelock: strands from the poll down the forehead
        if base == "Skull" and (upf or n[0] > 0.3 or (not sidef and not downf)):
            a = ((poll - P2) * fax).sum(-1)
            strand = np.floor((z - zc) * 2).astype(int)
            fl_len = (3.6 if kind == "horse" else 2.2) * hs * (0.8 if foal else 1.0)
            end = fl_len * (0.75 + 0.35 * EP.hash01(strand + seed0, np.full_like(strand, 17), np.full_like(strand, 2)))
            half = 0.95 * hs * (1 - 0.35 * np.clip(a / fl_len, 0, 1))
            on = (a < end) & (a > -1.4) & (np.abs(z - zc) < half)
            hv = 0.86 + 0.22 * EP.hash01(strand + seed0, np.full_like(strand, 23), np.full_like(strand, 4))
            col = np.where(on[..., None], mane_col * hv[..., None] / np.maximum(k[..., None], 0.3), col)
        # ---- points: lower legs in the dark colour, fading up over several texels
        if ls and pts_col is not None:
            j = knee if ls == "Fore" else hock
            t = ss(j + 1.2 + 3.0 * cd.get("up", 1.0), j - 0.4, y)
            if foal:
                t = t * 0.55
            col = _mix(col, pts_col, t)
        elif ls and kind == "horse":
            j = knee if ls == "Fore" else hock
            k *= 1 - 0.12 * ss(j + 3.0, j - 1.0, y)
        if ls and kind == "burro":
            j = knee if ls == "Fore" else hock
            k *= 1 - 0.22 * ss(j + 1.5, j - 2.5, y)
        # ---- dorsal stripe, the burro's shoulder cross, leg barring
        if cd.get("stripe") is not None and (rbase in ("BodyRear", "Loin", "Croup", "Barrel", "BodyChest") or base == "Tail") and upf:
            t = ss(0.75, 0.35, np.abs(z - zc)) * (0.95 if not foal else 0.6)
            col = _mix(col, cd["stripe"], t)
        if cd.get("cross") and rbase in ("BodyChest", "Barrel", "Scapula") and (sidef or upf):
            wx = land["withers"][0] + 8.0 + 0.6
            t = ss(0.75, 0.4, np.abs(x - wx - (top - y) * 0.12)) * ss(0.45, 0.8, hh) * (0.9 if not foal else 0.55)
            col = _mix(col, cd["stripe"], t)
        if cd.get("barring") and ls:
            bar = (np.floor(y * 2.0) % 3 == 0) & (y < (knee if ls == "Fore" else hock) + 1)
            k *= np.where(bar, 1 - cd["barring"] * 1.3, 1.0)
        # ---- dapples (world-space cells: light centres, a darker net between)
        if cd.get("dapple") and (trunk or slab or neck or (ls and np.mean(y) > knee)):
            cs = 2.2
            g = P / cs
            gi = np.floor(g).astype(int)
            dmin = np.full((h, w), 9.0)
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    for oz in (-1, 0, 1):
                        cx, cy, cz = gi[..., 0] + ox, gi[..., 1] + oy, gi[..., 2] + oz
                        jx = EP.hash01(cx, cy, cz); jy = EP.hash01(cy + 7, cz, cx); jz = EP.hash01(cz + 3, cx, cy)
                        d = np.sqrt((g[..., 0] - cx - jx) ** 2 + (g[..., 1] - cy - jy) ** 2 + (g[..., 2] - cz - jz) ** 2)
                        dmin = np.minimum(dmin, d)
            fade = ss(0.0, 0.45, hh) if not neck else 0.8
            k *= 1 + (0.10 * ss(0.42, 0.16, dmin) - 0.10 * ss(0.40, 0.64, dmin)) * fade
        # ---- the burro's pale parts: belly, inner legs, eye ring
        if cd.get("pale") is not None:
            pale = np.array(cd["pale"], float)
            if trunk or slab:
                t = ss(0.34, 0.06, hh)
                if downf:
                    t = np.ones_like(t)
                qq = np.floor(P * 2).astype(int)
                t = np.clip(t + (EP.hash01(qq[..., 0] + 11, qq[..., 1], qq[..., 2]) - 0.5) * 0.5 * (4 * t * (1 - t)), 0, 1)
                col = _mix(col, pale, t)
                k = k * (1 + (1 / np.maximum(k, 0.3) - 1) * t * 0.8)
            if ls:
                inward = -n[2] * np.sign(z - zc + 1e-6)
                t = np.where(inward > 0.5, 0.8, 0.0) + np.where((inward <= 0.5) & (n[0] < -0.5) & (y > (knee if ls == "Fore" else hock)), 0.35, 0.0)
                col = _mix(col, pale, t)
                k = k * (1 + (1 / np.maximum(k, 0.3) - 1) * t * 0.6)
            if base in ("Skull", "Cheek") and sidef:                  # the pale eye ring
                ey = [e2 for e2 in (land.get("eyes") or [])]
                for ec in ey:
                    d = np.sqrt((x - ec[0]) ** 2 + (y - ec[1]) ** 2)
                    t = ss(1.3, 0.8, d) * 0.7
                    col = _mix(col, pale, t)
                    k = k * (1 + (1 / np.maximum(k, 0.3) - 1) * t * 0.7)
        # ---- white face marks and socks
        face = cd.get("face")
        if face and base in ("Skull", "Nose", "Snout"):
            fwd = n[1] * math.cos(F) - n[0] * math.sin(F)        # the face's front: up and forward at the face angle
            on = (fwd > 0.5) | ((-n[0] > 0.5) & (base != "Skull"))
            if face == "star" and base == "Skull":
                a = ((poll - P2) * fax).sum(-1)
                d = np.sqrt(((a - 3.6 * hs) / 1.0) ** 2 + ((z - zc) / 0.75) ** 2)
                t = ss(1.0, 0.7, d) * on
                col = _mix(col, WHITE, t); k = np.where(t > 0.5, 1.0, k)
            if face == "blaze":
                t = ss(0.8, 0.5, np.abs(z - zc)) * on
                if base == "Skull":
                    t = t * ss(2.6 * hs, 3.6 * hs, ((poll - P2) * fax).sum(-1))
                col = _mix(col, WHITE, t); k = np.where(t > 0.5, 1.0, k)
        if ls and side and (side + " " + ls) in cd.get("socks", []):
            j = knee if ls == "Fore" else hock
            t = ss(j - 2.6, j - 3.6, y)
            col = _mix(col, WHITE, t); k = np.where(t > 0.5, np.maximum(k, 0.92), k)
        if foal:                                    # a foal's fuzz: paler belly, inner legs and muzzle; softer shading
            k = 1 + (k - 1) * 0.85
            light = np.minimum(255, body * 1.16 + 30)
            if trunk or slab or neck:
                col = _mix(col, light, (ss(0.6, 0.15, hh) * 0.7 + (0.2 if downf else 0)) if not neck else 0.0)
            if ls:
                inward = -n[2] * np.sign(z - zc + 1e-6)
                col = _mix(col, light, np.where(inward > 0.5, 0.4, 0.1))
        # dark coats: shading as a smaller share
        k = 1 + (k - 1) * dark_k
        out = col * k[..., None]
        # the grain added in proportion to a floor, so a dark coat still gets visible texel steps
        out = out + ((grain * blot) - 1)[..., None] * np.maximum(out, 92 if foal else 74)
        return np.clip(out, 0, 255)
    return fn
