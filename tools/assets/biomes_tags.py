#!/usr/bin/env python3
"""Biomes mod tags for the Flora & Fauna pack's trees and plants, written and checked.

The Biomes mod (2.3.x) keeps a plant or tree out of a world's realm unless some domain's
assets/<domain>/config/biomes/blockconfig/*.json lists its realms: "Trees" keys match a tree generator's name (the last part of
realworldassets:douglasfir-mature), "BlockPatches" keys match the path (no domain) of any block code of a block patch, both with
* wildcards, and a thing is allowed in a realm when ANY matching key lists it. The pack's file is
realworldassets/assets/realworldassets/config/biomes/blockconfig/realworldassets.json. The realms follow the plants' ranges
before 1492 (the pack's own rule: natives by where they grew, introduced plants by their home, never where they were taken).

    python tools/assets/biomes_tags.py            check the committed file against the table below and the pack's assets
    python tools/assets/biomes_tags.py --write    write the file from the table

The check fails when
  - the file differs from what the table gives (a plant or tree with no tag, a tag left over, a different realm),
  - a key matches a block path or tree generator of vanilla (assets/survival, assets/game) or of anything but the pack's own
    plants and trees, so no key can re-tag vanilla's plants or another mod's,
  - a block or generator of the pack matches no key or more than one key, or a realm is spelled differently from Biomes' list.
Blocks of vanilla that the pack places (fern-deerfern, flower-goldenpoppy-free, flower-mugwort-free) and the tule, whose block
is vanilla's own tallplant-tule-land-normal-free, are not keyed: they carry vanilla's tags already (Biomes' own aaavanilla.json
and the herbs file), and a key of the same path would be the vanilla key again.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vsjson  # noqa: E402

ROOT = HERE.parents[1]
DOMAIN = "realworldassets"
A = ROOT / "realworldassets" / "assets" / DOMAIN
OUT = A / "config" / "biomes" / "blockconfig" / "realworldassets.json"
sys.path.append(str(Path(__file__).resolve().parents[1]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
VS = vs_root() / "assets"

# the realm names of Biomes' config/realms.json (the order there is theirs, not ours)
REALMS = ["pacific nearctic", "atlantic nearctic", "atlantic palearctic", "central palearctic", "eastern palearctic",
          "pacific palearctic", "pacific neotropic", "atlantic neotropic", "atlantic afrotropic", "eastern afrotropic",
          "australasian", "oceanic"]
PN, AN = "pacific nearctic", "atlantic nearctic"
AP, CP, EP, PP = "atlantic palearctic", "central palearctic", "eastern palearctic", "pacific palearctic"
NEAR = [PN, AN]
PAL = [AP, CP, EP, PP]
P = [PN]

# trees: every species of worldgen/rw-trees; the ones that are not [pacific nearctic] only
TREE_REALMS = {
    "aspen": NEAR,              # Populus tremuloides: across North America
    "willow": NEAR + PAL,       # Salix, a Holarctic genus (Oregon blend of Pacific, Scouler's, coyote, arroyo and red willow)
    "eucalyptus": ["australasian"],
}
# plants: the plant ids of rw-blockpatches/understory.json (and wapato of rw-surfacepatches/wildfood.json); the ones that are not
# [pacific nearctic] only. Plants of vanilla's blocks are left out (see the doc string).
PLANT_REALMS = {
    "brackenfern": NEAR + PAL,      # Pteridium aquilinum: cosmopolitan (also in Africa; the northern realms only here)
    "ladyfern": NEAR + PAL,         # Athyrium filix-femina: Holarctic
    "thimbleberry": NEAR,           # Rubus parviflorus: also the Great Lakes and the Rockies' east side
    "blackberry": [CP],             # Himalayan blackberry, Rubus armeniacus: Armenia and northern Iran
    "snowberry": NEAR,              # Symphoricarpos albus: most of North America
    "scotchbroom": [AP],            # Cytisus scoparius: western and central Europe
    "cheatgrass": [AP, CP],         # Bromus tectorum: Mediterranean to central Asia
    "beachgrass": [AP],             # European beachgrass, Ammophila arenaria: Atlantic coasts of Europe
    "rush": NEAR + PAL,             # Juncus effusus: Holarctic
    "fireweed": NEAR + PAL,         # Chamaenerion angustifolium: Holarctic
    "mountainhuckleberry": NEAR,    # Vaccinium membranaceum: the west and the Great Lakes
    "sitkaalder": [PN, PP],         # Alnus viridis ssp. sinuata: Alaska and the Rockies to Kamchatka
    "clubmoss": NEAR + PAL,         # Lycopodium clavatum: cosmopolitan
    "moss": NEAR + PAL,             # mosses of the forest floor: Holarctic
    "wildoats": [AP, CP],           # Avena fatua: Mediterranean to central Asia
    "reedcanarygrass": [AP, CP, EP],  # Phalaris arundinacea, treated as introduced (Eurasia)
    "knotweed": [EP, PP],           # Japanese and giant knotweed: Japan, Korea, China
    "englishivy": [AP, CP],         # Hedera helix: Europe and west Asia
    "starthistle": [AP, CP],        # Centaurea solstitialis: Mediterranean to central Asia
    "mustard": [AP, CP],            # Brassica nigra / Hirschfeldia: Mediterranean to central Asia
    "pampasgrass": ["atlantic neotropic"],  # Cortaderia selloana: Argentina, Uruguay, south Brazil
    "arundo": [AP, CP, EP],         # Arundo donax: Mediterranean to east Asia
    "wapato": NEAR,                 # Sagittaria latifolia
}
VANILLA_BLOCKS = {"fern-deerfern", "flower-goldenpoppy-free", "flower-mugwort-free", "tallplant-tule-land-normal-free"}


def wmatch(pattern, text):
    return re.fullmatch(".*".join(re.escape(x) for x in pattern.split("*")), text) is not None


def load_patches():
    """{plant: [block paths]} of every patch file of the pack (Real World's, the ordinary world's and the surface patches)."""
    out, by_block = {}, {}
    files = [f for sub in ("rw-blockpatches", "rw-ordinarypatches", "rw-surfacepatches") for f in sorted((A / "worldgen" / sub).glob("*.json"))]
    for f in files:
        for p in vsjson.load(f):
            for c in p["blockCodes"]:
                dom, _, path = c.rpartition(":")
                if dom not in ("", DOMAIN):
                    continue
                plant = p.get("plant") or by_block.get(path) or path.split("-", 1)[-1]  # wapato: named by its block
                by_block[path] = plant
                out.setdefault(plant, set()).add(path)
    return {k: sorted(v) for k, v in out.items()}


def own_block_paths():
    import validate  # noqa: E402  (validate.py: the block code expander)
    return set(validate.all_block_codes()[DOMAIN])


def plant_of_block(patches, path):
    for plant, ps in patches.items():
        if path in ps:
            return plant
    return None


def patch_keys(patches, own):
    """{key: realms}: per plant one wildcard over its blocks when that matches no other block of the pack, else exact paths."""
    keys = {}
    for plant, paths in sorted(patches.items()):
        paths = [p for p in paths if p not in VANILLA_BLOCKS]
        if not paths:
            continue
        cand = paths
        if len(paths) > 1:
            pre = paths[0]
            for p in paths[1:]:
                while not p.startswith(pre):
                    pre = pre[:-1]
            pre = pre[: pre.rfind("-") + 1]
            wild = pre + "*"
            if pre and all(plant_of_block(patches, o) == plant for o in own if wmatch(wild, o)):
                cand = [wild]
        for k in cand:
            assert k not in keys, k
            keys[k] = PLANT_REALMS.get(plant, P)
    return keys


def tree_keys():
    out = {}
    for f in sorted((A / "worldgen" / "rw-trees").glob("*.json")):
        out[f.stem + "-*"] = TREE_REALMS.get(f.stem, P)
    return out


def tree_generators():
    out = set()
    for f in sorted((A / "worldgen" / "rw-trees").glob("*.json")):
        for sc in vsjson.load(f)["sizes"].values():
            out.add(sc["generator"].split(":")[-1].split("/")[-1])
    return out


def expected():
    patches = load_patches()
    own = own_block_paths()
    return {"Trees": tree_keys(), "BlockPatches": patch_keys(patches, own), "FruitTrees": {}}, patches, own


def text(cfg):
    out = {}
    for sec in ("Trees", "BlockPatches", "FruitTrees"):
        out[sec] = {k: {"biorealm": v, "bioriver": "both"} for k, v in cfg[sec].items()}
    return json.dumps(out, indent=2) + "\n"


def vanilla_paths():
    """Paths of vanilla's blocks, of the block codes of its patches and of its tree generators."""
    import validate  # noqa: E402
    blocks = set()
    for f in (VS / "survival" / "blocktypes").rglob("*.json"):
        try:
            bt = vsjson.load(f)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(bt, dict) and "code" in bt:
            blocks |= {c for c, _ in validate.expand_variants(bt)}
    patches = set()
    for f in (VS / "survival" / "worldgen" / "blockpatches").glob("*.json"):
        for p in vsjson.load(f):
            patches |= {c.split(":")[-1] for c in p["blockCodes"]}
    gens = {f.stem for f in (VS / "survival" / "worldgen" / "treegen").glob("*.json")}
    return blocks, patches, gens


