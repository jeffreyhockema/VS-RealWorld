"""Offline TEXTURED tree renderer: grows a treegen with treepreview.py's port of vanilla's generator and ray-casts the
voxels (orthographic) with the species' real textures and vanilla's leaf tint. Seconds per render, so tree textures and
generators can be iterated without the game rig (use the rig for the final check; docs/VEGETATION.md, "Building and
testing").

    tools/.venv/Scripts/python.exe tools/assets/treerender.py <tree> [options]

<tree>  a species id (douglasfir: its <id>-mature treegen, textures from realworldassets/assets/realworldassets/blocktypes/tree/<id>),
        "realworldassets:<name>" / "realworld:<name>" / "game:<name>" (a treegen in realworldassets/assets/realworldassets/worldgen/treegen,
        assets/realworld/worldgen/treegen or vanilla's), or a JSON path.
        The textures come from the generator's treeBlocks (log-grown-<wood>), e.g. game:fir -> vanilla pine.
options
  --view side|iso|closeup|bark   side: whole tree from the side (default); iso: 3/4 view from above; closeup: the
                                 lowest ~14 blocks of the crown at large scale; bark: the trunk base, textures large
  --size 1.0           generator size (as /rwtree grow <size>);  --seed 7
  --month jul|oct|jan  season colour map column (default jul)
  --lineup <id>        young, mature and old of a species side by side, heights labelled, sky and ground (<tree> is
                       then optional)
  --compare game:fir   adds a second tree (a generator spec, e.g. game:fir or game:redwoodpine) at the same scale;
                       --compare-size sets its generator size (default --size)
  --out file.png       (default treerender.png in the current folder)
  --height 1000        image height in px for side/iso/lineup;  --aa 2  supersampling (1 = fastest);  --sun/--exposure
  --temp 11 --rain 0.69   the climate colour map sample point (see below)

Tint: leaf textures are grey; each leaf pixel is multiplied by the climate colour map (vanilla's climatePlantTint, or
the species' own, sampled at one point) and the season colour map (e.g. seasonalNeedles) at the chosen month. The climate
sample is west-side Oregon: 11 C and rain 0.69 (the trial pick of the Coast Range test climate): x = 1 - (temp+20)/60
and y = rain over the 256 x 256 map inside its 4 px padding (the map is mostly green below its dry top third, so the
sample is not sensitive). The season map is sampled at x = (month - 0.5) / 12 of its width, with one of its 16 rows
chosen per block at random, as the game varies leaves from block to block.

What it is not: leaves are cubes with the leaf texture on every face (the game's leaf shapes are lumpier and ruffled in
the wind), lighting is one sun plus ambient plus a crown-depth darkening in place of the game's block light, shadows,
fog and bloom, and the colours are tuned by eye against rig screenshots (see --exposure). Good for comparing species and
spotting texture or crown problems; not a pixel match.
"""
import argparse
import fnmatch
import glob
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import treepreview as tp  # noqa: E402
from vsjson import load  # noqa: E402

