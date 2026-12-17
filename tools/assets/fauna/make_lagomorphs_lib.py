"""Shape, entity and file helpers for make_lagomorphs*.py, copied from make_coyote_cougar_lib.py (qa-cougar's file, at e1d6d8cb) so the
lagomorph scripts do not move when that file changes. Run from the repository root with tools/.venv/Scripts/python.exe."""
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
# LAGO_OUT: write to a scratch copy of the asset tree instead (work offline while a rig run of the tree is queued)
WC = Path(os.environ["LAGO_OUT"]) if os.environ.get("LAGO_OUT") else HERE.parent.parent.parent / "realworldassets" / "assets" / DOMAIN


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
