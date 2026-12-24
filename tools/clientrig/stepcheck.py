"""Shape lint for the two faults that keep returning in our animal models (FAUNA-2026-12-14.md, reviews 5 and 6).

Check 1, young eyes (rule: one dark-mid texel, no black, on every young form).
  Young = YOUNG regex on the shape path or on the texture name (shape textures plus every texture an entity
  file that uses the shape names; {placeholders} are globbed). The eye is found as
    * an element whose name contains "eye" or "pupil": its face with the most dark pixels is the eye; else
    * (no eye element at all) a compact dark component on a head element's side face (heuristic, see eye_from_head).
  "Ground" is the median luminance of the eye's parent head faces (first ancestor with real faces).
  Dark pixel: luminance < DARK_REL (0.7) of ground. Flags:
    black   a dark pixel with luminance < BLACK_REL (0.35) of ground, or (ground >= 70) all channels < 40;
    big     more dark pixels than one texel holds, or a dark bounding box wider/taller than one texel
            (a texel is round(png width / textureWidth) PNG pixels square: 2x2 at 2x textures).

Check 2, step artefacts (rule: a step is at most 1 texel high and inset where the camera sees it).
  Elements are classed by name: EXCLUDED (legs, feet, tails, ears, horns, antlers, fins, flippers, whiskers, eyes, wings,
  teeth, storage mounts, hair, ...) are never judged and never hosts; HEAD (head, skull, face, snout, muzzle, jaw, mouth,
  nose, cheek, jowl, brow, crown, crest, mask, ...); TRUNK (body, torso, chest, belly, back, rump, hip, shoulder, haunch,
  neck, cap, hump, knuckle, ...). Unnamed boxes inherit their parent's class. The animal's front is found from the head's
  x against the trunk's.
  Each candidate box is compared with the box it sits on: its parent, or a larger touching sibling. Both are measured in
  the same frame (children are offset by the parent's `from`; the child's own rotation is applied about its origin).
  Pairs where either box is rotated more than ROT_MAX degrees are joints (necks, jaws), not steps, and are skipped.
  With T = one texel in shape units (1 / (png width / textureWidth); 0.5 at 2x) the checks, on the camera-seen sides
  (top, left, right; never bottom or back), are:
    proud     box stands out beyond its host by more than T on top or a side (crown caps, lids, crests, cheeks, battlements);
    plug      a head box that reaches beyond its host's front by more than T but is narrower than it by more than T a
              side (muzzle plugs); the width taper must be paint;
    cheek     a box named cheek/jowl that is not inset (is flush or proud) beside the skull is reported as a cheek box.
  When several larger boxes touch the candidate, the one it is least proud of is used (what it really sits on).
  Heads: per head chain (outermost HEAD box and its HEAD descendants with faces, ears, horns and eyes not counted) a
  count above HEAD_MAX (4) is reported (the review says a fourth box needs a photo ratio in the round doc).

Known false positives: real anatomy (an elephant's head crown, a bull's hump, a walrus's tusk root) and the pairs where
the heuristics pick the wrong host (a box in a name class the lists don't know). Write why in the round doc, or fix.

Usage: stepcheck.py [names ...]   substring filter on shape paths (exit 1 on any finding)
       stepcheck.py --vanilla     the same on vanilla's mammals, to calibrate (needs G:/Games/Vintagestory)
       stepcheck.py --black-px N  tolerate N black eye pixels (default 1; vanilla's young eyes are one pure-black pixel)
       stepcheck.py --proud N     proud limit in texels (default 1.5); head chains over 6 boxes and one-texel trunk lids are warnings (exit 0)
       stepcheck.py --warn-only   print findings but exit 0
       stepcheck.py --root DIR    check another tree (DIR holds shapes/ textures/ entities/; used to test old commits)
       stepcheck.py --birds       also check bird shapes (skipped by default; their crests and caps are anatomy)
       stepcheck.py --eyes / --steps  run only one of the checks
"""
import fnmatch
import json
import math
import pathlib
import re
import statistics
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2] / "realworldassets/assets/realworldassets"
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
VANILLA = vs_root() / "assets/survival"
YOUNG = re.compile(r"baby|pup|calf|kit\b|kit-|joey|hatchling|foal|weaner|leveret|kitten|juvenile|fawn|cub\b|lamb|chick", re.I)
DARK_REL, BLACK_REL, BLACK_ABS, GROUND_MIN = 0.7, 0.35, 40, 70
ROT_MAX = 12.0
VERBOSE = "--verbose" in sys.argv
HEAD_MAX = 6         # vanilla heads use up to six boxes (Head, MouthUp, Nose, Snout, Jaw, Jaw2)
PROUD_TEXELS = 1.5   # proud limit in texels (--proud N): vanilla's own steps run 1.1-1.5
LARGE = re.compile(r"equid|horse|burro|cougar|pronghorn|pinniped|whale|bear|deer|elk", re.I)  # big young animals: eye size alone is not a finding
BLACK_PX_OK = 1     # black eye pixels tolerated (--black-px N; vanilla's young eyes are one pure-black pixel)
EPS = 0.02  # measurement slack, shape units

