"""Pronghorn shapes and skins: buck, doe and fawn (realworldassets:entity/animal/pronghorn/{adult-male,adult-female,baby}).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pronghorn.py            # shapes + skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pronghorn.py --preview  # also offline renders (scratch: --out DIR)

Shapes: make_pronghorn_shape.py (vanilla's Thomson's gazelle rig, re-proportioned). Skins are painted on the shape in 3D, the
way equid_paint.py does it (copied and adapted here, per the fauna push's ownership rules): a fresh uv atlas at the gazelle's
density (2 texels a voxel, no face rotation, so the game's 90/270 uv turn cannot bite), and every texel coloured from where it
sits on the animal (rest-pose world position, its place inside its box, the face normal), so the flank patch, the throat
bands, the rump patch and the countershading run on across box edges.

Markings (reference/photos/graphics/pronghorn/photos/): tan (cinnamon) back, upper sides, neck and outer legs; white belly
rising into a white flank patch behind the shoulder; a tan band down the thigh; the white rump patch round the tail; two
white bands across the throat, the upper one running up into white cheeks; a short dark mane; large dark eyes high on the head;
black hooves. Buck: black face mask down the bridge of the nose, a black cheek patch under the ear, black horns. Doe: tan face,
no cheek patch, horn nubs. Fawn: grey-buff, a paler belly and a faint rump patch.
Palette pulled toward vanilla's gazelle and deer (stylecheck entity bands).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import entityrender as er  # noqa: E402
import make_pinniped as mp  # noqa: E402  (FACE_DEF: the game's cube tessellation)
import make_pronghorn_shape as ps  # noqa: E402

REPO = HERE.parents[2]
ASSETS = REPO / "realworldassets" / "assets" / "realworldassets"
SHAPES = ASSETS / "shapes" / "entity" / "animal" / "pronghorn"
TEX = ASSETS / "textures" / "entity" / "animal" / "pronghorn"
PPU = 2   # texels per voxel: the gazelle's density (128 px over 64 units)
QSTEP = 2 # the palette step per channel


# ------------------------------------------------------------------------------------------- 3D painter (after equid_paint)

def enabled(fc):
    return fc.get("enabled") is not False and fc.get("texture") not in (None, "#null")


def face_dims(e, f):
    s = [e["to"][i] - e["from"][i] for i in range(3)]
    return {"north": (s[0], s[1]), "south": (s[0], s[1]), "east": (s[2], s[1]), "west": (s[2], s[1]),
            "up": (s[0], s[2]), "down": (s[0], s[2])}[f]


def relayout(shape, ppu=PPU, gap=2, texname="skin"):
    """Packs every enabled face into a fresh atlas (shelf packing, tallest first). Returns (pw, ph) in pixels."""
    items = []
    for e in ps.walk(shape["elements"]):
        for f, fc in (e.get("faces") or {}).items():
            if not enabled(fc):
                continue
            du, dv = face_dims(e, f)
            w, h = max(1, int(abs(du) * ppu + 0.3)), max(1, int(abs(dv) * ppu + 0.3))
            items.append((h, w, e["name"], f, fc))
    area = sum((w + gap) * (h + gap) for h, w, *_ in items)
    width = 16 * int(np.ceil(np.sqrt(area * 1.15) / 16))
    items.sort(key=lambda t: (-t[0], -t[1], t[2], t[3]))
    x = y = gap            # 2 px clear of the texture's border all round: the game's entity atlas bled a green texel into
                           # the fawn's thigh at a face 1 px from the edge (run 54955)
    row = 0
    for h, w, name, f, fc in items:
        if x + w + gap > width:
            x = gap; y += row + gap; row = 0
        fc["uv"] = [x / ppu, y / ppu, (x + w) / ppu, (y + h) / ppu]
        fc.pop("rotation", None)
        x += w + gap; row = max(row, h)
    height = 16 * int(np.ceil((y + row + gap) / 16))
    tw, th = width // ppu, height // ppu
    shape["textureWidth"], shape["textureHeight"] = int(tw), int(th)   # integers: "96.0" does not load (equids run 44875)
    shape["textureSizes"] = {texname: [int(tw), int(th)]}
    return width, height


def paint(shape, size, fn, ppu=PPU):
    pw, ph = size
    img = np.zeros((ph, pw, 4))
    els = {e["name"]: e for e in ps.walk(shape["elements"])}
    for f, pts, n, uv, name, rot, plane in er.quads2(shape, None):
        e = els[name]
        u1, v1, u2, v2 = uv
        x1, x2 = int(round(min(u1, u2) * ppu)), int(round(max(u1, u2) * ppu))
        y1, y2 = int(round(min(v1, v2) * ppu)), int(round(max(v1, v2) * ppu))
        if x2 <= x1 or y2 <= y1:
            continue
        xs = ((np.arange(x1, x2) + 0.5) / ppu - u1) / (u2 - u1)
        ys = ((np.arange(y1, y2) + 0.5) / ppu - v1) / (v2 - v1)
        XS, YS = np.meshgrid(xs, ys)
        s_, t_ = XS, 1 - YS
        P0, P1, P2, P3 = [np.array(p, float) for p in pts]
        P = P0 + s_[..., None] * (P1 - P0) + t_[..., None] * (P3 - P0)
        c = [np.array(q, float) for q in mp.FACE_DEF[f]]
        L = c[0] + s_[..., None] * (c[1] - c[0]) + t_[..., None] * (c[3] - c[0])
        ij = np.stack(np.meshgrid(np.arange(x1, x2), np.arange(y1, y2)), -1)
        ctx = dict(P=P, L=L, n=np.array(n, float), el=e, face=f, name=name, ij=ij)
        img[y1:y2, x1:x2, :3] = fn(ctx)
        img[y1:y2, x1:x2, 3] = 255
    return img


def bleed(img, passes=2):
    a = img.copy()
    for _ in range(passes):
        op = a[..., 3] > 0
        acc = np.zeros(a.shape[:2] + (3,)); cnt = np.zeros(a.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(a, dy, 0), dx, 1)
            so = np.roll(np.roll(op, dy, 0), dx, 1)
            acc += sh[..., :3] * so[..., None]; cnt += so
        fill = (~op) & (cnt > 0)
        # the gutter texels take the neighbours' colour with the coat's own texel play (copied flat they made flat runs)
        jy, jx = np.nonzero(fill)
        a[fill, :3] = acc[fill] / cnt[fill][:, None] * (1 + 0.05 * (hash01(jx, jy, 23) - 0.5))[:, None]
        a[fill, 3] = 255
    return a


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def hash01(*ints):
    h = np.zeros(np.broadcast(*ints).shape, dtype=np.uint64)
    for i, v in enumerate(ints):
        h = h ^ (np.asarray(v).astype(np.int64).astype(np.uint64) * np.uint64([0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D][i % 3]))
        h = (h ^ (h >> np.uint64(13))) * np.uint64(0x5BD1E995)
        h = h & np.uint64(0xFFFFFFFF)
    return (h % np.uint64(10007)).astype(float) / 10007.0


def vnoise(P, cell, seed=0):
    """Smooth value noise in 3D (world voxels), 0..1."""
    q = P / cell
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * hash01(i[..., 0] + dx + seed * 7919, i[..., 1] + dy, i[..., 2] + dz)
    return out


# ------------------------------------------------------------------------------------------------------------ the coats

C = lambda *v: np.array(v, float)  # noqa: E731
COATS = {
    # tan: back and sides at mid height; white: belly, patches (a warm cream, vanilla's gazelle white is (237,219,204)); dark:
    # mask, cheek patch, hooves; mane: the nape's short mane. Round 2: tan less saturated (r1's (192,128,74) read orange beside
    # the gazelle in game), browner cinnamon after the photos
    "male": dict(tan=C(188, 132, 84), tan_hi=C(200, 148, 98), white=C(234, 220, 200), dark=C(44, 36, 31), mane=C(92, 66, 46),
                 leg=C(194, 140, 92), pastern=C(146, 106, 74), horn=C(40, 34, 31), mask=True, pat=1.0),
    "female": dict(tan=C(192, 138, 90), tan_hi=C(204, 152, 102), white=C(234, 220, 200), dark=C(48, 39, 33), mane=C(108, 78, 56),
                   leg=C(198, 144, 96), pastern=C(150, 110, 78), horn=C(52, 44, 38), mask=False, pat=1.0),
    # the fawn: a warm buff-tan, the adult pattern faded (pat); r2's (202,170,132) read grey-brown in game (runs 37752, 6654:
    # its body renders at about 0.48 of the texture's value against the doe's 0.64), so lifted well past the offline look;
    # round 6 (coordinator on run 22835: "a uniform grey-tan box"): the ground warmer (r5's (224,186,136) read grey), the
    # pale parts a cream that stands off it, the pattern at 0.8 (r5 0.38)
    "baby": dict(tan=C(214, 164, 110), tan_hi=C(224, 178, 124), white=C(238, 226, 204), dark=C(56, 46, 40), mane=C(168, 124, 84),
                 leg=C(214, 168, 118), pastern=C(160, 126, 94), horn=C(60, 50, 44), mask=False, pat=0.8),
}


def landmarks(shape):
    """World boxes (rest pose) of the trunk: x0 chest front, x1 rump end, yb belly, yt back, zc the midline."""
    B = {}
    for f, pts, n, uv, name, rot, plane in er.quads2(shape, None):
        B.setdefault(name, []).extend(pts)
    t = np.array(B["Body"] + B["abdomen"] + B.get("back cap", []) + B.get("rump cap", []) + B.get("chest front", []))
    hd = np.array(B["head"])
    return dict(x0=t[:, 0].min(), x1=t[:, 0].max(), yb=np.percentile(t[:, 1], 2), yt=t[:, 1].max(), zc=t[:, 2].mean(),
                hw=(t[:, 2].max() - t[:, 2].min()) / 2, head=hd)


def edge(d, ij, P=None):
    """A marking's border: crisp and graphic, as the pronghorn's are. d: signed distance in voxels (> 0 inside); a texel is
    0.5 voxel, so the texels within a quarter voxel of the line take one mid value and every other texel is clean tan or
    clean white. Round 5 (coordinator on run 50763): r4's ragged dither read as noise and mange; r2's checker as a zipper."""
    return np.where(d > 0.25, 1.0, np.where(d < -0.25, 0.0, 0.5))


HEADFAM = ("head", "crown", "L eye bulge", "R eye bulge")
LEDGE_K = 0.74   # an up-facing step beside a side (a cap's ledge, a slab's top): the side's colour times this, since the game
                 # lights a top about 1.35x the sunlit side (FAUNA-2026-12-14.md, checklist 10)


def coat_fn(kind, LM):
    k = COATS[kind]
    TAN, WHITE, DARK, MANE = k["tan"], k["white"], k["dark"], k["mane"]
    male, baby, pat = k["mask"], kind == "baby", k["pat"]
    HT = LM["yt"] - LM["yb"]
    LT = LM["x1"] - LM["x0"]

    def mix(a, b, w):
        w = np.asarray(w, float)[..., None]
        return a * (1 - w) + b * w

    def flank_d(P, u):
        """Distance under the flank line: the white belly rises behind the elbow in a smooth curve to about half way up the
        barrel, runs back with a gentle wave and drops again in front of the thigh."""
        top = 0.12 + 0.40 * smoothstep(0.13, 0.30, u) * (1 - smoothstep(0.60, 0.76, u)) + 0.022 * np.sin(u * np.pi * 3.2)
        return LM["yb"] + top * HT - P[..., 1]

    def rump_d(P):
        """Distance inside the rump disc: a round white patch on the haunch round the tail."""
        cx, cy = LM["x1"] - 0.2, LM["yb"] + 0.6 * HT
        rx, ry = 0.205 * LT, 0.46 * HT
        r = np.sqrt(((P[..., 0] - cx) / rx) ** 2 + ((P[..., 1] - cy) / ry) ** 2)
        return (1 - r) * min(rx, ry)

    def fn(ctx):
        P, L, n, name, face = ctx["P"], ctx["L"], ctx["n"], ctx["name"], ctx["face"]
        h, w = P.shape[:2]
        ij = ctx["ij"]
        edg = lambda d, _ij: edge(d, _ij, P)  # noqa: E731  (the ragged line runs in world space, across box edges)
        dims = [ctx["el"]["to"][i] - ctx["el"]["from"][i] for i in range(3)]
        u = (P[..., 0] - LM["x0"]) / LT
        v = (P[..., 1] - LM["yb"]) / HT
        side = (P[..., 2] - LM["zc"])
        col = np.broadcast_to(TAN, (h, w, 3)).copy()
        shade = np.ones((h, w))
        white = np.zeros((h, w))
        dorsal = np.zeros((h, w))
        lname = name.lower()

        if name in ("Body", "abdomen", "back cap", "rump cap", "chest front", "chest cap") or "rump flare" in name:
            # countershade: the back a touch darker, the lower sides warmer before the white
            col = mix(TAN * 0.93, k["tan_hi"], smoothstep(0.15, 0.85, v) * (1 - smoothstep(0.85, 1.0, v)) * 0.6)
            shade *= 0.88 + 0.12 * smoothstep(0.05, 0.7, v)
            if abs(n[2]) > 0.6 and not baby:
                # the shoulder painted on the chest's side (round 6: the slab is inside the chest now): a little lighter over
                # the shoulder blade, its back edge one texel darker, from the withers down and forward to the elbow
                sd = ((0.16 + 0.08 * np.clip((v - 0.3) / 0.7, 0, 1)) - u) * LT
                col = np.where(((sd > 0) & (v > 0.28))[..., None], mix(col, k["tan_hi"], 0.3), col)
                shade *= np.where((sd <= 0) & (sd > -0.5) & (v > 0.32), 0.94, 1.0)
            if abs(n[2]) > 0.6 or abs(n[0]) > 0.6:
                white = np.maximum(edg(flank_d(P, u), ij), edg(rump_d(P), ij))
            if n[1] < -0.6:                                     # the belly
                white[:] = 1.0
            if n[0] > 0.6 and name not in ("Body", "back cap", "chest front", "chest cap"):  # the rump's back face: white, a tan line down to the tail
                stripe = edg(0.55 - np.abs(side), ij) * edg((v - 0.8) * HT, ij)
                white = 1 - stripe
            if n[1] > 0.6 and name in ("Body", "abdomen"):      # the ledge beside the cap: the side's colour, LEDGE_K
                shade *= LEDGE_K / 0.93
            if n[1] > 0.6:                                      # the back: tan, a darker line along the spine
                # (fauna checklist 7: one texel wide, 18 % darker, fading out at the withers and the rump; r2's 3-4 texel
                # band read as a strap)
                dorsal = (np.abs(side - 0.25) < 0.25) * smoothstep(0.08, 0.2, u) * (1 - smoothstep(0.85, 0.97, u)) * 1.8
                shade *= 0.93
            if n[0] < -0.6 and name in ("Body", "chest front", "chest cap"):  # the chest front: white below the neck
                # a rounded white shield, the tan wrapping down from the shoulders at the sides (round 4: r2's full-width
                # white read as a flat slab head-on)
                white = np.maximum(white, edg((0.4 - v) * HT - 4.5 * (side / LM["hw"]) ** 2, ij))
            if "rump flare" in name:
                white[:] = 1.0
            white = white * (pat if not ("rump flare" in name) else 1.0)
            if baby and n[1] < -0.6:
                white[:] = 0.95                                 # the fawn's belly pale tan (its "white" is a pale tan)
            if baby:
                shade *= 0.93 + 0.07 * smoothstep(0.1, 0.8, v)  # the back a little darker: not one value
        elif name in ("neck", "neck2"):
            Ly = L[..., 1]
            # sa: 0 at the shoulder .. 1 under the jaw; per sa unit `sv` voxels. q: 1 at the throat, 0 at the nape. The fawn's
            # neck is one box lying along its x, x 0 at the head, y toward the nape (round 6: r1-r5 read its y as the neck's
            # length, so its throat bands ran lengthwise, hidden)
            if baby:
                sa, sv = 1 - L[..., 0], dims[0]
                q, qv = 1 - Ly, dims[1]
                throat, nape = "down", "up"
            else:
                if name == "neck":
                    sa, sv = 0.5 * Ly, dims[1] / 0.5
                else:
                    sa, sv = 0.42 + 0.58 * Ly, dims[1] / 0.58
                q, qv = 1 - L[..., 0], dims[0]
                throat, nape = "west", "east"
            if face == throat:
                q = np.ones_like(q)
            # round 6 (coordinator on run 22835: the whole throat one white blob): two white bars across the tan throat, from the
            # side photo (pronghorn-male.jpg, jaw to brisket along the throat): tan under the jaw (0.72 up; the head hides the
            # neck's top), the upper bar (0.58-0.72), a tan band (0.44-0.58), the lower chevron at the neck's base
            # (0.28-0.44), tan down to the chest's white. Both rise toward the nape (a chevron, its point down the throat's
            # front) and stop short of the mane
            # Round 7, the doe (coordinator on run 45692): her own bands, measured on pronghorn-female-fawn.jpg (the doe's
            # throat from the jaw, y 228, to the brisket, y 275, at 5x): the upper bar 0.08-0.36 of that, tan 0.36-0.57, the
            # lower bar 0.57-0.85 running into the chest's white; on the neck as sa = 0.75 (1 - t) (0.75: the jaw line, the
            # head hiding the neck above it), so the upper bar sa 0.48-0.69, the lower 0.12-0.32; and fainter, at 0.85
            sb = sa - 0.10 * (1 - q)
            (a0, a1), (b0, b1), wk = (((0.48, 0.69), (0.12, 0.32), 0.85) if kind == "female" else
                                      ((0.58, 0.72), (0.28, 0.44), 0.7 if baby else 1.0))
            dA = np.minimum(np.minimum(sb - a0, a1 - sb) * sv, (q - 0.3) * qv)
            dB = np.minimum(np.minimum(sb - b0, b1 - sb) * sv, (q - 0.35) * qv)
            white = np.maximum(edg(dB, ij), edg(dA, ij)) * wk
            shade *= 0.92 + 0.08 * q
            mane = np.ones_like(q, bool) if face == nape else (q < 0.1)  # the nape under the mane: a little darker
            col = np.where(mane[..., None], mix(col, MANE, 0.35 if not baby else 0.3), col)
            white[mane] = 0
            if face == ("east" if baby else "up"):
                shade *= 0.92
        elif name.startswith("mane "):                          # the mane: 15-25 % darker than the coat (fauna checklist 7), tips darkest
            col = mix(mix(TAN, MANE, 0.3), mix(TAN, MANE, 0.5), L[..., 0] if face != "east" else 1.0)
        elif name in HEADFAM:
            # head coordinates (round 6): fb back from the face, fu up from the jaw line, in the box's fractions; db, du the box
            # in voxels along them (the fawn's head lies rotated in the calf's rig: its x points down, its y back)
            if baby:
                fb, fu, db, du = L[..., 1], 1 - L[..., 0], dims[1], dims[0]
            else:
                fb, fu, db, du = L[..., 0], L[..., 1], dims[0], dims[1]
            B, U = fb * db, fu * du
            sidef, topf, botf, frontf = abs(n[2]) > 0.6, n[1] > 0.6, n[1] < -0.6, n[0] < -0.6 and abs(n[2]) < 0.6
            if name == "head":
                cheek = 0.58 * db                               # the white cheek's back edge; behind it the jaw angle, tan
                if sidef:
                    white = edg(np.minimum((0.42 * du - U), cheek - B), ij) * (0.7 if baby else 1.0)
                    if male:
                        # the black cheek patch at the jaw angle, below and behind the eye (round 6: r5's sat on the eye line
                        # and read as a second eye): 2 x 3 texels, the corner texels half tone
                        px = np.abs(B - (0.68 * db)) / 0.55
                        py = np.abs(U - 0.26 * du) / 0.75
                        patch = (px < 1) & (py < 1)
                        corner = patch & (px > 0.5) & (py > 0.6)
                        col = np.where(patch[..., None], np.where(corner[..., None], mix(TAN, DARK, 0.5), DARK), col)
                        white[patch] = 0
                        front = (B < 0.8) & (U > 0.45 * du)     # the mask round the face's front
                        col = np.where(front[..., None], mix(col, DARK, 0.6), col)
                elif botf:
                    white = np.where(B < cheek, 0.9 if not baby else 0.7 * pat + 0.2, 0.0)
                elif topf:                                      # the forehead in front of the crown; the ledges beside it
                    fore = B < (0.9 if baby else 1.2)
                    shade *= np.where(fore, 0.9, LEDGE_K)
                    if male:
                        col = np.where((fore & (np.abs(L[..., 2] - 0.5) < 0.26))[..., None], mix(col, DARK, 0.75), col)
                elif frontf:                                    # the forehead's front: the buck's black mask a stripe down it
                    zz = np.abs(L[..., 2] - 0.5)
                    col = np.where((zz < 0.24)[..., None], mix(col, DARK, 0.85), mix(col, DARK, 0.2)) if male else col * 0.9
            elif name == "crown":
                shade *= LEDGE_K if topf else 1.0               # round 7, brief rule 1: a crown step's top at LEDGE_K
                if male and frontf:
                    col = mix(col, DARK, 0.5)
            elif "eye bulge" in name:
                if sidef:
                    # the eye on the bulge's outer face (fauna checklist 2): the adult's 2 x 2 texels, dark brown with one
                    # catch-light, a dark rim before and behind it; the fawn's below
                    nb, nu = max(1, int(db * PPU + 0.3)), max(1, int(du * PPU + 0.3))
                    cb = np.minimum((fb * nb).astype(int), nb - 1)
                    cu = np.minimum((fu * nu).astype(int), nu - 1)
                if sidef and baby:
                    # round 7 (coordinator on run 45692, brief rule 4: r6's 3 x 2 black eye read as a toy): a young eye is one
                    # dark-mid texel at 0.55 of the head's colour, no black, no catch-light; its rim soft, the texels round it
                    # one step darker than the head
                    ec, er_ = 1, nu // 2
                    eye = (cb == ec) & (cu == er_)
                    rim = (np.abs(cb - ec) <= 1) & (np.abs(cu - er_) <= 1) & ~eye
                    col = np.where(rim[..., None], col * 0.88, col)
                    col = np.where(eye[..., None], col * 0.55, col)
                    white[eye | rim] = 0
                elif sidef:
                    ew, c0 = 2, 1
                    # the eye's two rows under the bulge's top row, which is a dark lash line (the horn's foot sat right on
                    # an eye in the top rows)
                    r0 = max(0, nu - 3)
                    eye = (cb >= c0) & (cb < c0 + ew) & (cu >= r0) & (cu < r0 + 2)
                    rim = ((cb == c0 - 1) | (cb == c0 + ew)) & (cu >= r0) & (cu < r0 + 2)
                    lash = (cu >= r0 + 2) & (cb >= c0 - 1) & (cb <= c0 + ew)
                    col = np.where(lash[..., None], mix(col, DARK, 0.45), col)
                    col = np.where(rim[..., None], mix(col, DARK, 0.35), col)
                    col = np.where(eye[..., None], C(34, 26, 22), col)
                    glint = eye & (cb == c0) & (cu == r0 + 1)
                    col = np.where(glint[..., None], C(96, 86, 78), col)
                    white[eye | rim | lash] = 0
                elif topf:                                      # the brow: a ledge beside the skull's side, a lash line
                    shade *= LEDGE_K
                    col = mix(col, DARK, 0.25 if not baby else 0.08)
                elif botf:
                    white[:] = 0.6 if not baby else 0.4
        elif name in ("mouth up", "mouth-up", "nose bridge"):
            if baby:
                fu, du = 1 - L[..., 0], dims[0]
            else:
                fu, du = L[..., 1], dims[1]
            sidef, botf, frontf = abs(n[2]) > 0.6, n[1] < -0.6, n[0] < -0.6 and abs(n[2]) < 0.6
            muzz = DARK if male else C(128, 90, 60)
            if sidef:
                # the sides tan, a dark band along the top (the bridge), a white lip line below (round 2: r1's all-dark
                # sides read heavy head-on)
                if name == "nose bridge":
                    col = mix(col, muzz, 0.8 if male else 0.5)
                else:
                    col = mix(col, muzz, edg((fu - 0.68) * du, ij) * (0.85 if male else 0.5))
                    white = edg((0.34 - fu) * du, ij) * (0.9 if not baby else 0.85)
            elif botf:
                white[:] = 0.9
            elif frontf:                                        # the front: dark over a pale lip
                col = mix(col, muzz, 0.85 if male else 0.6)
                white = edg((0.3 - fu) * du, ij) * 0.8
            else:
                col = mix(col, muzz, 0.88 if male else 0.6)
        elif name in ("nose", "noseline"):
            col = np.broadcast_to(C(30, 25, 23), (h, w, 3)).copy()
        elif name == "jaw":
            white[:] = 0.9
        elif "ear" in lname:
            tip = L[..., 2] if name.startswith("L") else 1 - L[..., 2]
            if kind == "baby":
                tip = 1 - L[..., 0]     # the fawn's ears lie along x
            if face == "west" or (kind == "baby" and face == "down"):
                rim = (L[..., 1] < 0.2) | (L[..., 1] > 0.8)
                col = np.where(rim[..., None], col, WHITE * 0.92)
            col = mix(col, DARK, smoothstep(0.72, 0.95, tip) * 0.9)
        elif "horn" in lname:
            # black, the front (west) and the tops catching light so the prong and the hooked tip read as lines
            col = np.broadcast_to(k["horn"], (h, w, 3)).copy()
            if face == "west":
                col = col * 1.45
            elif face == "up":
                col = col * 1.8
            elif face == "east":
                col = col * 0.85
            if "nub" in lname:
                col = mix(col, TAN * 0.7, 0.35)
            if name.endswith("base"):
                col = mix(col, MANE, smoothstep(0.22, 0.0, L[..., 1]) * 0.6)
        elif "hoof" in lname:
            col = np.broadcast_to(C(42, 38, 36), (h, w, 3)).copy()
            shade *= 1.0 + 0.15 * (face == "west")
        elif "tail" in lname:
            if face == "up" or (face in ("north", "south") and L[..., 1].mean() > 2):
                col = mix(TAN * 0.85, MANE, 0.3)
            else:
                white[:] = pat if baby else 1.0
                if face == "up":
                    white[:] = 0
        elif any(t in name for t in ("Thigh", "Arm", "arm", "pastern", "paw")):
            hind = "back" in name
            inner = (abs(n[2]) > 0.6) and (n[2] * float(np.mean(side)) < 0)
            lower = any(t in name for t in ("lower arm", "pastern", "paw"))
            col = np.broadcast_to(k["leg"] if lower or "Upper" in name else TAN, (h, w, 3)).copy()
            if "pastern" in name or "paw" in name:
                col = mix(col, k["pastern"], 0.6)
            if inner:
                white[:] = 0.85 * pat
            if baby and "Thigh" in name and abs(n[2]) > 0.6 and not inner:
                # round 6: the fawn's faded rump patch and flank line run on over its thigh slabs (r5 painted them on the
                # trunk only, which the slabs hide)
                white = np.maximum(white, edg(rump_d(P), ij) * pat if hind else edg(flank_d(P, u), ij) * pat)
            if baby and hind and n[0] > 0.6 and not lower:
                white = np.maximum(white, pat)
            if not baby:
                if hind and n[0] > 0.6 and not lower:           # the back of the haunch and gaskin: the rump patch runs down
                    white[:] = 1.0
                if hind and "Thigh" in name and abs(n[2]) > 0.6 and not inner:
                    white = np.maximum(white, edg(rump_d(P), ij))
                if not hind and n[0] > 0.6 and not lower:       # the back of the forearm: pale
                    white = np.maximum(white, 0.7)
                if not hind and "Thigh" in name and abs(n[2]) > 0.6 and not inner:
                    white = np.maximum(white, edg(flank_d(P, u), ij))
                if lower and n[0] > 0.6:
                    white = np.maximum(white, 0.45)
            shade *= 0.92 + 0.08 * smoothstep(0.0, 9.0, P[..., 1])
            if n[1] > 0.6 and "Thigh" in name:                  # a slab's top beside the body side: LEDGE_K
                shade *= LEDGE_K
        # white, then the light: faces looking down a step darker
        wcl = np.clip(white, 0, 1)
        col = mix(col, WHITE, wcl)
        if n[1] < -0.6:
            shade *= 0.9
        shade *= 1 - 0.1 * dorsal
        # vanilla's hand-pixelled fur, at the gazelle's density (round 2: r1 read smooth beside it in game): a soft mottle a
        # texel or two across, every texel its own step, and darker brown flecks on the tan; softer on the white
        mot = vnoise(P, 0.8, 4) - 0.5
        tx = hash01(ij[..., 0], ij[..., 1], 5) - 0.5
        fleck = (hash01(ij[..., 0], ij[..., 1], 29) > 0.88).astype(float)
        tanw = 1 - wcl
        dark_part = np.isin(name, ("nose", "noseline")) or "horn" in lname or "hoof" in lname
        amp_m = np.where(wcl > 0.5, 0.05, 0.11)
        amp_t = np.where(wcl > 0.5, 0.075, 0.15)
        if dark_part:
            amp_m, amp_t = 0.06, 0.2
        shade = shade * (1 + amp_m * 2 * mot) * (1 + amp_t * tx) * (1 - 0.1 * fleck * tanw * (not dark_part))
        out = col * shade[..., None]
        jit = hash01(ij[..., 0], ij[..., 1], 3) - 0.5
        out[..., 0] *= 1 + 0.02 * jit                          # a little hue play per texel (vanilla: nearly every texel its own)
        out[..., 2] *= 1 - 0.03 * jit
        return np.clip(out, 0, 255)

    return fn


# ------------------------------------------------------------------------------------------------------------ build

def build(kind):
    shape = ps.adult(True) if kind == "male" else ps.adult(False) if kind == "female" else ps.baby()
    size = relayout(shape)
    LM = landmarks(shape)
    img = bleed(paint(shape, size, coat_fn(kind, LM)))
    # every texel opaque: the gutters and the margin filled outward from the islands' edge colours, so no mip level of the
    # game's entity atlas averages a transparent texel or a neighbour's colour into a face (run 50763: teal and green specks
    # on the fawn's ear, cheek and flank, its texture the smallest and so the deepest mip)
    while (img[..., 3] == 0).any():
        img = bleed(img, passes=4)
    # a painted palette, not every texel its own colour: vanilla's animal skins hold about 0.13 colours a texel (the gazelle
    # 0.12; r1 0.22-0.38), so each channel in steps of QSTEP
    # (clipped: a red of 255 rounded to 256 and wrapped to 0 in uint8, the teal (0,212,154) specks on the fawn in runs 54955 and
    # 50763 that looked like atlas bleed)
    img[..., :3] = np.clip(np.round(img[..., :3] / QSTEP) * QSTEP, 0, 255)
    return shape, Image.fromarray(np.rint(img).astype(np.uint8), "RGBA")


NAMES = {"male": "adult-male", "female": "adult-female", "baby": "baby"}


def write_all(root=None):
    """root: write shapes/ and textures/ under this folder instead of the mod (offline previews while a run of ours is queued:
    the rig builds the working tree)."""
    global SHAPES, TEX
    if root:
        SHAPES, TEX = Path(root) / "shapes", Path(root) / "textures"
    SHAPES.mkdir(parents=True, exist_ok=True)
    TEX.mkdir(parents=True, exist_ok=True)
    for kind, nm in NAMES.items():
        shape, img = build(kind)
        (SHAPES / f"{nm}.json").write_text(json.dumps(shape, indent=1), encoding="utf-8")
        img.save(TEX / f"{nm}.png")
        print("wrote", SHAPES / f"{nm}.json", TEX / f"{nm}.png", img.size)


def preview(out, views="side,three,front,rear", anim=None, frame=0):
    out.mkdir(parents=True, exist_ok=True)
    size = {"male": 0.88, "female": 0.82, "baby": 0.75}
    for kind, nm in NAMES.items():
        cmd = [sys.executable, str(HERE.parent / "entityrender.py"), "--shape", str(SHAPES / f"{nm}.json"), "--tex", str(TEX / f"{nm}.png"),
               "--scale", str(size[kind]), "--win", "2.0x1.7", "--ppb", "200", "--views", views, "--out", str(out / f"pronghorn-{nm}.png")]
        if anim:
            cmd += ["--anim", anim, "--frame", str(frame)]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--out", default=str(REPO / "reference" / "photos" / "graphics" / "pronghorn" / "work"))
    ap.add_argument("--anim")
    ap.add_argument("--frame", type=float, default=0)
    ap.add_argument("--scratch", help="write shapes and textures here, not into the mod")
    a = ap.parse_args()
    write_all(a.scratch)
    if a.preview:
        preview(Path(a.out), anim=a.anim, frame=a.frame)