VSROOT = Path(os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory") / "assets"
TEX = 64          # level 0 texture resolution (smaller textures are upscaled with nearest)
NLEVEL = 7        # 64..1
SUB = 9           # textures per palette: 0 bark, 1 bark-h, 2 end, 3..5 leaves, 6..8 branchy leaves
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
SUN = np.array([0.35, 0.80, 0.50]); SUN = SUN / np.linalg.norm(SUN)


# ----------------------------------------------------------------------------------------------------------------- assets
def tex_files(ref):
    """Files for a texture reference like "realworldassets:block/tree/x/leaves-small*" (sorted; wildcard allowed). Either of our
    domains is looked up in both mods' textures, the content mod's first."""
    dom, _, path = ref.partition(":") if ":" in ref else ("game", "", ref)
    roots = [d / "textures" for d in tp.OWN_DIRS] if dom in tp.OWN else \
        [VSROOT / "survival" / "textures", VSROOT / "game" / "textures"]
    for r in roots:
        hits = sorted(glob.glob(str(r / (path + ".png"))))
        if hits:
            return hits
    raise FileNotFoundError(f"texture not found: {ref}")


def load_tex(path):
    im = Image.open(path).convert("RGBA")
    if im.size != (TEX, TEX):
        im = im.resize((TEX, TEX), Image.NEAREST)
    return np.asarray(im, dtype=np.float32) / 255.0


def colormap_files():
    out = {}
    for d in ("game", "survival"):
        p = VSROOT / d / "config" / "colormaps.json"
        if p.exists():
            for e in load(p):
                out[e["code"]] = e["texture"]["base"]
    # our own maps: patches that add to game:config/colormaps.json (tools/assets/make_colormap.py)
    for p in sorted(f for d in tp.OWN_DIRS for f in (d / "patches").glob("*.json")):
        for e in load(p):
            if e.get("file") == "game:config/colormaps.json" and e.get("op") == "add" and "code" in e.get("value", {}):
                out[e["value"]["code"]] = e["value"]["texture"]["base"]
    return out


COLORMAPS = None
SEASON_OVERRIDE = None


def colormap_image(code):
    global COLORMAPS
    if COLORMAPS is None:
        COLORMAPS = colormap_files()
    return np.asarray(Image.open(tex_files(COLORMAPS[code])[0]).convert("RGB"), dtype=np.float32) / 255.0


def by_type(d, key, code):
    """d[key] or the first matching d[key+'ByType'] pattern for a block code."""
    if key in d:
        return d[key]
    bt = d.get(key + "ByType")
    if bt:
        for pat, v in bt.items():
            if pat != "*" and fnmatch.fnmatch(code, pat):
                return v
        return bt.get("*")
    return None




def make_leaf_variants(large, smalls, branch):
    """-> list of 6 arrays (3 leaf, 3 branchy leaf) of [TEX,TEX,5] (premult rgb, alpha, tint mask)."""
    def leaf(t):
        a = t[..., 3:4]
        return np.concatenate([t[..., :3] * a, a, np.ones_like(a)], axis=-1)
    smalls = (smalls + smalls)[:2]
    leaves = [leaf(large[0]), leaf(smalls[0]), leaf(smalls[1])]
    out = list(leaves)
    for l in leaves:  # the branch drawn over the leaves, untinted
        if branch is None:
            out.append(l); continue
        ba = branch[..., 3:4]
        rgb = branch[..., :3] * ba + l[..., :3] * (1 - ba)
        a = ba + l[..., 3:4] * (1 - ba)
        mask = np.ones_like(ba)   # the game tints the whole block, branches included
        out.append(np.concatenate([rgb, a, mask], axis=-1))
    return out


def opaque(t):
    return np.concatenate([t[..., :3], np.ones_like(t[..., :1]), np.zeros_like(t[..., :1])], axis=-1)


class Palette:
    def __init__(self, name):
        self.name = name
        self.tex = []        # SUB arrays
        self.climate = np.ones(3, np.float32)
        self.season = np.ones((16, 3), np.float32); self.weight = 1.0; self.season_cols = [np.ones((16, 3), np.float32)] * 8


def build_palette(cfg, label, month, temp, rain):
    tb = tp.ci(cfg, "treeBlocks", {}) or {}
    logc = tp.ci(tb, "logBlockCode", "log-grown-oak-ud")
    leafc = tp.ci(tb, "leavesBlockCode", None)
    dom, _, code = logc.partition(":") if ":" in logc else ("game", "", logc)
    wood = code.split("-")[2]
    lwood = (leafc.split(":")[-1].split("-")[2]) if leafc else wood
    pal = Palette(label)
    if dom in tp.OWN:
        base = next((d / "blocktypes" / "tree" / wood for d in tp.OWN_DIRS if (d / "blocktypes" / "tree" / wood).exists()), None)
        if base is None:
            raise SystemExit(f"no blocktypes for our wood '{wood}' (looked in {[str(d / 'blocktypes' / 'tree') for d in tp.OWN_DIRS]})")
        log = load(base / "log.json"); lv = load(base / "leaves.json")
        lb = load(base / "leavesbranchy.json") if (base / "leavesbranchy.json").exists() else lv
        tbt = log["texturesByType"]
        ud = next(v for k, v in tbt.items() if k.endswith("-ud")); ns = next(v for k, v in tbt.items() if k.endswith("-ns"))
        bark = ud["all"]["base"]; end = ud["up"]["base"]; barkh = ns["all"]["base"]
        lt = lv["textures"]; bt = lb["textures"]
        large = lt["largeleaves"]["base"]; small = lt["smallleaves"]["base"]
        branch = bt.get("branch", {}).get("base")
        climate = by_type(lv, "climateColorMap", f"leaves-grown-{wood}") or "climatePlantTint"
        season = by_type(lv, "seasonColorMap", f"leaves-grown-{wood}") or "seasonalFoliage"
    else:
        W = "block/wood/"
        bark = f"{W}bark/{wood}"; barkh = f"{W}bark/{wood}-h"; end = f"{W}treetrunk/{wood}"
        lw = {"larch": "pine", "redwood": "pine", "crimsonkingmaple": "maple"}.get(lwood, lwood)
        large = f"block/plant/leaves/large/{lw}*"; small = f"block/plant/leaves/small/{lw}*"
        branch = "block/plant/leaves/large/branch"
        climate = {"crimsonkingmaple": "climateCrimsonKingTint", "redwood": "climateDarkerPlantTint"}.get(lwood, "climatePlantTint")
        season = {"pine": "seasonalNeedles", "redwood": "seasonalNeedles", "birch": "seasonalBirch", "maple": "seasonalMaple",
                  "oak": "seasonalOak", "walnut": "seasonalWalnut", "larch": "seasonalLarch",
                  "crimsonkingmaple": "seasonalCrimsonKingMaple"}.get(lwood, "seasonalFoliage")
        if not tex_try(barkh):
            barkh = bark
    pal.tex = [opaque(load_tex(tex_files(bark)[0])), opaque(load_tex(tex_files(barkh)[0])), opaque(load_tex(tex_files(end)[0]))]
    larges = [load_tex(f) for f in tex_files(large)]
    smalls = [load_tex(f) for f in tex_files(small)]
    br = load_tex(tex_files(branch)[0]) if branch and tex_try(branch) else None
    pal.tex += make_leaf_variants(larges, smalls, br)
    # tint
    if SEASON_OVERRIDE:   # --season-map: preview a colour map (e.g. a custom one) without switching the species
        season = SEASON_OVERRIDE
    cm = colormap_image(climate)
    n = cm.shape[0] - 8
    tr = min(1.0, max(0.0, (temp + 20) / 60))      # the game's tempRel
    x = int(round(tr * (n - 1))) + 4
    y = int(round(min(1, max(0, rain)) * (n - 1))) + 4
    pal.climate = cm[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0)
    sm = colormap_image(season)
    # colormap.vsh: seasonWeight = clamp(0.5 - cos(x/42)/2.3 + max(0,128-x)/512 - max(0,x-130)/200, 0, 1), x = tempRel*255
    xr = tr * 255
    pal.weight = float(min(1, max(0, 0.5 - math.cos(xr / 42.0) / 2.3 + max(0, 128 - xr) / 512 - max(0, xr - 130) / 200)))
    # season column: seasonRel (mid month) + a little noise (b/40, b in 0..2); one tint per 1/16 of that noise range
    pal.season = np.zeros((16, 3), np.float32)
    base = (MONTHS.index(month) + 0.5) / 12
    pal.season_cols = [sm[:, int(min(0.99, base + k / 8 * 0.05) * sm.shape[1])] for k in range(8)]  # 8 x [16 rows, 3]
    pal.climate_name, pal.season_name = climate, season
    return pal


def tex_try(ref):
    try:
        tex_files(ref); return True
    except FileNotFoundError:
        return False


def mip_chain(arr):
    """arr [N,64,64,5] -> list of NLEVEL arrays; premult colour and alpha averaged, mask alpha-weighted."""
    levels = [arr]
    cur = arr
    for _ in range(NLEVEL - 1):
        a = cur[:, ::2, ::2] + cur[:, 1::2, ::2] + cur[:, ::2, 1::2] + cur[:, 1::2, 1::2]
        a = a / 4.0
        # mask is stored as a fraction of alpha: re-weight
        m = (cur[..., 4] * cur[..., 3])
        m = (m[:, ::2, ::2] + m[:, 1::2, ::2] + m[:, ::2, 1::2] + m[:, 1::2, 1::2]) / 4.0
        a[..., 4] = np.where(a[..., 3] > 1e-5, m / np.maximum(a[..., 3], 1e-5), 0)
        levels.append(a.astype(np.float32)); cur = levels[-1]
    return levels


# ---------------------------------------------------------------------------------------------------------------- world
class Item:
    def __init__(self, label, blocks, axes, pal, S):
        self.label, self.blocks, self.axes, self.pal, self.S = label, blocks, axes, pal, S
        ys = [k[1] for k in blocks]; xs = [k[0] for k in blocks]; zs = [k[2] for k in blocks]
        self.ymin, self.ymax = min(ys), max(ys)
        self.xmin, self.xmax, self.zmin, self.zmax = min(xs), max(xs), min(zs), max(zs)
        self.height = self.ymax - self.ymin + 1
        logs = [k for k, b in blocks.items() if b == 0 and k[1] == self.ymin]
        self.tx = sum(k[0] for k in logs) / max(1, len(logs)) if logs else (self.xmin + self.xmax) / 2
        self.tz = sum(k[2] for k in logs) / max(1, len(logs)) if logs else (self.zmin + self.zmax) / 2
        leafy = [k[1] for k, b in blocks.items() if b != 0]
        self.crown_base = min(leafy) if leafy else self.ymin


class World:
    """Voxel grid with padding: kind (0 air, 1 log, 2 branchy, 3 leaves), palette, log axis, hash, light."""

    def __init__(self, items, gap=4):
        x = 0; self.offsets = []
        for it in items:
            w = it.xmax - it.xmin + 1
            self.offsets.append((x - it.xmin, -it.ymin, 0))
            x += w + gap
            it.cx = self.offsets[-1][0] + it.tx; it.cz = self.offsets[-1][2] + it.tz
        zmin = min(it.zmin for it in items); zmax = max(it.zmax for it in items)
        self.zoff = 1 - zmin
        self.N = (x - gap + 2, max(it.height for it in items) + 2, zmax - zmin + 3)
        N = self.N
        self.kind = np.zeros(N, np.uint8); self.pal = np.zeros(N, np.uint8); self.axis = np.zeros(N, np.uint8)
        for pi, (it, off) in enumerate(zip(items, self.offsets)):
            it.pi = pi
            for (bx, by, bz), b in it.blocks.items():
                X, Y, Z = bx + off[0] + 1, by + off[1] + 1, bz + self.zoff
                self.kind[X, Y, Z] = b + 1; self.pal[X, Y, Z] = pi
                if b == 0:
                    self.axis[X, Y, Z] = {"ud": 1, "ns": 2, "we": 0}[it.axes.get((bx, by, bz), "ud")]
            it.cx += 1.5; it.cz += self.zoff + 0.5  # grid coordinates of the trunk
        ix, iy, iz = np.indices(N, dtype=np.uint32)
        h = (ix * np.uint32(73856093)) ^ (iy * np.uint32(19349663)) ^ (iz * np.uint32(83492791))
        h ^= h >> np.uint32(13); h *= np.uint32(0x5bd1e995); h ^= h >> np.uint32(15)
        self.hash = h
        self.light = self._light()

    def _light(self):
        occ = (self.kind > 0).astype(np.float32)
        occ_leaf = (self.kind >= 2).astype(np.float32)
        X, Y, Z = occ.shape
        # density above (cumulative count of blocks over the column, blurred 3x3 in x/z)
        above = np.cumsum(occ_leaf[:, ::-1, :], axis=1)[:, ::-1, :] - occ_leaf
        p = np.pad(above, ((2, 2), (0, 0), (2, 2)), mode="edge")
        blur = sum(p[i:i + X, :, j:j + Z] for i in range(5) for j in range(5)) / 25.0
        # neighbourhood fill (3x3x3)
        po = np.pad(occ, 1)
        nb = sum(po[i:i + X, j:j + Y, k:k + Z] for i in range(3) for j in range(3) for k in range(3)) - occ
        sky = np.exp(-0.17 * blur)
        ao = 1.0 - 0.45 * (nb / 26.0)
        return (np.clip(sky * ao, 0.18, 1.0)).astype(np.float32)


# ---------------------------------------------------------------------------------------------------------------- render
class Camera:
    def __init__(self, yaw, pitch, center, W, H, ppb):
        y, p = math.radians(yaw), math.radians(pitch)
        self.d = np.array([-math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)])
        up = np.array([0.0, 1.0, 0.0])
        r = np.cross(self.d, up); self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.d)
        self.c = np.asarray(center, float); self.W, self.H, self.ppb = W, H, ppb


