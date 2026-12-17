"""Pre-flight: does every entity a scenario spawns exist?  The game answers "ok" to /entity spawnat with an unknown code
and spawns nothing, so such a scenario "passes" an hour-long run with empty shots.

    python tools/clientrig/scenariocheck.py <scenario.yaml> [--mods <dir>]

Finds every `/entity spawn <code>` and `/entity spawnat <code> ...` in the scenario (cmd:, bot: cmd/cmdseq, ShotBot lines;
chained `||` commands too) and resolves each code to an entity type, expanding variantgroups the way the game does
(code-<state>-<state>..., one group per dash, allowedVariants/skipVariants applied; a group loaded from properties is
treated as matching anything; variant states our patches add, such as felinae's lynxrufus, are applied). Where the types are read from:
  game:      G:\\Games\\Vintagestory\\assets\\survival\\entities (VINTAGE_STORY env overrides the game folder)
  our own:   assets/<domain>/entities and realworldassets/assets/<domain>/entities of this repo
  mods:      --mods <dir>: <dir>/<mod>/assets, <dir>/<mod>/x/assets (unpacked folders) and <dir>/*.zip, read in place
Wildcards (*) in a spawn code match if any expanded code matches. A code of a domain nobody provides is reported
"unverified (mod not given)" and does not fail. Also prints an estimated run time and warns above 24 min (the limit is 25; warning only). Also checks every `bot:` line: its verb must be one ShotBot.cs implements (a typo is otherwise a silent no-op) and lookatap/use/drop/anims must have their arguments. Exit 1 on any unknown code or bad bot line, printing file:line.
"""
import argparse
import fnmatch
import itertools
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "assets"))
import vsjson  # noqa: E402

LIMIT_MIN = 24   # rig-locked.sh stops a run after 25 minutes (a 28-minute pinniped run was cut at step 1226)
STARTUP_S = 240  # server, client, login and world load before the first step: 2.3 to 8.5 min measured under load (4 lanes), 4 used
STEP = re.compile(r"^\s*-\s+(\w+):\s*(.*?)\s*$")


def estimate_seconds(path):
    """Run time of a scenario from its steps, with the costs measured in rig reports of runs 49791, 47411, 45692, 43750 (a bot command about 0.9 s, a shot 4.2 s alone and 10 s with three lanes busy: 6 used,
    a cmd 2 s, ready 3.5 s, sleeps as written) plus rig.py's weather re-apply before the first shot after each teleport
    (3 commands and a 3 s wait for clearsky). This is the RIG\'s time, which the 25-minute limit counts from the server start; the queue\'s "minutes" also count waiting for the build, lane and vs-client locks (often 5-15 more)."""
    total, moved, weather = STARTUP_S, False, None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = STEP.match(line)
            if not m:
                continue
            kind, text = m.group(1), m.group(2)
            if kind == "sleep":
                total += float(re.match(r"[\d.]+", text).group(0)) / 1000 + 0.1 if re.match(r"[\d.]+", text) else 0.5
            elif kind == "shot":
                total += 6.0
                if moved and weather:
                    total += 5.0 if weather.startswith("clearsky") else 3.5
                moved = False
            elif kind == "bot":
                verb = text.split(None, 1)[0] if text else ""
                if verb == "ready":
                    total += 3.5
                elif verb == "wait":
                    total += (float(text.split()[1]) / 1000 if len(text.split()) > 1 else 1) + 0.3
                elif verb == "cmdseq":
                    total += 1.1 + 0.3 * max(0, text.count("||"))   # about 0.27 s per extra line (before the per-frame pump; 40 ms now)
                elif verb == "cmd":
                    total += 1.0
                else:
                    total += 0.6
                w = re.search(r"/weather\s+set\s+(\S+)", text)
                if w:
                    weather, moved = w.group(1), False
                if re.search(r"/(rw\s+tp|tp|teleport)\b", text):
                    moved = True
            elif kind in ("cmd", "server"):
                total += 2.1 if kind == "cmd" else 1.0
                w = re.search(r"/weather\s+set\s+(\S+)", text)
                if w:
                    weather, moved = w.group(1), False
                if re.search(r"/(rw\s+tp|tp|teleport)\b", text):
                    moved = True
            else:
                total += 0.3
    return total


SHOTBOT_SRC = os.path.join(REPO, "tools", "shotbot", "ShotBot.cs")


