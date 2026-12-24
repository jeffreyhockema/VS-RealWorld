#!/usr/bin/env python
"""Writes the "Start at" dropdown (realworldPlace) from the place files, so the world form and the places cannot drift apart.

    python tools/places/gen_place_options.py          # rewrites worldconfig.json's realworldPlace attribute and the
                                                      # worldconfig-realworldPlace-* labels of assets/game/lang/worldconfig-en.json
    python tools/places/gen_place_options.py --check  # changes nothing; exit 1 when they are out of date

Re-run it after adding, renaming or removing a place in assets/realworld/config/places/<state>.json. The value of each entry is a
stable id (state and name as a slug, e.g. "or-crater-lake"), never the display name, so a saved choice survives a rename of the
label. The first entry is "custom": use the coordinates (or name or address) of the box below. Entries are sorted by state, then
name, labelled like "Alsea (OR)". The same slug rule is in src/Data/PlaceLookup.cs (Slug), which a unit test checks against this output.
"""
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PLACES = os.path.join(ROOT, "assets", "realworld", "config", "places")
STATES = {"oregon": "OR", "washington": "WA", "california": "CA", "nevada": "NV", "idaho": "ID"}
CONFIG = os.path.join(ROOT, "worldconfig.json")
LANG = os.path.join(ROOT, "assets", "game", "lang", "worldconfig-en.json")
CUSTOM_LABEL = "Custom: use the coordinates below"


def slug(state, name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return state.lower() + "-" + s


def entries():
    out = []
    for fn, st in STATES.items():
        with open(os.path.join(PLACES, fn + ".json"), encoding="utf-8") as f:
            for p in json.load(f)["places"]:
                out.append((st, p["name"]))
    out.sort(key=lambda t: (t[0], t[1].casefold(), t[1]))
    seen, res = set(), []
    for st, name in out:
        sl = base = slug(st, name)
        n = 2
        while sl in seen:
            sl = "%s-%d" % (base, n)
            n += 1
        seen.add(sl)
        res.append((sl, "%s (%s)" % (name, st)))
    return res


def main():
    check = "--check" in sys.argv
    es = entries()
    values = ["custom"] + [e[0] for e in es]
    attr = ('    {"category": "realworld", "code": "realworldPlace", "dataType": "dropdown", "values": %s, "names": %s, '
            '"default": "custom", "onlyDuringWorldCreate": true},' % (json.dumps(values), json.dumps(values)))
    with open(CONFIG, encoding="utf-8") as f:
        cfg = f.read()
    pat = re.compile(r'^ *\{"category": "realworld", "code": "realworldPlace".*\},[ \t]*$', re.M)
    if not pat.search(cfg):
        sys.exit("worldconfig.json has no realworldPlace attribute line to replace (put one in front of realworldCenter)")
    new_cfg = pat.sub(lambda m: attr, cfg, count=1)
    json.loads(new_cfg)
    with open(LANG, encoding="utf-8") as f:
        lang = json.load(f)
    pre = "worldconfig-realworldPlace-"
    new_lang = {k: v for k, v in lang.items() if not k.startswith(pre)}
    new_lang[pre + "custom"] = CUSTOM_LABEL
    for sl, label in es:
        new_lang[pre + sl] = label
    new_lang_text = json.dumps(new_lang, indent=2, ensure_ascii=False) + "\n"
    with open(LANG, encoding="utf-8") as f:
        old_lang_text = f.read()
    stale = new_cfg != cfg or new_lang_text != old_lang_text
    if check:
        print("out of date: run tools/places/gen_place_options.py" if stale else "up to date (%d places)" % len(es))
        return 1 if stale else 0
    with open(CONFIG, "w", encoding="utf-8", newline="") as f:
        f.write(new_cfg)
    with open(LANG, "w", encoding="utf-8", newline="") as f:
        f.write(new_lang_text)
    print("%d places written to worldconfig.json and the lang file" % len(es))
    return 0


if __name__ == "__main__":
    sys.exit(main())
