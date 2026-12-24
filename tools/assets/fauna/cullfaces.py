"""Switch off the faces of an entity shape that can never be seen: a face is turned off ("enabled": false, as vanilla's own
shapes do) when every point just outside it lies inside another solid, opaque element that moves rigidly with it. The look
does not change; the game simply has fewer faces to draw.

    tools/.venv/Scripts/python.exe tools/assets/fauna/cullfaces.py <shape.json | dir> ...   # cull in place
    ... cullfaces.py --dry <paths>     report what would be culled, write nothing
    ... cullfaces.py --check <paths>   exit 1 if any shape still has cullable faces (after a generator rewrote it)

Run it again after any generator rewrites a shape: generators write every face on.

Rules, chosen so that nothing that can be seen is ever removed:
- A covering element must be a closed box (all six faces on, with UVs), not a plane, and opaque: every texel its faces use is
  fully opaque (alpha 255) in every skin an entity type of ours draws the shape with (each variant and alternate).
- It must be rigidly joined to the covered face: the two share their nearest moving ancestor (an element any of the shape's
  animations moves, or one named head or neck, which the game turns to look around). A face covered only by an element on
  another joint (a thigh inside the body) is kept, since blended animations and head turning can open a gap there.
- The face is sampled on a grid of 1/8 voxel, 0.01 voxel outside the face; every sample must be inside a coverer.
- Planes (zero thickness: ears, whiskers) are never culled nor used as coverers.
- Faces already off stay off; nothing is ever turned back on.
The file keeps its indent and line endings. Birds' shapes use another layout and are not handled.
"""
import argparse
import fnmatch
import glob
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[2] / "realworldassets" / "assets"
VANILLA = os.environ.get("VS_ASSETS") or os.path.join(os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory",
                                                      "assets", "survival")
D2R = math.pi / 180
FACES = ("north", "east", "south", "west", "up", "down")
STEP = 0.125   # sample spacing, voxels
EPS = 0.01     # how far outside the face the samples sit, voxels
MARGIN = 1e-4  # a sample must be this far inside a coverer


def rx(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], float)


def ry(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], float)


def rz(d):
    c, s = math.cos(d * D2R), math.sin(d * D2R)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)


