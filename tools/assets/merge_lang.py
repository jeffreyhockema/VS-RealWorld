"""Merges the lang parts into the file the game reads (docs/VEGETATION.md, "Who owns what", Lang).

    tools/.venv/Scripts/python.exe tools/assets/merge_lang.py [mod root ...] [--check]

Each mod keeps its strings in <mod root>/assets/<modid>/lang/parts/<owner>.json; the game reads only
<mod root>/assets/<modid>/lang/en.json. The mod roots are the repository (Real World, assets/realworld) and realworldassets/
(Real World Asset Pack, realworldassets/assets/realworldassets); with none given, both are merged. For each, this sets every part's
keys in en.json (a part's value wins), keeps every other key of en.json as it is, in its place, and appends new keys at
the end, part by part in name order. It is idempotent, so any worker may run it. --check only reports what would change
(exit 1 if anything would). A key removed from a part stays in en.json; delete it there by hand.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vsjson import loads  # noqa: E402
from mods import MOD_ROOTS, assets_of  # noqa: E402


def merge(root, check):
    """Merges one mod's parts; returns the keys that changed (or would)."""
    lang = assets_of(root) / "lang"
    en_path = lang / "en.json"
    en = loads(en_path.read_text(encoding="utf-8")) if en_path.exists() else {}
    merged = dict(en)
    changed = []
    for part in sorted((lang / "parts").glob("*.json")):
        for k, v in loads(part.read_text(encoding="utf-8")).items():
            if merged.get(k) != v:
                changed.append(f"{part.stem}: {k}")
            merged[k] = v
    name = en_path.relative_to(MOD_ROOTS[0]).as_posix()
    if check:
        print("\n".join(f"{name}: {c}" for c in changed) if changed else f"{name} is up to date")
        return changed
    if changed:
        with open(en_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(merged, f, indent="\t", ensure_ascii=False)
            f.write("\n")
    print(f"{name}: {len(changed)} keys set, {len(merged)} in all")
    return changed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roots", nargs="*", help="mod roots (folders with a modinfo.json); default: every mod of the repository")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    roots = [Path(r).resolve() for r in a.roots] or MOD_ROOTS
    changed = [c for r in roots for c in merge(r, a.check)]
    if a.check:
        sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
