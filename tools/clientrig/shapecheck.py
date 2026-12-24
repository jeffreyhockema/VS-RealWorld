"""Refuse shapes the game client crashes on.

Vintage Story throws "Invalid animation ... QuantityFrames always must be higher than frame number"
the first time an animation with a keyframe at frame >= quantityframes plays, and the whole client
dies (run 1142, our horse). A few vanilla shapes break the rule too (bow "draw", bed-exit), in animations
that seem never to reach the entity animator; ours are held to it strictly. Usage: shapecheck.py [shapes dir] [--scenario x.yaml]  (exit 1 when any animation is bad).
Also refused: a keyframe element that sets only some of a triplet (rotationZ without rotationX/Y, offsetY alone ...).
Animation.lerpKeyFrameElement reads all three with .Value, so the entity's animator throws "Nullable object
must have a value" every tick (run 55093: our cougar's canter, Tail1). Vanilla never does it.
Also refused: elements nested so deep that the JSON passes Newtonsoft's MaxDepth of 64 ("The reader's MaxDepth of 64 has
been exceeded", run 20261221-141008: the rattlesnake's chain of 30 segments, each a child of the last, made it invisible).
Each element level costs two JSON levels (the children array and the object); 64 allows about 30 levels, so 28 is the cap here.
With --scenario, only a bad shape whose folder names (horse, equid ...) occur in the scenario refuses it;
the rest are printed as warnings, so one agent's broken shape doesn't block everyone else's runs.
"""
import json
import pathlib
import sys

args = sys.argv[1:]
scenario = None
if "--scenario" in args:
    i = args.index("--scenario")
    scenario = pathlib.Path(args[i + 1]).read_text(encoding="utf-8", errors="replace").lower()
    del args[i:i + 2]
root = pathlib.Path(args[0] if args else
                    pathlib.Path(__file__).resolve().parents[2] / "realworldassets/assets/realworldassets/shapes")
TRIPLETS = (("offsetX", "offsetY", "offsetZ"), ("rotationX", "rotationY", "rotationZ"), ("stretchX", "stretchY", "stretchZ"))
bad = []
warn = []
for p in sorted(root.rglob("*.json")):
    try:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:
        continue  # json5 or not a shape; the game reports those itself
    if not isinstance(d, dict):
        continue
    rel = p.relative_to(root)
    names = [n.lower() for n in rel.parts[:-1] if n.lower() not in ("entity", "animal", "land", "block", "item")]
    hits = scenario is None or any(n in scenario for n in names)
    def depth(els, n=1):
        return max((max(n, depth(e.get("children") or [], n + 1)) for e in els if isinstance(e, dict)), default=n - 1)
    dmax = depth(d.get("elements") or [])
    if dmax > 28:
        (bad if hits else warn).append(f"{rel}: elements nested {dmax} deep; the game's JSON reader stops at about 30 (cap 28): "
                                       "attach some chains to an earlier parent")
    for a in d.get("animations") or []:
        q = a.get("quantityframes", a.get("quantityFrames"))
        keys = [k for k in a.get("keyframes") or [] if isinstance(k, dict)]
        frames = [k.get("frame", 0) for k in keys]
        if q is not None and frames and max(frames) >= q:
            (bad if hits else warn).append(f"{rel}: animation '{a.get('code')}' quantityframes={q} but a key at frame {max(frames)}")
        for k in keys:
            for el, v in (k.get("elements") or {}).items():
                if not isinstance(v, dict):
                    continue
                for g in TRIPLETS:
                    n = sum(1 for c in g if c in v)
                    if 0 < n < 3:
                        (bad if hits else warn).append(
                            f"{rel}: animation '{a.get('code')}' frame {k.get('frame', 0)} element '{el}' sets only "
                            f"{[c for c in g if c in v]} (all three of {g[0][:-1]}X/Y/Z are needed)")
for w in warn[:10]:
    print("shapecheck (warning, not in this scenario):", w)
for b in bad[:40]:
    print("shapecheck:", b)
if len(bad) > 40:
    print(f"shapecheck: ... and {len(bad) - 40} more")
sys.exit(1 if bad else 0)
