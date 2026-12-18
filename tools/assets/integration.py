"""Checks that Real World's assets work with the vanilla game's rules (Vintage Story 1.22), not only that they are well formed
(validate.py does that and calls check_integration() from here). Vanilla matches wildcards only inside their own domain
(WildcardUtil.Match), so a vanilla rule naming `flower-*` never sees `realworldassets:flower-*`: most findings below are
that gap. Both mods are checked: Real World (realworld) and Real World Asset Pack (realworldassets).

    tools/.venv/Scripts/python.exe tools/assets/integration.py

I1. Dead ByType keys. Every key of every object named ...ByType, at any depth (attributes included), in a blocktype,
    itemtype or entity must match a variant code of that asset. The game matches `*` wildcards (and @regex), a key with a domain
    against domain:code. A key that matches nothing is silently ignored, so its value never applies (a `log-` pattern on a
    `logresin` block leaves the harvested resin log looking full).
I2. Fruiting bushes. A block with the FruitingBush entity behaviour must give every variant a cuttingBlockCode naming a block that
    exists. Vanilla's knife-harvest code (ItemKnife -> SetHarvested) builds an AssetLocation from that attribute and throws on null.
I3. Pannable. A block with attributes.pannable needs a pannedBlock that exists and a panningDrops key of vanilla's pan
    (blocktypes/wood/pan.json) or of a patch of ours that matches its code as BlockPan matches it (Code.ToShortString(): bare for
    game, domain:path for others), or panning it throws "no drops defined for source mat". Also: a base-mod sand, gravel or wet
    sand slab must be pannable if the full block it stands for is (vanilla's sand and gravel are; panning is the copper and flint loop).
I4. Slab parity (assets/realworld/blocktypes/*slab*.json). A slab matches the full block it imitates on blockmaterial,
    requiredMiningTier, propickable (the prospecting pick acts only on propickable blocks) and the presence of UnstableFalling
    (a slab under no support must fall as the block does).
I5. Entities. A creature with drops needs a server "harvestable" behaviour that holds them (the corpse is harvested with a knife
    and the handbook lists the loot from it); an animal is tagged "huntable"; every code and form has a creature item
    (creature-<code>, as vanilla's itemtypes/creature/creature.json) so it can be spawned from the creative inventory.
I6. Food. Anything with nutritionProps also has transitionableProps with a Perish entry (food spoils); a food itemtype
    (itemtypes/food) also has nutritionPropsWhenInMeal or inPieProperties (a meal or pie ignores an ingredient without them).
I7. Domain reach. The wildcard block and item patterns of vanilla's consumers (recipes of every type, multi-stage constructions
    such as boat-construction and the water wheel, entity spawnconditions insideBlockCodes, the scythe's codePrefixes and the
    pan's panningDrops) are matched against our codes with the domain ignored. A pattern that matches some of ours is reported
    unless our assets carry a counterpart: a recipe of the same type that makes the same output from codes of ours, or a recipe
    naming the same pattern in our domain, or a JSON patch of ours on the same vanilla file that adds our codes.
    (Counterparts made in C#, such as Wildlife.cs for fish, are not seen here.)
I8. Regrowth, replanting and obtainability. (a) A block of ours with vanilla's CuttableTallGrass behaviour (a knife cut leaves the
    "eaten" stubble that regrows) needs a variant group named "tallgrass" with an "eaten" state, and every eaten variant a
    Transient entity and transientProps whose convertTo exists; a block that gives drygrass to a knife with neither that behaviour
    nor a harvested state (the tall plants regrow from theirs) is cut for good, unlike vanilla's tall grass. (b) Vanilla's wild
    berry bushes: the base mod drops vanilla's fruitingbush- patches that start with one of UnderstoryPass.ReplacedVanilla; each
    fruit so dropped must be one a fruitingbush of ours gives as its cutting (otherwise that fruit cannot be had in Real World
    worlds). (c) An itemtype of class RealWorldWildRoot names an existing block in its plantBlock attribute. (d) Every UnderstoryPass.AbsentVanilla prefix starts some vanilla patch.

Findings are looked up in tools/assets/integration-allow.json (relaxed JSON). "accepted": a deliberate choice, not reported.
"todo": a known gap with a pointer to its audit report, printed as a note: line (one per entry, with a count) and not a failure.
Every other finding fails validate.py. An entry names a rule ("rule"), a finding key ("code": fnmatch wildcards allowed, or a list
of them) and a "reason"; todo entries also a "report". A finding's key is printed in its line, so it can be copied into the file.
"""
import fnmatch
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# validate's helpers. When validate.py itself runs it is the module __main__, and importing "validate" would load a second
# copy with its own problems and notes lists, so take the running one.
_main = sys.modules.get("__main__")
if _main is not None and hasattr(_main, "check_json"):
    V = _main
