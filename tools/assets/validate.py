"""Checks Real World's assets before a game run (docs/VEGETATION.md, "Adding a tree"). The repository holds two mods
(tools/assets/mods.py): Real World (assets/realworld, domain realworld, the framework and the vanilla stand-in tree roster)
and Real World Asset Pack (realworldassets/assets/realworldassets, domain realworldassets, the content). Each mod's own assets are
checked in its own domain; a reference resolves in realworld, realworldassets or game (vanilla).

    tools/.venv/Scripts/python.exe tools/assets/validate.py [species ...]

1. Every JSON file under assets/ and realworldassets/assets/ parses (Vintage Story's relaxed JSON: comments, unquoted keys,
   trailing commas).
2. For each tree species (tools/assets/species/<id>.json, or the ids given): every variant of every blocktype in
   realworldassets/assets/realworldassets/blocktypes/tree/<id>/ resolves each texture it uses, including the textures its shape
   names that the block does not override, to a file that exists (ours, or vanilla's for game: paths); its shapes exist; the
   species' textures are 32 x 32 (leaves-large, branch and *-2x2 64 x 64, as vanilla's) and the leaf textures are grey
   with see-through gaps. Its tree seed (itemtypes/tree/<id>) gets the same checks; its sapling's treeGen exists, and
   the generated <id>-sapling generator is newer than <id>-young.
3. Every other blocktype of each mod (plants, slabs, rails, water ...) gets the same texture and shape checks
   (shape and texture alternates included; vanilla variant lists such as game:abstract/fertility are expanded).
4. Every block code of every blocktype of a mod has a name in that mod's lang/en.json (a block of realworldassets in
   oregon's, a base block in the base's), every key of its lang parts is in its en.json (run merge_lang.py), and every
   lang key names something that exists (no orphans; treegen-species-<id> keys name roster species, in whichever mod
   has the roster entry or the species spec). The world settings (worldconfig.json) have names and descriptions in
   assets/game/lang/worldconfig-en.json, and no orphan keys.
5. Tree generators (worldgen/treegen/) name blocks that exist; roster entries (worldgen/rw-trees/) name generators that
   exist, ours or vanilla's (game:fir) and carry an integer "priority" if they have one; block patches name blocks that
   exist.
6. Every item or block stack named in a blocktype (drops, harvested stacks) or a recipe exists: codes of our domains
   against our blocktypes and itemtypes, game: codes against vanilla's base codes (a typo in the base code is caught;
   the variant part is not expanded).
Exit 1 if anything fails. With species ids given only those species are checked in step 2; steps 1 and 3-6 always run.
"""
import fnmatch
import itertools
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vsjson import load  # noqa: E402
from mods import BASE, BASE_DOMAIN, MOD_ROOTS, CONTENT, CONTENT_DOMAIN, REPO, assets_of, domain_of  # noqa: E402

ASSETS = REPO / "assets"  # (also holds the game domain's additions: assets/game)
# every mod of the repository: (domain, its assets folder), base first
MODS = [(domain_of(r), assets_of(r)) for r in MOD_ROOTS]
OWN = dict(MODS)  # domain -> assets folder
VS = Path(os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory") / "assets"
GAME_DIRS = [VS / "survival", VS / "game", VS / "creative"]

problems = []
notes = []


def fail(msg):
    problems.append(msg)


def try_load(f):
    """A JSON file, or None if it does not parse (check_json reports that)."""
    try:
        return load(f)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- assets by domain

def domain_dirs(dom):
    """The asset folders a domain's files can be in: vanilla's and the mods' additions to game, or a mod's own folder."""
    if dom == "game":
        return GAME_DIRS + [ASSETS / "game"]  # (a mod may add to the game domain)
    return [OWN[dom]] if dom in OWN else [ASSETS / dom]


def asset_file(domain_path, kind, ext, default_domain):
    """The file of an asset location ("game:block/x" or "block/x") under textures/, shapes/, ...; None if missing."""
    dom, _, path = domain_path.partition(":") if ":" in domain_path else (default_domain, "", domain_path)
    rel = Path(kind, *path.split("/"))
    rel = rel.with_name(rel.name + ext) if not rel.name.endswith(ext) else rel
    for d in domain_dirs(dom):
        if "*" in rel.name:  # a random-variant base ("var*"): the first file that matches
            hits = sorted((d / rel.parent).glob(rel.name)) if (d / rel.parent).exists() else []
            if hits:
                return hits[0]
        elif (d / rel).exists():
            return d / rel
    return None


def texture_exists(base, default_domain):
    """A texture base may end in * (random alternates: base1, base2, ...)."""
    if base.endswith("*"):
        dom, _, path = base[:-1].partition(":") if ":" in base else (default_domain, "", base[:-1])
        folder = Path(path).parent.as_posix()
        stem = Path(path).name
        for d in domain_dirs(dom):
            p = d / "textures" / folder
            if p.exists() and any(f.name.startswith(stem) and f.suffix == ".png" for f in p.iterdir()):
                return True
        return False
    return asset_file(base, "textures", ".png", default_domain) is not None


# ---------------------------------------------------------------- variants and ByType

def wildcard_match(pattern, code):
    if pattern.startswith("@"):
        return re.fullmatch(pattern[1:], code) is not None
    return fnmatch.fnmatchcase(code, pattern)


def load_props(ref):
    """The codes of a world property list ("game:block/rock" -> worldproperties/block/rock.json); None if it is not found."""
    dom, _, path = ref.partition(":") if ":" in ref else ("game", "", ref)
    dirs = GAME_DIRS if dom == "game" else domain_dirs(dom)
    for d in dirs:
        f = d / "worldproperties" / (path + ".json")
        if f.exists():
            data = load(f)
            vs = data.get("variants") or data.get("states") or []
            return [str(next((v[k] for k in v if k.lower() == "code"), "")) for v in vs if isinstance(v, dict)]
    return None


def expand_variants(bt):
    """Every variant code (path, without domain) of a blocktype, with its variant values."""
    groups = bt.get("variantgroups") or bt.get("variantGroups") or []
    code = bt["code"]
    lists = []
    for g in groups:
        states = list(g.get("states", []))
        if g.get("loadFromProperties"):
            loaded = load_props(g["loadFromProperties"])
            if loaded is None:
                notes.append(f"{code}: variant group {g.get('code')}: {g['loadFromProperties']} not found (group not expanded)")
            else:
                states += loaded
        lists.append([(g.get("code"), s) for s in states])
    out = []
    for combo in itertools.product(*lists) if lists else [()]:
        c = "-".join([code] + [s for _, s in combo])
        out.append((c, dict(combo)))
    allowed = bt.get("allowedVariants")
    skip = bt.get("skipVariants")
    if allowed:
        out = [o for o in out if any(wildcard_match(p, o[0]) for p in allowed)]
    if skip:
        out = [o for o in out if not any(wildcard_match(p, o[0]) for p in skip)]
    return out


def by_type(obj, key, code):
    """Resolves key or keyByType for one variant code (first matching pattern wins, as in the game)."""
    for k, v in obj.items():
        if k.lower() == (key + "bytype").lower() and isinstance(v, dict):
            for pat, val in v.items():
                if wildcard_match(pat, code):
                    return val
            return None
    for k, v in obj.items():
        if k.lower() == key.lower():
            return v
    return None


def subst(s, values):
    return re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), s)