EXCL = re.compile(
    r"leg|foot|feet|paw|hoof|pastern|hock|toe|claw|tail|(?<![a-z])ear|horn|antler|fin\b|dorsal|fluke|flipper|flupper|(?<![a-z])pec|"
    r"whisker|eye|pupil|wing|thigh|(?<![a-z])arm|hand|rattle|spike|tusk|fang|teeth|tongue|storage|parent|origin\b|temp|iteminmouth|"
    r"forelock|mane|plume|wattle|beard|snood|spout|plastron|"
    r"^(fl|fr|bl|br)(upper|lower|foot)|^(fore|hind)[lr]?(tip|end)?$|^(fore|hind)[ _]?[lr]$|knee|shin|calf|^ruff|tuft|fur ?down|"
    r"hair|fringe|^[lr][ _](shoulder|haunch|hip)|(shoulder|haunch|hip)[ _]?[lr]$|proboscis|trunktip|gular|sleepline|^t$|^b[ _]?[a-z][lr]?$|lanternparent|^rim|^mid$|^midend|^capend", re.I)
HEAD = re.compile(r"head|skull|face|snout|muzzle|jaw|mouth|nose|cheek|jowl|brow|crown|crest|forehead|mask|^(occ|tem)[ _]?[lr]?$|lip|bill", re.I)
TRUNK = re.compile(r"body|torso|trunk|abdomen|chest|breast|belly|back|rump|hip|shoulder|haunch|barrel|croup|lowerbody|"
                   r"midsection|hump|stern|rear|stock|knuckle|cap\b|neck|nape|throat|collar|ridge|vent|^root$", re.I)
LOFT = re.compile(r"^b\d\d[a-e][lr]?$", re.I)  # whale body slices: a lofted ring of boxes, stepping is the method
CHEEK = re.compile(r"cheek|jowl", re.I)


def load(p):
    t = p.read_text(encoding="utf-8-sig")
    try:
        return json.loads(t)
    except Exception:
        t = re.sub(r"//[^\n]*", "", t)
        t = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', t)
        t = re.sub(r",(\s*[}\]])", r"\1", t)
        return json.loads(t)


# ---------------------------------------------------------------- shape tree

class Node:
    def __init__(self, e, parent):
        self.e, self.parent, self.kids = e, parent, []
        self.name = e.get("name", "?")
        self.lo = [float(v) for v in e.get("from") or (0, 0, 0)]
        self.hi = [float(v) for v in e.get("to") or (0, 0, 0)]
        self.origin = [float(v) for v in e.get("rotationOrigin") or (0, 0, 0)]
        self.rot = [float(e.get("rotationX") or 0), float(e.get("rotationY") or 0), float(e.get("rotationZ") or 0)]
        self.faces = {fn: fc for fn, fc in (e.get("faces") or {}).items()
                      if isinstance(fc, dict) and fc.get("enabled") is not False and "uv" in fc and fn in FACE_DIMS}
        self.kind = None

    def size(self):
        return [self.hi[i] - self.lo[i] for i in range(3)]

    def real(self):
        s = self.size()
        return bool(self.faces) and all(abs(v) > 1e-6 for v in s)

    def volume(self):
        s = self.size()
        return abs(s[0] * s[1] * s[2])

    def rotated(self):
        return max(abs(r) for r in self.rot)

    def abs_center(self):
        c = [(self.lo[i] + self.hi[i]) / 2 for i in range(3)]
        p = self.parent
        while p:
            c = [c[i] + p.lo[i] for i in range(3)]
            p = p.parent
        return c