else:
    import validate as V  # noqa: E402
MODS, OWN, GAME_DIRS, REPO = V.MODS, V.OWN, V.GAME_DIRS, V.REPO
by_type, expand_variants, wildcard_match = V.by_type, V.expand_variants, V.wildcard_match
all_block_codes, all_item_codes, try_load, fail, notes = V.all_block_codes, V.all_item_codes, V.try_load, V.fail, V.notes

ALLOW_FILE = HERE / "integration-allow.json"
SURVIVAL = GAME_DIRS[0]
GAME = GAME_DIRS[1]

# the base mod's slab blocktype -> the full block it stands for (src/Worldgen/SlabPass.cs: Prefixes and Exact). A domain-less
# code is vanilla's; "realworld:" ones are the base mod's own full blocks.
SLAB_OF = {"soilslab": "soil", "forestfloorslab": "forestfloor", "sandslab": "sand", "gravelslab": "gravel",
           "rockslab": "rock", "muddygravelslab": "muddygravel", "packeddirtslab": "packeddirt",
           "drypackeddirtslab": "drypackeddirt", "stonepathfullslab": "stonepathfullblock",
           "wetsandslab": "realworld:wetsand", "roadslab": "realworld:roadsurface"}
# our ground blocks that are sand or gravel in all but name: vanilla's panning (and falling) rules apply to them too
PAN_LIKE = {"sandslab": "sand", "gravelslab": "gravel", "wetsandslab": "sand", "wetsand": "sand"}


# ---------------------------------------------------------------- the allowlist and the report

class Report:
    """Collects findings: each is a failure, a todo note or accepted, by the allowlist."""

    def __init__(self):
        raw = try_load(ALLOW_FILE) if ALLOW_FILE.exists() else {}
        self.accepted = [dict(e, hits=0) for e in (raw or {}).get("accepted", [])]
        self.todo = [dict(e, hits=0, eg=[]) for e in (raw or {}).get("todo", [])]
        self.failed = 0

    @staticmethod
    def _hit(entries, rule, key):
        for e in entries:
            codes = e.get("code", "")
            if e.get("rule") == rule and any(fnmatch.fnmatchcase(key, c) for c in ([codes] if isinstance(codes, str) else codes)):
                return e
        return None

    def add(self, rule, key, msg):
        """One finding: key is what the allowlist's "code" matches, msg the text of its line."""
        e = self._hit(self.accepted, rule, key)
        if e:
            e["hits"] += 1
            return
        e = self._hit(self.todo, rule, key)
        if e:
            e["hits"] += 1
            if len(e["eg"]) < 3 and key not in e["eg"]:
                e["eg"].append(key)
            return
        self.failed += 1
        fail(f"integration {rule}: {msg} [allowlist key: {key}]")

    def finish(self):
        for e in self.todo:
            if e["hits"]:
                what = e["code"] if isinstance(e["code"], str) else f"{len(e['code'])} codes"
                notes.append(f"integration {e['rule']} todo ({e.get('report', '?')}): {e['hits']} x {what}: {e.get('reason', '')}"
                             f" (e.g. {'; '.join(e['eg'])})")
        for kind, entries in (("accepted", self.accepted), ("todo", self.todo)):
            for e in entries:
                if not e["hits"]:
                    notes.append(f"integration: stale {kind} entry {e.get('rule')} {e.get('code')} matches no finding (fixed, or not detectable? delete it from {ALLOW_FILE.name})")


# ---------------------------------------------------------------- assets

_assets = None


def our_assets():
    """[(kind, domain, file, parsed json, variants)] of every blocktype, itemtype and entity of both mods; kind is block, item or entity.
    The variants are skipped (None) when a variant list could not be expanded (validate's note says so)."""
    global _assets
    if _assets is not None:
        return _assets
    _assets = []
    for dom, A in MODS:
        for kind, folder in (("block", "blocktypes"), ("item", "itemtypes"), ("entity", "entities")):
            if not (A / folder).exists():
                continue
            for f in sorted((A / folder).rglob("*.json")):
                o = try_load(f)
                if not isinstance(o, dict) or not isinstance(o.get("code"), str):
                    continue
                n = len(notes)
                variants = expand_variants(o)
                if len(notes) != n:
                    del notes[n:]  # (an unexpandable property list: the variants are not trustworthy)
                    variants = None
                _assets.append((kind, dom, f, o, variants))
    return _assets