def shape_textures(shape_base, default_domain):
    """The texture codes a shape names and their own paths (relative to the shape's domain)."""
    f = asset_file(shape_base, "shapes", ".json", default_domain)
    if f is None:
        return None, None
    sh = load(f)
    dom = shape_base.split(":")[0] if ":" in shape_base else default_domain
    return {k: v for k, v in (sh.get("textures") or {}).items()}, dom


def used_codes(shape_file):
    """Texture codes the shape's faces use (#code)."""
    sh = load(shape_file)
    codes = set()

    def walk(els):
        for e in els or []:
            for face in (e.get("faces") or {}).values():
                t = face.get("texture")
                if t and face.get("enabled", True) is not False:
                    codes.add(t.lstrip("#"))
            walk(e.get("children"))
    walk(sh.get("elements"))
    return codes


# ---------------------------------------------------------------- checks

# block texture keys that stand for several faces (the game's TextureAtlasManager.ResolveTextureDict)
FACE_ALIASES = {"sides": ["north", "east", "south", "west", "up", "down"],
                "horizontals": ["north", "east", "south", "west"], "verticals": ["up", "down"],
                "westeast": ["west", "east"], "northsouth": ["north", "south"]}


def check_json():
    n = 0
    for f in sorted(f for r in MOD_ROOTS for f in (r / "assets").rglob("*.json")):
        n += 1
        try:
            load(f)
        except Exception as e:  # noqa: BLE001
            fail(f"JSON: {f.relative_to(REPO)}: {e}")
    return n


def check_shape_ints():
    """Fields the game deserializes as integers must be written as integers in every shape: "96.0" for textureWidth makes the
    whole shape fail to load ("Input string '96.0' is not a valid integer"; every equid was invisible, 5dddfd7)."""
    n = 0

    def bad(v):
        return isinstance(v, float) or isinstance(v, bool)

    def faces(els, f):
        for e in els or []:
            for fn, fc in (e.get("faces") or {}).items():
                if isinstance(fc, dict) and "rotation" in fc and bad(fc["rotation"]):
                    fail(f"shape {f.relative_to(REPO)}: {e.get('name')} face {fn} rotation {fc['rotation']!r} is not an integer")
            faces(e.get("children"), f)

    for _, A in MODS:
        for f in sorted((A / "shapes").rglob("*.json")):
            sh = try_load(f)
            if not isinstance(sh, dict):
                continue
            n += 1
            for k in ("textureWidth", "textureHeight"):
                if k in sh and bad(sh[k]):
                    fail(f"shape {f.relative_to(REPO)}: {k} {sh[k]!r} is not an integer (the game will not load the shape)")
            for code, wh in (sh.get("textureSizes") or {}).items():
                if not isinstance(wh, list) or any(bad(x) for x in wh):
                    fail(f"shape {f.relative_to(REPO)}: textureSizes {code} {wh!r} are not integers (the game will not load the shape)")
            faces(sh.get("elements"), f)
    return n


def texture_variants(v):
    """The texture bases of one texture entry: its own and its alternates'."""
    if isinstance(v, str):
        return [v]
    if not isinstance(v, dict):
        return []
    out = [v["base"]] if v.get("base") else []
    for a in v.get("alternates") or []:
        out += texture_variants(a)
    return out