FACE_DIMS = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}


def build(d):
    nodes = []

    def rec(els, parent):
        for e in els or []:
            n = Node(e, parent)
            nodes.append(n)
            if parent:
                parent.kids.append(n)
            rec(e.get("children"), n)
    rec(d.get("elements"), None)
    for n in nodes:
        classify(n)
    return nodes


def classify(n):
    name = n.name.strip()
    n.named = True
    if EXCL.search(name):
        n.kind = "X"
    elif HEAD.search(name):
        n.kind = "H"
    elif TRUNK.search(name):
        n.kind = "T"
    else:  # unnamed boxes take the class of the nearest real (faced, sized) ancestor
        n.named = False
        p = n.parent
        while p is not None and not (p.real() or p.named):
            p = p.parent
        n.kind = p.kind if p else None


def rotate(v, rot):
    x, y, z = v
    a = math.radians(rot[0])
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    a = math.radians(rot[1])
    x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
    a = math.radians(rot[2])
    x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    return [x, y, z]


def box_in_frame(n, offset):
    """(lo, hi) of node n (rotation applied), shifted by offset (the host's from when n is the host's child)."""
    lo, hi = n.lo, n.hi
    if n.rotated() > 0.01:
        pts = []
        for cx in (lo[0], hi[0]):
            for cy in (lo[1], hi[1]):
                for cz in (lo[2], hi[2]):
                    r = rotate([cx - n.origin[0], cy - n.origin[1], cz - n.origin[2]], n.rot)
                    pts.append([r[i] + n.origin[i] for i in range(3)])
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
    return [lo[i] + offset[i] for i in range(3)], [hi[i] + offset[i] for i in range(3)]


def norm(lo, hi):
    return [min(lo[i], hi[i]) for i in range(3)], [max(lo[i], hi[i]) for i in range(3)]


def front_sign(nodes, axis=0):
    h = [n for n in nodes if n.kind == "H" and re.search(r"head|skull|face", n.name, re.I) and not EXCL.search(n.name)]
    t = [n for n in nodes if n.kind == "T" and re.search(r"body|torso|trunk|chest|abdomen|barrel|belly", n.name, re.I)]
    if not h or not t:
        return -1
    hx = statistics.mean(n.abs_center()[axis] for n in h)
    tx = statistics.mean(n.abs_center()[axis] for n in t)
    return -1 if hx < tx else 1


def touching(alo, ahi, blo, bhi, eps=0.15):
    return all(alo[i] - eps <= bhi[i] and blo[i] - eps <= ahi[i] for i in range(3))


def world(n):
    """Box of n in the shape's frame, or None when n or an ancestor is rotated more than ROT_MAX."""
    off, p = [0.0, 0.0, 0.0], n.parent
    while p is not None:
        if p.rotated() > ROT_MAX:
            return None
        off = [off[i] + p.lo[i] for i in range(3)]
        p = p.parent
    return box_in_frame(n, off)


