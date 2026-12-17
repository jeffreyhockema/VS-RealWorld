"""Offline TEXTURED tree renderer with the REAL block shapes. treerender.py draws every leaf block as a textured cube; this
draws what the game draws: the shape JSON of the leaves block (angled and crossed planes that reach past the block, a palm's
fan crown, a hanging frond skirt, flower elements with their own colour map), with the block's textures and the tint the
shader would give each element. Grows the tree with treepreview.py's port of vanilla's TreeGen. Seconds to a minute per
render, so leaf shapes, textures and colour maps can be iterated before a slow in-game check (docs/VEGETATION.md).

    tools/.venv/Scripts/python.exe tools/assets/shaperender.py <tree> [options]

<tree>  as in treerender.py: a species id (its <id>-mature treegen), "realworldassets:<name>" / "game:<name>", or a JSON
        path. Vanilla's oak is game:englishoak ("game:oak" is mapped to it).
options
  --view side|iso        side (default) or 3/4 from above
  --lineup <id>          <id>-young, -mature, -old side by side (those that exist), heights labelled, sky and ground
  --compare spec[@size]  adds another generator at the same scale (repeatable), e.g. --compare game:englishoak@2
  --block <code>         ONE block alone from 4 angles (side, 45 degrees, top, below) with the 1 m cube outlined, to judge a
                         leaf shape: realworldassets:leaves-grown-joshuatree, game:leaves-grown-oak, ...; also any plant block of a
                         blocktypes/**/<family>.json: realworldassets:wildflower-lupine, realworldassets:shrub-bitterbrush (the code's
                         parts fill the family's variantgroups in order)
                         (--variant N picks the shape alternate / texture variant; default from --seed)
  --month jul            season column of the colour maps;  --months apr,jul,oct  the same picture for several months, side by side
  --temp 11 --rain 0.69  the climate colour map sample point (as treerender.py)
  --no-rwtint            vanilla's shader (no Real World mild-winter patch); default is Real World's (src/Climate/ShaderTint.cs)
  --size 1.0 --seed 7    generator size and seed;  --out file.png;  --height 1000 (px; per panel for --block);  --aa 2;  --exposure

Blocks are resolved from the generator's treeBlocks (logBlockCode, leavesBlockCode, leavesBranchyBlockCode): our blocktypes
(realworldassets/assets/realworldassets/blocktypes/tree/<wood>/{log,leaves,leavesbranchy}.json) or vanilla's (plant/leaves/normal.json
and branchy.json, the code's wood filling {wood}); the shape, its alternates, the block's textures over the shape's, wildcards
and alternates picked per block by a hash, UVs in the shape's texture units, face rotation, enabled:false faces skipped.

Tint, per ELEMENT: its own climateColorMap / seasonColorMap if it has them, else the block's; none at all means untinted (twigs,
dead fronds). tint = mix(climate sample, season sample, seasonWeight) times the texture; the season row is chosen per block and
the column by month, as treerender.py. Real World's shader patch multiplies seasonWeight by (1 - mild * winter) for season maps
not flagged deciduous (winter from December to mid May; mild = tempNow / 5 clamped, tempNow = --temp less a +-8 C sine, coldest
mid January), so an evergreen stays green in a mild winter while a flagged map (vanilla's list in RealClimate.cs, or a patch
with realworldDeciduous) keeps its winter tint, e.g. white flower elements on a deciduous custom map stay white in April.

What it is not: orthographic software rasteriser with a z-buffer and alpha test (< 0.5 discarded), one sun plus ambient and a
crown-depth darkening in place of the game's light, no wind, shadows, fog or bloom; shade:false faces get no directional shading;
gradientShade, windMode, renderPass, zOffset are ignored; the colour is tuned by eye like treerender.py's (--exposure). Good for
judging shapes, textures and tints; not a pixel match.
"""
import argparse
import glob
import math
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import treepreview as tp  # noqa: E402
import treerender as trr  # noqa: E402
from vsjson import load  # noqa: E402

MONTHS = trr.MONTHS
VSROOT = trr.VSROOT
SUN = trr.SUN
AMB_COL, SUN_COL = trr.AMB_COL, trr.SUN_COL
LEAF_GAIN, LEAF_DESAT, LEAF_LIFT = trr.LEAF_GAIN, trr.LEAF_DESAT, trr.LEAF_LIFT
D2R = math.pi / 180
FACE_DEF = {  # BL, BR, TR, TL seen from outside (the game's cube tessellation); uv [u1,v1,u2,v2]: BL=(u1,v2) BR=(u2,v2) TR=(u2,v1)
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
FALLBACK_DECIDUOUS = ["seasonalOak", "seasonalLarch", "seasonalBirch", "seasonalMaple", "seasonalWalnut", "seasonalCrimsonKingMaple",
                      "seasonalEaglefern"]
WARNED = set()


def warn(msg):
    if msg not in WARNED:
        WARNED.add(msg)
        print("warning:", msg)


# -------------------------------------------------------------------------------------------------------------- matrices
def rx(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], float)


def ry(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], float)


def rz(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)