def shape_bases(sh):
    """The shape bases of one shape entry: its own and its alternates'."""
    if not isinstance(sh, dict):
        return []
    out = [sh["base"]] if sh.get("base") else []
    for a in sh.get("alternates") or []:
        out += shape_bases(a) if isinstance(a, dict) and a.get("base") else []
    return out


def check_blocktype(bt, label, dom):
    """Shapes and textures of every variant of one blocktype (of the mod with asset domain dom); returns the number of
    texture references checked."""
    checked = 0
    for code, values in expand_variants(bt):
        # shape: the block's shape (cube for drawtype cube), and its texture codes
        shape = by_type(bt, "shape", code)
        base = subst(shape.get("base"), values) if isinstance(shape, dict) and shape.get("base") else None
        textures = by_type(bt, "textures", code) or {}
        textures = {k: v for k, v in textures.items()}
        need = {}
        for alt in shape_bases(shape):
            alt = subst(alt, values)
            if "{" in alt:
                continue
            if asset_file(alt, "shapes", ".json", dom) is None:
                fail(f"{label}: {code}: shape {alt} missing")
        if base:
            sf = asset_file(base, "shapes", ".json", dom) if "{" not in base else None
            if sf is None:
                if "{" not in base:
                    continue  # (reported above)
            else:
                sdef, sdom = shape_textures(base, dom)
                drawtype = by_type(bt, "drawtype", code)
                if str(drawtype).lower() == "cube" or base.endswith("block/basic/cube"):
                    pass  # cube blocks take "all" and face keys from the block
                else:
                    aliased = dict(textures)
                    for alias, faces in FACE_ALIASES.items():
                        if alias in textures:
                            for fc in faces:
                                aliased.setdefault(fc, textures[alias])
                    for c in used_codes(sf):
                        if c in aliased:
                            need[c] = aliased[c]
                        elif "all" in textures and c not in (sdef or {}):
                            need[c] = textures["all"]  # the game falls back to "all" for a code the block does not set
                        elif c in (sdef or {}):
                            need[c] = {"base": (sdef[c] if ":" in sdef[c] else f"{sdom}:{sdef[c]}")}
                        else:
                            fail(f"{label}: {code}: shape {base} uses texture #{c}, which neither the shape nor the block sets")
        for k, v in textures.items():
            need.setdefault(k, v)
        for k, v in need.items():
            for tb in texture_variants(v):
                tb = subst(tb, values)
                if "{" in tb:
                    continue  # a placeholder of a runtime variant (berry stage, health state ...)
                checked += 1
                if not texture_exists(tb, dom):
                    fail(f"{label}: {code}: texture {k} = {tb} missing")
        for k in ("lod0Shape", "shapeInventory"):
            s2 = by_type(bt, k, code)
            for b2 in shape_bases(s2):
                if asset_file(subst(b2, values), "shapes", ".json", dom) is None:
                    fail(f"{label}: {code}: {k} {b2} missing")
    return checked


def vanilla_colormaps():
    """code -> texture base of the vanilla colour maps (game and survival config/colormaps.json; survival's wins)."""
    out = {}
    for d in ("game", "survival"):
        f = VS / d / "config" / "colormaps.json"
        if f.exists():
            for e in load(f):
                out[e["code"]] = e
    return out


MAX_COLORMAPS = 40  # colorMapRects[40] in the game's colormap.vsh


def check_colormaps():
    """Custom colour maps (tools/assets/make_colormap.py): each patch of game:config/colormaps.json (of either mod) adds a
    code that starts with "realworld", has a 128 x 16 (or 16-row) png that exists, and fits the shader's 40 maps; every
    seasonColorMap / climateColorMap named in our blocktypes and shapes is a vanilla or our map. Returns the number of
    custom maps."""
    vanilla = vanilla_colormaps()
    ours = {}
    patches = [f for _, A in MODS for f in (sorted((A / "patches").glob("*.json")) if (A / "patches").exists() else [])]
    for f in patches:
        patch = try_load(f)
        for e in patch if isinstance(patch, list) else []:
            if e.get("file") != "game:config/colormaps.json":
                continue
            v = e.get("value") or {}
            code = v.get("code", "")
            where = f.relative_to(REPO).as_posix()
            if e.get("op") != "add" or not code.startswith("realworld"):
                fail(f"colormap: {where}: want op add of a code starting 'realworld' (got {e.get('op')} {code!r})")
                continue
            if code in vanilla or code in ours:
                fail(f"colormap: {where}: code {code} is already defined")
            base = ((v.get("texture") or {}).get("base")) or ""
            png = asset_file(base, "textures", ".png", BASE_DOMAIN)
            if png is None:
                fail(f"colormap: {where}: texture {base} not found")
            else:
                try:
                    from PIL import Image
                    w, h = Image.open(png).size
                    if h != 16 or w < 16:
                        fail(f"colormap: {png.relative_to(REPO).as_posix()} is {w} x {h}; season maps are 128 x 16 (16 rows)")
                except ImportError:
                    pass
            if not v.get("loadIntoBlockTextureAtlas"):
                fail(f"colormap: {where}: loadIntoBlockTextureAtlas must be true")
            ours[code] = f
    if len(vanilla) + len(ours) > MAX_COLORMAPS:
        fail(f"colormap: {len(vanilla)} vanilla + {len(ours)} custom maps exceed the shader's {MAX_COLORMAPS}")
    known = set(vanilla) | set(ours)
    # a climate map is picked by a 4-bit index (the first 15 maps), so a custom one cannot be a climate map
    climate_ok = {c for c, e in vanilla.items() if "climate" in c}
    files = [f for _, A in MODS for kind in ("blocktypes", "shapes") for f in (A / kind).rglob("*.json")]

    def walk(o, f):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("seasonColorMap", "climateColorMap") and isinstance(v, str) and v not in known:
                    fail(f"colormap: {f.relative_to(REPO).as_posix()}: {k} {v!r} is not a vanilla or custom colour map")
                elif k in ("seasonColorMapByType", "climateColorMapByType") and isinstance(v, dict):
                    for c in v.values():
                        if isinstance(c, str) and c not in known:
                            fail(f"colormap: {f.relative_to(REPO).as_posix()}: {k} {c!r} is not a vanilla or custom colour map")
                if k in ("climateColorMap",) and isinstance(v, str) and v in ours:
                    fail(f"colormap: {f.relative_to(REPO).as_posix()}: custom map {v} used as a climate map (only the first 15 maps can be)")
                walk(v, f)
        elif isinstance(o, list):
            for x in o:
                walk(x, f)
    for f in files:
        o = try_load(f)
        if o is not None:
            walk(o, f)
    return len(ours)