LEAF_GAIN = 1.85; LEAF_DESAT = 0.18; LEAF_LIFT = np.array([0.0, 0.01, 0.07], np.float32)
AMB_COL = np.array([0.92, 0.97, 1.0], np.float32); SUN_COL = np.array([1.1, 0.97, 0.78], np.float32)   # sun slightly warm, ambient sky slightly cool
LAYER_OFF = [(0.0, 0.0), (0.5, 0.31), (0.27, 0.69), (0.77, 0.12)]


def render(world, pals, cam, aa=2, ground=None, sky=True, layers=3, exposure=1.0, log=print):
    """-> float32 RGB image [H,W,3] (0..1). ground = (ground_y, cx, cz, radius) in grid coordinates or None."""
    t0 = time.time()
    W, H, ppb = cam.W * aa, cam.H * aa, cam.ppb * aa
    N = np.array(world.N)
    tex = np.stack([t for p in pals for t in p.tex])           # [npal*SUB,64,64,5]
    tex = np.nan_to_num(tex)
    levels = mip_chain(tex)
    lvl = int(min(NLEVEL - 1, max(0, math.floor(math.log2(TEX / max(ppb, 1e-3)) + 0.25))))
    T = levels[lvl]; ts = T.shape[1]
    # final tint = mix(climate, season, weight)  (the game's getColorMapped): table [npal, 8 season columns, 16 rows, 3]
    tint_tab = np.stack([np.stack([p.climate * (1 - p.weight) + sc * p.weight for sc in p.season_cols]) for p in pals])
    d = cam.d.copy()
    d[np.abs(d) < 1e-9] = 1e-9
    # rays: screen grid
    ii, jj = np.meshgrid(np.arange(W), np.arange(H))
    sx = ((ii - W / 2 + 0.5) / ppb).astype(np.float64).ravel(); sy = ((H / 2 - jj - 0.5) / ppb).astype(np.float64).ravel()
    # cull rays that cannot touch any block: splat the projected voxel centres
    kidx = np.argwhere(world.kind > 0).astype(np.float64) + 0.5
    rel = kidx - cam.c
    px = rel @ cam.r * ppb + W / 2; py = H / 2 - rel @ cam.u * ppb
    rad = int(math.ceil(ppb * 0.87)) + 1
    diff = np.zeros((H + 2, W + 2), np.int32)
    x0 = np.clip((px - rad).astype(int), 0, W); x1 = np.clip((px + rad).astype(int) + 1, 0, W)
    y0 = np.clip((py - rad).astype(int), 0, H); y1 = np.clip((py + rad).astype(int) + 1, 0, H)
    np.add.at(diff, (y0, x0), 1); np.add.at(diff, (y0, x1), -1); np.add.at(diff, (y1, x0), -1); np.add.at(diff, (y1, x1), 1)
    cover = (np.cumsum(np.cumsum(diff, 0), 1)[:H, :W] > 0).ravel()
    sel = np.nonzero(cover)[0]
    sx, sy = sx[sel], sy[sel]
    n0 = sel.size
    ox = cam.c[0] + cam.r[0] * sx + cam.u[0] * sy
    oy = cam.c[1] + cam.r[1] * sx + cam.u[1] * sy
    oz = cam.c[2] + cam.r[2] * sx + cam.u[2] * sy
    # slab test against [0,N]
    tn = np.full(n0, -1e18); tf = np.full(n0, 1e18)
    for o, dd, nn in ((ox, d[0], N[0]), (oy, d[1], N[1]), (oz, d[2], N[2])):
        t1 = (0 - o) / dd; t2 = (nn - o) / dd
        tn = np.maximum(tn, np.minimum(t1, t2)); tf = np.minimum(tf, np.maximum(t1, t2))
    ok = tf > tn
    idx = np.nonzero(ok)[0]
    ox, oy, oz, tn, tf = ox[idx], oy[idx], oz[idx], tn[idx] + 1e-6, tf[idx]
    ray_id = sel[idx]
    px_ = ox + d[0] * tn; py_ = oy + d[1] * tn; pz_ = oz + d[2] * tn
    ix = np.clip(np.floor(px_), 0, N[0] - 1).astype(np.int64)
    iy = np.clip(np.floor(py_), 0, N[1] - 1).astype(np.int64)
    iz = np.clip(np.floor(pz_), 0, N[2] - 1).astype(np.int64)
    step = np.sign(d).astype(np.int64)
    td = np.abs(1.0 / d)
    def first(i, o, dd):
        return ((i + (1 if dd > 0 else 0)) - o) / dd
    tx = first(ix, ox, d[0]); ty = first(iy, oy, d[1]); tz = first(iz, oz, d[2])
    t = tn.copy()
    strides = np.array([N[1] * N[2], N[2], 1], np.int64) * step
    lin = ix * (N[1] * N[2]) + iy * N[2] + iz
    kind = world.kind.ravel(); palg = world.pal.ravel(); axg = world.axis.ravel(); hsh = world.hash.ravel(); lit = world.light.ravel()
    acc = np.zeros((n0, 3), np.float32); Tr = np.ones(n0, np.float32)
    # face lambert by axis/sign: normal = -step on the hit axis
    lam = np.zeros((3, 2));
    for a in range(3):
        for s in (0, 1):
            nrm = np.zeros(3); nrm[a] = 1 if s else -1
            lam[a, s] = max(0.0, float(nrm @ SUN))
    amb = 0.55
    state_ray = np.arange(ray_id.size)       # index into acc/Tr
    sd = [d[0], d[1], d[2]]
    steps = 0
    while state_ray.size:
        steps += 1
        a = (tx <= ty) & (tx <= tz); b = (~a) & (ty <= tz); c = ~(a | b)
        t = np.where(a, tx, np.where(b, ty, tz))
        tx = np.where(a, tx + td[0], tx); ty = np.where(b, ty + td[1], ty); tz = np.where(c, tz + td[2], tz)
        lin = lin + np.where(a, strides[0], np.where(b, strides[1], strides[2]))
        alive = t <= tf
        if not alive.all():
            keep = np.nonzero(alive)[0]
            state_ray, lin, tx, ty, tz, t, tf, a, b, c = (v[keep] for v in (state_ray, lin, tx, ty, tz, t, tf, a, b, c))
            ox, oy, oz = ox[keep], oy[keep], oz[keep]
            if not state_ray.size:
                break
        k = kind[lin]
        hit = np.nonzero(k)[0]
        if hit.size == 0:
            continue
        l = lin[hit]; kh = k[hit]; th = t[hit]
        ah = np.where(a[hit], 0, np.where(b[hit], 1, 2))
        Px = ox[hit] + d[0] * th; Py = oy[hit] + d[1] * th; Pz = oz[hit] + d[2] * th
        fx = Px - np.floor(Px); fy = Py - np.floor(Py); fz = Pz - np.floor(Pz)
        # uv on the face
        u = np.where(ah == 0, fz, fx); v = np.where(ah == 1, fz, 1 - fy)
        h = hsh[l]
        flip = (h >> 5) & 1; swp = np.where(kh == 1, 0, (h >> 6) & 1)  # logs never turn their bark sideways in game
        u = np.where(flip == 1, 1 - u, u)
        u2 = np.where(swp == 1, v, u); v2 = np.where(swp == 1, u, v)
        pal = palg[l].astype(np.int64)
        var = (h % 3).astype(np.int64)
        isl = kh == 1
        lax = axg[l]
        endf = (lax == ah)
        sub = np.where(isl, np.where(endf, 2, np.where((lax == 1), 0, np.where(ah == 1, 0, 1))), np.where(kh == 3, 3 + var, 6 + var))
        # light
        sgn = (step[ah] < 0).astype(np.int64)             # face normal is -step: sgn 1 means normal +
        lam_f = lam[ah, sgn]
        li = lit[l]
        shade = (amb * AMB_COL + (1 - amb) * lam_f[:, None] * SUN_COL) * ((0.4 + 0.6 * li) * exposure)[:, None]
        row = np.clip(((((h >> 9) & 255) / 255.0 - 0.5) * 0.5 + 0.56) * 16, 0, 15).astype(np.int64)
        colx = ((h >> 17) & 7).astype(np.int64)
        tint = tint_tab[pal, colx, row]
        # a leaf block is several crossed quads in the game: sample the texture in `layers` shifted layers
        nl = np.where(isl, 1, layers)
        col = np.zeros((hit.size, 3), np.float32); trn = np.ones(hit.size, np.float32)
        for li_ in range(layers):
            use = nl > li_
            du, dv = LAYER_OFF[li_]
            uu = (u2 + du) % 1.0; vv = (v2 + dv) % 1.0
            ti = np.clip((uu * ts).astype(np.int64), 0, ts - 1); tj = np.clip((vv * ts).astype(np.int64), 0, ts - 1)
            s = T[pal * SUB + sub, tj, ti]
            mk = s[:, 4:5]
            c = s[:, :3] * (1 - mk + mk * tint) * shade * (1.0 - 0.07 * li_)
            leaf = (~isl)[:, None]
            # leaves in game read brighter, less saturated and bluer (sky ambient, fog) than grey x tint: tuned by eye
            cl = c * LEAF_GAIN
            lum = cl.mean(1, keepdims=True)
            cl = cl * (1 - LEAF_DESAT) + lum * LEAF_DESAT + LEAF_LIFT * s[:, 3:4]
            c = np.where(leaf, cl, c)
            al = np.where(use, s[:, 3], 0)
            col += trn[:, None] * np.where(use[:, None], c, 0)
            trn = trn * (1 - al)
        al = 1 - trn
        sr = state_ray[hit]
        acc[sr] += Tr[sr][:, None] * col
        Tr[sr] = Tr[sr] * trn
        done = Tr[state_ray] < 0.02
        if done.any():
            keep = np.nonzero(~done)[0]
            state_ray, lin, tx, ty, tz, t, tf = (v[keep] for v in (state_ray, lin, tx, ty, tz, t, tf))
            ox, oy, oz = ox[keep], oy[keep], oz[keep]
    log(f"  rays {n0}, steps {steps}, mip {lvl}, {time.time() - t0:.1f}s")
    # image
    img = np.zeros((H * W, 3), np.float32); trans = np.ones(H * W, np.float32)
    img[ray_id] = acc; trans[ray_id] = Tr
    bg = background(cam, W, H, ppb, ground, world, sky)
    out = img + trans[:, None] * bg.reshape(-1, 3)
    out = out.reshape(H, W, 3)
    if aa > 1:
        out = out.reshape(cam.H, aa, cam.W, aa, 3).mean((1, 3))
    return np.clip(out, 0, 1)