def shotbot_verbs():
    """The verbs ShotBot.cs implements (its `case "verb":` lines)."""
    with open(SHOTBOT_SRC, encoding="utf-8", errors="replace") as f:
        return set(re.findall(r'^\s*case "(\w+)":', f.read(), re.M))


def check_bot_line(text, verbs):
    """Problem with one `bot:` line's verb and arguments, or None. Chained cmdseq lines are not looked into."""
    parts = text.split()
    if not parts:
        return "empty bot line"
    v, args = parts[0], parts[1:]
    if v not in verbs:
        return f"unknown ShotBot verb '{v}' (it would be logged as 'unknown command' and the step still pass)"
    num = lambda a: re.fullmatch(r"-?\d+(\.\d+)?", a) is not None
    if v == "lookatap" and len(args) != 2:
        return "lookatap needs <code-part> <APname>, e.g. lookatap horse HeadAP"
    if v == "use" and args and not num(args[0]):
        return "use takes <ms> [hotkeys...], e.g. use 300 sprint"
    if v == "freeze" and not args:
        return "freeze takes a code part, e.g. freeze horse"
    if v == "anims" and len(args) != 1:
        return "anims takes one code part, e.g. anims tamedhorse"
    if v == "drop" and args and (len(args) > 1 or not num(args[0])):
        return "drop takes an optional count, e.g. drop 2"
    return None


SPAWN = re.compile(r"/entity\s+spawn(?:at)?\s+(\S+)")


def expand(ent):
    """Concrete codes of an entity type's JSON (a list of strings; '\\0' stands for a group read from properties)."""
    base = ent.get("code")
    if not isinstance(base, str):
        return []
    groups, wild = [], False
    for g in ent.get("variantgroups") or []:
        if g.get("loadFromProperties") or g.get("combine") is not None or "states" not in g:
            wild = True
            groups.append(["\0"])
        else:
            groups.append([str(s) for s in g["states"]])
    codes = ["-".join([base, *c]) for c in itertools.product(*groups)] if groups else [base]
    if not wild:
        allowed, skip = ent.get("allowedVariants"), ent.get("skipVariants")
        if allowed:
            codes = [c for c in codes if any(fnmatch.fnmatchcase(c, p) for p in allowed)]
        if skip:
            codes = [c for c in codes if not any(fnmatch.fnmatchcase(c, p) for p in skip)]
    return codes


class Types:
    def __init__(self):
        self.ents = {}      # (domain, "path/under/entities.json") -> parsed JSON
        self.patches = []   # our patches (and the mods') that add variant states to an entity file
        self.by_domain = {}   # domain -> set of expanded codes, filled by finish()

    def add_json(self, domain, text, where, rel=None):
        try:
            ent = vsjson.loads(text)
        except Exception as e:  # a broken entity file is somebody else's finding; say so but go on
            print(f"  (skipped unparsable {where}: {str(e)[:80]})", file=sys.stderr)
            return
        if isinstance(ent, dict):
            self.ents[(domain, rel or where)] = ent

    def add_patch_json(self, text):
        try:
            ops = vsjson.loads(text)
        except Exception:
            return
        for op in ops if isinstance(ops, list) else []:
            if isinstance(op, dict) and op.get("op") == "add" and re.fullmatch(r"/variantgroups/\d+/states/-", op.get("path", "")):
                self.patches.append(op)

    def add_assets_dir(self, assets):
        """assets/<domain>/entities/**.json; the game's survival folder is domain game."""
        for dom in (os.listdir(assets) if os.path.isdir(assets) else []):
            ed = os.path.join(assets, dom, "entities")
            for dp, _, fs in os.walk(ed):
                for f in fs:
                    if f.endswith(".json"):
                        p = os.path.join(dp, f)
                        with open(p, encoding="utf-8", errors="replace") as fh:
                            self.add_json(dom, fh.read(), p, os.path.relpath(p, ed).replace(os.sep, "/"))
            pd = os.path.join(assets, dom, "patches")
            for f in (os.listdir(pd) if os.path.isdir(pd) else []):
                if f.endswith(".json"):
                    with open(os.path.join(pd, f), encoding="utf-8", errors="replace") as fh:
                        self.add_patch_json(fh.read())

    def add_zip(self, path):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                m = re.match(r"(?:[^/]+/)?assets/([^/]+)/entities/(.+\.json)$", n)
                if m:
                    self.add_json(m.group(1), z.read(n).decode("utf-8", "replace"), f"{path}!{n}", m.group(2))
                elif re.match(r"(?:[^/]+/)?assets/[^/]+/patches/[^/]+\.json$", n):
                    self.add_patch_json(z.read(n).decode("utf-8", "replace"))

    def finish(self):
        """Applies the variant-state patches (e.g. our lynxrufus added to felinae) and expands every type."""
        for op in self.patches:
            dom, _, rel = op.get("file", "").partition(":")
            ent = self.ents.get((dom, rel.split("entities/", 1)[-1]))
            if ent is None:
                continue
            i = int(op["path"].split("/")[2])
            groups = ent.get("variantgroups") or []
            if i < len(groups) and isinstance(groups[i].get("states"), list):
                groups[i]["states"].append(op.get("value"))
        for (dom, _), ent in self.ents.items():
            self.by_domain.setdefault(dom, set()).update(expand(ent))

    def has(self, domain):
        return domain in self.by_domain

    def match(self, domain, code):
        pool = self.by_domain.get(domain, ())
        rx = re.compile("^" + "".join(".*" if t == "*" else re.escape(t) for t in re.split(r"(\*)", code)) + "$")
        for c in pool:
            if "\0" in c:   # a group read from properties: any text there
                if re.match("^" + "[^-]+".join(re.escape(p) for p in c.split("\0")) + "$", code.replace("*", "x")):
                    return True
            elif rx.match(c):
                return True
        return False