def tm(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


# ------------------------------------------------------------------------------------------------------------ asset lookup
def split_dom(ref, default="game"):
    return ref.partition(":")[::2] if ":" in ref else (default, ref)


def find_asset(sub, ref, ext=".json"):
    """Path of "domain:path" under <sub> (shapes, blocktypes): our two mods for our domains, else vanilla's survival then game."""
    dom, path = split_dom(ref)
    roots = [d / sub for d in tp.OWN_DIRS] if dom in tp.OWN else [VSROOT / "survival" / sub, VSROOT / "game" / sub]
    for r in roots:
        p = r / (path + ext)
        if p.exists():
            return p
    return None


_shape_cache = {}


def load_shape(ref):
    if ref not in _shape_cache:
        p = find_asset("shapes", ref)
        _shape_cache[ref] = load(p) if p else None
        if p is None:
            warn(f"shape not found: {ref}")
    return _shape_cache[ref]


class Tex:
    """A texture with a premultiplied mip chain (alpha-tested leaves stay full when shrunk)."""
    _cache = {}

    def __init__(self, path):
        a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255.0
        a = a.copy()
        a[..., :3] *= a[..., 3:4]
        self.levels = [a]
        while min(a.shape[:2]) > 2 and len(self.levels) < 6:
            h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
            a = (a[:h:2, :w:2] + a[1:h:2, :w:2] + a[:h:2, 1:w:2] + a[1:h:2, 1:w:2]) / 4
            self.levels.append(a)
        self.h, self.w = self.levels[0].shape[:2]

    @classmethod
    def get(cls, path):
        if path not in cls._cache:
            cls._cache[path] = cls(path)
        return cls._cache[path]

    @classmethod
    def solid(cls, rgb):
        t = cls.__new__(cls)
        t.levels = [np.concatenate([np.array(rgb, np.float32), [1.0]]).reshape(1, 1, 4)]
        t.h = t.w = 1
        return t


def tex_candidates(ref):
    """All files a texture reference stands for (wildcard expanded), [] if none."""
    try:
        return trr.tex_files(ref)
    except FileNotFoundError:
        warn(f"texture not found: {ref}")
        return []


def entry_files(entry):
    """A block texture entry {base, alternates, rotation} or a plain reference -> (files, rotation)."""
    if isinstance(entry, str):
        return tex_candidates(entry), 0
    refs = [entry["base"]] + [a["base"] for a in entry.get("alternates", []) if "base" in a]
    files = []
    for r in refs:
        files += tex_candidates(r)
    return files, int(entry.get("rotation", 0))


# --------------------------------------------------------------------------------------------------------------- shapes
class Template:
    """A shape's quads, in block units (rotated by the block's shape rotation), plus per-quad data."""

    def __init__(self):
        self.pts, self.nrm, self.uv, self.rot, self.code = [], [], [], [], []
        self.thin, self.dirs, self.clim, self.seas = [], [], [], []
        self.textures = {}   # the shape's own: code -> reference

    def finish(self):
        self.pts = np.array(self.pts, float).reshape(-1, 4, 3)
        self.nrm = np.array(self.nrm, float).reshape(-1, 3)
        self.uv = np.array(self.uv, float).reshape(-1, 4)
        self.rot = np.array(self.rot, int)
        self.thin = np.array(self.thin, bool)
        self.dirs = np.array(self.dirs, bool)
        return self


_tmpl_cache = {}


def template_for(shape, rotx=0, roty=0, rotz=0, key=None):
    if key is not None and key in _tmpl_cache:
        return _tmpl_cache[key]
    t = Template()
    t.textures = {k: (v if isinstance(v, str) else v.get("base")) for k, v in (shape.get("textures") or {}).items()}
    sw, sh = shape.get("textureWidth", 16), shape.get("textureHeight", 16)
    sizes = shape.get("textureSizes") or {}
    block = tm(8, 8, 8) @ rx(rotx) @ ry(roty) @ rz(rotz) @ tm(-8, -8, -8)

    def walk(els, pm):
        for e in els:
            o = e.get("rotationOrigin", [0, 0, 0])
            fr, to = e["from"], e["to"]
            m = tm(*o) @ rx(e.get("rotationX", 0)) @ ry(e.get("rotationY", 0)) @ rz(e.get("rotationZ", 0)) @ tm(fr[0] - o[0], fr[1] - o[1], fr[2] - o[2])
            w = pm @ m
            size = [to[i] - fr[i] for i in range(3)]
            thin = min(abs(s) for s in size) < 1e-3
            for f, fd in (e.get("faces") or {}).items():
                if fd.get("enabled", True) is False:
                    continue
                tref = fd.get("texture")
                if not tref or tref in ("#none", "none"):
                    continue
                code = tref.lstrip("#")
                tw, th = sizes.get(code, [sw, sh])
                uv = fd.get("uv") or [0, 0, tw, th]
                wb = block @ w
                t.pts.append([(wb @ np.array([c[0] * size[0], c[1] * size[1], c[2] * size[2], 1.0]))[:3] / 16.0 for c in FACE_DEF[f]])
                n = wb[:3, :3] @ np.array(NORMAL[f], float)
                t.nrm.append(n / (np.linalg.norm(n) + 1e-9))
                t.uv.append([uv[0] / tw, uv[1] / th, uv[2] / tw, uv[3] / th])
                t.rot.append(int(fd.get("rotation", 0)))
                t.code.append(code)
                t.thin.append(thin)
                t.dirs.append(bool(e.get("shade", True)))
                t.clim.append(e.get("climateColorMap"))
                t.seas.append(e.get("seasonColorMap"))
            if e.get("children"):
                walk(e["children"], w)

    walk(shape.get("elements") or [], np.eye(4))
    t.finish()
    if key is not None:
        _tmpl_cache[key] = t
    return t


def cube_shape(faces):
    return {"textureWidth": 16, "textureHeight": 16, "elements": [
        {"name": "cube", "from": [0, 0, 0], "to": [16, 16, 16], "faces": {f: {"texture": "#" + f, "uv": [0, 0, 16, 16]} for f in faces}}]}


# ------------------------------------------------------------------------------------------------------------ block defs
def subst(v, wood):
    if isinstance(v, str):
        return v.replace("{wood}", wood)
    if isinstance(v, dict):
        return {k: subst(x, wood) for k, x in v.items()}
    if isinstance(v, list):
        return [subst(x, wood) for x in v]
    return v


def plant_block_json(dom, parts, name):
    """Any other block of a family file blocktypes/**/<family>.json (flowers, shrubs, grasses, ferns, ...), ours or vanilla's, with
    its variant groups filled in from the code's parts: --block realworldassets:wildflower-lupine, game:flower-cornflower-free.
    -> (json, name, "") or None. Drawn like a leaf block (shape alternates, textures over the shape's, colour maps)."""
    roots = [d / "blocktypes" for d in tp.OWN_DIRS] if dom in tp.OWN else [VSROOT / "survival" / "blocktypes", VSROOT / "game" / "blocktypes"]
    for r in roots:
        for p in sorted(r.rglob(parts[0] + ".json")):
            d = load(p)
            vals = {}
            for i, g in enumerate(d.get("variantgroups") or []):
                if "code" in g and i + 1 < len(parts):
                    vals[g["code"]] = parts[i + 1]
            return qualify(subst_vars(d, vals), dom), name, ""
    return None


def qualify(v, dom):
    """The game reads a block's domain-less "base" references (textures, shapes) in the block's own domain."""
    if isinstance(v, dict):
        return {k: (f"{dom}:{x}" if k == "base" and isinstance(x, str) and ":" not in x else qualify(x, dom)) for k, x in v.items()}
    if isinstance(v, list):
        return [qualify(x, dom) for x in v]
    return v


def subst_vars(v, vals):
    if isinstance(v, str):
        for k, x in vals.items():
            v = v.replace("{" + k + "}", x)
        return v
    if isinstance(v, dict):
        return {k: subst_vars(x, vals) for k, x in v.items()}
    if isinstance(v, list):
        return [subst_vars(x, vals) for x in v]
    return v


def find_block_json(code):
    """-> (json, code without domain, wood) or None."""
    dom, name = split_dom(code)
    parts = name.split("-")
    wood = parts[2] if len(parts) > 2 else parts[-1]
    if dom in tp.OWN:
        for d in tp.OWN_DIRS:
            p = d / "blocktypes" / "tree" / wood / (parts[0] + ".json")
            if p.exists():
                return load(p), name, wood
        return plant_block_json(dom, parts, name)
    if parts[0] not in ("leaves", "leavesbranchy", "leavesbranchystatic"):
        return plant_block_json(dom, parts, name)
    vp = {"leaves": "plant/leaves/normal", "leavesbranchy": "plant/leaves/branchy", "leavesbranchystatic": "plant/leaves/branchy-birch-static"}
    if parts[0] in vp:
        p = find_asset("blocktypes", "game:" + vp[parts[0]])
        if p:
            return load(p), name, wood
    return None


class LeafDef:
    """A leaves / branchy block: shape variants, textures, block-level colour maps."""

    def __init__(self, code):
        self.code = code
        self.fallback = False
        self.variants = []     # (shape ref, rotateX, rotateY, rotateZ)
        self.textures = {}     # code -> reference or entry
        self.climate = self.season = None
        if code.startswith("shape:"):   # a bare shape file (e.g. shape:game:block/plant/ferntree/foliage), no block maps
            self.variants = [(code[6:], 0, 0, 0)]
            return
        found = find_block_json(code)
        if not found:
            warn(f"block not found: {code}; drawing cubes")
            self.fallback = True
            self.textures = {"all": f"block/plant/leaves/large/oak*"}
            return
        d, name, wood = found
        d = subst(d, wood)
        sh = trr.by_type(d, "shape", name)
        if not sh:
            warn(f"{code}: no shape; drawing cubes")
            self.fallback = True
        else:
            base = sh.get("base") or trr.by_type(sh, "base", name)
            for alt in [{}] + list(sh.get("alternates", [])):
                self.variants.append((alt.get("base", base), alt.get("rotateX", sh.get("rotateX", 0)) if alt else sh.get("rotateX", 0),
                                      alt.get("rotateY", sh.get("rotateY", 0)) if alt else sh.get("rotateY", 0), alt.get("rotateZ", sh.get("rotateZ", 0)) if alt else sh.get("rotateZ", 0)))
        tx = trr.by_type(d, "textures", name) or {}
        for k in {kk[:-6] if kk.endswith("ByType") else kk for kk in tx}:
            v = trr.by_type(tx, k, name)
            if v is not None:
                self.textures[k] = v
        self.climate = trr.by_type(d, "climateColorMap", name)
        self.season = trr.by_type(d, "seasonColorMap", name)
        if self.fallback and "largeleaves" in self.textures:
            self.textures["all"] = self.textures["largeleaves"]


class LogDef:
    def __init__(self, code):
        self.code = code
        self.json = None
        found = find_block_json(code) if split_dom(code)[0] in tp.OWN else None
        if found:
            self.json, self.name, self.wood = found
            self.json = subst(self.json, self.wood)
            self.textures = trr.by_type(self.json, "textures", self.name)
        else:
            dom, name = split_dom(code)
            parts = name.split("-")
            self.wood = parts[2] if len(parts) > 2 else "oak"
            self.name = name

    def face_entries(self, axis):
        """face -> (files, rotation) for the block with the given axis (ud/ns/we)."""
        out = {}
        if self.json is not None:
            name = "-".join(self.name.split("-")[:-1] + [axis])
            t = trr.by_type(self.json, "textures", name) or {}
            for f in FACE_DEF:
                e = t.get(f) or t.get("all")
                out[f] = entry_files(e) if e else ([], 0)
            return out
        w = self.wood
        bark, barkh, end = f"block/wood/bark/{w}", f"block/wood/bark/{w}-h", f"block/wood/treetrunk/{w}"
        if not trr.tex_try(barkh):
            barkh = bark
        endaxis = {"ud": ("up", "down"), "ns": ("north", "south"), "we": ("east", "west")}[axis]
        for f in FACE_DEF:
            ref = end if f in endaxis else (bark if axis == "ud" else barkh)
            out[f] = (tex_candidates(ref), 0)
        return out


# ------------------------------------------------------------------------------------------------------------------ tint
def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def deciduous_maps():
    names = set(FALLBACK_DECIDUOUS)
    try:
        txt = (tp.REPO / "src" / "Climate" / "RealClimate.cs").read_text(encoding="utf-8")
        m = re.search(r"DeciduousSeasonMaps\s*=\s*\{(.*?)\};", txt, re.S)
        if m:
            names = set(re.findall(r'"(\w+)"', re.sub(r"//[^\n]*", "", m.group(1))))
    except OSError:
        pass
    for p in sorted(f for d in tp.OWN_DIRS for f in (d / "patches").glob("*.json")):
        for e in load(p):
            v = e.get("value", {})
            if e.get("file") == "game:config/colormaps.json" and v.get("realworldDeciduous") is True and "code" in v:
                names.add(v["code"])
    return names


class Tinter:
    """The shader's tint for a (climate map, season map) pair, per block hash, at one month and climate."""

    def __init__(self, month, temp, rain, rw=True):
        self.month, self.temp, self.rain, self.rw = month, temp, rain, rw
        self.sr = (MONTHS.index(month) + 0.5) / 12
        self.tr = min(1.0, max(0.0, (temp + 20) / 60))
        xr = self.tr * 255
        self.w0 = float(min(1, max(0, 0.5 - math.cos(xr / 42.0) / 2.3 + max(0, 128 - xr) / 512 - max(0, xr - 130) / 200)))
        sr = self.sr
        self.now = temp - 8 * math.cos(2 * math.pi * (sr - 0.5 / 12))
        self.mild = min(1.0, max(0.0, self.now / 5))
        rwfrom = 0.917
        self.winter = smoothstep(rwfrom - 0.04, rwfrom + 0.02, sr) if sr >= rwfrom - 0.04 else 1 - smoothstep(0.40, 0.47, sr)
        self.deciduous = deciduous_maps()
        self._tab = {}
        self._miss = set()

    def table(self, climate, season):
        """[8 columns, 16 rows, 3] tints or None when the pair is empty."""
        if not climate and not season:
            return None
        key = (climate, season)
        if key in self._tab:
            return self._tab[key]
        clim = np.ones(3, np.float32)
        try:
            if climate:
                cm = trr.colormap_image(climate)
                n = cm.shape[0] - 8
                x = int(round(self.tr * (n - 1))) + 4
                y = int(round(min(1, max(0, self.rain)) * (n - 1))) + 4
                clim = cm[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0)
            if season:
                sm = trr.colormap_image(season)
                w = self.w0
                if self.rw and season not in self.deciduous:
                    w *= 1 - self.mild * self.winter
                cols = np.stack([sm[:, int(min(0.99, self.sr + k / 8 * 0.05) * sm.shape[1])] for k in range(8)])  # [8,16,3]
                tab = clim * (1 - w) + cols * w
            else:
                tab = np.broadcast_to(clim, (8, 16, 3))
        except (KeyError, FileNotFoundError):
            warn(f"colour map not found: {climate} / {season}; untinted")
            tab = None
        self._tab[key] = tab
        return tab

    def rgb(self, climate, season, h):
        tab = self.table(climate, season)
        if tab is None:
            return None
        row = int(np.clip((((h >> 9) & 255) / 255.0 - 0.5) * 0.5 + 0.56, 0, 0.9999) * 16)
        return tab[(h >> 17) & 7, row]


# --------------------------------------------------------------------------------------------------------------- records
class Records:
    def __init__(self):
        self.P, self.N, self.UV, self.ROT, self.TEX = [], [], [], [], []
        self.TINT, self.TINTED, self.DIR, self.THIN, self.LIGHT = [], [], [], [], []

    def finish(self):
        c = lambda l, shape: np.concatenate(l).reshape(shape) if l else np.zeros((0,) + shape[1:])  # noqa: E731
        self.P = c(self.P, (-1, 4, 3)); self.N = c(self.N, (-1, 3)); self.UV = c(self.UV, (-1, 4))
        self.ROT = np.concatenate(self.ROT) if self.ROT else np.zeros(0, int)
        self.TINT = np.array(self.TINT, np.float32).reshape(-1, 3)
        self.TINTED = np.array(self.TINTED, bool); self.DIR = np.concatenate(self.DIR) if self.DIR else np.zeros(0, bool)
        self.THIN = np.concatenate(self.THIN) if self.THIN else np.zeros(0, bool)
        self.LIGHT = np.array(self.LIGHT, np.float32)
        return self

    def shift(self, dx, dy, dz):
        self.P = self.P + np.array([dx, dy, dz])


def bhash(x, y, z):
    h = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791)
    h &= 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5bd1e995) & 0xFFFFFFFF
    h ^= h >> 15
    return h