def check_species(sid):
    """A tree species of the content mod (Real World Asset Pack): its blocktypes, seed, sapling generator and textures."""
    OURS, DOM = CONTENT, CONTENT_DOMAIN
    folder = OURS / "blocktypes" / "tree" / sid
    if not folder.exists():
        fail(f"{sid}: no blocktypes in {folder.relative_to(REPO)} (run make_tree.py {sid})")
        return 0
    checked = 0
    for f in sorted(folder.glob("*.json")):
        checked += check_blocktype(load(f), sid, DOM)
    items = sorted((OURS / "itemtypes" / "tree" / sid).glob("*.json"))
    if not items:
        fail(f"{sid}: no tree seed in {(OURS / 'itemtypes' / 'tree' / sid).relative_to(REPO).as_posix()} (run make_tree.py {sid})")
    for f in items:
        checked += check_blocktype(load(f), sid, DOM)  # (an item's shape and textures resolve as a block's do)
    sap = try_load(folder / "sapling.json") or {}
    gen = ((sap.get("attributes") or {}).get("treeGen") or "")
    gdom, _, gname = gen.partition(":")
    if gdom in OWN and not (OWN[gdom] / "worldgen" / "treegen" / f"{gname}.json").exists():
        fail(f"{sid}: the sapling grows tree generator {gen}, which does not exist (run make_tree.py {sid})")
    # the generated sapling tree must follow its young generator
    sg, yg = OURS / "worldgen" / "treegen" / f"{sid}-sapling.json", OURS / "worldgen" / "treegen" / f"{sid}-young.json"
    if sg.exists() and yg.exists():
        import hashlib
        m = re.search(r"sha1 ([0-9a-f]{12})", sg.read_text(encoding="utf-8").splitlines()[0])
        if not m or m.group(1) != hashlib.sha1(yg.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]:
            fail(f"{sid}: {sg.name} is older than {yg.name} (run make_tree.py {sid} --no-textures)")
    # texture sizes and leaf texture style
    try:
        from PIL import Image
        import numpy as np
        tdir = OURS / "textures" / "block" / "tree" / sid
        style = []
        for p in sorted(tdir.glob("*.png")):
            im = Image.open(p)
            want = (64, 64) if p.stem in ("leaves-large", "branch") or p.stem.endswith("-2x2") else (32, 32)
            if im.size != want:
                fail(f"{sid}: {p.name} is {im.size[0]} x {im.size[1]}, not {want[0]} x {want[1]}")
            if p.stem.startswith("leaves"):
                a = np.asarray(im.convert("RGBA")).astype(int)
                m = a[..., 3] > 0
                cover = m.mean()
                if not (0.3 <= cover <= 0.8):
                    fail(f"{sid}: {p.name} covers {cover:.0%} (vanilla's leaves: 45-60%)")
                # a faint cast is allowed: blue-green conifers (spruce, noble fir) are multiplied by about (0.90, 1.0, 1.10)
                if m.any() and (abs(a[..., 0] - a[..., 1])[m].max() > 24 or abs(a[..., 1] - a[..., 2])[m].max() > 24):
                    fail(f"{sid}: {p.name} is coloured; leaf textures are grey (the game tints them)")
                # style hints (notes, not failures): vanilla's leaves stay in a narrow grey band, and lone
                # (4-neighbour-free) pixels are at most about 3% of the covered pixels (pine1 large: 55 of 1865)
                if m.any():
                    g = a[..., :3].mean(-1)[m]
                    n4 = sum(np.roll(m, s, ax) for s in (1, -1) for ax in (0, 1))
                    lone = int((m & (n4 == 0)).sum())
                    if g.max() > 215 or g.std() > 46 or lone > 0.035 * m.sum():
                        style.append(f"{p.stem} max {g.max():.0f} std {g.std():.0f} lone {lone}")
        if style:
            notes.append(f"{sid}: leaf style off vanilla's (aim: grey max <= 215, std <= 46, lone pixels <= 3.5%; "
                         f"docs/VEGETATION.md, Adding a tree): " + "; ".join(style))
    except ImportError:
        notes.append("PIL not found: texture sizes not checked")
    return checked