_vanilla = None


def vanilla_blocks():
    """Vanilla's blocktypes: {base code: (parsed json, [(variant code, values)])}, game and survival."""
    global _vanilla
    if _vanilla is None:
        _vanilla = {}
        for d in GAME_DIRS:
            for f in (d / "blocktypes").rglob("*.json") if (d / "blocktypes").exists() else []:
                o = try_load(f)
                if isinstance(o, dict) and isinstance(o.get("code"), str):
                    n = len(notes)
                    vs = expand_variants(o)
                    del notes[n:]
                    # several files can share a code (sand.json and sand-layered.json are both `sand`): keep every
                    # file's variants, and as the block's json the file named after the code (the full block)
                    old = _vanilla.get(o["code"])
                    if old is None:
                        _vanilla[o["code"]] = (o, vs)
                    else:
                        _vanilla[o["code"]] = (o if f.stem == o["code"] else old[0], old[1] + vs)
    return _vanilla


def block_exists(code, default):
    """Whether a block code (with or without domain, wildcards allowed) is a block of ours or vanilla's."""
    dom, _, path = code.partition(":") if ":" in code else (default, "", code)
    path = re.sub(r"\{\w+\}", "*", path)
    if dom in OWN:
        return any(wildcard_match(path, c) for c in all_block_codes()[dom])
    if dom != "game":
        return True  # (another mod's: not checked)
    vb = vanilla_blocks()
    base = path.split("-")[0]
    if base in vb:
        return any(wildcard_match(path, c) for c, _ in vb[base][1])
    return any(wildcard_match(path, c) for _, vs in vb.values() for c, _ in vs)


def walk(o, path=()):
    """Every (path of keys, key, value) of every dict at any depth of a JSON value."""
    if isinstance(o, dict):
        for k, v in o.items():
            yield path, k, v
            yield from walk(v, path + (k,))
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, path)


def names_of(lst):
    """The behaviour names of a behaviors or entityBehaviors list."""
    return [b.get("name") or b.get("code") for b in lst or [] if isinstance(b, dict)]


def attrs_of(o, code):
    a = by_type(o, "attributes", code)
    return a if isinstance(a, dict) else {}


# ---------------------------------------------------------------- I1

def check_i1(rep):
    """Dead ByType keys; returns the number of keys checked."""
    n = 0
    for kind, dom, f, o, variants in our_assets():
        if variants is None:
            continue
        codes = [c for c, _ in variants]
        seen = set()
        for path, k, v in walk(o):
            if not (k.lower().endswith("bytype") and isinstance(v, dict)):
                continue
            for pat in v:
                if (k, pat) in seen:
                    continue
                seen.add((k, pat))
                n += 1
                p = re.sub(r"\{\w+\}", "*", pat)
                # the game matches a key with a domain against the full code, one without against the path
                hit = any(wildcard_match(p, f"{dom}:{c}" if ":" in p else c) for c in codes)
                if not hit:
                    rep.add("I1", f"{dom}:{o['code']} {k} {pat}",
                            f"{f.relative_to(REPO).as_posix()}: {k} key {pat!r} matches no variant of {o['code']}"
                            f" (a dead key: its value never applies)")
    return n


# ---------------------------------------------------------------- I2

def check_i2(rep):
    n = 0
    for kind, dom, f, o, variants in our_assets():
        if kind != "block" or variants is None:
            continue
        bad = []
        for code, values in variants:
            behaviors = by_type(o, "entityBehaviors", code) or []
            if "FruitingBush" not in names_of(behaviors):
                continue
            n += 1
            cut = attrs_of(o, code).get("cuttingBlockCode")
            if cut is None:
                cut = by_type(attrs_of(o, code), "cuttingBlockCode", code)
            if not isinstance(cut, str):
                bad.append(f"{code}: none")
                continue
            cut = re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), cut)
            if not block_exists(cut, dom):
                bad.append(f"{code}: {cut} does not exist")
        if bad:
            rep.add("I2", f"{dom}:{o['code']}",
                    f"{f.relative_to(REPO).as_posix()}: {len(bad)} variants have no usable cuttingBlockCode (e.g. {'; '.join(bad[:2])});"
                    f" knife-harvesting one throws")
    return n


# ---------------------------------------------------------------- I3