def light_field(blocks):
    ks = list(blocks)
    mn = np.min(ks, 0)
    dims = np.max(ks, 0) - mn + 1
    occ = np.zeros(dims, np.float32); leaf = np.zeros(dims, np.float32)
    for k, b in blocks.items():
        i = tuple(np.array(k) - mn)
        occ[i] = 1
        if b != 0:
            leaf[i] = 1
    X, Y, Z = dims
    above = np.cumsum(leaf[:, ::-1, :], axis=1)[:, ::-1, :] - leaf
    p = np.pad(above, ((2, 2), (0, 0), (2, 2)), mode="edge")
    blur = sum(p[i:i + X, :, j:j + Z] for i in range(5) for j in range(5)) / 25.0
    po = np.pad(occ, 1)
    nb = sum(po[i:i + X, j:j + Y, k:k + Z] for i in range(3) for j in range(3) for k in range(3)) - occ
    lit = np.clip(np.exp(-0.17 * blur) * (1.0 - 0.45 * (nb / 26.0)), 0.18, 1.0)
    return lambda k: float(lit[tuple(np.array(k) - mn)])


def add_template(rec, tmpl, origin, h, defn, tinter, tex_for, light, variant_key=None):
    """Append the quads of a template at a block origin. tex_for(code) -> (Tex, extra rotation) or None."""
    n = len(tmpl.code)
    keep = []
    texs, rots = [], []
    cache = {}
    for i in range(n):
        c = tmpl.code[i]
        if c not in cache:
            cache[c] = tex_for(c)
        tt = cache[c]
        if tt is None:
            continue
        keep.append(i); texs.append(tt[0]); rots.append(tt[1])
    if not keep:
        return
    keep = np.array(keep)
    tint_cache = {}
    for i, tt in zip(keep, texs):
        pair = (tmpl.clim[i] or (defn.climate if defn else None), tmpl.seas[i] or (defn.season if defn else None))
        if pair not in tint_cache:
            tint_cache[pair] = tinter.rgb(pair[0], pair[1], h)
        rgb = tint_cache[pair]
        rec.TEX.append(tt)
        rec.TINTED.append(rgb is not None)
        rec.TINT.append(rgb if rgb is not None else (1, 1, 1))
    rec.P.append(tmpl.pts[keep] + np.array(origin, float))
    rec.N.append(tmpl.nrm[keep]); rec.UV.append(tmpl.uv[keep])
    rec.ROT.append((tmpl.rot[keep] + np.array(rots)) % 360)
    rec.DIR.append(tmpl.dirs[keep]); rec.THIN.append(tmpl.thin[keep])
    rec.LIGHT += [light] * len(keep)