def background(cam, W, H, ppb, ground, world, sky=True):
    jj, ii = np.mgrid[0:H, 0:W]
    top = np.array([0.45, 0.62, 0.92]); bot = np.array([0.74, 0.85, 0.97])
    f = (jj / max(1, H - 1))[..., None]
    bg = top * (1 - f) + bot * f
    if ground is None:
        return bg.astype(np.float32)
    gy, cx, cz, rad = ground
    grass = np.array([0.36, 0.52, 0.22])
    d = cam.d
    sy = (H / 2 - jj - 0.5) / ppb; sx = (ii - W / 2 + 0.5) / ppb
    if abs(d[1]) < 1e-6:   # horizontal view: the ground is everything under the horizon
        v0 = (gy - cam.c[1])          # screen v of the ground plane
        under = sy < v0
        shade = 1 - 0.12 * np.clip((v0 - sy) * ppb / max(1, H) * 3, 0, 1)
        bg = np.where(under[..., None], grass * shade[..., None], bg)
        line = np.abs(sy - v0) * ppb < 1.5 * (W / cam.W)
        bg = np.where(line[..., None], np.array([0.2, 0.3, 0.14]), bg)
        return bg.astype(np.float32)
    ox = cam.c[0] + cam.r[0] * sx + cam.u[0] * sy; oy = cam.c[1] + cam.r[1] * sx + cam.u[1] * sy
    oz = cam.c[2] + cam.r[2] * sx + cam.u[2] * sy
    tg = (gy - oy) / d[1]
    gxp = ox + d[0] * tg; gzp = oz + d[2] * tg
    r = np.hypot(gxp - cx, gzp - cz)
    inside = (tg > -1e9) & (r < rad)
    chk = ((np.floor(gxp / 4) + np.floor(gzp / 4)) % 2)[..., None]
    gcol = grass * (0.93 + 0.07 * chk) * (1 - 0.25 * np.clip((r - rad * 0.7) / (rad * 0.3), 0, 1))[..., None]
    return np.where(inside[..., None], gcol, bg).astype(np.float32)