def all_block_codes():
    """domain -> {block code (without domain): its file} of every mod's blocktypes."""
    out = {}
    for dom, A in MODS:
        codes = out[dom] = {}
        for f in sorted((A / "blocktypes").rglob("*.json")):
            try:
                bt = load(f)
            except Exception:  # noqa: BLE001  (reported by check_json)
                continue
            if not isinstance(bt, dict) or "code" not in bt:
                continue
            for code, _ in expand_variants(bt):
                codes[code] = f
    return out


_item_codes = None


def all_item_codes():
    """domain -> {item code (without domain): its file} of every mod's itemtypes (the tree seeds)."""
    global _item_codes
    if _item_codes is not None:
        return _item_codes
    out = _item_codes = {}
    for dom, A in MODS:
        codes = out[dom] = {}
        for f in sorted((A / "itemtypes").rglob("*.json")) if (A / "itemtypes").exists() else []:
            it = try_load(f)
            if isinstance(it, dict) and "code" in it:
                for code, _ in expand_variants(it):
                    codes[code] = f
        # items added to another item file by a patch (the creature items of mammals: patches/*-creature.json add states to
        # itemtypes/creature/creature.json, which the bird generator writes): variant group 0's states, as "<code>-<state>"
        for f in sorted((A / "patches").glob("*-creature.json")) if (A / "patches").exists() else []:
            for op in try_load(f) or []:
                if isinstance(op, dict) and op.get("path") == "/variantgroups/0/states" and op.get("op") in ("add", "addmerge"):
                    for st in op.get("value") or []:
                        codes[f"creature-{st}"] = f
    return out


UI_PREFIXES = ("ui-", "climate-", "world-", "zoo-menu", "zoo-msg-", "museum-menu", "museum-msg-", "guide-", "menu-", "hoe-")  # lang keys of the mod's own interface (lang/parts/ui.json; the climate overlay's; the world, zoo and museum menus, messages and guide maps; the in-game error when hoeing a soil slab), not block, item or species names


def species_ids():
    """Every tree species: a spec in tools/assets/species or a roster entry (worldgen/rw-trees) in either mod."""
    return {p.stem for p in (HERE / "species").glob("*.json")} | \
        {p.stem for _, A in MODS for p in (A / "worldgen" / "rw-trees").glob("*.json")}


