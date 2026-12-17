"""Helpers for make_cougar.py (once shared with make_coyote.py, removed 2026-12-14) (West Coast fauna, docs/GAMEPLAY.md "Wildlife").

Both animals are built from vanilla's wolf: its shape (re-proportioned element by element, element names and hierarchy kept so
vanilla's wolf animations still drive it), its textures (recoloured by luminance, so vanilla's pixel pattern stays) and its
entity JSON (behaviours, sounds, diet). This file holds what they share:

    shape:     load_shape, find, walk, edit_box (resizes an element and keeps its children where they were), render_preview
    texture:   uv_mask (a mask of the faces of named elements), gradient_map
    entity:    vanilla_entity, dump (writes our relaxed JSON as strict JSON)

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
WOLF_SHAPE = VANILLA / "shapes/entity/animal/mammal/wolf"
DOMAIN = "realworldassets"
SCRATCH = Path(r"C:\Users\<user>\AppData\Local\Temp\claude\s\745112318998\scratchpad\fauna-cats")
# COUGAR_WC: write somewhere else (a scratch copy) while the shared working tree must keep the committed assets (a queued rig run)
WC = Path(os.environ.get("COUGAR_WC") or HERE.parent.parent.parent / "realworldassets" / "assets" / DOMAIN)


# ---------------------------------------------------------------- shapes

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


def set_origin(shape, name, origin):
    find(shape, name)["rotationOrigin"] = [round(v, 4) for v in origin]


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


def drop_element(shape, name):
    for e, parent in walk(shape["elements"]):
        if e["name"] == name:
            lst = parent["children"] if parent else shape["elements"]
            lst.remove(e)
            return
    raise KeyError(name)


def rename_texture(shape, key="skin"):
    """vanilla's wolf shape names its texture #wolf5; ours are all #skin like the baby wolf's, so the entity's texture (and the
    creature item's) always applies."""
    s = json.dumps(shape)
    for old in list(shape.get("textures", {})) + ["wolf5", "wolf88"]:
        s = s.replace('"#%s"' % old, '"#%s"' % key)
    out = json.loads(s)
    sz = out.get("textureSizes") or {}
    out["textureSizes"] = {key: sz.get("wolf5") or sz.get(key) or [out["textureWidth"], out["textureHeight"]]}
    out["textures"] = {key: "game:entity/animal/mammal/wolf/eurasian-adult5"}
    return out