def tr(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def visible(fd):
    return isinstance(fd, dict) and fd.get("enabled", True) is not False and "uv" in fd


def tex_file(ref):
    dom, _, path = ref.rpartition(":") if ":" in ref else ("game", "", ref)
    root = Path(VANILLA) if dom == "game" else ASSETS / dom
    return root / "textures" / (path + ".png")


def _match(pattern, code):
    return fnmatch.fnmatchcase(code, pattern.split(":")[-1])


def _refs(spec, subst):
    """Texture ids of one texture spec ({base, alternates}), variant placeholders filled."""
    out = []
    if isinstance(spec, dict):
        for t in [spec] + list(spec.get("alternates") or []):
            if isinstance(t, dict) and t.get("base"):
                b = t["base"]
                for k, v in subst.items():
                    b = b.replace("{" + k + "}", v)
                out.append(b if ":" in b else "game:" + b)
    return out


def entity_skins():
    """{shape id: {texture key or '*': set(texture ids)}} from every entity type of our domains, each variant resolved."""
    index = {}
    for f in glob.glob(str(ASSETS / "*" / "entities" / "**" / "*.json"), recursive=True):
        dom = Path(f).relative_to(ASSETS).parts[0]
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8-sig"))
        except Exception:
            sys.path.insert(0, str(HERE.parent))
            import vsjson
            d = vsjson.load(f)
        cl = d.get("client") or {}
        groups = [(g["code"], g.get("states") or []) for g in d.get("variantgroups") or [] if g.get("states")]
        combos = [[]]
        for code, states in groups:
            combos = [c + [(code, s)] for c in combos for s in states]
        for c in combos:
            subst = dict(c)
            full = "-".join([d.get("code", "")] + [s for _, s in c])
            shape = cl.get("shape")
            for pat, spec in (cl.get("shapeByType") or {}).items():
                if _match(pat, full):
                    shape = spec
                    break
            if not isinstance(shape, dict) or not shape.get("base"):
                continue
            sid = shape["base"]
            for k, v in subst.items():
                sid = sid.replace("{" + k + "}", v)
            sid = sid if ":" in sid else dom + ":" + sid
            texs = cl.get("textures")
            for pat, spec in (cl.get("texturesByType") or {}).items():
                if _match(pat, full):
                    texs = spec
                    break
            tex = cl.get("texture")
            for pat, spec in (cl.get("textureByType") or {}).items():
                if _match(pat, full):
                    tex = spec
                    break
            slot = index.setdefault(sid, {})
            for key, spec in (texs or {}).items():
                slot.setdefault(key, set()).update(_refs(spec, subst))
            if tex:
                slot.setdefault("*", set()).update(_refs(tex, subst))
    return index


ENTITY_SKINS = None


class Skins:
    """Per texture key, the alpha channels of every skin that may be drawn with it: the shape's own texture and every texture an
    entity type of ours gives that shape (each variant and alternate)."""

    def __init__(self, shape, shape_id=None):
        global ENTITY_SKINS
        if ENTITY_SKINS is None:
            ENTITY_SKINS = entity_skins()
        given = ENTITY_SKINS.get(shape_id, {}) if shape_id else {}
        self.unused = shape_id is not None and not given
        self.missing = set()
        self.by_key = {}
        for key, ref in (shape.get("textures") or {}).items():
            refs = {ref} | given.get(key, set()) | given.get("*", set())
            alphas = []
            for r in sorted(refs):
                f = tex_file(r)
                if not f.exists():
                    self.missing.add(r)
                    alphas = None
                    break
                alphas.append(np.asarray(Image.open(f).convert("RGBA"))[..., 3])
            self.by_key[key] = alphas
        self.tw = float(shape.get("textureWidth", 16))
        self.th = float(shape.get("textureHeight", 16))

    def opaque(self, fd):
        key = str(fd.get("texture", "")).lstrip("#")
        alphas = self.by_key.get(key)
        if not alphas:
            return False
        u1, v1, u2, v2 = fd["uv"]
        for a in alphas:
            h, w = a.shape
            sx, sy = w / self.tw, h / self.th
            x0, x1 = sorted((u1 * sx, u2 * sx))
            y0, y1 = sorted((v1 * sy, v2 * sy))
            x0, y0 = int(math.floor(x0 + 1e-6)), int(math.floor(y0 + 1e-6))
            x1, y1 = max(x0 + 1, int(math.ceil(x1 - 1e-6))), max(y0 + 1, int(math.ceil(y1 - 1e-6)))
            reg = a[max(0, y0):min(h, y1), max(0, x0):min(w, x1)]
            if reg.size == 0 or (reg < 255).any():
                return False
        return True


def flatten(shape):
    """Elements in order with their rest-pose world matrix (box corner at the origin, box along +x +y +z) and their joint."""
    moving = {"head", "neck"}
    for an in shape.get("animations") or []:
        for kf in an.get("keyframes") or []:
            moving.update(n.lower() for n in (kf.get("elements") or {}))
    out = []

    def walk(els, pm, joint):
        for e in els:
            o = e.get("rotationOrigin", [0, 0, 0])
            m = tr(*o) @ rx(e.get("rotationX", 0)) @ ry(e.get("rotationY", 0)) @ rz(e.get("rotationZ", 0))
            m = m @ tr(e["from"][0] - o[0], e["from"][1] - o[1], e["from"][2] - o[2])
            w = pm @ m
            j = id(e) if str(e.get("name", "")).lower() in moving else joint
            size = np.array([e["to"][i] - e["from"][i] for i in range(3)], float)
            out.append({"el": e, "w": w, "inv": np.linalg.inv(w), "joint": j, "size": size})
            if e.get("children"):
                walk(e["children"], w, j)

    walk(shape["elements"], np.eye(4), None)
    return out


def face_samples(face, size):
    """Points (n, 3) in the element's box frame just outside one face."""
    sx, sy, sz = size
    axis = {"north": (2, 0.0, -1), "south": (2, sz, 1), "west": (0, 0.0, -1), "east": (0, sx, 1), "down": (1, 0.0, -1), "up": (1, sy, 1)}[face]
    k, plane, sign = axis
    others = [i for i in range(3) if i != k]

    def ticks(length):
        n = max(2, int(math.ceil(length / STEP)) + 1)
        return np.linspace(min(1e-3, length / 2), max(length - 1e-3, length / 2), n)

    a, b = np.meshgrid(ticks(size[others[0]]), ticks(size[others[1]]), indexing="ij")
    pts = np.zeros((a.size, 3))
    pts[:, others[0]] = a.ravel()
    pts[:, others[1]] = b.ravel()
    pts[:, k] = plane + sign * EPS
    return pts


def shape_id(path):
    try:
        rel = Path(path).resolve().relative_to(ASSETS.resolve())
    except ValueError:
        return None
    dom, sub = rel.parts[0], rel.parts[1:]
    if not sub or sub[0] != "shapes":
        return None
    return dom + ":" + "/".join(sub[1:])[:-5]


def cull_shape(shape, sid=None):
    """Turns hidden faces off in place; returns (faces before, faces culled, skins)."""
    skins = Skins(shape, sid)
    els = flatten(shape)
    covers = []
    for x in els:
        fs = x["el"].get("faces") or {}
        if (x["size"] > 1e-6).all() and all(visible(fs.get(f)) for f in FACES) and all(skins.opaque(fs[f]) for f in FACES):
            covers.append(x)
    before = sum(1 for x in els for fd in (x["el"].get("faces") or {}).values() if visible(fd))
    culled = 0
    for x in els:
        if (x["size"] <= 1e-6).any():
            continue
        mates = [c for c in covers if c is not x and c["joint"] == x["joint"]]
        if not mates:
            continue
        for f, fd in (x["el"].get("faces") or {}).items():
            if f not in FACES or not visible(fd):
                continue
            p = face_samples(f, x["size"])
            wp = np.c_[p, np.ones(len(p))] @ x["w"].T
            left = np.ones(len(p), bool)
            for c in mates:
                q = (wp[left] @ c["inv"].T)[:, :3]
                inside = ((q > MARGIN) & (q < c["size"] - MARGIN)).all(axis=1)
                idx = np.flatnonzero(left)
                left[idx[inside]] = False
                if not left.any():
                    break
            if not left.any():
                fd["enabled"] = False
                culled += 1
    return before, culled, skins


def layout(raw):
    text = raw.decode("utf-8")
    crlf = "\r\n" in text
    t = text.replace("\r\n", "\n")
    d = json.loads(t)
    for ind in (1, 2, 4):
        for tail in ("\n", ""):
            if json.dumps(d, indent=ind) + tail == t:
                return d, ind, tail, crlf
    return d, None, None, crlf


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files = []
    for p in a.paths:
        files += sorted(glob.glob(os.path.join(p, "**", "*.json"), recursive=True)) if os.path.isdir(p) else [p]
    tot_b = tot_c = 0
    dirty = []
    for f in files:
        d, ind, tail, crlf = layout(Path(f).read_bytes())
        if "elements" not in d:
            continue
        if ind is None:
            print(f"skip (layout not recognised): {f}")
            continue
        b, c, sk = cull_shape(d, shape_id(f))
        tot_b += b
        tot_c += c
        note = ("  (no entity uses it: own skin only)" if sk.unused else "") + (f"  (missing skins: {sorted(sk.missing)})" if sk.missing else "")
        print(f"{c:5d} of {b:5d} faces off  {f}{note}")
        if c and not (a.dry or a.check):
            out = json.dumps(d, indent=ind) + tail
            Path(f).write_bytes((out.replace("\n", "\r\n") if crlf else out).encode("utf-8"))
        if c:
            dirty.append(f)
    print(f"total: {tot_c} of {tot_b} faces ({100 * tot_c / max(1, tot_b):.0f}%){' would be' if a.dry or a.check else ''} switched off")
    if a.check and dirty:
        sys.exit(1)


if __name__ == "__main__":
    main()