def pick(files, h):
    return files[(h >> 8) % len(files)] if files else None


class Item:
    def __init__(self, label, cfg, size, seed, variant=None):
        self.label = label
        axes = {}
        self.blocks, self.S = tp.grow(cfg, size, seed, axes=axes)
        self.axes = axes
        if not self.blocks:
            raise SystemExit(f"{label}: grew no blocks")
        tb = tp.ci(cfg, "treeBlocks", {}) or {}
        logc = tp.ci(tb, "logBlockCode", "log-grown-oak-ud")
        wood = split_dom(logc)[1].split("-")[2]
        dom = split_dom(logc, "")[0] if ":" in logc else ""
        leafc = tp.ci(tb, "leavesBlockCode", None) or (f"{dom}:" if dom else "") + f"leaves-grown-{wood}"
        brc = tp.ci(tb, "leavesBranchyBlockCode", None) or (f"{dom}:" if dom else "") + f"leavesbranchy-grown-{split_dom(leafc)[1].split('-')[2]}"
        self.log = LogDef(logc)
        self.leaf = {2: LeafDef(leafc), 1: LeafDef(brc) if brc != leafc else None}
        self.leaf[1] = self.leaf[1] or self.leaf[2]
        ys = [k[1] for k in self.blocks]
        self.ymin, self.ymax = min(ys), max(ys)
        self.height = self.ymax - self.ymin + 1
        xs = [k[0] for k in self.blocks]; zs = [k[2] for k in self.blocks]
        self.width = max(xs) - min(xs) + 1
        logs = [k for k, b in self.blocks.items() if b == 0 and k[1] == self.ymin]
        self.tx = (sum(k[0] for k in logs) / len(logs) if logs else (min(xs) + max(xs)) / 2) + 0.5
        self.tz = (sum(k[2] for k in logs) / len(logs) if logs else (min(zs) + max(zs)) / 2) + 0.5
        self.variant = variant
        self.light = light_field(self.blocks)

    def records(self, tinter):
        rec = Records()
        shape_dir = {}
        for pos, kind in self.blocks.items():
            h = bhash(*pos)
            lt = self.light(pos)
            origin = (pos[0] - self.tx, pos[1] - self.ymin, pos[2] - self.tz)
            if kind == 0:
                self._log(rec, pos, origin, h, lt, tinter)
            else:
                self._leaf(rec, self.leaf[kind], origin, h, lt, tinter, self.variant)
        return rec.finish()

    def _log(self, rec, pos, origin, h, lt, tinter):
        axis = self.axes.get(pos, "ud")
        ents = self.log.face_entries(axis)
        tmpl = template_for(cube_shape(list(FACE_DEF)), key=("cube",))
        picked = {}

        def tex_for(code):
            files, rot = ents[code]
            f = pick(files, h)
            if f is None:
                warn(f"log {self.log.code}: no texture for {code}; brown")
                return Tex.solid((0.35, 0.22, 0.13)), 0
            return Tex.get(f), rot
        add_template(rec, tmpl, origin, h, None, tinter, tex_for, lt)

    def _leaf(self, rec, d, origin, h, lt, tinter, variant):
        if d.fallback or not d.variants:
            tmpl = template_for(cube_shape(list(FACE_DEF)), key=("cube",))
            ref = d.textures.get("all") or d.textures.get("largeleaves")

            def tex_for(code):
                f = pick(entry_files(ref)[0], h) if ref else None
                return (Tex.get(f), 0) if f else None
            add_template(rec, tmpl, origin, h, d, tinter, tex_for, lt)
            return
        vi = (h % len(d.variants)) if variant is None else variant % len(d.variants)
        base, rotx, roty, rotz = d.variants[vi]
        shape = load_shape(base)
        if shape is None:
            return
        tmpl = template_for(shape, rotx, roty, rotz, key=(base, rotx, roty, rotz))

        def tex_for(code):
            ref = d.textures.get(code) or tmpl.textures.get(code)
            if ref is None:
                warn(f"{d.code}: texture #{code} undefined in {base}")
                return None
            files, rot = entry_files(ref)
            f = pick(files, h)
            return (Tex.get(f), rot) if f else None
        add_template(rec, tmpl, origin, h, d, tinter, tex_for, lt)