def check_lang(dom, A, codes):
    """One mod's names: its blocks and items in its own lang/en.json (codes: that mod's block codes)."""
    items = all_item_codes()[dom]
    lang_file = A / "lang" / "en.json"
    en = load(lang_file) if lang_file.exists() else {}
    patterns = [k[len("block-"):] for k in en if k.startswith("block-")]
    for code, f in sorted(codes.items()):
        if not any(wildcard_match(p, code) for p in patterns):
            fail(f"lang: no name for block {dom}:{code} ({f.relative_to(REPO).as_posix()}; names go in {lang_file.relative_to(REPO).as_posix()})")
    item_patterns = [k[len("item-"):] for k in en if k.startswith("item-")]
    for code, f in sorted(items.items()):
        if not any(wildcard_match(p, code) for p in item_patterns):
            fail(f"lang: no name for item {dom}:{code} ({f.relative_to(REPO).as_posix()}; names go in {lang_file.relative_to(REPO).as_posix()})")
    for part in sorted((A / "lang" / "parts").glob("*.json")):
        for k, v in load(part).items():
            if en.get(k) != v:
                fail(f"lang: {dom} {part.name}: {k} is not in en.json (run tools/assets/merge_lang.py)")
    # birds (Real World Asset Pack, entities/bird/, written by tools/birds/datagen/gen-species.js): one name per entity code
    # (item-creature-<species>-<form>), plus the handbook group and Heartwood: Wingspan's game-domain keys per species
    birds = {}
    for f in sorted((A / "entities" / "bird").glob("*.json")):
        e = load(f)
        forms = next((g["states"] for g in e.get("variantgroups", []) if g.get("code") == "form"), [])
        birds[e["code"]] = [f"{e['code']}-{s}" for s in forms]
    for sid, ecodes in birds.items():
        for c in ecodes:
            if f"item-creature-{c}" not in en:
                fail(f"lang: no name for bird {dom}:{c} (tools/birds/datagen/gen-species.js writes lang/parts/birds.json)")
    bird_entities = {c for cs in birds.values() for c in cs}
    for f in sorted((A / "entities").glob("*/*.json")):
        if f.parent.name == "bird":
            continue
        e = load(f)  # (mammals: entities/mammal/<code>.json with variant groups; the names are item-creature-<code>)
        if isinstance(e, dict) and "code" in e:
            for c, _ in expand_variants(e):
                bird_entities.add(c)
    # the other creatures (entities/animal, entities/equid ...): one name per entity code, a corpse name, the handbook group, death messages
    fauna = set()
    for f in sorted((A / "entities").rglob("*.json")):
        if f.parent.name != "bird":
            fauna |= {c for c, _ in expand_variants(load(f))}
    creature_entities = bird_entities | fauna
    creature_key = ("itemdesc-creature-", "prefixandcreature-", "deathmsg-", "creaturegroup-", "game:creaturegroup-")
    bird_key = re.compile(r"^(creaturegroup-birds-|game:creaturegroup-birds-|game:birds-species-|game:birds-ws-(desc|habitat|behavior|hint)-)(\w+)$")
    # orphans: a name for a block or species that does not exist (a renamed or removed block leaves its key behind, and
    # merge_lang.py never deletes keys)
    species = species_ids()
    # another mod's domain our patches target (felinae: the bobcat variant we add to Felinae's lynx): its item and creature
    # names are keyed in that domain (felinae:item-...) or as game:prefixandcreature-<mod>-..., and are not ours to check
    patched = set()
    for f in sorted((A / "patches").glob("*.json")):
        patched |= set(re.findall(r'"file"\s*:\s*"([a-z0-9]+):', f.read_text(encoding="utf-8")))
    foreign = tuple(d + ":" for d in patched - {"game", dom}) + tuple(f"game:prefixandcreature-{d}-" for d in patched - {"game", dom})
    for k in en:
        if foreign and k.startswith(foreign):
            pass  # a name for a thing a patch of ours adds to another mod
        elif k.startswith("item-creature-") and creature_entities:
            if k[len("item-creature-"):] not in creature_entities:
                fail(f"lang: orphan key {k}: no {dom} creature entity matches it")
        elif k.startswith("item-dead-creature-") and creature_entities:
            if k[len("item-dead-creature-"):] not in creature_entities:
                fail(f"lang: orphan key {k}: no {dom} creature entity matches it")
        elif k.startswith(creature_key) and not bird_key.match(k) and fauna:
            pass  # a creature's description, group, death message (names the game looks up by the entity's code)
        elif bird_key.match(k):
            if bird_key.match(k).group(3) not in birds:
                fail(f"lang: orphan key {k}: no such bird species")
        elif k.startswith(("blockdesc-", "itemdesc-", "handbook-")) or re.match(r"(block|item)-handbook(title|text)-", k):
            pass  # descriptions, notes and guide pages: handbookcheck.py
        elif k.startswith("block-"):
            pat = k[len("block-"):]
            if not any(wildcard_match(pat, c) for c in codes):
                fail(f"lang: orphan key {k}: no {dom} block matches it (delete it from en.json and its part)")
        elif k.startswith("item-"):
            if not any(wildcard_match(k[len("item-"):], c) for c in items):
                fail(f"lang: orphan key {k}: no {dom} item matches it")
        elif k.startswith(UI_PREFIXES):
            pass  # interface text (HUD, menus, hotkeys); used by src/Client; see the note on unused ones below
        elif k.startswith("treegen-species-"):
            # names a roster species (the game shows it for a species of the roster), not a block
            if k[len("treegen-species-"):] not in species:
                fail(f"lang: orphan key {k}: no such species")
        elif k.startswith("game:treeseed-planted-"):
            # BlockEntitySapling names a planted seed by this game-domain key
            if k[len("game:treeseed-planted-"):] not in species:
                fail(f"lang: orphan key {k}: no such species")
        else:
            fail(f"lang: key {k} is not a block or species name (item and other names are not checked; is it needed?)")
    ui = [k for k in en if k.startswith(UI_PREFIXES)]
    if ui:
        src_text = " ".join(f.read_text(encoding="utf-8", errors="replace") for f in (REPO / "src").rglob("*.cs"))
        unused = [k for k in ui if k[len("ui-"):] not in src_text and k not in src_text]
        if unused:  # a note only: the C# may build a key from parts
            notes.append(f"lang: {len(unused)} ui-* keys never appear in src/**/*.cs as written (e.g. {unused[0]}); unused, or built from parts?")


def check_worldconfig():
    """worldconfig.json (the world settings) against assets/game/lang/worldconfig-en.json."""
    wc_file = REPO / "worldconfig.json"
    lang_file = ASSETS / "game" / "lang" / "worldconfig-en.json"
    if not wc_file.exists():
        return
    wc = load(wc_file)
    lang = load(lang_file) if lang_file.exists() else {}

    def vanilla_world_settings():
        """Vanilla's world settings (defined in VSSurvivalMod.dll), known by their worldattribute-<code> names in its lang."""
        f = VS / "game" / "lang" / "en.json"
        return {k[len("worldattribute-"):] for k in (load(f) if f.exists() else {}) if k.startswith("worldattribute-")}
    used = set()

    def need(key, what):
        used.add(key)
        if key not in lang:
            fail(f"worldconfig: no lang key {key} ({what})")

    for ps in wc.get("playStyles", []):
        lc = ps.get("langCode", ps.get("code"))
        need(f"playstyle-{lc}", f"name of play style {ps.get('code')}")
        need(f"playstyle-desc-{lc}", f"description of play style {ps.get('code')}")
        known = {a["code"] for a in wc.get("worldConfigAttributes", [])} | vanilla_world_settings()
        for k in ps.get("worldConfig", {}):
            if k not in known and not k.startswith("world") and k not in ("gameMode", "temporalStability", "temporalStorms",
                                                                          "graceTimer", "spawnRadius", "realworldDerivedStreams"):  # (the last: src/WorldOptions.cs, not on the form)
                fail(f"worldconfig: play style {ps.get('code')} sets {k}, which is not a world setting of this mod")
    cats = set()
    for a in wc.get("worldConfigAttributes", []):
        c = a["code"]
        cats.add(a.get("category"))
        if a.get("onCustomizeScreen") is False:
            continue  # hidden setting: needs no name
        need(f"worldattribute-{c}", f"name of setting {c}")
        need(f"worldattribute-{c}-desc", f"description of setting {c}")
        if a.get("dataType") == "intRange":
            need(f"worldattribute-{c}-unit", f"unit of setting {c}") if f"worldattribute-{c}-unit" in lang else None
        for v in a.get("names") or a.get("values", []):
            # the game looks the value up as it is written in "names" if the setting has them, else in "values"
            need(f"worldconfig-{c}-{v}", f"name of value {v} of setting {c}")
        if a.get("default") is not None and a.get("values") and str(a["default"]) not in map(str, a["values"]):
            fail(f"worldconfig: setting {c}: default {a['default']!r} is not one of {a['values']}")
    for c in cats:
        need(f"worldconfig-category-{c}", f"name of category {c}")
    for k in lang:
        # the world map's layer names ride in this file too: the game reads only <code>.json and worldconfig-<code>.json
        # lang files, and vanilla looks the names up as game:maplayer-<layer code>
        if k.startswith("maplayer-realworld-"):
            continue
        if k not in used and not k.endswith("-unit"):
            fail(f"worldconfig: orphan lang key {k} (no setting, value or play style uses it)")
        if k.endswith("-unit") and f"worldattribute-{k[len('worldattribute-'):-len('-unit')]}" not in lang:
            fail(f"worldconfig: orphan lang key {k}")