def pan_keys():
    """The panningDrops keys of vanilla's pan and of our patches that add to it."""
    pan = try_load(SURVIVAL / "blocktypes" / "wood" / "pan.json") or {}
    keys = set(((pan.get("attributes") or {}).get("panningDrops") or {}))
    for dom, A in MODS:
        for f in sorted((A / "patches").glob("*.json")) if (A / "patches").exists() else []:
            for e in try_load(f) or []:
                if not (isinstance(e, dict) and str(e.get("file", "")).endswith("blocktypes/wood/pan.json")):
                    continue
                p = e.get("path", "")
                if p.startswith("/attributes/panningDrops/"):
                    keys.add(p.split("/")[3].replace("~1", "/").replace("~0", "~"))
                elif p == "/attributes/panningDrops" and isinstance(e.get("value"), dict):
                    keys |= set(e["value"])
    return keys


def check_i3(rep):
    n = 0
    keys = pan_keys()
    vb = vanilla_blocks()
    for kind, dom, f, o, variants in our_assets():
        if kind != "block" or variants is None:
            continue
        rel = f.relative_to(REPO).as_posix()
        bad_panned, bad_key = [], []
        for code, values in variants:
            a = attrs_of(o, code)
            pannable = a.get("pannable") if "pannable" in a else by_type(a, "pannable", code)
            if not pannable:
                continue
            n += 1
            pb = a.get("pannedBlock")
            if not isinstance(pb, str):
                bad_panned.append(f"{code}: no pannedBlock")
            else:
                pb = re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), pb)
                if not block_exists(pb, dom):
                    bad_panned.append(f"{code}: {pb} does not exist")
            short = code if dom == "game" else f"{dom}:{code}"  # BlockPan matches Code.ToShortString()
            if not any(wildcard_match(k, short) for k in keys):
                bad_key.append(short)
        if bad_panned:
            rep.add("I3", f"{dom}:{o['code']} pannedBlock",
                    f"{rel}: {len(bad_panned)} pannable variants with a bad pannedBlock (e.g. {'; '.join(bad_panned[:2])})")
        if bad_key:
            rep.add("I3", f"{dom}:{o['code']} panningDrops",
                    f"{rel}: pannable, but no panningDrops key of the pan matches {bad_key[0]} (and {len(bad_key) - 1} more);"
                    f" panning it throws. Add a patch of game:blocktypes/wood/pan.json")
        # a sand or gravel look-alike is pannable when vanilla's is
        like = PAN_LIKE.get(o["code"]) if dom == "realworld" else None
        if like and like in vb:
            van = vb[like][0]
            vcode = vb[like][1][0][0]
            if attrs_of(van, vcode).get("pannable") and not any(attrs_of(o, c).get("pannable") for c, _ in variants):
                rep.add("I3", f"{dom}:{o['code']} lacks pannable",
                        f"{rel}: not pannable, but the {like} it stands for is (panning is the copper and flint loop)")
    return n


# ---------------------------------------------------------------- I4

def check_i4(rep):
    n = 0
    base = {o["code"]: (f, o, v) for k, d, f, o, v in our_assets() if k == "block" and d == "realworld" and v}
    vb = vanilla_blocks()

    def full_of(name):
        if name.startswith("realworld:"):
            e = base.get(name.split(":")[1])
            return (e[1], e[2], name) if e else None
        e = vb.get(name)
        return (e[0], e[1], name) if e else None

    for slab, full in sorted(SLAB_OF.items()):
        if slab not in base:
            rep.add("I4", f"realworld:{slab}", f"base slab {slab} is not found (SLAB_OF in integration.py is out of date)")
            continue
        f, so, sv = base[slab]
        fo = full_of(full)
        if fo is None:
            rep.add("I4", f"realworld:{slab}", f"{f.relative_to(REPO).as_posix()}: the full block {full} it stands for is not found")
            continue
        fo, fv, fname = fo
        fbase = fname.split(":")[-1]
        fcodes = {c for c, _ in fv}
        pairs = [(sc, fbase + sc[len(slab):]) for sc, _ in sv if fbase + sc[len(slab):] in fcodes] or [(sv[0][0], fv[0][0])]
        diffs = {}
        for sc, fc in pairs:
            n += 1
            for field, get in (
                    ("blockmaterial", lambda o, c: by_type(o, "blockmaterial", c) or "Stone"),  # (the game's default)
                    ("requiredMiningTier", lambda o, c: by_type(o, "requiredMiningTier", c) or 0),
                    ("propickable", lambda o, c: bool(attrs_of(o, c).get("propickable"))),
                    ("UnstableFalling", lambda o, c: "UnstableFalling" in names_of(by_type(o, "behaviors", c)))):
                a, b = get(so, sc), get(fo, fc)
                if a != b:
                    diffs.setdefault(field, (a, b, sc))
        for field, (a, b, sc) in sorted(diffs.items()):
            rep.add("I4", f"realworld:{slab} {field}",
                    f"{f.relative_to(REPO).as_posix()}: {field} is {a!r}, the {fname} it stands for has {b!r} (e.g. {sc})")
    return n