def save_shape(shape, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    shape = copy.deepcopy(shape)
    shape.pop("editor", None)
    path.write_text(json.dumps(shape, indent=1) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- preview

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


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


COLOURS = [("Ear", (170, 90, 60)), ("Tail", (110, 110, 200)), ("Nose", (230, 190, 110)), ("Jaw", (230, 190, 110)),
           ("Head", (200, 150, 90)), ("Paw", (50, 110, 50)), ("Arm", (90, 160, 90)), ("Leg", (90, 160, 90)),
           ("Shoulder", (110, 170, 110)), ("Haunch", (110, 170, 110)), ("Neck", (190, 140, 90))]


def _colour(path):
    for key, c in COLOURS:
        if any(key.lower() in p.lower() for p in path[::-1][:3]):
            return c
    return (200, 170, 120)


def _face_colour(shape, el, img, face):
    """Mean colour of a face's texels in a PIL image (the shape's uv are in its texture size), or None."""
    import numpy as np
    f = el.get("faces", {}).get(face) or el.get("faces", {}).get("west")
    if not f or "uv" not in f:
        return None
    a = np.asarray(img.convert("RGBA"), dtype=float)
    sz = a.shape[0]
    tw, th = shape.get("textureWidth", 16), shape.get("textureHeight", 16)
    x0, x1 = sorted((f["uv"][0], f["uv"][2]))
    y0, y1 = sorted((f["uv"][1], f["uv"][3]))
    xa, xb = int(x0 / tw * sz), max(int(x1 / tw * sz), int(x0 / tw * sz) + 1)
    ya, yb = int(y0 / th * sz), max(int(y1 / th * sz), int(y0 / th * sz) + 1)
    cut = a[ya:yb, xa:xb]
    if cut.size == 0:
        return None
    return tuple(int(v) for v in cut[..., :3].reshape(-1, 3).mean(axis=0))


def render_preview(shapes, out, scale=12, labels=None, textures=None, skip=("Eye", "Pupil", "sleepline", "MouthInner", "Fang", "Teeth")):
    """Side view (head to the left, ground line) and top view of each shape, one row each, as a PNG. 16 model units = 1 block."""
    from PIL import Image, ImageDraw
    data = []
    for s in shapes:
        bx = boxes(s)
        xs = [p[0] for _, pts, _, _ in bx for p in pts]
        ys = [p[1] for _, pts, _, _ in bx for p in pts]
        zs = [p[2] for _, pts, _, _ in bx for p in pts]
        data.append((bx, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    W = int(max(r[2] - r[1] for r in data) * scale) + 40
    H1 = int(max(r[4] - r[3] for r in data) * scale) + 40
    H2 = int(max(r[6] - r[5] for r in data) * scale) + 40
    img = Image.new("RGB", (W * 2 + 20, (H1 + H2) * len(data)), (236, 232, 222))
    d = ImageDraw.Draw(img)
    y0 = 0
    for ri, (bx, x0, x1, ya, yb, za, zb) in enumerate(data):
        for view in (0, 1):
            ox = view * (W + 20) + 20
            order = sorted(bx, key=lambda b: sum(p[2] if view == 0 else p[1] for p in b[1]) / 8)
            for name, pts, path, el in order:
                if any(k in name for k in skip):
                    continue
                if view == 0:
                    poly = [(ox + (p[0] - x0) * scale, y0 + 20 + (yb - p[1]) * scale) for p in pts]
                else:
                    poly = [(ox + (p[0] - x0) * scale, y0 + H1 + 20 + (p[2] - za) * scale) for p in pts]
                h = _hull(poly)
                if len(h) >= 3:
                    col = _colour(path)
                    if textures and textures[ri] is not None:
                        col = _face_colour(shapes[ri], el, textures[ri], "east" if view == 0 else "up") or col
                    d.polygon(h, fill=col, outline=(50, 40, 30))
        d.line([(20, y0 + 8), (20 + 16 * scale, y0 + 8)], fill=(0, 0, 0), width=2)
        d.text((24 + 16 * scale, y0 + 2), "1 block", fill=(0, 0, 0))
        if labels:
            d.text((W - 200, y0 + 2), labels[ri], fill=(0, 0, 0))
        y0 += H1 + H2
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def extent(shape):
    """(length x, height y, width z) of the rest pose in model units (16 per block)."""
    bx = boxes(shape)
    xs = [p[0] for _, pts, _, _ in bx for p in pts]
    ys = [p[1] for _, pts, _, _ in bx for p in pts]
    zs = [p[2] for _, pts, _, _ in bx for p in pts]
    return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)


# ---------------------------------------------------------------- textures

def uv_mask(shape, names, tex_px, exclude=(), faces=None, children=True):
    """Boolean array (tex_px x tex_px) of the texels used by the faces of the named elements and their children.
    names: a set of element names, or a callable name -> bool. The shape's uv are in its texture size; tex_px scales them."""
    import numpy as np
    tw = shape.get("textureWidth", 16)
    th = shape.get("textureHeight", 16)
    mask = np.zeros((tex_px, tex_px), bool)
    test = names if callable(names) else (lambda n: n in names)

    def paint(el):
        if any(x in el["name"] for x in exclude):
            return
        for fname, f in el.get("faces", {}).items():
            if faces is not None and fname not in faces:
                continue
            u = f.get("uv")
            if not u:
                continue
            x0, x1 = sorted((u[0], u[2]))
            y0, y1 = sorted((u[1], u[3]))
            xa, xb = int(math.floor(x0 / tw * tex_px)), int(math.ceil(x1 / tw * tex_px))
            ya, yb = int(math.floor(y0 / th * tex_px)), int(math.ceil(y1 / th * tex_px))
            mask[max(ya, 0):max(yb, 0), max(xa, 0):max(xb, 0)] = True
        for c in el.get("children", []) if children else []:
            paint(c)

    for e, _ in walk(shape["elements"]):
        if test(e["name"]):
            paint(e)
    return mask


def gradient_map(l, stops):
    """Colour stops [(t, (r,g,b)), ...] walked by l (an array, 0..1) -> float RGB array."""
    import numpy as np
    ts = [s[0] for s in stops]
    out = np.zeros(l.shape + (3,))
    for c in range(3):
        out[..., c] = np.interp(l, ts, [s[1][c] for s in stops])
    return out


# ---------------------------------------------------------------- entities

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


# ---------------------------------------------------------------- entities from vanilla's wolf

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


def drop_tasks(entity, pred):
    t = tasks(entity)
    t[:] = [x for x in t if not pred(x)]


def task(entity, code, priority=None, animation=None):
    """The first AI task of this code (and priority or animation)."""
    for x in tasks(entity):
        if x["code"] == code and (priority is None or x.get("priority") == priority) and (animation is None or x.get("animation") == animation):
            return x
    raise KeyError((code, priority, animation))


def wolf_entity(age):
    """Vanilla's wolf-adult / wolf-baby, with sound paths in the game domain, as a plain dict to edit."""
    return game_paths(vanilla_entity("wolf-" + age))


KEEP = ("Eye", "Pupil", "sleepline", "Fang", "Teeth", "MouthInner", "eye", "Eye", "nose")


def recolour(src_path, shape, base, regions=(), spread=0.2, keep=KEEP, spots=None):
    """A vanilla wolf texture recoloured by luminance (its pixel pattern stays), as a float RGBA array.
    base: colour stops dark..light for the whole coat; regions: [(mask, stops)] painted over it, in order; the texels of the eyes
    and teeth (keep) stay vanilla's. The lightness is read as a z-score, t = 0.5 + z * spread, so the pattern keeps its strength.
    spots: optional (mask, strength 0..1, noise array 0..1 above 0.7) darkening spots."""
    import numpy as np
    sys.path.insert(0, str(ASSETS))
    from texlib import vanilla, lum, gradient
    src = vanilla(src_path)
    px = src.shape[0]
    l = lum(src)
    opaque = src[..., 3] > 0
    z = (l - l[opaque].mean()) / max(l[opaque].std(), 1e-6)
    t = 0.5 + z * spread
    out = gradient(t, base, alpha=src[..., 3])
    for mask, stops in regions:
        g = gradient(t, stops, alpha=src[..., 3])
        out[mask] = g[mask]
    if spots is not None:
        mask, col, field = spots
        m = mask & (field > 0.0)
        out[m, :3] = out[m, :3] * (1 - col[1]) + np.array(col[0]) * col[1]
    kmask = uv_mask(shape, lambda n: any(k in n for k in keep), px, children=False)
    out[kmask] = src[kmask]
    return out


# ---------------------------------------------------------------- creature items, lang, patches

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


def predator_patches(prey_files, predators):
    """JSON patches adding our predators to vanilla's flee and stay-away lists. predators: {code prefix: (needles, files)}: for each
    vanilla entity file and each task array (entityCodes of a fleeentity, stopOnNearbyEntityCodes of an idle) that holds one of
    the needles ("wolf-*"), the prefix is added. Returns a list of patch dicts."""
    out = []
    for name, rel in prey_files:
        ent = vsjson.load(str(VANILLA / "entities" / (rel + ".json")))
        for i, b in enumerate(ent.get("server", {}).get("behaviors", [])):
            if b.get("code") != "taskai":
                continue
            for j, t in enumerate(b.get("aitasks", [])):
                for key in ("entityCodes", "stopOnNearbyEntityCodes"):
                    arr = t.get(key)
                    if not isinstance(arr, list):
                        continue
                    if key == "entityCodes" and t["code"] != "fleeentity":
                        continue
                    for prefix, needles in predators.get(name, {}).items():
                        if any(n in arr for n in needles) and prefix not in arr:
                            out.append({"file": "game:entities/" + rel + ".json", "op": "add",
                                        "path": f"/server/behaviors/{i}/aitasks/{j}/{key}/-", "value": prefix, "side": "Server"})
    return out


# ---------------------------------------------------------------- painting in 3D (cougar-r2)
# A copy of the qa-horse session's equid_paint.py (relayout, paint, bleed, stepped_grain, smoothstep, hash01), adapted: every texel
# of the skin is painted from where it sits on the animal (rest-pose world position, place inside its box, face normal), so the
# dorsal shading, the pale underside and the markings run on across box edges, and every face gets its own net with no uv
# rotation (the game turns 90/270 face uvs the other way from the offline renderer: commit 3b1b3928, the bobcat's belly stripe).

FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}  # BL, BR, TR, TL seen from outside (the game's cube tessellation); uv [u1,v1,u2,v2]: BL=(u1,v2) BR=(u2,v2) TR=(u2,v1)


def _enabled(fc):
    return fc.get("enabled") is not False and fc.get("texture") not in (None, "#null")


def _face_dims(e, f):
    s = [e["to"][i] - e["from"][i] for i in range(3)]
    return {"north": (s[0], s[1]), "south": (s[0], s[1]), "east": (s[2], s[1]), "west": (s[2], s[1]),
            "up": (s[0], s[2]), "down": (s[0], s[2])}[f]


def relayout(shape, ppu=2, width=None, gap=2, texname="skin", minpx=1):
    """A fresh uv atlas: one rectangle per enabled face, ppu texels per voxel (at least minpx), `gap` px gutters, no face rotation
    or mirroring. Sets textureWidth/Height/Sizes (uv units = ppu px). Returns (width, height) in pixels."""
    items = []
    for e, _ in walk(shape["elements"]):
        for f, fc in (e.get("faces") or {}).items():
            if not _enabled(fc):
                continue
            du, dv = _face_dims(e, f)
            w, h = max(minpx, int(abs(du) * ppu + 0.3)), max(minpx, int(abs(dv) * ppu + 0.3))
            items.append((h, w, e["name"], f, fc))
    area = sum((w + gap) * (h + gap) for h, w, *_ in items)
    if width is None:
        width = 16 * int(math.ceil(math.sqrt(area * 1.15) / 16))
    items.sort(key=lambda t: (-t[0], -t[1], t[2], t[3]))
    x = y = gap // 2
    row = 0
    for h, w, name, f, fc in items:
        if x + w + gap // 2 > width:
            x = gap // 2
            y += row + gap
            row = 0
        fc["uv"] = [x / ppu, y / ppu, (x + w) / ppu, (y + h) / ppu]
        fc.pop("rotation", None)
        x += w + gap
        row = max(row, h)
    height = 16 * int(math.ceil((y + row + gap) / 16))
    assert width % ppu == 0 and height % ppu == 0, (width, height, ppu)
    tw, th = width // ppu, height // ppu
    shape["textureWidth"], shape["textureHeight"] = int(tw), int(th)
    shape["textureSizes"] = {texname: [int(tw), int(th)]}
    return width, height


def paint(shape, ppu, size, fn):
    """Calls fn(ctx) for every face of the rest pose; ctx: P (h, w, 3) world positions (model units), L (h, w, 3) positions inside
    the box (0..1), n the world normal, el, face, name, s and t (face coordinates 0..1, t up). fn returns RGB (h, w, 3).
    size = (width, height) pixels; returns a float RGBA array."""
    import numpy as np
    sys.path.insert(0, str(ASSETS))
    import entityrender as er
    pw, ph = size
    img = np.zeros((ph, pw, 4))
    els = {e["name"]: e for e, _ in walk(shape["elements"])}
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
        assert rot == 0, (name, f, rot)
        s_, t_ = XS, 1 - YS
        P0, P1, P2, P3 = [np.array(p, float) for p in pts]
        P = P0 + s_[..., None] * (P1 - P0) + t_[..., None] * (P3 - P0)
        c = [np.array(q, float) for q in FACE_DEF[f]]
        Lc = c[0] + s_[..., None] * (c[1] - c[0]) + t_[..., None] * (c[3] - c[0])
        ctx = dict(P=P, L=Lc, n=np.array(n, float), el=e, face=f, name=name, s=s_, t=t_, wpx=x2 - x1, hpx=y2 - y1)
        img[y1:y2, x1:x2, :3] = fn(ctx)
        img[y1:y2, x1:x2, 3] = 255
    return img


def bleed(img, passes=2):
    """Grows every painted rectangle into the transparent gutter around it (edge colours: no seams from mip bleed)."""
    import numpy as np
    a = img.copy()
    for _ in range(passes):
        op = a[..., 3] > 0
        acc = np.zeros(a.shape[:2] + (3,))
        cnt = np.zeros(a.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(a, dy, 0), dx, 1)
            so = np.roll(np.roll(op, dy, 0), dx, 1)
            acc += sh[..., :3] * so[..., None]
            cnt += so
        fill = (~op) & (cnt > 0)
        a[fill, :3] = acc[fill] / cnt[fill][:, None]
        a[fill, 3] = 255
    return a


def smoothstep(a, b, x):
    import numpy as np
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def hash01(*ints):
    """A repeatable pseudo-random 0..1 per integer lattice point (arrays allowed)."""
    import numpy as np
    h = np.zeros(np.broadcast(*ints).shape, dtype=np.uint64)
    for i, v in enumerate(ints):
        h = h ^ (np.asarray(v).astype(np.int64).astype(np.uint64) * np.uint64([0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D][i % 3]))
        h = (h ^ (h >> np.uint64(13))) * np.uint64(0x5BD1E995)
        h = h & np.uint64(0xFFFFFFFF)
    return (h % np.uint64(10007)).astype(float) / 10007.0


def vnoise3(P, cell, seed=0):
    """Smooth value noise over world positions P (..., 3), lattice `cell` units: 0..1."""
    import numpy as np
    q = P / cell
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * hash01(i[..., 0] + dx + seed * 7919, i[..., 1] + dy, i[..., 2] + dz)
    return out


def ramp(t, stops):
    import numpy as np
    t = np.clip(t, 0, 1)
    out = np.zeros(np.shape(t) + (3,))
    for c in range(3):
        out[..., c] = np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops])
    return out


