#!/usr/bin/env python3
"""Puts the Biomes mod's `biorealm` attribute on our animals' entity files from tools/assets/biorealms.json.

    python tools/assets/biorealms.py            write the attribute into the files that lack it or differ
    python tools/assets/biorealms.py --check    only report (exit 1 when a file is out of date)

The birds are written by tools/birds/datagen/gen-species.js from the same table. A species whose realms differ by variant
(skunk: striped / spotted) gets `attributesByType` keyed by its code; the others get `attributes.biorealm`. Files are edited as
text (one inserted line or block), so nothing else in them changes. Tame and semi-tame horses and burros are not wild animals: skipped.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENT = os.path.join(ROOT, "realworldassets", "assets", "realworldassets", "entities")
TABLE = json.load(open(os.path.join(ROOT, "tools", "assets", "biorealms.json"), encoding="utf-8"))
REALMS, GROUPS = TABLE["realms"], TABLE["groups"]


def expand(spec):
    out = []
    for tok in spec.split():
        for t in GROUPS.get(tok, tok).split():
            if t not in REALMS:
                sys.exit("biorealms.json: unknown realm " + t)
            if REALMS[t] not in out:
                out.append(REALMS[t])
    return out


def desired(code):
    """(biorealm list, None) for one set, (None, {pattern: list}) per variant, or None for a code not in the table."""
    row = TABLE["animals"].get(code)
    if row is None:
        return None
    if "realms" in row:
        return expand(row["realms"]), None
    return None, {code + "-" + k + "-*": expand(v["realms"]) for k, v in row.items()}


def block(indent, items):
    pad = " " * indent
    return ("[\n" + ",\n".join(pad + "  " + json.dumps(i) for i in items) + "\n" + pad + "]")


def main():
    check = "--check" in sys.argv
    stale = 0
    for f in sorted(glob.glob(os.path.join(ENT, "**", "*.json"), recursive=True)):
        raw = open(f, encoding="utf-8", newline="").read()
        d = json.loads(raw)
        want = desired(d.get("code"))
        if want is None:
            if d.get("code", "").startswith(("tamed", "semitamed")):
                continue
            if "bird" in f.replace("\\", "/").split("/entities/")[-1][:5]:
                continue
            print("no realms for", os.path.relpath(f, ROOT), "(code %s)" % d.get("code"))
            stale += 1
            continue
        flat, bytype = want
        have_flat = (d.get("attributes") or {}).get("biorealm")
        have_type = {k: v.get("biorealm") for k, v in (d.get("attributesByType") or {}).items()}
        if (flat is not None and have_flat == flat and not have_type) or (bytype is not None and have_type == bytype and have_flat is None):
            continue
        stale += 1
        print(("would write " if check else "writing ") + os.path.relpath(f, ROOT))
        if check:
            continue
        nl = "\r\n" if "\r\n" in raw else "\n"
        text = raw.replace("\r\n", "\n")
        if have_flat is not None or have_type:
            # present but different: rewrite through json (rare; the file's own whitespace quirks are normalised)
            d.setdefault("attributes", {})
            d["attributes"].pop("biorealm", None)
            d.pop("attributesByType", None)
            text = json.dumps(d, indent=2, ensure_ascii=False) + "\n"
        marker = '\n  "attributes": {\n'
        at = text.find(marker)
        if at < 0:
            sys.exit("no top-level attributes in " + f)
        if flat is not None:
            ins = '\n  "attributes": {\n    "biorealm": ' + block(4, flat) + ",\n"
            text = text[:at] + ins + text[at + len(marker):]
        else:
            body = ",\n".join('    ' + json.dumps(k) + ': {\n      "biorealm": ' + block(6, v) + "\n    }" for k, v in bytype.items())
            text = text[:at] + '\n  "attributesByType": {\n' + body + "\n  }," + marker + text[at + len(marker):]
        open(f, "w", encoding="utf-8", newline="").write(text.replace("\n", nl))
        json.loads(open(f, encoding="utf-8").read())
    if check and stale:
        sys.exit(1)
    print("biorealms:", "up to date" if not stale else "%d file(s) changed" % stale)


if __name__ == "__main__":
    main()