# ---------------------------------------------------------------- I5

def check_i5(rep):
    n = 0
    items = all_item_codes()
    for kind, dom, f, o, variants in our_assets():
        if kind != "entity":
            continue
        n += 1
        rel = f.relative_to(REPO).as_posix()
        server = (o.get("server") or {})
        sb = server.get("behaviors") or []
        harvest = [b for b in sb if isinstance(b, dict) and b.get("code") == "harvestable"]
        if o.get("drops") or any(b.get("drops") for b in harvest):
            if not harvest:
                rep.add("I5", f"{dom}:{o['code']} harvestable",
                        f"{rel}: has drops but no server 'harvestable' behaviour (no harvest interaction, no loot in the handbook)")
            elif not any(b.get("drops") for b in harvest):
                rep.add("I5", f"{dom}:{o['code']} harvestable",
                        f"{rel}: the 'harvestable' behaviour holds no drops")
        tags = o.get("tags") or []
        if "animal" in tags and "huntable" not in tags:
            rep.add("I5", f"{dom}:{o['code']} huntable", f"{rel}: an animal without the 'huntable' tag")
        missing = [c for c, _ in (variants or [(o["code"], {})]) if f"creature-{c}" not in items[dom]]
        if missing:
            rep.add("I5", f"{dom}:{o['code']} creatureitem",
                    f"{rel}: no creature item for {len(missing)} codes (e.g. {dom}:creature-{missing[0]}); "
                    f"it cannot be spawned from the creative inventory")
    return n


# ---------------------------------------------------------------- I6

def has_perish(o, code):
    tp = by_type(o, "transitionableProps", code)
    return any(isinstance(t, dict) and str(t.get("type", "")).lower() == "perish" for t in tp or [])


def check_i6(rep):
    n = 0
    for kind, dom, f, o, variants in our_assets():
        if kind == "entity" or variants is None:
            continue
        rel = f.relative_to(REPO).as_posix()
        food_dir = kind == "item" and "food" in f.relative_to(OWN[dom]).parts
        nop, noreach = [], []
        for code, values in variants:
            if by_type(o, "nutritionProps", code):
                n += 1
                if not has_perish(o, code):
                    nop.append(code)
            if food_dir:
                a = attrs_of(o, code)
                inmeal = by_type(o, "nutritionPropsWhenInMeal", code) or a.get("nutritionPropsWhenInMeal") \
                    or by_type(a, "nutritionPropsWhenInMeal", code)
                inpie = by_type(a, "inPieProperties", code) or by_type(o, "inPieProperties", code)
                if not (inmeal or inpie):
                    noreach.append(code)
        if nop:
            rep.add("I6", f"{dom}:{o['code']} perish", f"{rel}: {len(nop)} variants have nutritionProps but no Perish transition (e.g. {nop[0]})")
        if noreach:
            rep.add("I6", f"{dom}:{o['code']} meal",
                    f"{rel}: food item without nutritionPropsWhenInMeal or inPieProperties, so it adds nothing to meals or pies "
                    f"(e.g. {noreach[0]})")
    return n


# ---------------------------------------------------------------- I7

def pat_regex(p):
    """A vanilla wildcard (`*` only) or @regex as a compiled regex."""
    if p.startswith("@"):
        return re.compile(p[1:])
    return re.compile("(.*)".join(re.escape(s) for s in p.split("*")))


def norm(code):
    """(domain, path pattern) of a code of a vanilla asset; {placeholders} stand for any text."""
    dom, _, path = code.partition(":") if ":" in code else ("game", "", code)
    return dom, re.sub(r"\{\w+\}", "*", path)