def block_exists(code, codes, default):
    """True/False for a block of one of our domains (codes: domain -> codes), None for any other (not expanded here)."""
    dom, _, path = code.partition(":") if ":" in code else (default, "", code)
    if dom in OWN:
        mine = codes[dom]
        return any(wildcard_match(path, c) for c in mine) if "*" in path else path in mine
    return None  # vanilla codes are not expanded here


def check_worldgen(dom, A, codes):
    """One mod's tree generators, roster entries and recipes."""
    gens = {f"{d}:{f.stem}" for d, B in MODS for f in (B / "worldgen" / "treegen").glob("*.json")}
    for f in sorted((A / "worldgen" / "treegen").glob("*.json")):
        tg = try_load(f)
        if tg is None:
            continue
        tb = tg.get("treeBlocks") or {}
        for k in ("logBlockCode", "otherLogBlockCode", "leavesBlockCode", "leavesBranchyBlockCode", "vinesBlockCode", "vinesEndBlockCode", "mossDecorCode"):
            c = tb.get(k)
            if c and block_exists(c, codes, dom) is False:
                fail(f"treegen {f.name}: {k} {c} is not a block")
        for k in ("leavesBlockCode", "leavesBranchyBlockCode"):
            c = tb.get(k, "")
            cdom, _, path = c.rpartition(":")
            if (cdom or dom) in OWN and path.split("-")[1:2] == ["grown"]:
                for i in range(1, 8):
                    alt = path.replace("-grown-", f"-grown{i}-", 1)
                    if alt not in codes[cdom or dom]:
                        fail(f"treegen {f.name}: {k}: no {alt} (leaves need grown1..7 for colour variety)")
    vanilla_gens = {"game:" + p.stem for p in (VS / "survival" / "worldgen" / "treegen").glob("*.json")}
    for f in sorted((A / "worldgen" / "rw-trees").glob("*.json")):
        r = try_load(f)
        if r is None:
            continue
        if r.get("species") != f.stem:
            fail(f"roster {f.name}: species is {r.get('species')!r}, the file name says {f.stem!r}")
        # which entry of a species the world uses: the highest priority (0 for a base stand-in, 10 for the content mod's)
        if "priority" in r and (not isinstance(r["priority"], int) or isinstance(r["priority"], bool)):
            fail(f"roster {f.name}: priority must be an integer (got {r['priority']!r})")
        for name, sc in (r.get("sizes") or {}).items():
            g = sc.get("generator", "")
            g = g if ":" in g else f"{dom}:{g}"
            if g not in gens and g not in vanilla_gens:
                fail(f"roster {f.name}: size {name}: no tree generator {g}")
            if not (0 < sc.get("minSize", 0.8) <= sc.get("maxSize", 1.2)):
                fail(f"roster {f.name}: size {name}: minSize/maxSize out of order")
        for key in ("trial", "ordinary"):
            sw = ((r.get(key) or {}).get("sizeWeights") or {})
            for name in sw:
                if name not in (r.get("sizes") or {}):
                    fail(f"roster {f.name}: {key} size weight for {name}, which is not a size class")
            env = r.get(key) or {}
            if env and not (env.get("minTemp", -40) < env.get("maxTemp", 40) and env.get("minRain", 0) < env.get("maxRain", 255)
                            and env.get("minForest", 0) < env.get("maxForest", 255) and env.get("minHeight", 0) < env.get("maxHeight", 1)):
                fail(f"roster {f.name}: {key} has a range with its minimum at or over its maximum")
    for f in sorted((A / "recipes").rglob("*.json")):
        rs = try_load(f)
        if rs is None:
            continue
        for r in rs if isinstance(rs, list) else [rs]:
            ing = r.get("ingredients") or {}
            items = (list(ing.values()) if isinstance(ing, dict) else list(ing)) + [r.get("output") or {}]  # grid: by letter; barrel: a list
            for it in items:
                c = it.get("code")
                if it.get("type") == "block" and c and block_exists(c, codes, dom) is False:
                    fail(f"recipe {f.relative_to(A).as_posix()}: no block {c}")