def texel_grain(c, seed, amp):
    """Vanilla's hand-pixelled fur: per-texel stepped light/dark (a multiplier about 1) in short strands down the face (a texel
    shares part of its value with the one under it). c: the paint() context (the face's own texel grid, so every texel differs
    from its neighbours even on rotated boxes)."""
    import numpy as np
    import zlib
    h, w = c["s"].shape
    key = zlib.crc32((c["name"] + c["face"]).encode()) % 100003 + seed * 7
    iy, ix = np.mgrid[0:h, 0:w]
    a = hash01(ix + key, iy, np.full_like(ix, 3))
    b = hash01(ix + key, iy + 1, np.full_like(ix, 3))
    g = 0.6 * a + 0.4 * b
    g = np.round((g - 0.5) * 9) / 4                # nine steps: few neighbours share a value (vanilla: about 14 % flat pairs)
    return 1 + amp * np.clip(g, -1, 1)


def texel_jitter(c, seed, amp=3.0):
    """A per-texel, per-channel colour wobble of +-amp (0..255), as a hand-painted skin's: nearly every texel its own colour
    (stylecheck ncol) without changing the tone steps. Returns (h, w, 3) to add."""
    import numpy as np
    import zlib
    h, w = c["s"].shape
    key = zlib.crc32((c["name"] + c["face"]).encode()) % 100003 + seed * 13
    iy, ix = np.mgrid[0:h, 0:w]
    return np.stack([hash01(ix + key, iy, np.full_like(ix, k)) - 0.5 for k in (5, 6, 7)], -1) * 2 * amp