def collect_vanilla():
    """{(file relative to the asset folder, kind): {(pattern, type)}} of the wildcard consumers of vanilla.
    kind is the recipe type (grid, barrel ...) or "asset"."""
    out = {}

    def add(rel, kind, code, typ, entry=None):
        if not isinstance(code, str):
            return
        dom, path = norm(code)
        if dom != "game" or path in ("", "*"):
            return
        # (one entry per pattern and recipe output: the same pattern in two recipes of a file is two uses)
        outkey = norm(entry[1])[1] if entry and entry[1] else None
        out.setdefault((rel, kind), {}).setdefault((path, typ, outkey), entry)

    for d in (SURVIVAL, GAME):
        for f in sorted((d / "recipes").rglob("*.json")) if (d / "recipes").exists() else []:
            o = try_load(f)
            rel = f.relative_to(d).as_posix()
            kind = f.relative_to(d / "recipes").parts[0]
            for r in o if isinstance(o, list) else [o]:
                if not isinstance(r, dict):
                    continue
                outcode = (r.get("output") or {}).get("code") if isinstance(r.get("output"), dict) else None
                for ing in ingredient_dicts(r):
                    add(rel, kind, ing["code"], ing.get("type", "item"), (ing, outcode))
    for d in (SURVIVAL, GAME):
        for folder in ("entities", "blocktypes", "itemtypes"):
            for f in sorted((d / folder).rglob("*.json")) if (d / folder).exists() else []:
                o = try_load(f)
                if not isinstance(o, dict):
                    continue
                rel = f.relative_to(d).as_posix()
                for path, k, v in walk(o):
                    kl = k.lower()
                    if kl == "insideblockcodes" and isinstance(v, list):
                        for c in v:
                            add(rel, "asset", c, "block")
                    # (codePrefixes is not one: the scythe tests Code.PathStartsWith, which ignores the domain, so our codes
                    # reach it; check_scythe asks the other way, whether our scythe plants are in the list)
                    elif kl == "insideblockcodesbytype" and isinstance(v, dict):
                        for lst in v.values():
                            for c in lst if isinstance(lst, list) else []:
                                add(rel, "asset", c, "block")
                    elif kl == "panningdrops" and isinstance(v, dict):
                        for c in v:
                            add(rel, "asset", c, "block")
                    elif kl == "requirestacks" and isinstance(v, list):
                        for s in v:
                            if isinstance(s, dict) and isinstance(s.get("code"), str):
                                add(rel, "asset", s["code"], s.get("type", "item"))
    return out


def ingredient_dicts(r):
    """The dicts of a recipe that name an ingredient: {type, code}, outside its outputs."""
    found = []

    def go(o, key=""):
        if isinstance(o, dict):
            if key.lower() in ("output", "returnedstack", "outputs", "cooksintostack"):
                return
            if o.get("type") in ("item", "block") and isinstance(o.get("code"), str):
                found.append(o)
            for k, v in o.items():
                go(v, k)
        elif isinstance(o, list):
            for v in o:
                go(v, key)
    go(r)
    return found


def variant_list(entry, key):
    """The lower-case allowedVariants or skipVariants of an ingredient (the game reads the key without regard to case)."""
    for k, v in (entry or {}).items():
        if k.lower() == key.lower() and isinstance(v, list):
            return {str(x).lower() for x in v}
    return None


def matches_of(pat, pool, entry):
    """The codes of pool that a pattern matches with the domain ignored; for an ingredient the part a single * stands for
    must be in its allowedVariants and not in its skipVariants (the game's name matching)."""
    rx = pat_regex(pat)
    allowed, skip = variant_list(entry, "allowedVariants"), variant_list(entry, "skipVariants")
    out = []
    for c in pool:
        m = rx.fullmatch(c)
        if not m:
            continue
        if (allowed or skip) and "*" in pat:
            # all that the first * and what follows stand for, less the rest of the pattern's length (WildcardUtil.MatchesVariants):
            # with a second * this is no variant at all, and the ingredient matches nothing
            i = pat.index("*")
            part = c[i:len(c) - (len(pat) - i - 1)].lower()
            if (allowed and part not in allowed) or (skip and part in skip):
                continue
        out.append(c)
    return out


def our_counterparts():
    """What our assets offer in place of vanilla's wildcard consumers:
    recipes: {kind: [(output path or None, set of ingredient paths)]}; patched: {vanilla file: True} for our JSON patches on it."""
    recipes, patched = {}, set()
    for dom, A in MODS:
        for f in sorted((A / "recipes").rglob("*.json")) if (A / "recipes").exists() else []:
            kind = f.relative_to(A / "recipes").parts[0]
            o = try_load(f)
            for r in o if isinstance(o, list) else [o]:
                if not isinstance(r, dict):
                    continue
                out = (r.get("output") or {}).get("code") if isinstance(r.get("output"), dict) else None
                ings = {norm(i["code"])[1] for i in ingredient_dicts(r) if norm(i["code"])[0] in OWN}
                recipes.setdefault(kind, []).append((norm(out)[1] if out else None, ings))
        for f in sorted((A / "patches").glob("*.json")) if (A / "patches").exists() else []:
            for e in try_load(f) or []:
                if isinstance(e, dict) and str(e.get("file", "")).startswith("game:") and "realworld" in json.dumps(e.get("value")):
                    patched.add(e["file"].split(":", 1)[1])
    return recipes, patched


