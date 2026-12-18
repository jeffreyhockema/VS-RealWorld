"""Checks the handbook's texts of our assets (docs/ASSET-INTEGRATION.md, "Handbook and story"); validate.py runs it too.

    tools/.venv/Scripts/python.exe tools/assets/handbookcheck.py

H1. Every block, item and creature of ours with a page of its own has a description (blockdesc-<code> / itemdesc-<code>, vanilla's keys).
    PLAIN lists what needs none, as in vanilla: what the name says already (boards, stairs, fences).
H2. Every description and note (<kind>-handbooktitle-<code>, <kind>-handbooktext-<code>) is for a block or item that exists, and a note has
    both its title and its text.
H3. Every handbook://<page> link to a block or item of ours, to one of vanilla's guides or to a guide of ours has its page; every guide
    (config/handbook/*.json) has its title and text.
H4. The story: a hundred years after people. No text speaks of lawns, feeders, farm fields, power lines or parking lots as if they were there
    (STORY below; the zoo's own menu and the world form are exempt).
H5. Food categories are the game's own (EnumFoodCategory). One unknown word in one creature's diet breaks every page of the handbook,
    vanilla's too: the western pond turtle's "Meat" did, from 2026-12-14 to 2026-12-18.
"""
import fnmatch
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PLAIN = ["debarkedlog-*", "planks-*", "plankslab-*", "plankstairs-*", "supportbeam-*", "woodenfence*", "wildbeehive-*", "leaves-*", "leavesbranchy-*",
         "logresin-*", "logsection-*", "riverwater-*", "rapidriverwater-*"]   # (leaves and resin logs have notes instead, as vanilla's do)
CATEGORIES = {"fruit", "vegetable", "protein", "grain", "dairy", "unknown", "nonutrition"}
STORY = re.compile(r"\b(lawns?|feeders?|suburb\w*|campers?|campsites?|picnics?|farmland|farmyards?|farms|pastures?|feedlots?|mown|golf|parking lots?|car park|"
                   r"power lines?|utility poles?|telephone|wires?|fence posts?|plou?g?h?w?ed|ploughs?|hedgerows?|backyards?|yards|gardens|parks|harbours?|piers|"
                   r"reservoirs?|irrigation|rooftops?|cities|downtown|traffic|tourists?|hikers?|anglers?)\b", re.I)
# said of the past, or of people who brought a thing: fine
PAST = ("knotweed", "eucalyptus", "pampasgrass", "coyotebrush")


def check_handbook(fail):
    from validate import MODS, VS, all_block_codes, all_item_codes, by_type, load, try_load
    n = 0
    blocks, items = all_block_codes(), all_item_codes()
    guides = {try_load(f).get("pageCode") for f in (VS / "survival" / "config" / "handbook").glob("*.json")}
    for _, A in MODS:
        guides |= {(try_load(f) or {}).get("pageCode") for f in (A / "config" / "handbook").glob("*.json")}
    for dom, A in MODS:
        en = load(A / "lang" / "en.json")
        known = {"block": blocks[dom], "item": items[dom]}
        for kind, codes in known.items():
            pats = [k[len(kind) + 5:] for k in en if k.startswith(kind + "desc-")]
            missing = {}
            for code, f in codes.items():
                n += 1
                o = try_load(f)
                attrs = o.get("attributes") or by_type(o, "attributes", code) or {}
                hb = attrs.get("handbook") or by_type(attrs, "handbook", code) or {}
                if hb.get("exclude") or any(fnmatch.fnmatchcase(code, p) for p in PLAIN) or code.endswith("-snow"):
                    continue
                if not any(fnmatch.fnmatchcase(code, p) for p in pats):
                    missing.setdefault(f, []).append(code)
            for f, c in missing.items():
                fail(f"handbook: H1: no description ({kind}desc-...) for {len(c)} of {f.name}'s variants (e.g. {dom}:{c[0]})")
        for k, v in en.items():
            m = re.match(r"(block|item)(desc|-handbooktitle|-handbooktext)-(.+)$", k)
            if m and not m.group(3).startswith("creature-"):
                n += 1
                if not any(fnmatch.fnmatchcase(c, m.group(3)) for c in known[m.group(1)]):
                    fail(f"handbook: H2: {k} is for no {m.group(1)} of {dom}")
                other = k.replace("handbooktitle", "handbooktext") if "handbooktitle" in k else k.replace("handbooktext", "handbooktitle")
                if other not in en:
                    fail(f"handbook: H2: {k} has no {other}")
            for page in re.findall(r'handbook://([^"\\]+)', v):
                n += 1
                q = re.match(r"(block|item)-(realworld|realworldassets):(.+)$", page)
                if q and q.group(3) not in (blocks if q.group(1) == "block" else items)[q.group(2)]:
                    fail(f"handbook: H3: {k} links to {page}, which does not exist")
                if not q and not page.startswith(("block-", "item-", "tab-")) and page not in guides:
                    fail(f"handbook: H3: {k} links to the guide {page}, which does not exist")
            hit = STORY.search(v)
            if hit and not k.startswith(("zoo-", "ui-")) and not any(p in k for p in PAST):
                fail(f"handbook: H4: {k} speaks of \"{hit.group(0)}\" a hundred years after people: {v[:90]}")
        for f in sorted((A / "config" / "handbook").glob("*.json")):
            g = load(f)
            for part in ("title", "text"):
                if str(g.get(part, "")).split(":")[-1] not in en:
                    fail(f"handbook: H3: {f.name}: no lang key {g.get(part)}")

        def walk(o, f):
            nonlocal n
            if isinstance(o, dict):
                for key, v in o.items():
                    if key.lower() in ("foodcategories", "foodcategory"):
                        for c in [v] if isinstance(v, str) else v:
                            n += 1
                            if str(c).lower() not in CATEGORIES:
                                fail(f"handbook: H5: {f.relative_to(A).as_posix()}: food category {c!r} is not one of the game's: it breaks every handbook page")
                    else:
                        walk(v, f)
            elif isinstance(o, list):
                for v in o:
                    walk(v, f)
        for sub in ("entities", "itemtypes", "blocktypes"):
            for f in sorted((A / sub).rglob("*.json")) if (A / sub).exists() else []:
                walk(try_load(f), f)
    return n


if __name__ == "__main__":
    bad = []
    print(f"handbook: {check_handbook(bad.append)} things checked")
    print("\n".join(bad) if bad else "OK")
    sys.exit(1 if bad else 0)