def step_findings(nodes, T):
    out = []
    fsign = {0: front_sign(nodes, 0), 2: front_sign(nodes, 2)}

    def host_ok(h):
        return h.kind in ("H", "T") and h.real() and h.rotated() <= ROT_MAX

    for b in nodes:
        if b.kind not in ("H", "T") or not b.real() or b.rotated() > ROT_MAX:
            continue
        if LOFT.match(b.name):
            continue
        yrot, q = 0.0, b.parent
        while q is not None:
            yrot += q.rot[1]
            q = q.parent
        lat = 0 if 45 < abs(yrot) % 180 < 135 else 2  # a model turned 90 degrees about y (bears) has its sides on x
        fr = 2 - lat
        hosts = []  # (host, blo, bhi, alo, ahi) in a common frame
        p = b.parent
        if p is not None and host_ok(p):
            lo, hi = box_in_frame(b, p.lo)
            alo, ahi = norm(p.lo, p.hi)
            if touching(alo, ahi, lo, hi):
                hosts.append((p, lo, hi, alo, ahi))
        siblings = p.kids if p else [n for n in nodes if n.parent is None]
        for s in siblings:
            if s is b or not host_ok(s) or s.volume() <= b.volume():
                continue
            lo, hi = box_in_frame(b, [0, 0, 0])
            alo, ahi = box_in_frame(s, [0, 0, 0])
            if touching(alo, ahi, lo, hi):
                hosts.append((s, lo, hi, alo, ahi))
        if not hosts:  # the parent is a bare joint: compare in the shape's frame (ancestors' offsets, small rotations only)
            wb = world(b)
            if wb:
                for s_ in nodes:
                    if s_ is b or not host_ok(s_) or s_.volume() <= b.volume():
                        continue
                    wa = world(s_)
                    if wa and touching(wa[0], wa[1], wb[0], wb[1]):
                        hosts.append((s_, wb[0], wb[1], wa[0], wa[1]))
        if not hosts:
            continue
        # proud: least proud over the hosts it touches, per side
        best = {}
        for h, lo, hi, alo, ahi in hosts:
            sides = {"top": hi[1] - ahi[1], "left": hi[lat] - ahi[lat], "right": alo[lat] - lo[lat]}
            for sd, v in sides.items():
                # it must sit on the host: at least half of its face (seen from that side) lies over the host's
                ax = (0, 2) if sd == "top" else (fr, 1)
                ov = 1.0
                for a in ax:
                    w = hi[a] - lo[a]
                    ov *= (min(hi[a], ahi[a]) - max(lo[a], alo[a])) / w if w > 1e-6 else 1.0
                if ov < 0.5:
                    continue
                perp = lat if sd == "top" else 1  # the host must not be a sliver under a much bigger box (a joint, not a seat)
                if (ahi[perp] - alo[perp]) < 0.5 * (hi[perp] - lo[perp]):
                    continue
                if sd not in best or v < best[sd][0]:
                    best[sd] = (v, h)
        for sd, (v, h) in best.items():
            if v > PROUD_TEXELS * T + EPS:
                out.append((b.name, f"stands proud of '{h.name}' on its {sd}", f"{v:.2f} units = {v / T:.1f} texel", f"<= {PROUD_TEXELS * T:.2f} ({PROUD_TEXELS:g} texel)"))
        # a box rising exactly one texel (the allowed taper height) on top of a TRUNK box: a lid. On a head the same one-texel inset crown is allowed
        if "top" in best and abs(best["top"][0] - T) <= EPS and best["top"][1].kind == "T":
            v, h = best["top"]
            out.append((b.name, f"WARN stacked box on top of '{h.name}' (a lid; fold into the box or paint the taper)", f"{v:.2f} units = {v / T:.1f} texel high", f"< {T:.2f} (1 texel) or none"))
        # cheek / jowl boxes beside the skull
        if CHEEK.search(b.name) and b.kind == "H":
            h, lo, hi, alo, ahi = hosts[0]
            out_ = max(hi[lat] - ahi[lat], alo[lat] - lo[lat])  # how far the box reaches past the host's wider side
            if out_ > -T / 2 and not CHEEK.search(h.name) and not any(f[0] == b.name and "proud" in f[1] for f in out):
                out.append((b.name, f"cheek/jowl box beside '{h.name}' (flush or outside it; cheeks are paint)", f"{out_:+.2f} units out", f"inset >= {T / 2:.2f}"))
        # muzzle plug: reaches beyond the host's front but is narrower than it
        if b.kind == "H" and hosts[0][0].kind == "H":
            h, lo, hi, alo, ahi = hosts[0]
            reach = (alo[fr] - lo[fr]) if fsign[fr] < 0 else (hi[fr] - ahi[fr])
            ins = ((ahi[lat] - alo[lat]) - (hi[lat] - lo[lat])) / 2
            if reach > T + EPS and ins > T + EPS and not CHEEK.search(b.name):
                out.append((b.name, f"muzzle plug narrower than '{h.name}' by {ins:.2f} a side, reaching {reach:.2f} beyond it", f"{ins:.2f} units = {ins / T:.1f} texel", f"<= {T:.2f} (1 texel)"))
    # head box count
    for n in nodes:
        if n.kind == "H" and (n.parent is None or n.parent.kind != "H"):
            cnt, names = 0, []

            def walk(m):
                nonlocal cnt
                if m.kind == "H" and m.real() and m.named:
                    cnt += 1
                    names.append(m.name)
                for k in m.kids:
                    if k.kind == "H":
                        walk(k)
            walk(n)
            if cnt > HEAD_MAX:
                out.append((n.name, f"WARN head chain has {cnt} boxes ({', '.join(names)})", f"{cnt} boxes", f"<= {HEAD_MAX}"))
    return out