def check_i7(rep):
    consumers = collect_vanilla()
    recipes, patched = our_counterparts()
    ours = {"block": sorted({c for d in all_block_codes().values() for c in d}),
            "item": sorted({c for d in all_item_codes().values() for c in d})}
    n = 0
    for (rel, kind), pats in sorted(consumers.items()):
        if rel in patched:
            continue
        for (pat, typ, outkey), entry in sorted(pats.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or "")):
            n += 1
            ing = entry[0] if kind != "asset" and entry else None
            hits = matches_of(pat, ours["item"] if typ == "item" else ours["block"], ing)
            if not hits:
                continue
            if kind != "asset":
                out_rx = pat_regex(norm(entry[1])[1]) if entry[1] else None
                hitset = set(hits)
                covered = False
                for ours_out, ings in recipes.get(kind, []):
                    # a recipe of ours that makes the same thing (when vanilla's output is known) from the same pattern in our
                    # domain, or from codes the pattern matches
                    if out_rx is not None and not (ours_out and out_rx.fullmatch(ours_out)):
                        continue
                    if pat in ings or any(pat_regex(i).fullmatch(h) for i in ings for h in hits):
                        covered = True
                        break
                if covered:
                    continue
            label = f"{rel} {pat}" + (f" -> {outkey}" if outkey else "")
            rep.add("I7", label,
                    f"{rel}: {pat}{' (for ' + outkey + ')' if outkey else ''} ({typ}) would match {len(hits)} of ours (e.g. {', '.join(hits[:3])}) if the domain were ignored;"
                    f" no recipe or patch of ours covers it")
    return n + check_scythe(rep)


def check_scythe(rep):
    """A block of ours that drops something to a scythe must start with one of the scythe's codePrefixes (vanilla's list, plus
    our patches' additions), or the scythe breaks only the one block instead of sweeping the patch."""
    sc = try_load(SURVIVAL / "itemtypes" / "tool" / "scythe.json") or {}
    prefixes = list((sc.get("attributes") or {}).get("codePrefixes") or [])
    for dom, A in MODS:
        for f in sorted((A / "patches").glob("*.json")) if (A / "patches").exists() else []:
            for e in try_load(f) or []:
                if isinstance(e, dict) and str(e.get("file", "")).endswith("itemtypes/tool/scythe.json") and "codePrefixes" in e.get("path", ""):
                    v = e.get("value")
                    prefixes += v if isinstance(v, list) else [v]
    n = 0
    for kind, dom, f, o, variants in our_assets():
        if kind != "block" or variants is None:
            continue
        bad = []
        for code, _ in variants:
            drops = by_type(o, "drops", code) or []
            if any(isinstance(d, dict) and d.get("tool") == "scythe" for d in drops):
                n += 1
                if not any(code.startswith(p) for p in prefixes):
                    bad.append(code)
        if bad:
            rep.add("I7", f"itemtypes/tool/scythe.json {dom}:{o['code']}",
                    f"{f.relative_to(REPO).as_posix()}: drops to a scythe, but {bad[0]} (and {len(bad) - 1} more) starts with none of the scythe's "
                    f"codePrefixes; add a patch of game:itemtypes/tool/scythe.json")
    return n


# ---------------------------------------------------------------- I8

