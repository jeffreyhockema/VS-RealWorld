"""Shared helpers for the mustelid scripts (make_mustelids*.py: fisher, Pacific marten, wolverine; docs/reviews/graphics/mustelids-r1.md).

Copied on 2026-12-14 from make_lagomorphs_lib.py and make_lagomorphs_shape.py (new-lagomorphs' files, at a26429cc; themselves
copied from make_coyote_cougar_lib.py) so the mustelid scripts do not move when those files change:

    shapes:   load_shape, walk, find, boxes (rest-pose world corners), save_shape
    uv:       reuv (every face its own unrotated rectangle at PPV texels a voxel), texels (per face: texel world positions)
    entities: vanilla_entity, dump, game_paths, find_behavior, tasks, write_creature_item, update_lang

Run from the repository root with tools/.venv/Scripts/python.exe.
"""
import copy
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent
sys.path.insert(0, str(ASSETS))
import vsjson  # noqa: E402

VANILLA = Path(os.environ.get("VS_ASSETS") or r"G:\Games\Vintagestory\assets\survival")
DOMAIN = "realworldassets"
WC = HERE.parent.parent.parent / "realworldassets" / "assets" / DOMAIN


def load_shape(path):
    return vsjson.load(str(path))


def walk(elements, parent=None):
    """Yields (element, parent) depth-first."""
    for e in elements:
        yield e, parent
        yield from walk(e.get("children", []), e)


def find(shape, name):
    for e, _ in walk(shape["elements"]):
        if e["name"] == name:
            return e
    raise KeyError(name)


def _shift(el, d):
    for k in ("from", "to", "rotationOrigin"):
        if k in el:
            el[k] = [round(el[k][i] + d[i], 4) for i in range(3)]


def edit_box(shape, name, frm=None, to=None, move=None, keep_children=True):
    """Sets an element's from/to, or moves it whole by `move` (origin with it). A child is in its parent's frame, relative to the
    parent's from, so with keep_children a changed from shifts the children back to the same place in the model."""
    e = find(shape, name)
    old_from = list(e["from"])
    if move is not None:
        _shift(e, move)
    if frm is not None:
        e["from"] = [round(v, 4) for v in frm]
    if to is not None:
        e["to"] = [round(v, 4) for v in to]
    d = [e["from"][i] - old_from[i] for i in range(3)]
    if keep_children:
        for c in e.get("children", []):
            _shift(c, [-d[0], -d[1], -d[2]])
    return e


def set_rot(shape, name, rx=None, ry=None, rz=None):
    e = find(shape, name)
    for k, v in (("rotationX", rx), ("rotationY", ry), ("rotationZ", rz)):
        if v is not None:
            e[k] = v
    return e


def scale_element(shape, name, sx=1, sy=1, sz=1, about=None):
    """Scales an element's box about a point (default its rotation origin), keeping its children in place."""
    e = find(shape, name)
    o = about or e.get("rotationOrigin") or e["from"]
    s = (sx, sy, sz)
    frm = [o[i] + (e["from"][i] - o[i]) * s[i] for i in range(3)]
    to = [o[i] + (e["to"][i] - o[i]) * s[i] for i in range(3)]
    return edit_box(shape, name, frm=frm, to=to)