# --------------------------------------------------------------------------------------------------------------- render
def render(rec, cam, aa, exposure, bg_fn, log=print):
    """-> float RGB [H,W,3]. cam is trr.Camera; rec.P in world coordinates."""
    t0 = time.time()
    W, H, ppb = cam.W * aa, cam.H * aa, cam.ppb * aa
    n = len(rec.P)
    rel = rec.P - cam.c
    A = rel @ cam.r * ppb + W / 2
    B = H / 2 - rel @ cam.u * ppb
    Dp = rel @ cam.d
    facing = np.einsum("ij,j->i", rec.N, cam.d)
    cull = (~rec.THIN) & (facing > 0.02)
    zb = np.full((H, W), np.inf, np.float32)
    col = np.zeros((H, W, 3), np.float32)
    hit = np.zeros((H, W), bool)
    amb = 0.55
    drawn = 0
    for i in range(n):
        if cull[i]:
            continue
        a, b, dp = A[i], B[i], Dp[i]
        es0, es1 = a[1] - a[0], b[1] - b[0]
        et0, et1 = a[3] - a[0], b[3] - b[0]
        det = es0 * et1 - es1 * et0
        if abs(det) < 1e-6:
            continue
        x0, x1 = max(0, int(math.floor(a.min()))), min(W, int(math.ceil(a.max())) + 1)
        y0, y1 = max(0, int(math.floor(b.min()))), min(H, int(math.ceil(b.max())) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        gx = (np.arange(x0, x1) + 0.5 - a[0])[None, :]
        gy = (np.arange(y0, y1) + 0.5 - b[0])[:, None]
        s = (gx * et1 - gy * et0) / det
        t = (-gx * es1 + gy * es0) / det
        inside = (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
        d = dp[0] + (dp[1] - dp[0]) * s + (dp[3] - dp[0]) * t
        mask = inside & (d < zb[y0:y1, x0:x1])
        ys, xs = np.nonzero(mask)
        if ys.size == 0:
            continue
        sv, tv = s[ys, xs], t[ys, xs]
        r = int(rec.ROT[i])
        if r == 90:
            sv, tv = tv, 1 - sv
        elif r == 180:
            sv, tv = 1 - sv, 1 - tv
        elif r == 270:
            sv, tv = 1 - tv, sv
        u1, v1, u2, v2 = rec.UV[i]
        tex = rec.TEX[i]
        u = u1 + sv * (u2 - u1)
        v = v2 - tv * (v2 - v1)
        # mip level from texels per pixel
        tpx = max(abs(u2 - u1) * tex.w / max(math.hypot(es0, es1), 1e-3), abs(v2 - v1) * tex.h / max(math.hypot(et0, et1), 1e-3))
        lvl = int(min(len(tex.levels) - 1, max(0, math.floor(math.log2(max(tpx, 1e-3)) + 0.25))))
        arr = tex.levels[lvl]
        hh, ww = arr.shape[:2]
        ix = np.clip((u * ww).astype(np.int64), 0, ww - 1)
        iy = np.clip((v * hh).astype(np.int64), 0, hh - 1)
        px = arr[iy, ix]
        al = px[:, 3]
        ok = al >= 0.5
        if not ok.any():
            continue
        rgb = px[ok, :3] / np.maximum(al[ok], 1e-4)[:, None]
        ys, xs = ys[ok], xs[ok]
        nrm = rec.N[i]
        if rec.THIN[i] and facing[i] > 0:
            nrm = -nrm
        lam = max(0.0, float(nrm @ SUN)) if rec.DIR[i] else 0.6
        shade = (amb * AMB_COL + (1 - amb) * lam * SUN_COL) * ((0.4 + 0.6 * rec.LIGHT[i]) * exposure)
        c = rgb * rec.TINT[i] * shade
        if rec.TINTED[i]:
            c = c * LEAF_GAIN
            lum = c.mean(1, keepdims=True)
            c = c * (1 - LEAF_DESAT) + lum * LEAF_DESAT + LEAF_LIFT
        col[ys + y0, xs + x0] = c
        zb[ys + y0, xs + x0] = d[ys, xs]
        hit[ys + y0, xs + x0] = True
        drawn += 1
    log(f"  {n} quads ({drawn} drawn) in {time.time() - t0:.1f}s")
    bg = bg_fn(W, H, ppb)
    out = np.where(hit[..., None], col, bg)
    if aa > 1:
        out = out.reshape(cam.H, aa, cam.W, aa, 3).mean((1, 3))
    return np.clip(out, 0, 1)


# ------------------------------------------------------------------------------------------------------------------ CLI
def resolve(spec, suffix="mature"):
    s = trr.resolve_spec(spec, suffix)
    if s.startswith("game:") and not os.path.exists(s):
        name = s[5:]
        if not (tp.VS / "worldgen" / "treegen" / f"{name}.json").exists():
            alias = {"oak": "englishoak"}.get(name)
            if alias:
                print(f"note: game:{name} does not exist, using game:{alias}")
                return "game:" + alias
    return s


def make_item(spec, label, size, seed):
    cfg, _ = tp.load_gen(spec)
    return Item(label, cfg, size, seed)


def font(size):
    return trr.font(size)




def render_trees(items, a, month, tinter):
    """-> PIL image of the items side by side at a month."""
    t0 = time.time()
    recs = [it.records(tinter) for it in items]
    gap = 3.0
    x = 0.0
    for it, r in zip(items, recs):
        mn, mx = r.P[..., 0].min(), r.P[..., 0].max()
        r.shift(x - mn, 0, 0)
        it.cx = x - mn
        x += mx - mn + gap
    allp = np.concatenate([r.P.reshape(-1, 3) for r in recs])
    if a.view == "iso":
        yaw, pitch = 38, -30
    else:
        yaw, pitch = 0, 0
    H = a.height
    mt, mb = 56, 24
    cam0 = trr.Camera(yaw, pitch, (0, 0, 0), 10, 10, 1)
    rel = np.vstack([allp, [[allp[:, 0].mean(), 0, allp[:, 2].mean()]]]) - cam0.c
    sxs, sys_ = rel @ cam0.r, rel @ cam0.u
    ppb = (H - mt - mb) / ((sys_.max() - sys_.min()) * 1.04)
    Wpx = max(int(math.ceil((sxs.max() - sxs.min()) * ppb + 80)), 360)
    ctr = cam0.c + cam0.r * (sxs.max() + sxs.min()) / 2 + cam0.u * ((sys_.max() + sys_.min()) / 2 + (mt - mb) / 2 / ppb)
    cam = trr.Camera(yaw, pitch, ctr, Wpx, H, ppb)
    cx, cz = (allp[:, 0].min() + allp[:, 0].max()) / 2, allp[:, 2].mean()
    ground = (0.0, cx, cz, (allp[:, 0].max() - allp[:, 0].min()) / 2 + 6)
    print(f"  {month}: built records in {time.time() - t0:.1f}s; {sum(len(r.P) for r in recs)} quads; {cam.W}x{cam.H} at {cam.ppb:.1f} px/block")
    merged = Records()
    merged.P = np.concatenate([r.P for r in recs]); merged.N = np.concatenate([r.N for r in recs])
    merged.UV = np.concatenate([r.UV for r in recs]); merged.ROT = np.concatenate([r.ROT for r in recs])
    merged.TINT = np.concatenate([r.TINT for r in recs]); merged.TINTED = np.concatenate([r.TINTED for r in recs])
    merged.DIR = np.concatenate([r.DIR for r in recs]); merged.THIN = np.concatenate([r.THIN for r in recs])
    merged.LIGHT = np.concatenate([r.LIGHT for r in recs]); merged.TEX = [t for r in recs for t in r.TEX]
    img = render(merged, cam, a.aa, a.exposure, lambda W, H, p: trr.background(cam, W, H, p, ground, None, True))
    im = Image.fromarray((img * 255 + 0.5).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    f, fs = font(22), font(16)
    for it in items:
        tcx = ((it.cx - cam.c[0]) * cam.r[0] + (0 - cam.c[2]) * cam.r[2]) * cam.ppb + cam.W / 2
        dr.text((tcx, 8), it.label, fill=(10, 20, 40), font=f, anchor="mt")
        dr.text((tcx, 34), f"{it.height} m tall, crown {it.width} m wide", fill=(10, 20, 40), font=fs, anchor="mt")
    if a.view == "side" and cam.ppb > 3:
        hmax = max(it.height for it in items)
        step = 10 if hmax > 14 else 5 if hmax > 6 else 1
        for m in range(0, hmax + 1, step):
            yy = cam.H / 2 - (m - cam.c[1]) * cam.ppb
            dr.line([(0, yy), (14, yy)], fill=(0, 0, 0), width=2)
            dr.text((18, yy), f"{m}", fill=(0, 0, 0), font=fs, anchor="lm")
    return im, cam


def footer(im, text):
    dr = ImageDraw.Draw(im)
    dr.text((8, im.height - 8), text, fill=(255, 255, 255), font=font(16), anchor="lb", stroke_width=2, stroke_fill=(0, 0, 0))


def tint_desc(items, tinter, a):
    d = items[0].leaf[2]
    return f"{a.view}, {tinter.month}, {d.climate} @ {a.temp:g} C rain {a.rain:g}, {d.season} x{tinter.w0:.2f}" + \
        ((f" winter x{1 - tinter.mild * tinter.winter:.2f}" if d.season not in tinter.deciduous else " deciduous") + f" (now {tinter.now:.0f} C)" if tinter.rw else " (vanilla tint)")


def render_block(code, a, tinter):
    """One block from 4 angles in a 2x2 sheet."""
    cfg = {"treeBlocks": {}}
    it = Item.__new__(Item)
    it.label = code
    dom, name = split_dom(code)
    fake = (f"{dom}:" if ":" in code else "") + name
    kind = "shape" if code.startswith("shape:") else name.split("-")[0]
    if kind == "shape":
        fake = code
    it.axes = {(0, 0, 0): "ud"}
    it.blocks = {(0, 0, 0): 0 if kind == "log" else 2}
    it.tx = it.tz = 0.5; it.ymin = 0
    it.log = LogDef(fake) if kind == "log" else None
    it.leaf = {1: None, 2: LeafDef(fake) if kind != "log" else None}
    it.variant = a.variant
    it.light = lambda k: 1.0
    h = bhash(a.seed, 1, 2)
    rec = Records()
    if kind == "log":
        it._log(rec, (0, 0, 0), (-0.5, 0, -0.5), h, 1.0, tinter)
    else:
        it._leaf(rec, it.leaf[2], (-0.5, 0, -0.5), h, 1.0, tinter, a.variant)
    rec.finish()
    if not len(rec.P):
        sys.exit(f"{code}: nothing to draw (block, variant group order or textures not found; see the warnings above)")
    rec.shift(0, 0, 0)
    centre = np.array([0.0, 0.5, 0.0])
    R = max(np.linalg.norm(rec.P.reshape(-1, 3) - centre, axis=1).max(), 0.87)
    Hh = a.height
    ppb = Hh / (2 * R * 1.12)
    views = [("side", 0, 0), ("45 deg", 45, -20), ("top", 0, -89.0), ("below", 0, 60)]
    panels = []
    corners = np.array([[x, y, z] for x in (-0.5, 0.5) for y in (0, 1) for z in (-0.5, 0.5)], float)
    edges = [(i, j) for i in range(8) for j in range(i + 1, 8) if bin(i ^ j).count("1") == 1]
    for nm, yaw, pitch in views:
        cam = trr.Camera(yaw, pitch, centre, Hh, Hh, ppb)

        def bg(W, H, p):
            top = np.array([0.55, 0.68, 0.9]); bot = np.array([0.8, 0.88, 0.97])
            f = (np.arange(H) / max(1, H - 1))[:, None, None]
            return np.broadcast_to(top * (1 - f) + bot * f, (H, W, 3)).astype(np.float32)
        img = render(rec, cam, a.aa, a.exposure, bg, log=lambda *x: None)
        im = Image.fromarray((img * 255 + 0.5).astype(np.uint8))
        dr = ImageDraw.Draw(im)
        scr = [((c - centre) @ cam.r * cam.ppb + cam.W / 2, cam.H / 2 - (c - centre) @ cam.u * cam.ppb) for c in corners]
        for i, j in edges:
            dr.line([scr[i], scr[j]], fill=(255, 255, 255), width=1)
        dr.text((8, 8), nm, fill=(10, 20, 40), font=font(20))
        panels.append(im)
    sheet = Image.new("RGB", (Hh * 2, Hh * 2))
    for k, im in enumerate(panels):
        sheet.paste(im, ((k % 2) * Hh, (k // 2) * Hh))
    footer(sheet, f"{code}, {tinter.month}, {len(rec.P)} quads, cube = 1 m (white), {it.leaf[2].climate if it.leaf[2] else ''} / {it.leaf[2].season if it.leaf[2] else ''}")
    return sheet


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree", nargs="?")
    ap.add_argument("--size", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--view", default="side", choices=["side", "iso"])
    ap.add_argument("--month", default="jul", choices=MONTHS)
    ap.add_argument("--months", help="comma list, e.g. apr,jul,oct: one panel per month")
    ap.add_argument("--out", default="shaperender.png")
    ap.add_argument("--compare", action="append", default=[])
    ap.add_argument("--lineup")
    ap.add_argument("--block")
    ap.add_argument("--variant", type=int)
    ap.add_argument("--height", type=int, default=1000)
    ap.add_argument("--aa", type=int, default=2)
    ap.add_argument("--exposure", type=float, default=1.35)
    ap.add_argument("--temp", type=float, default=11.0)
    ap.add_argument("--rain", type=float, default=0.69)
    ap.add_argument("--no-rwtint", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    months = a.months.split(",") if a.months else [a.month]
    for m in months:
        if m not in MONTHS:
            ap.error(f"bad month {m}")
    panels = []
    if a.block:
        for m in months:
            panels.append(render_block(a.block, a, Tinter(m, a.temp, a.rain, not a.no_rwtint)))
    else:
        items = []
        if a.lineup:
            for i, suf in enumerate(("young", "mature", "old")):
                try:
                    spec = resolve(a.lineup, suf)
                    items.append(make_item(spec, f"{a.lineup} {suf}", a.size, a.seed + i))
                except FileNotFoundError:
                    pass
        elif a.tree:
            items.append(make_item(resolve(a.tree), a.tree, a.size, a.seed))
        else:
            ap.error("give a tree, --lineup or --block")
        for spec in a.compare:
            sp, _, sz = spec.partition("@")
            items.append(make_item(resolve(sp), sp, float(sz) if sz else a.size, a.seed + 10))
        print(f"grown in {time.time() - t0:.1f}s")
        for m in months:
            tinter = Tinter(m, a.temp, a.rain, not a.no_rwtint)
            im, cam = render_trees(items, a, m, tinter)
            footer(im, tint_desc(items, tinter, a))
            panels.append(im)
    if len(panels) == 1:
        out = panels[0]
    else:
        out = Image.new("RGB", (sum(p.width for p in panels) + 6 * (len(panels) - 1), max(p.height for p in panels)), (255, 255, 255))
        x = 0
        for p in panels:
            out.paste(p, (x, 0)); x += p.width + 6
    out.save(a.out)
    print(f"wrote {a.out} ({out.width}x{out.height}) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
