"""Pre-flight: does the texture you edited get loaded by anything? Catches "edited the wrong file".

    python tools/clientrig/assetcheck.py [--since <git rev>]        (default HEAD~1, plus uncommitted and untracked changes)

1. Every changed .png under assets/ or realworldassets/assets/ (its textures/ folder) must be referenced by some JSON
   (blocktypes, itemtypes, entities, shapes) of the same domain. VS writes textures without the domain prefix (inside the
   JSON's own domain) or as "domain:path", relative to textures/, without .png; variant patterns ({type}, *) and numbered
   variants (name1.png, name2.png for base "name") are expanded. A match only through a pattern is flagged "(wildcard)":
   check it really is the file the game picks. Textures chosen in C# code are invisible here.
2. For every changed blocktype/itemtype/entity JSON, prints the texture files it resolves to (through its shapes too).
3. Colour-map budget (always run): vanilla's colour maps (game config/colormaps.json, 26 in 1.21) plus every
   op "add" to game:config/colormaps.json in our patches must stay at most 40. The client crashes at start-up above that
   (System.IndexOutOfRangeException in ClientWorldMap.PopulateColorMaps; 41 crashed every rig client, 2026-12-13), so a new
   season map needs an old one retired: reuse an existing map, or bake the colour into the texture.
Exit 1 when there are ORPHANS (changed textures nothing references) or the colour-map budget is exceeded.
"""
import argparse
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ROOTS = ["assets", "realworldassets/assets"]
KINDS = ("blocktypes", "itemtypes", "entities", "shapes")
STR = re.compile(r'"((?:[^"\\\n]|\\.)*)"')


def git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    return [l for l in r.stdout.splitlines() if l.strip()]


def split(path):
    """('domain', 'kind', 'rel without extension') for assets/<domain>/<kind>/..., or None."""
    for root in ROOTS:
        if path.startswith(root + "/"):
            parts = path[len(root) + 1:].split("/")
            if len(parts) >= 3:
                return parts[0], parts[1], "/".join(parts[2:])
    return None


def walk(kind_filter, ext):
    for root in ROOTS:
        base = os.path.join(REPO, root)
        for dom in (os.listdir(base) if os.path.isdir(base) else []):
            for dp, _, fs in os.walk(os.path.join(base, dom)):
                for f in fs:
                    if f.lower().endswith(ext):
                        p = os.path.join(dp, f)
                        rel = os.path.relpath(p, REPO).replace(os.sep, "/")
                        s = split(rel)
                        if s and s[1] in kind_filter:
                            yield rel, s


def pattern(lit):
    """Regex for a literal with {var} and * wildcards, or None when it is plain."""
    if "{" not in lit and "*" not in lit:
        return None
    out = ""
    for tok in re.split(r"(\{[^}]*\}|\*)", lit):
        out += "[^/]+" if tok.startswith("{") else (".*" if tok == "*" else re.escape(tok))
    return re.compile("^" + out + "$")


def literals(rel):
    """(domain, path) of every path-like string of a JSON file (comments tolerated: plain text scan)."""
    dom = split(rel)[0]
    with open(os.path.join(REPO, rel), encoding="utf-8", errors="replace") as f:
        txt = f.read()
    res = set()
    for m in STR.finditer(txt):
        s = m.group(1)
        if "/" not in s or " " in s or len(s) > 200:
            continue
        d, _, p = s.rpartition(":") if ":" in s else (dom, "", s)
        p = re.sub(r"\.(png|json)$", "", p.lstrip("/"))
        res.add((d or dom, p))
    return res


def candidates(rel):
    yield rel
    n = re.sub(r"\d+$", "", rel)
    if n != rel:
        yield n   # numbered variant (name1.png is an alternate of base "name")


COLORMAP_LIMIT = 40     # the client's colour-map array: 41 crashes ClientWorldMap.PopulateColorMaps at start-up
VANILLA_COLORMAPS = 26  # vanilla config/colormaps.json (1.21); counted from the game folder when it is found