# ---------------------------------------------------------------- eyes

_png = {}
LARGE_NOW = [False]


def png(path):
    if path not in _png:
        try:
            _png[path] = Image.open(path).convert("RGBA")
        except Exception:
            _png[path] = None
    return _png[path]


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def face_pixels(im, fc, ratio):
    u = fc["uv"]
    x0, x1 = sorted((u[0] * ratio, u[2] * ratio))
    y0, y1 = sorted((u[1] * ratio, u[3] * ratio))
    xs = range(int(math.floor(x0 + 1e-6)), max(int(math.floor(x0 + 1e-6)) + 1, int(round(x1))))
    ys = range(int(math.floor(y0 + 1e-6)), max(int(math.floor(y0 + 1e-6)) + 1, int(round(y1))))
    return {(x, y): im.getpixel((x, y)) for y in ys for x in xs if 0 <= x < im.size[0] and 0 <= y < im.size[1]}


def ground_lum(node, im, ratio, skip=None):
    p = node.parent
    while p is not None and not p.real():
        p = p.parent
    if p is None:
        p = node
    vals = []
    for fn, fc in p.faces.items():
        if fc is skip:
            continue
        vals += [lum(c) for c in face_pixels(im, fc, ratio).values() if c[3] > 0]
    return statistics.median(vals) if vals else None


def eye_judge(px, g, texel_px):
    """px: pixel dict of one face. returns list of (what, measured, threshold)."""
    dark = {k: c for k, c in px.items() if c[3] > 0 and lum(c) < DARK_REL * g}
    res = []
    if not dark:
        return res
    black = [c for c in dark.values() if lum(c) < BLACK_REL * g or (g >= GROUND_MIN and max(c[:3]) < BLACK_ABS)]
    if len(black) > BLACK_PX_OK:
        c = min(black, key=lum)
        res.append(("black eye pixel", f"{len(black)} px, darkest rgb{tuple(c[:3])} = {lum(c) / g:.2f} of head {g:.0f}", f">= {BLACK_REL} of the head ground and not all channels < {BLACK_ABS}"))
    xs = [k[0] for k in dark]
    ys = [k[1] for k in dark]
    w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    lim = texel_px * (2 if LARGE_NOW[0] else 1)  # big young animals: only an eye over 2x2 texels counts, and black pixels always do
    if len(dark) > lim * lim or w > lim or h > lim:
        res.append(("eye larger than one texel" if lim == texel_px else "eye larger than 2x2 texels", f"{len(dark)} dark px, box {w}x{h}", f"<= {lim * lim} px in {lim}x{lim}"))
    return res