_vanilla_bases = None


def vanilla_bases():
    """Lower-case base codes of vanilla's blocktypes and itemtypes."""
    global _vanilla_bases
    if _vanilla_bases is None:
        _vanilla_bases = set()
        for d in GAME_DIRS:
            for kind in ("blocktypes", "itemtypes"):
                for f in (d / kind).rglob("*.json"):
                    try:
                        bt = load(f)
                    except Exception:  # noqa: BLE001
                        continue
                    if isinstance(bt, dict) and isinstance(bt.get("code"), str):
                        _vanilla_bases.add(bt["code"].lower())
    return _vanilla_bases


def stack_ok(kind, code, codes, default):
    """None if a drop/ingredient stack exists (or cannot be checked), else why not. kind is "item" or "block"; default is
    the domain of the mod the stack is named in."""
    dom, _, path = code.partition(":") if ":" in code else (default, "", code)
    path = re.sub(r"\{\w+\}", "*", path)
    if dom in OWN:
        if kind == "item":
            return None if any(wildcard_match(path, c) for c in all_item_codes()[dom]) else f"no such {dom} item"
        return None if any(wildcard_match(path, c) for c in codes[dom]) else f"no such {dom} block"
    if dom != "game":
        return None
    parts = path.lower().split("-")
    bases = vanilla_bases()
    if any("-".join(parts[:i]) in bases for i in range(1, len(parts) + 1)) or path.startswith("*"):
        return None
    return "no vanilla block or item of that name"


def walk_stacks(obj):
    """Every {"type": "item"|"block", "code": ...} stack in a JSON value."""
    if isinstance(obj, dict):
        if obj.get("type") in ("item", "block") and isinstance(obj.get("code"), str):
            yield obj["type"], obj["code"]
        for v in obj.values():
            yield from walk_stacks(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_stacks(v)


def check_refs(dom, A, codes):
    """Drops and harvested stacks of every blocktype of a mod, ingredients and outputs of every recipe, block patches."""
    for f in sorted((A / "blocktypes").rglob("*.json")):
        try:
            bt = load(f)
        except Exception:  # noqa: BLE001
            continue
        for kind, code in sorted(set(walk_stacks(bt))):
            why = stack_ok(kind, code, codes, dom)
            if why:
                fail(f"{f.relative_to(A).as_posix()}: {kind} {code}: {why}")
    for f in sorted((A / "recipes").rglob("*.json")):
        for kind, code in sorted(set(walk_stacks(try_load(f) or {}))):
            why = stack_ok(kind, code, codes, dom)
            if why:
                fail(f"recipe {f.relative_to(A).as_posix()}: {kind} {code}: {why}")
    for sub in ("rw-blockpatches", "rw-ordinarypatches", "rw-surfacepatches"):
        for f in sorted((A / "worldgen" / sub).glob("*.json")):
            for i, patch in enumerate(try_load(f) or []):
                for c in patch.get("blockCodes") or []:
                    why = stack_ok("block", c, codes, dom)
                    if why:
                        fail(f"{sub} {f.name} #{i} ({patch.get('plant', '?')}): {c}: {why}")


def check_other_blocktypes(dom, A):
    """Textures and shapes of every blocktype of a mod outside blocktypes/tree/ (plants, slabs, rails, water)."""
    n = 0
    for f in sorted((A / "blocktypes").rglob("*.json")):
        if f.relative_to(A / "blocktypes").parts[0] == "tree":
            continue
        try:
            bt = load(f)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(bt, dict) and "code" in bt:
            n += check_blocktype(bt, f.stem, dom)
    return n


def main():
    ids = sys.argv[1:] or sorted(p.stem for p in (HERE / "species").glob("*.json"))
    n = check_json()
    print(f"JSON: {n} files under assets/ and realworldassets/assets/ parsed")
    print(f"shapes: {check_shape_ints()} checked for integer texture sizes and face rotations")
    for sid in ids:
        k = check_species(sid)
        print(f"species {sid}: {k} texture references checked")
    for dom, A in MODS:
        print(f"{dom}: other blocktypes: {check_other_blocktypes(dom, A)} texture references checked")
    print(f"colour maps: {check_colormaps()} custom maps checked")
    codes = all_block_codes()
    for dom, A in MODS:
        check_lang(dom, A, codes[dom])
        print(f"{dom} lang: {len(codes[dom])} block codes checked")
    check_worldconfig()
    for dom, A in MODS:
        check_worldgen(dom, A, codes)
        check_refs(dom, A, codes)
    print("worldgen, recipes and drops checked")
    from integration import check_integration  # noqa: E402  (integration.py: the vanilla gameplay rules)
    print(f"integration: {check_integration()} things checked")
    from handbookcheck import check_handbook  # noqa: E402  (handbookcheck.py: descriptions, notes, guides and the story)
    print(f"handbook: {check_handbook(fail)} things checked")
    for m in sorted(set(notes)):
        print("note:", m)
    if problems:
        print(f"\n{len(problems)} problems:")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    print("\nOK")


if __name__ == "__main__":
    main()