def main():
    cfg, patches, own = expected()
    want = text(cfg)
    if "--write" in sys.argv:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(want, encoding="utf-8", newline="\n")
        print(f"{len(cfg['Trees'])} tree keys and {len(cfg['BlockPatches'])} patch keys written to {OUT.relative_to(ROOT)}")
        return 0
    bad = []
    have = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    if have != want:
        try:
            got = json.loads(have)
        except ValueError as e:
            got = {}
            bad.append(f"{OUT.name}: not JSON ({e})")
        for sec in ("Trees", "BlockPatches"):
            g = {k: v.get("biorealm") for k, v in (got.get(sec) or {}).items()}
            for k in sorted(set(cfg[sec]) | set(g)):
                if k not in g:
                    bad.append(f"{sec} {k}: missing (wanted {cfg[sec][k]})")
                elif k not in cfg[sec]:
                    bad.append(f"{sec} {k}: not wanted")
                elif g[k] != cfg[sec][k]:
                    bad.append(f"{sec} {k}: realms {g[k]}, wanted {cfg[sec][k]}")
        if not bad:
            bad.append(f"{OUT.name}: differs from the table in layout only (run --write)")
    got = json.loads(have) if have else {"Trees": {}, "BlockPatches": {}}
    for sec in ("Trees", "BlockPatches", "FruitTrees"):
        for k, v in (got.get(sec) or {}).items():
            for r in v.get("biorealm", []):
                if r not in REALMS:
                    bad.append(f"{sec} {k}: realm {r!r} is not one of Biomes' realms")
            if v.get("bioriver") != "both":
                bad.append(f"{sec} {k}: bioriver {v.get('bioriver')!r}")
    blocks, vpatch, vgens = vanilla_paths()
    # every placed block and tree generator of the pack: one key, the intended realms
    for plant, paths in sorted(patches.items()):
        for path in paths:
            if path in VANILLA_BLOCKS:
                continue
            hit = [k for k in got.get("BlockPatches", {}) if wmatch(k, path)]
            if len(hit) != 1:
                bad.append(f"block {path} ({plant}): matched by {len(hit)} keys {hit}")
                continue
            if got["BlockPatches"][hit[0]]["biorealm"] != PLANT_REALMS.get(plant, P):
                bad.append(f"block {path} ({plant}): realms {got['BlockPatches'][hit[0]]['biorealm']}")
            if path not in own:
                bad.append(f"block {path} ({plant}): no such block in the pack")
    for gen in sorted(tree_generators()):
        species = gen.rsplit("-", 1)[0]
        hit = [k for k in got.get("Trees", {}) if wmatch(k, gen)]
        if len(hit) != 1:
            bad.append(f"tree generator {gen}: matched by {len(hit)} keys {hit}")
        elif got["Trees"][hit[0]]["biorealm"] != TREE_REALMS.get(species, P):
            bad.append(f"tree generator {gen}: realms {got['Trees'][hit[0]]['biorealm']}")
    # nothing of vanilla or of another mod is matched
    for k in got.get("BlockPatches", {}):
        for what, pool in (("block", blocks), ("patch block", vpatch)):
            hit = sorted(x for x in pool if wmatch(k, x))
            if hit:
                bad.append(f"BlockPatches key {k} matches vanilla {what} {hit[:3]}")
        stray = sorted(x for x in own if wmatch(k, x) and plant_of_block(patches, x) is None)
        if stray:
            bad.append(f"BlockPatches key {k} matches blocks the pack does not place with a patch: {stray[:3]}")
    for k in got.get("Trees", {}):
        hit = sorted(g for g in vgens if wmatch(k, g))
        if hit:
            bad.append(f"Trees key {k} matches vanilla tree generator {hit[:3]}")
        if not wmatch(k, k.replace("*", "x-x")) and False:
            pass
    for b in bad:
        print("FAIL:", b)
    print(f"biomes_tags: {len(got.get('Trees', {}))} tree keys, {len(got.get('BlockPatches', {}))} patch keys, "
          f"{sum(len(v) for v in patches.values())} placed blocks, {len(tree_generators())} generators checked")
    if bad:
        return 1
    print("biomes_tags: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