# ------------------------------------------------------------------------------------------------------------------ CLI
def resolve_spec(spec, suffix="mature"):
    """A species id, 'realworldassets:x', 'realworld:x', 'game:x' or a path -> a spec load_gen understands."""
    if os.path.exists(spec) or ":" in spec:
        return spec
    for dom, d in tp.OWN.items():
        for name in (f"{spec}-{suffix}", spec):
            if (d / "worldgen" / "treegen" / f"{name}.json").exists():
                return f"{dom}:{name}"
    return f"game:{spec}"


def make_item(spec, label, size, seed, month, temp, rain):
    cfg, name = tp.load_gen(spec)
    axes = {}
    blocks, S = tp.grow(cfg, size, seed, axes=axes)
    if not blocks:
        raise SystemExit(f"{spec}: grew no blocks")
    pal = build_palette(cfg, label, month, temp, rain)
    return Item(label, blocks, axes, pal, S)


def font(size):
    for f in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("tree", nargs="?")
    ap.add_argument("--size", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--view", default="side", choices=["side", "iso", "closeup", "bark"])
    ap.add_argument("--month", default="jul", choices=MONTHS)
    ap.add_argument("--out", default="treerender.png")
    ap.add_argument("--compare")
    ap.add_argument("--compare-size", type=float, help="generator size of the --compare tree (default --size; vanilla's trees are small, try 2-3)")
    ap.add_argument("--lineup")
    ap.add_argument("--height", type=int, default=1000)
    ap.add_argument("--aa", type=int, default=2)
    ap.add_argument("--layers", type=int, default=3, help="texture layers per leaf block (the game's leaf shapes are denser than one face)")
    ap.add_argument("--exposure", type=float, default=1.35)
    ap.add_argument("--season-map", help="colour map code to use as the season map instead of the species' own "
                    "(vanilla's, or one made by make_colormap.py, e.g. realworldSeasonalWhiteoakAutumn)")
    ap.add_argument("--temp", type=float, default=11.0)
    ap.add_argument("--rain", type=float, default=0.69)
    a = ap.parse_args()
    global SEASON_OVERRIDE
    SEASON_OVERRIDE = a.season_map
    t0 = time.time()
    items = []
    if a.lineup:
        for i, suf in enumerate(("young", "mature", "old")):
            spec = resolve_spec(a.lineup, suf)
            items.append(make_item(spec, f"{a.lineup} {suf}", a.size, a.seed + i, a.month, a.temp, a.rain))
    elif a.tree:
        items.append(make_item(resolve_spec(a.tree), a.tree, a.size, a.seed, a.month, a.temp, a.rain))
    else:
        ap.error("give a tree or --lineup")
    if a.compare:
        items.append(make_item(resolve_spec(a.compare), a.compare, a.compare_size or a.size, a.seed + 10, a.month, a.temp, a.rain))
    world = World(items)
    pals = [it.pal for it in items]
    hmax = max(it.height for it in items)
    margin_top = 56
    if a.view in ("side", "iso"):
        yaw, pitch = (0, 0) if a.view == "side" else (38, -30)
        pad = 1.07
        H = a.height
        cam0 = Camera(yaw, pitch, (world.N[0] / 2, 1 + hmax / 2, world.N[2] / 2), 10, 10, 1)
        zlo, zhi = (world.N[2] / 2 - 8, world.N[2] / 2 + 8)
        corners = np.array([[x, y, z] for x in (0, world.N[0]) for y in (1, hmax + 1) for z in (zlo, zhi)], float)
        rel = corners - cam0.c
        sxs = rel @ cam0.r; sys_ = rel @ cam0.u
        ppb = (H - margin_top - 24) / ((sys_.max() - sys_.min()) * pad)
        Wpx = max(int(math.ceil((sxs.max() - sxs.min()) * ppb + 80)), 360)
        ctr = cam0.c + cam0.r * (sxs.max() + sxs.min()) / 2 + cam0.u * ((sys_.max() + sys_.min()) / 2 + (margin_top - 24) / 2 / ppb)
        cam = Camera(yaw, pitch, ctr, Wpx, H, ppb)
        ground = (1.0, world.N[0] / 2, world.N[2] / 2, world.N[0] / 2 + 6)
    else:
        it = items[0]
        yaw, pitch = (28, -12) if a.view == "closeup" else (25, -8)
        if a.view == "closeup":
            y0 = max(it.ymin, it.crown_base - 3) - it.ymin + 1; span = 14
        else:
            y0 = 1; span = 7
        H = a.height
        ppb = H / span
        Wpx = int(H * 1.25)
        cx, cz = it.cx, it.cz
        cam = Camera(yaw, pitch, (cx, y0 + span / 2, cz), Wpx, H, ppb)
        ground = (1.0, cx, cz, 10) if a.view == "bark" or y0 <= 2 else None
    print(f"grown in {time.time() - t0:.1f}s; rendering {cam.W}x{cam.H} at {cam.ppb:.1f} px/block")
    img = render(world, pals, cam, aa=a.aa, ground=ground, exposure=a.exposure, layers=max(1, min(4, a.layers)))
    im = Image.fromarray((img * 255 + 0.5).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    f = font(22); fs = font(16)
    # labels
    for it in items:
        tcx = ((it.cx - cam.c[0]) * cam.r[0] + (it.cz - cam.c[2]) * cam.r[2]) * cam.ppb + cam.W / 2
        if a.view in ("side", "iso"):
            dr.text((tcx, 8), it.label, fill=(10, 20, 40), font=f, anchor="mt")
            dr.text((tcx, 34), f"{it.height} m tall, crown {it.xmax - it.xmin + 1} m wide", fill=(10, 20, 40), font=fs, anchor="mt")
    pal = items[0].pal
    foot = f"{a.view}, {a.month}, {pal.climate_name} @ {a.temp:g} C rain {a.rain:g}, {pal.season_name} x{pal.weight:.2f}"
    dr.text((8, cam.H - 8), foot, fill=(255, 255, 255), font=fs, anchor="lb", stroke_width=2, stroke_fill=(0, 0, 0))
    if a.view in ("side",) and cam.ppb > 3:
        # height ruler: ticks every 10 m at the left edge
        for m in range(0, hmax + 1, 10):
            yy = cam.H / 2 - (m + 1 - cam.c[1]) * cam.ppb
            dr.line([(0, yy), (14, yy)], fill=(0, 0, 0), width=2)
            dr.text((18, yy), f"{m}", fill=(0, 0, 0), font=fs, anchor="lm")
    im.save(a.out)
    print(f"wrote {a.out} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