def save_shape(shape, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    shape = copy.deepcopy(shape)
    shape.pop("editor", None)
    path.write_text(json.dumps(shape, indent=1) + "\n", encoding="utf-8")


def _mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def _trans(t):
    return [[1, 0, 0, t[0]], [0, 1, 0, t[1]], [0, 0, 1, t[2]], [0, 0, 0, 1]]


def _rot(rx, ry, rz):
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    Rx = [[1, 0, 0, 0], [0, cx, -sx, 0], [0, sx, cx, 0], [0, 0, 0, 1]]
    Ry = [[cy, 0, sy, 0], [0, 1, 0, 0], [-sy, 0, cy, 0], [0, 0, 0, 1]]
    Rz = [[cz, -sz, 0, 0], [sz, cz, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    return _mat_mul(Rx, _mat_mul(Ry, Rz))


def boxes(shape):
    """Every cuboid as (name, 8 world corners, path of names) in model units (1 unit = 1/16 block), rest pose."""
    out = []

    def rec(el, space, path):
        o = el.get("rotationOrigin", el["from"])
        r = _rot(el.get("rotationX", 0), el.get("rotationY", 0), el.get("rotationZ", 0))
        local = _mat_mul(space, _mat_mul(_trans(o), _mat_mul(r, _trans([-o[0], -o[1], -o[2]]))))
        f, t = el["from"], el["to"]
        if any(abs(t[i] - f[i]) > 1e-6 for i in range(3)):
            pts = []
            for x in (f[0], t[0]):
                for y in (f[1], t[1]):
                    for z in (f[2], t[2]):
                        v = [x, y, z, 1]
                        pts.append([sum(local[i][k] * v[k] for k in range(4)) for i in range(3)])
            out.append((el["name"], pts, path + [el["name"]], el))
        child_space = _mat_mul(local, _trans(f))
        for c in el.get("children", []):
            rec(c, child_space, path + [el["name"]])

    for e in shape["elements"]:
        rec(e, _trans([0, 0, 0]), [])
    return out


def vanilla_entity(name):
    return vsjson.load(str(VANILLA / "entities/animal/mammal" / (name + ".json")))


def dump(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def map_strings(obj, fn):
    """Deep copy of obj with every string value passed through fn(str) -> str."""
    if isinstance(obj, dict):
        return {k: map_strings(v, fn) for k, v in obj.items()}
    if isinstance(obj, list):
        return [map_strings(v, fn) for v in obj]
    if isinstance(obj, str):
        return fn(obj)
    return obj


def game_paths(obj):
    """Every sound path vanilla names without a domain gets game: (an unprefixed path resolves in our own domain)."""
    def fn(s):
        if ":" in s:
            return s
        if s.startswith(("creature/", "walk/", "effect/", "sounds/")):
            return "game:" + s
        return s
    return map_strings(obj, fn)


def find_behavior(entity, side, code):
    for b in entity[side]["behaviors"]:
        if b["code"] == code:
            return b
    raise KeyError(code)


def tasks(entity):
    return find_behavior(entity, "server", "taskai")["aitasks"]


# The game's AI tasks match entity codes exactly, or as a prefix when the pattern ENDS in "*" (AiTaskBaseTargetable.InitializeTargetCodes);
# a "*" in the middle is taken literally, so "hare-*-baby-*" never matches anything: the types have to be spelled out.
TYPES = {"hare": ("arctic", "cape", "european", "indian", "jackblack", "scrub"), "cottontail": ("brush", "desert", "mountain"),
         "marmot": ("hoary", "yellowbellied")}


def young(*codes):
    """Prefix patterns for the young of the named animals, one per type for those that have types."""
    return [f"{c}-{t}-baby-*" for c in codes for t in TYPES[c]]


def write_creature_item(name, states, shapes, textures, gui, hand, ground=None):
    """A creative spawner item file itemtypes/creature/creature-<name>.json (class ItemCreature, code "creature": variants must not
    overlap other creature item files; the code stays creature-<entity code>). shapes / textures / gui / hand: {type pattern: value};
    the more specific (baby) patterns come first, the first match wins."""
    def first_baby(d):
        return dict(sorted(d.items(), key=lambda kv: 0 if "baby" in kv[0] else 1))
    item = {
        "code": "creature", "class": "ItemCreature", "maxstacksize": 64,
        "variantgroups": [{"code": "type", "states": states}],
        "shapeByType": first_baby(shapes),
        "texturesByType": {k: {"skin": {"base": v}} for k, v in first_baby(textures).items()},
        "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
        "materialDensity": 600,
        "heldTpIdleAnimationByType": {"*-baby-male": "holdbothhands", "*-baby-female": "holdbothhands", "*": "holdunderarm"},
        "guiTransformByType": first_baby(gui),
        "tpHandTransformByType": first_baby(hand),
    }
    if ground:
        item["groundTransformByType"] = first_baby(ground)
    dump(item, WC / "itemtypes" / "creature" / f"creature-{name}.json")


def update_lang(keys, part="fauna"):
    """Sets keys in lang/parts/<part>.json (a shared file: other sessions' keys stay), then merge_lang.py builds en.json."""
    p = WC / "lang" / "parts" / (part + ".json")
    cur = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    cur.update(keys)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cur, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


import numpy as np  # noqa: E402

PPV = 2  # texels per voxel (vanilla's fox and raccoon: a 64 px skin on a 32-unit uv)


# ---------------------------------------------------------------- uv

FACE_DIMS = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}  # (u axis, v axis)


def _snap(v):
    return max(0.5, math.floor(v * PPV + 0.4) / PPV)  # rounds down unless within 0.1 texel of the next (the lagomorphs' 0.2 left the marten's small faces at density 0.91)


def reuv(s):
    """Every face its own rectangle, no rotation, sized to the box (snapped to whole texels), shelf-packed; texture size set."""
    rects = []
    for e, _ in walk(s["elements"]):
        size = [e["to"][i] - e["from"][i] for i in range(3)]
        for f, fd in e.get("faces", {}).items():
            fd.pop("rotation", None)
            fd["texture"] = "#skin"
            ua, va = FACE_DIMS[f]
            rects.append((fd, _snap(abs(size[ua])), _snap(abs(size[va]))))
    rects.sort(key=lambda r: (-r[2], -r[1]))
    for W in (16, 24, 32, 48, 64, 96, 128):
        x = y = shelf = 0.0
        ok = True
        for fd, w, h in rects:
            if x + w > W:
                x, y, shelf = 0.0, y + shelf, 0.0
            if w > W:
                ok = False
                break
            fd["_uv"] = [x, y, x + w, y + h]
            x += w
            shelf = max(shelf, h)
        H = y + shelf
        if ok and H <= W:
            break
    H = int(math.ceil(H / 8.0) * 8)
    for fd, w, h in rects:
        fd["uv"] = [round(v, 4) for v in fd.pop("_uv")]
    s["textureWidth"], s["textureHeight"] = W, max(H, 8)
    s["textureSizes"] = {}
    return s


# ---------------------------------------------------------------- texel geometry for the painter

FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}  # BL, BR, TR, TL seen from outside (the game's cube tessellation, as make_pinniped.py); uv BL=(u1,v2) TR=(u2,v1)
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def _m_rot(ax, deg):
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    if ax == "x":
        return np.array([[1, 0, 0, 0], [0, c, -s_, 0], [0, s_, c, 0], [0, 0, 0, 1.0]])
    if ax == "y":
        return np.array([[c, 0, s_, 0], [0, 1, 0, 0], [-s_, 0, c, 0], [0, 0, 0, 1.0]])
    return np.array([[c, -s_, 0, 0], [s_, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])


def _m_tr(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def texels(s):
    """For every face of every element: dict(name, face, uv px rect, fr (h,w,3 unit-cube coords), P (h,w,3 rest-pose model
    coords), N (world normal)). One entry per face."""
    out = []

    def rec(els, pm):
        for e in els:
            o = e.get("rotationOrigin", [0, 0, 0])
            m = _m_tr(*o) @ _m_rot("x", e.get("rotationX", 0)) @ _m_rot("y", e.get("rotationY", 0)) @ _m_rot("z", e.get("rotationZ", 0))
            m = m @ _m_tr(e["from"][0] - o[0], e["from"][1] - o[1], e["from"][2] - o[2])
            w = pm @ m
            size = np.array([e["to"][i] - e["from"][i] for i in range(3)])
            for f, fd in e.get("faces", {}).items():
                u1, v1, u2, v2 = fd["uv"]
                x0, y0 = int(round(u1 * PPV)), int(round(v1 * PPV))
                wp, hp = int(round((u2 - u1) * PPV)), int(round((v2 - v1) * PPV))
                c = [np.array(p, float) for p in FACE_DEF[f]]  # BL BR TR TL
                S = (np.arange(wp) + 0.5) / wp
                T = (np.arange(hp) + 0.5) / hp
                Sg, Tg = np.meshgrid(S, T)
                top = c[3][None, None] + (c[2] - c[3])[None, None] * Sg[..., None]
                bot = c[0][None, None] + (c[1] - c[0])[None, None] * Sg[..., None]
                fr = top + (bot - top) * Tg[..., None]
                loc = fr * size[None, None]
                P = loc @ w[:3, :3].T + w[:3, 3]
                n = w[:3, :3] @ np.array(NORMAL[f], float)
                out.append(dict(name=e["name"], face=f, x0=x0, y0=y0, w=wp, h=hp, fr=fr, P=P, N=n / np.linalg.norm(n)))
            rec(e.get("children", []), w)

    rec(s["elements"], np.eye(4))
    return out