def load_types(mods):
    t = Types()
    game = os.environ.get("VINTAGE_STORY", r"G:\Games\Vintagestory")
    gd = os.path.join(game, "assets", "survival", "entities")
    for dp, _, fs in os.walk(gd):
        for f in fs:
            if f.endswith(".json"):
                with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                    t.add_json("game", fh.read(), os.path.join(dp, f))
    for root in ("assets", os.path.join("realworldassets", "assets")):
        t.add_assets_dir(os.path.join(REPO, root))
    if mods and os.path.isdir(mods):
        for name in sorted(os.listdir(mods)):
            p = os.path.join(mods, name)
            if name.lower().endswith(".zip"):
                t.add_zip(p)
            elif os.path.isdir(p):
                t.add_assets_dir(os.path.join(p, "assets"))
                t.add_assets_dir(os.path.join(p, "x", "assets"))
    t.finish()
    return t


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scenario", nargs="+", help="one or more scenario files (the entity types are read once)")
    ap.add_argument("--mods", default=None, help="folder of mods (unpacked folders or .zip) that provide other domains")
    a = ap.parse_args()
    t = load_types(a.mods)
    nbad = 0
    for path in a.scenario:
        bad, unverified, seen = [], {}, 0
        verbs = shotbot_verbs()
        with open(path, encoding="utf-8", errors="replace") as f:
            for n, line in enumerate(f, 1):
                m = re.match(r"\s*-\s+bot:\s*(.*?)\s*$", line)
                if m and not line.lstrip().startswith("#"):
                    problem = check_bot_line(m.group(1).split(" #")[0], verbs)
                    if problem:
                        bad.append((n, "bot verb", f"{problem}: {line.strip()[:160]}"))
        with open(path, encoding="utf-8", errors="replace") as f:
            for n, line in enumerate(f, 1):
                if line.lstrip().startswith("#"):
                    continue
                for m in SPAWN.finditer(line.split(" #")[0]):
                    seen += 1
                    code = m.group(1).strip("'\"")
                    if "<" in code:   # a placeholder in a template, not a code
                        continue
                    dom, _, name = code.rpartition(":")
                    dom = dom or "game"
                    if not t.has(dom):
                        unverified.setdefault(code, n)
                    elif not t.match(dom, name):
                        bad.append((n, code, line.strip()))
        for code, n in unverified.items():
            print(f"{path}:{n}: unverified (mod not given): {code}")
        for n, code, line in bad:
            print(f"{path}:{n}: " + (f"BAD BOT LINE {line}" if code == "bot verb" else f"UNKNOWN ENTITY {code}\n    {line[:200]}"))
        print(f"scenariocheck {path}: {seen} spawn(s), {len(bad)} unknown, {len(unverified)} unverified")
        nbad += len(bad)
        est = estimate_seconds(path) / 60
        print(f"scenariocheck {path}: estimated rig time {est:.0f} min (the queue's minutes add lock waits)" + (
            f"  WARNING: over {LIMIT_MIN} min; the run limit is 25 min (exit 124, no report). Split the scenario into two files "
            f"(queue each; repeat the setup steps up to the first tp in both)." if est > LIMIT_MIN else ""))
    sys.exit(1 if nbad else 0)


if __name__ == "__main__":
    main()