def colormap_budget():
    """(ok, message): vanilla colour maps plus our patches' additions to game:config/colormaps.json, against the limit."""
    vanilla, src = VANILLA_COLORMAPS, "assumed"
    for g in (os.environ.get("VINTAGE_STORY"), os.path.join(os.environ.get("APPDATA", ""), "Vintagestory"), r"G:\Games\Vintagestory"):
        f = os.path.join(g or "", "assets", "survival", "config", "colormaps.json")
        if g and os.path.isfile(f):
            with open(f, encoding="utf-8", errors="replace") as fh:
                vanilla, src = len(re.findall(r'(?m)^\s*"?code"?\s*:', fh.read())), f
            break
    ours = []
    for root in ROOTS:
        base = os.path.join(REPO, root)
        for dom in (os.listdir(base) if os.path.isdir(base) else []):
            pd = os.path.join(base, dom, "patches")
            for dp, _, fs in (os.walk(pd) if os.path.isdir(pd) else []):
                for fn in fs:
                    if not fn.endswith(".json"):
                        continue
                    with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as fh:
                        txt = fh.read()
                    if "config/colormaps.json" in txt:
                        ours += [c for c in re.findall(r'"code"\s*:\s*"([^"]+)"', txt)]
    n = vanilla + len(ours)
    msg = (f"colour maps: {n} of at most {COLORMAP_LIMIT} (vanilla {vanilla} [{src}] + ours {len(ours)}: "
           f"{', '.join(sorted(ours))})")
    if n > COLORMAP_LIMIT:
        return False, (f"FAIL     {msg}\n           above {COLORMAP_LIMIT} the client crashes at start-up (IndexOutOfRangeException"
                       f" in ClientWorldMap.PopulateColorMaps): reuse an existing season map or bake the colour into the texture")
    return True, f"OK       {msg}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", default="HEAD~1")
    a = ap.parse_args()
    cm_ok, cm_msg = colormap_budget()
    print(cm_msg + "\n")
    changed = set(git("diff", "--name-only", a.since)) | set(git("ls-files", "-o", "--exclude-standard"))
    pngs, jsons = [], []
    for c in sorted(changed):
        s = split(c)
        if not s or not os.path.exists(os.path.join(REPO, c)):
            continue
        if c.lower().endswith(".png") and s[1] == "textures":
            pngs.append((c, s))
        elif c.lower().endswith(".json") and s[1] in KINDS + ():
            jsons.append((c, s))
    if not pngs and not jsons:
        print(f"no changed textures or asset JSON since {a.since}")
        return 0 if cm_ok else 1

    lits = {}   # json rel -> literals
    exact, pats = {}, []   # (dom, path) -> [json]; [(dom, regex, json, lit)]
    for rel, s in walk(KINDS, ".json"):
        L = literals(rel)
        lits[rel] = L
        for d, p in L:
            pt = pattern(p)
            if pt:
                pats.append((d, pt, rel, p))
            else:
                exact.setdefault((d, p), []).append(rel)

    print(f"assetcheck since {a.since}: {len(pngs)} changed texture(s), {len(jsons)} changed JSON(s)\n")
    orphans = 0
    for rel, (dom, _, tex) in pngs:
        tex = tex[:-4]
        refs, wild = [], []
        for cand in candidates(tex):
            refs += exact.get((dom, cand), [])
            wild += [f"{j} ({lit})" for d, pt, j, lit in pats if d == dom and pt.match(cand)]
        if refs:
            extra = ""
            print(f"OK       {rel}\n           referenced by {', '.join(sorted(set(refs))[:4])}{' ...' if len(set(refs)) > 4 else ''}")
        elif wild:
            print(f"OK       {rel}   (wildcard only)\n           matched by pattern: {'; '.join(sorted(set(wild))[:4])}{' ...' if len(set(wild)) > 4 else ''}")
        else:
            orphans += 1
            print(f"ORPHAN   {rel}\n           nothing in {dom}: references textures/{tex} (no exact, numbered-variant or wildcard match)")

    # texture index per domain, for resolving JSON -> files
    tex_idx = {}
    for rel, (dom, kind, t) in walk(("textures",), ".png"):
        tex_idx.setdefault(dom, []).append((t[:-4], rel))
    shape_idx = {(s[0], s[2][:-5]): rel for rel, s in walk(("shapes",), ".json")}

    def resolve(L, seen):
        out = {}
        for d, p in L:
            pt = pattern(p)
            for t, f in tex_idx.get(d, []):
                for cand in candidates(t):
                    if (pt.match(cand) if pt else cand == p):
                        out[f] = "wildcard" if pt else ("numbered variant" if cand != t else "")
            sh = [shape_idx[(d, p)]] if (d, p) in shape_idx else []
            if pt:
                sh += [r for (sd, sp), r in shape_idx.items() if sd == d and pt.match(sp)]
            for r in sh:
                if r not in seen:
                    seen.add(r)
                    for f, how in resolve(lits.get(r) or literals(r), seen).items():
                        out.setdefault(f, how or "via shape")
        return out

    for rel, s in jsons:
        if s[1] == "shapes" or rel not in lits:
            continue
        res = resolve(lits[rel], set())
        print(f"\n{rel} resolves to {len(res)} texture file(s):")
        for f in sorted(res)[:40]:
            print(f"   {f}{'   [' + res[f] + ']' if res[f] else ''}")
        if len(res) > 40:
            print(f"   ... {len(res) - 40} more")
    print(f"\n{orphans} orphan(s)")
    return 1 if orphans or not cm_ok else 0


if __name__ == "__main__":
    sys.exit(main())