def check_i8(rep):
    n = 0
    for kind, dom, f, o, variants in our_assets():
        if variants is None:
            continue
        rel = f.relative_to(REPO).as_posix()
        if kind == "block":
            cuttable = any("CuttableTallGrass" in names_of(by_type(o, "behaviors", c) or []) for c, _ in variants)
            if cuttable:
                n += 1
                eaten = [(c, v) for c, v in variants if v.get("tallgrass") == "eaten"]
                if not eaten:
                    rep.add("I8", f"{dom}:{o['code']} eaten",
                            f"{rel}: CuttableTallGrass reads the variant 'tallgrass' and cuts to its 'eaten' state; none exists")
                for c, v in eaten:
                    tp = attrs_of(o, c).get("transientProps") or by_type(attrs_of(o, c), "transientProps", c)
                    ok = isinstance(tp, dict) and isinstance(tp.get("convertTo"), str) and block_exists(tp["convertTo"], dom)
                    if not ok or "Transient" not in str(by_type(o, "entityClass", c) or ""):
                        rep.add("I8", f"{dom}:{o['code']} {c}",
                                f"{rel}: {c} is the eaten stubble but has no Transient entity or no transientProps convertTo that exists (it would never regrow)")
            else:
                for c, _ in variants:
                    drops = by_type(o, "drops", c) or []
                    if any(isinstance(d, dict) and d.get("tool") == "knife" and str(d.get("code", "")).endswith("drygrass") for d in drops):
                        n += 1
                        if not any("harvested" in c2 for c2, _ in variants):
                            rep.add("I8", f"{dom}:{o['code']} knife cut",
                                    f"{rel}: gives dry grass to a knife but has neither CuttableTallGrass nor a harvested state: a cut plant never regrows")
                        break
        if kind == "item" and "RealWorldWildRoot" in json.dumps(o.get("classByType", o.get("class", ""))):
            for c, _ in variants:
                n += 1
                pb = attrs_of(o, c).get("plantBlock") or by_type(attrs_of(o, c), "plantBlock", c)
                if str(o.get("classByType", {}).get("*-raw", "")) and not c.endswith("-raw"):
                    continue
                if not isinstance(pb, str) or not block_exists(pb if ":" in pb else f"{dom}:{pb}", dom):
                    rep.add("I8", f"{dom}:{o['code']} {c} plantBlock", f"{rel}: {c} plants no existing block (plantBlock {pb!r})")
    # (b) vanilla's wild bush patches the base mod drops
    src = REPO / "src" / "Worldgen" / "UnderstoryPass.cs"
    m = re.search(r"ReplacedVanilla\s*=\s*\{([^}]*)\}", src.read_text(encoding="utf8")) if src.exists() else None
    if m:
        dropped = [x for x in re.findall(r'"([^"]+)"', m.group(1)) if x.startswith("fruitingbush")]
        ours = set()
        for kind, dom, f, o, variants in our_assets():
            if kind == "block" and variants and any("FruitingBush" in names_of(by_type(o, "entityBehaviors", c) or []) for c, _ in variants):
                for c, vals in variants:
                    cut = attrs_of(o, c).get("cuttingBlockCode") or by_type(attrs_of(o, c), "cuttingBlockCode", c)
                    if isinstance(cut, str):
                        ours.add(re.sub(r"\{(\w+)\}", lambda mm: vals.get(mm.group(1), mm.group(0)), cut).split(":")[-1])
        for d in sorted((SURVIVAL / "worldgen" / "blockpatches").glob("*.json")):
            for p in try_load(d) or []:
                codes = p.get("blockCodes") or []
                if not codes or not any(codes[0].startswith(x) for x in dropped):
                    continue
                fruit = re.match(r"fruitingbush-wild-([a-z]+)", codes[0]).group(1)
                n += 1
                if not any(fruit in c for c in ours):
                    rep.add("I8", f"worldgen/blockpatches/{d.name} {codes[0]}",
                            f"UnderstoryPass.ReplacedVanilla drops vanilla's {codes[0]} patch, and no fruitingbush of ours gives a {fruit} cutting: "
                            f"{fruit} cannot be had in Real World worlds")
    # (d) UnderstoryPass.AbsentVanilla: each prefix must match some vanilla patch (a typo would leave the plant in the world)
    m2 = re.search(r"AbsentVanilla\s*=\s*\{([^}]*)\}", src.read_text(encoding="utf8")) if src.exists() else None
    if m2:
        first = [(p.get("blockCodes") or [""])[0] for d in (SURVIVAL / "worldgen" / "blockpatches").glob("*.json") for p in (try_load(d) or [])]
        for x in re.findall(r'"([^"]+)"', m2.group(1)):
            n += 1
            if not any(c.startswith(x) for c in first):
                rep.add("I8", f"UnderstoryPass.AbsentVanilla {x}", f"AbsentVanilla names {x!r}, which starts no vanilla block patch's first block code (a typo?)")
    return n


# ---------------------------------------------------------------- entry points

def check_integration():
    """Runs I1 to I8; returns the number of things checked. Failures go to validate.fail, todo notes to validate.notes."""
    rep = Report()
    n = 0
    for check in (check_i1, check_i2, check_i3, check_i4, check_i5, check_i6, check_i7, check_i8):
        n += check(rep)
    rep.finish()
    return n


def main():
    n = check_integration()
    print(f"integration: {n} things checked")
    for m in sorted(set(notes)):
        print("note:", m)
    if V.problems:
        print(f"\n{len(V.problems)} problems:")
        for p in V.problems:
            print("  " + p)
        sys.exit(1)
    print("\nOK")


if __name__ == "__main__":
    main()