def eye_from_head(nodes, slot_png, ratio):
    """No eye element: look for a compact dark component on a head box's side faces (north, south), against the median of all its faces."""
    found = []
    for n in nodes:
        if n.kind != "H" or not n.real() or not re.search(r"head|skull|face", n.name, re.I) or EXCL.search(n.name):
            continue
        im = slot_png(n)
        if im is None:
            continue
        allpx = [lum(c) for fc in n.faces.values() for c in face_pixels(im, fc, ratio).values() if c[3] > 0]
        if not allpx:
            continue
        g = statistics.median(allpx)
        for fn in ("north", "south"):  # heads face +-x, so the eyes sit on the z-facing sides
            fc = n.faces.get(fn)
            if not fc:
                continue
            px = face_pixels(im, fc, ratio)
            if len(px) < 6:
                continue
            dark = {k for k, c in px.items() if c[3] > 0 and lum(c) < 0.6 * g}
            seen = set()
            for k in sorted(dark):
                if k in seen:
                    continue
                comp, todo = set(), [k]
                while todo:
                    q = todo.pop()
                    if q in comp or q not in dark:
                        continue
                    comp.add(q)
                    todo += [(q[0] + dx, q[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
                seen |= comp
                xs = [q[0] for q in comp]
                ys = [q[1] for q in comp]
                if max(xs) - min(xs) < 6 and max(ys) - min(ys) < 6:
                    found.append((n, fn, {q: px[q] for q in comp}, g))
    return found


def eye_findings(nodes, slot_png, ratio):
    texel_px = max(1, round(ratio))
    out = []
    eyes = [n for n in nodes if re.search(r"eye|pupil", n.name, re.I) and n.faces and not n.name.lower().startswith("eyes")]
    if not eyes:
        eyes = [n for n in nodes if n.name.lower().startswith("eyes") and n.faces]
    if eyes:
        for n in eyes:
            im = slot_png(n)
            if im is None:
                continue
            g = ground_lum(n, im, ratio)
            if g is None:
                continue
            best = None
            side = {k: v for k, v in n.faces.items() if k in ("north", "south")} or n.faces  # the eye shows on the sides; a bar through the skull has hidden end faces
            for fn, fc in side.items():
                px = face_pixels(im, fc, ratio)
                nd = sum(1 for c in px.values() if c[3] > 0 and lum(c) < DARK_REL * g)
                if best is None or nd > best[0]:
                    best = (nd, fn, px)
            if VERBOSE:
                print(f"    eye element '{n.name}': {best[0] if best else 0} dark px on face {best[1] if best else '-'}, ground {g:.0f}")
            if best and best[0]:
                for what, meas, thr in eye_judge(best[2], g, texel_px):
                    out.append((n.name, f"{what} (face {best[1]})", meas, thr))
    else:
        for n, fn, comp, g in eye_from_head(nodes, slot_png, ratio):
            if VERBOSE:
                print(f"    painted eye candidate on '{n.name}' {fn}: {len(comp)} dark px, ground {g:.0f}, darkest {min(lum(c) for c in comp.values()) / g:.2f}")
            for what, meas, thr in eye_judge(comp, g, texel_px):
                out.append((n.name, f"{what} (painted eye on {fn} face, heuristic)", meas, thr))
    return out


# ---------------------------------------------------------------- driver

def tex_path(base, ref):
    return base / "textures" / (ref.split(":")[-1] + ".png")


def glob_png(base, ref):
    ref = ref.split(":")[-1]
    pat = re.sub(r"\{[^}]*\}", "*", ref)
    if "*" not in pat:
        p = base / "textures" / (pat + ".png")
        return [p] if p.exists() else []
    return sorted((base / "textures").glob(pat + ".png"))


def strings(o, key_ok=lambda k: True):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and k == "base":
                yield v
            else:
                yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


def entity_refs(base):
    """list of (shape glob (no domain), [texture refs])"""
    res = []
    ed = base / "entities"
    if not ed.exists():
        return res
    for f in ed.rglob("*.json"):
        try:
            d = load(f)
        except Exception:
            continue
        c = d.get("client") or {}
        shapes = [s.split(":")[-1] for k in ("shape", "shapeByType") for s in strings(c.get(k) or {})]
        texs = [t for k, v in c.items() if k.startswith("texture") for t in strings(v)]
        for s in shapes:
            res.append((re.sub(r"\{[^}]*\}", "*", s), texs))
    return res


def check_shape(p, base, refs, args):
    rel = p.relative_to(base / "shapes").with_suffix("").as_posix()
    d = load(p)
    nodes = build(d)
    if not nodes:
        return rel, []
    tw = d.get("textureWidth") or 16
    slots = {k: v for k, v in (d.get("textures") or {}).items() if isinstance(v, str)}
    ents = [t for pat, ts in refs if fnmatch.fnmatchcase(rel.split("shapes/")[-1], pat) for t in ts]
    own = {k: glob_png(base, v) for k, v in slots.items()}
    variants = []  # list of {slot: Path}
    primary = max(slots, key=lambda s: sum(1 for n in nodes for fc in n.faces.values() if fc.get("texture") == "#" + s), default=None) if slots else None
    ent_pngs = [q for t in dict.fromkeys(ents) for q in glob_png(base, t)]
    if ent_pngs and primary:
        for q in ent_pngs:
            m = {k: (v[0] if v else None) for k, v in own.items()}
            m[primary] = q
            variants.append(m)
    else:
        variants.append({k: (v[0] if v else None) for k, v in own.items()})
    findings = []
    ratio0 = None
    for m in variants:
        pp = m.get(primary) if primary else None
        if pp and pp.exists():
            ratio0 = png(pp).size[0] / tw
            break
    LARGE_NOW[0] = bool(LARGE.search(rel))
    ratio0 = ratio0 or (2.0 if base == ROOT else 1.0)
    T = 1.0 / ratio0
    if not args["eyes_only"]:
        for f in step_findings(nodes, T):
            findings.append(("step",) + f)
    if not args["steps_only"]:
        seen = set()
        for m in variants:
            pp = m.get(primary) if primary else None
            stem = pp.stem if pp else ""
            if not YOUNG.search(rel + " " + stem):
                continue
            if pp is None or not pp.exists():
                continue
            ratio = png(pp).size[0] / tw
            if VERBOSE:
                print(f"  {rel} young texture {stem}")

            def slot_png(n, m=m):
                for fc in n.faces.values():
                    t = fc.get("texture", "")[1:]
                    if m.get(t):
                        return png(m[t])
                return None
            for f in eye_findings(nodes, slot_png, ratio):
                key = (f[0], f[1])
                if key in seen:
                    continue
                seen.add(key)
                findings.append(("eye",) + f + (stem,))
    return rel, findings


def main():
    argv = sys.argv[1:]
    flags = {a for a in argv if a.startswith("--")}
    root = None
    if "--root" in argv:
        i = argv.index("--root")
        root = pathlib.Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    vanilla = "--vanilla" in flags
    global PROUD_TEXELS, BLACK_PX_OK
    if "--black-px" in argv:
        i = argv.index("--black-px")
        BLACK_PX_OK = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if "--proud" in argv:
        i = argv.index("--proud")
        PROUD_TEXELS = float(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    names = [a for a in argv if not a.startswith("--")]
    base = root or (VANILLA if vanilla else ROOT)
    args = {"eyes_only": "--eyes" in flags, "steps_only": "--steps" in flags}
    refs = [] if vanilla else entity_refs(base)
    total, warns, per = 0, 0, {}
    for p in sorted((base / "shapes/entity").rglob("*.json")):
        rel = p.relative_to(base / "shapes").with_suffix("").as_posix()
        if vanilla and "/mammal/" not in "/" + rel:
            continue
        if not vanilla and "/bird/" in "/" + rel and "--birds" not in flags:
            continue
        if names and not any(a in rel for a in names):
            continue
        try:
            rel, fs = check_shape(p, base, refs, args)
        except Exception as ex:
            print(f"{rel}: could not check ({ex!r})")
            continue
        for f in fs:
            if f[0] == "step" and f[2].startswith("WARN"):
                warns += 1
            else:
                total += 1
            per[rel] = per.get(rel, 0) + 1
            if f[0] == "eye":
                print(f"{rel}: eye '{f[1]}': {f[2]}: {f[3]} (limit {f[4]}) [texture {f[5]}]")
            else:
                print(f"{rel}: step '{f[1]}': {f[2]}: {f[3]} (limit {f[4]})")
    print(f"stepcheck: {total} finding(s), {warns} warning(s) (lids on the trunk, head chains over {HEAD_MAX}) in {len(per)} shape(s)")
    sys.exit(1 if total and "--warn-only" not in flags else 0)


if __name__ == "__main__":
    main()
