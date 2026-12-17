"""Real World's wood textures in vanilla's style: bark, bark-h, treetrunk (log end), treetrunk-debarked, debarked,
planks1-4 and branch for every tree species, all derived from vanilla's own pixels (docs/VEGETATION.md, "Quality bar").

    tools/.venv/Scripts/python.exe tools/assets/species/_woodstyle.py [id ...]   # rewrite these species' wood only
    (make_tree.py <id> runs it too: each species' make(out) ends with _woodstyle.write(out, "<id>"))

How each texture is made:

- bark: vanilla bark light and shade (one or two vanilla barks, the source of vanilla's hand-painted pixel strokes) with
  the rounded-log edge shading divided out, re-patterned per seed (rolled, mirrored), then shaped by a soft species
  macro pattern (furrows, plates, scales, fibrous strips, blocks, smooth), coloured through a species palette (a second
  palette for furrows or plates of another colour, patches for lichen, peel or moss, lenticel dashes), given vanilla's
  per-pixel colour jitter (the sources' own hue variation plus a little noise) and vanilla's edge darkening.
  bark-h is the same recipe with its own seed, turned as vanilla turns its -h barks.
- treetrunk: vanilla's log end template (all vanilla log ends share one: noisy rings, cracks, a dark inner-bark rim and a
  1 px bark border), recoloured: heartwood, a sapwood band, the rim in the species' inner-bark colour, the border from our
  bark's pixels.
- treetrunk-debarked: vanilla's debarked log end, recoloured as the wood.
- debarked, planks, branch: vanilla's, recoloured by colour gain (keeps every pixel's light, shade and hue jitter, so
  board seams and contrast stay vanilla's).

Per species: an entry in SPECIES below. Bark: "src" (vanilla barks and weights), "pal" (dark to light), "macro",
optional "pal2"/"mix2" (furrow colour), "patches", "lent" (lenticels). Wood: "heart", "sap", optional "deb", "plank",
"tt" (vanilla log end template), "debsrc", "planksrc", "twig". Pick the closest vanilla relative as the base; keep the
species' colour family and pattern type from docs/vegetation/species/<id>.md and reference/photos/<id>/.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from texlib import cells, fbm, gradient, lum, noise, save, vanilla, warp_x  # noqa: E402

# ---------------------------------------------------------------- shared measures of vanilla

# vanilla bark's baked edge shading: the mean column lightness of its 12 coloured barks, mirrored, centre = 1
_HALF = np.array([0.43, 0.47, 0.58, 0.62, 0.67, 0.82, 0.87, 0.90, 0.97, 0.98, 0.97, 0.98, 1.0, 1.02, 1.02, 1.0])


def profile(w, strength=1.0):
    """The edge shading across a texture w pixels wide (64: a 2 x 2 texture spans the two blocks)."""
    full = np.concatenate([_HALF, _HALF[::-1]])
    xs = (np.arange(w) + 0.5) * 32 / w - 0.5
    return np.interp(xs, np.arange(32), full) ** strength


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def pal(cols):
    """Colour stops evenly spread over 0..1 from hex strings, dark to light."""
    n = len(cols)
    return [(i / (n - 1), tuple(hexc(c))) for i, c in enumerate(cols)]


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _src(path, n):
    a = vanilla(path)
    if a.shape[0] != n:  # a 32 px texture for a 64 px one: tile it
        k = n // a.shape[0]
        a = np.tile(a, (k, k, 1))
    return a


# ---------------------------------------------------------------- bark

def detail(srcs, n, seed):
    """Vanilla bark strokes as (d, res): d the lightness around 0 (std about vanilla's), res the per-pixel hue jitter
    (colour / lightness, minus its mean), from the vanilla barks srcs [(name, weight)] with their edge shading divided
    out, each rolled and mirrored by seed, mixed by weight."""
    rng = np.random.default_rng(seed)
    acc_d = np.zeros((n, n)); acc_r = np.zeros((n, n, 3)); wsum = 0.0; sd = 0.0
    prof = profile(n)[None, :]
    for name, w in srcs:
        path = f"block/wood/bark/{name}"
        if n == 64 and name == "redwood":
            path += "-2x2"
        a = _src(path, n)
        l = lum(a) * 255 + 1
        l = l / prof
        rgb = a[..., :3] / prof[..., None]
        # hue per pixel; the darkest source pixels carry noisy hue, so they count as a little lighter, and no pixel
        # strays far (a lone saturated speck reads as a dot of paint, not bark)
        res = rgb / (l[..., None] + 12) * (l.mean() + 12) / l.mean()
        res = res - res.reshape(-1, 3).mean(0)
        nrm = np.linalg.norm(res, axis=-1, keepdims=True)
        res = res * np.minimum(1.0, 0.22 / np.maximum(nrm, 1e-6))
        l = l / l.mean() - 1
        if rng.random() < 0.5:
            l = l[:, ::-1]; res = res[:, ::-1]
        if rng.random() < 0.5:
            l = l[::-1]; res = res[::-1]
        dy, dx = int(rng.integers(n)), int(rng.integers(n))
        l = np.roll(l, (dy, dx), (0, 1)); res = np.roll(res, (dy, dx), (0, 1))
        acc_d += w * l; acc_r += w * res; wsum += w; sd += w * l.std()
    d = acc_d / wsum
    d = d / max(d.std(), 1e-6) * (sd / wsum)  # mixing lowers the spread: give it back
    return d, acc_r / wsum


def macro(M, n, seed):
    """A soft species pattern: (f, lift). f 0..1 is how far into a furrow, crack or gap a pixel is; lift -1..1 the
    tone of the plate, ridge or strip it sits on. Kinds: furrows (interlacing vertical ridges), plates (large plates),
    scales (small flakes), strips (long fibrous strips), blocks (ridges cut across into blocks), smooth."""
    kind = M.get("kind", "smooth")
    s = n / 32
    rng = np.random.default_rng(seed + 77)
    f = np.zeros((n, n)); lift = np.zeros((n, n))
    wob = (noise(n, n, (2, 3), seed + 1) - 0.5) * M.get("wob", 2.0) * s
    if kind in ("furrows", "plates", "scales"):
        dflt = {"furrows": (12, (1.0, 0.24), 0.9), "plates": (7, (1.0, 0.5), 1.4), "scales": (24, (1.0, 0.7), 0.8)}[kind]
        cnt = int(M.get("n", dflt[0]) * s * s)
        f1, f2, idx = cells(n, n, cnt, seed, stretch=M.get("stretch", dflt[1]), jitter=1.0)
        e = warp_x(f2 - f1, wob)
        w = M.get("width", dflt[2]) * s
        f = np.clip(1 - e / w, 0, 1) ** M.get("gamma", 1.0)
        tone = rng.random(cnt) * 2 - 1
        lift = warp_x(tone[idx].astype(float), wob)
        # break some furrows so ridges join (interlacing), never a closed grid
        brk = noise(n, n, (3, 5), seed + 3)
        f = f * np.clip(0.35 + brk * 1.1, 0, 1) ** M.get("break", 0.0)
    elif kind in ("strips", "blocks"):
        k = int(M.get("n", 6))
        xs = np.sort(rng.random(k)) * n
        yy, xx = np.mgrid[0:n, 0:n].astype(float)
        wan = (noise(n, n, (1, M.get("wcells", 4)), seed + 5) - 0.5) * M.get("wander", 2.5) * s
        dist = np.full((n, n), 1e9); near = np.zeros((n, n), int)
        for i, x0 in enumerate(xs):
            dxx = np.abs((xx - x0 - wan * (1 if i % 2 else -1)) % n)
            dxx = np.minimum(dxx, n - dxx)
            near = np.where(dxx < dist, i, near); dist = np.minimum(dist, dxx)
        w = M.get("width", 0.9) * s
        f = np.clip(1 - dist / w, 0, 1)
        depth = noise(n, n, (1, M.get("seg", 4)), seed + 9)  # furrows fade and return along their length
        f = f * np.clip(0.2 + depth * 1.3, 0, 1)
        tone = rng.random(k) * 2 - 1
        lift = tone[near].astype(float)
        if kind == "blocks":  # soft horizontal cracks, staggered strip by strip
            rows = M.get("rows", 4)
            for i in range(k):
                y0 = rng.random() * n
                for j in range(rows):
                    yc = (y0 + j * n / rows + rng.uniform(-1.5, 1.5) * s) % n
                    dy = np.abs(yy - yc); dy = np.minimum(dy, n - dy)
                    band = np.clip(1 - dy / (0.8 * s), 0, 1) * (near == i) * (rng.random() < M.get("crack", 0.8))
                    f = np.maximum(f, band * rng.uniform(0.6, 1.0))
                    # the block below a crack starts lighter
                    lift = lift + 0.5 * ((near == i) & (((yy - yc) % n) < 3 * s)) * rng.uniform(0.2, 1.0) * M.get("lip", 1.0)
            lift = np.clip(lift, -1, 1)
        # fibrous strands within the strips
        st = noise(n, n, (int(16 * s), int(3 * s)), seed + 11, smooth=False)
        lift = lift + M.get("strand", 0.5) * (warp_x(st, wan) - 0.5)
    if M.get("gaps"):  # delete a share of the line pixels in short runs, so plates are broken, not closed loops
        g = noise(n, n, (int(5 * s), int(7 * s)), seed + 17)
        g = 0.6 * g + 0.4 * noise(n, n, (int(9 * s), int(12 * s)), seed + 19)
        th = np.percentile(g, 100 * M["gaps"])
        f = f * _smooth(g, th - 0.04, th + 0.04)
    lift = lift + M.get("mottle", 0.0) * (fbm(n, n, (3, 3), 2, seed + 13) - 0.5) * 2
    return f, lift


def _patch(P, n, seed):
    """A soft 0..1 patch mask (lichen, peel, moss): fbm above a threshold chosen to cover P["cover"]."""
    cl = P.get("cells", (3, 3)); k = n // 32
    fld = fbm(n, n, (cl[0] * k, cl[1] * k), P.get("oct", 3), seed + P.get("seed", 0))
    if P.get("stretch"):
        fld = 0.5 * fld + 0.5 * fbm(n, n, (P["stretch"][0] * k, P["stretch"][1] * k), 2, seed + 50)
    th = np.percentile(fld, 100 * (1 - P["cover"]))
    m = _smooth(fld, th - P.get("soft", 0.03), th + P.get("soft", 0.03))
    return m


def bark(W, seed, n=32):
    """A bark texture (RGBA float) for species parameters W."""
    rng = np.random.default_rng(seed + 1000)
    d, res = detail(W["src"], n, seed)
    M = W.get("macro", {})
    f, lift = macro(M, n, seed)
    r = (1 + W.get("dk", 1.0) * d) * (1 - M.get("depth", 0.45) * f) * (1 + M.get("lift", 0.12) * lift)
    lo, hi = np.percentile(r, [0.5, 99.5])
    t = np.clip((r - lo) / (hi - lo), 0, 1) ** W.get("gamma", 1.0)
    col = gradient(t, pal(W["pal"]))
    if W.get("pal2"):  # furrows (or plate edges) in their own colour
        col = col + (gradient(t, pal(W["pal2"])) - col) * (W.get("mix2", 0.6) * f)[..., None]
    for k, P in enumerate(W.get("patches", [])):
        m = _patch(P, n, seed + 31 * k) * P.get("alpha", 1.0)
        if P.get("ridges"):  # lichen and peel sit on the ridges, not in the furrows
            m = m * (1 - f)
        pc = gradient(np.clip(t * P.get("tspan", 0.6) + (1 - P.get("tspan", 0.6)) / 2, 0, 1), pal(P["pal"]))
        col = col + (pc - col) * m[..., None]
        if P.get("shadow"):  # a curled or lifted edge: a soft shadow just under the patch
            sh = np.clip(np.roll(m, 1, 0) - m, 0, 1) + 0.5 * np.clip(np.roll(m, 1, 1) - m, 0, 1)
            col[..., :3] *= 1 - P["shadow"] * np.clip(sh, 0, 1)[..., None]
    for _ in range(W.get("lent", 0)):  # lenticels and dark marks: short soft horizontal dashes
        x, y = int(rng.integers(n)), int(rng.integers(n)); ln = int(rng.integers(*W.get("lentlen", (2, 5))))
        k = W.get("lentdk", 0.55)
        for i in range(ln):
            e = 1.0 if 0 < i < ln - 1 else 0.6
            col[y, (x + i) % n, :3] *= 1 - (1 - k) * e
            col[(y + 1) % n, (x + i) % n, :3] *= 1 - (1 - k) * 0.35 * e
            col[(y - 1) % n, (x + i) % n, :3] *= 1 + 0.06 * e  # a lit lip above
    # vanilla's per-pixel colour: the sources' own hue jitter plus a little noise
    L = lum(col)[..., None] * 255
    col[..., :3] += W.get("chroma", 0.55) * res * L
    col[..., :3] *= 1 + rng.normal(0, W.get("jit", 0.025), (n, n, 3))
    col[..., :3] *= 1 + rng.normal(0, W.get("vjit", 0.04), (n, n, 1))
    col[..., :3] *= profile(n, W.get("edge", 1.0))[None, :, None]
    if W.get("hl"):  # vanilla's bright 1-3 px highlight flecks beside dark gaps: lift the pixels that stand out most
        L = lum(col) * 255
        nb = (np.roll(L, 1, 0) + np.roll(L, -1, 0) + np.roll(L, 1, 1) + np.roll(L, -1, 1)) / 4
        lap = np.where(L > np.median(L), L - nb, -1e9)
        th = np.percentile(lap, 100 * (1 - W["hl"]))
        pick = lap >= th
        pick = pick | (np.roll(pick, 1, 0) & (lap > th * 0.5))  # some flecks run 2 px down a ridge
        col[..., :3] *= np.where(pick, W.get("hlk", 1.2), 1.0)[..., None]
    if W.get("std"):  # the species' roughness: the lightness spread around the mean
        L = lum(col) * 255
        m = col[..., :3].reshape(-1, 3).mean(0)
        col[..., :3] = m + (col[..., :3] - m) * (W["std"] / max(L.std(), 1e-6))
    if W.get("mean"):  # the species' mean colour, so species stay apart at a distance
        col[..., :3] *= hexc(W["mean"]) / np.maximum(col[..., :3].reshape(-1, 3).mean(0), 1e-3)
    # no near-black: lift the darkest pixels to a floor, keeping their hue
    L = lum(col) * 255
    fl = W.get("floor", 14)
    lift_k = np.where(L < fl, (fl + 0.4 * (L - fl).clip(-fl, 0) + 1e-6) / np.maximum(L, 1e-3), 1.0)
    col[..., :3] *= np.minimum(lift_k, 4.0)[..., None]
    col[..., :3] = np.clip(col[..., :3], 0, 255)
    col[..., 3] = 255
    return col


# ---------------------------------------------------------------- recolours by colour gain

def gain(src, target, contrast=1.0, hue=1.0, mask=None, absk=0.7):
    """Recolours a vanilla texture so its mean colour (of opaque pixels, or of mask) becomes target, keeping each pixel's
    light and shade (times contrast) and hue jitter (hue: 1 keeps it all). absk 1 keeps the source's lightness steps in
    absolute terms (a light target stays as soft as vanilla's light woods), 0 keeps them relative to the mean."""
    a = src
    op = a[..., 3] > 0 if mask is None or mask.sum() < 4 else mask
    l = lum(a) * 255 + 1
    m = l[op].mean()
    rgb = a[..., :3]
    h = rgb / l[..., None]
    hm = h[op].mean(0)
    hdev = h / hm
    tl = lum(np.array(target, float)[None, None, :])[0, 0] * 255
    ratio = np.maximum(1 + (l / m - 1) * (m / tl) ** absk * contrast, 0.12)
    out = a.copy()
    tgt = np.array(target, float)
    out[..., :3] = tgt * ratio[..., None] * (hdev ** hue)
    # the colour gain changes the mean lightness slightly when hue jitter is kept: settle it
    cur = lum(out)[op].mean() * 255
    out[..., :3] *= tl / max(cur, 1e-3)
    out[..., :3] = np.clip(out[..., :3], 0, 255)
    return out


def _sat(c, k):
    """Scales a colour's saturation by k around its lightness."""
    c = np.array(c, float); l = c.mean()
    return np.clip(l + (c - l) * k, 0, 255)


def despeckle_dark(img, keep=None, k=0.72):
    """Replaces lone dark pixels (darker than k times their neighbours' median, with no dark pixel beside them in the
    row: so seams and cracks stay) by their neighbours' mean. keep: a mask of pixels never touched."""
    L = lum(img) * 255
    nbs = np.stack([np.roll(np.roll(L, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])
    med = np.median(nbs, 0)
    dark = L < k * med
    lone = dark & ~np.roll(dark, 1, 1) & ~np.roll(dark, -1, 1) & ~np.roll(dark, 1, 0) & ~np.roll(dark, -1, 0)
    if keep is not None:
        lone &= ~keep
    nrgb = np.stack([np.roll(np.roll(img[..., :3], dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])
    out = img.copy()
    out[lone, :3] = nrgb.mean(0)[lone]
    return out


def planks(W, psrc, i, colour):
    """Vanilla's planks recoloured, with vanilla's seam contrast (dark gap line, lit edge under it), seams moved per
    variant (each variant rolled and mirrored differently) and no lone dark dots."""
    src = vanilla(f"block/wood/planks/{psrc}{i}")
    shift = [0, 5, 11, 3][i - 1] + W.get("plankroll", 0)
    src = np.roll(src, shift, 0)
    if i in (2, 4):
        src = src[:, ::-1]
    img = gain(src, colour, contrast=W.get("plankc", 1.0), hue=0.5)
    L = lum(img) * 255
    rowm = L.mean(1)
    seam_rows = rowm < np.percentile(rowm, 12)  # the board gaps: the darkest rows
    seam = seam_rows[:, None] & (L < np.median(L) * 0.92)
    img[..., :3] *= np.where(seam, W.get("seamk", 0.68), 1.0)[..., None]
    lit = np.roll(seam_rows, 1)[:, None] & ~seam_rows[:, None] & np.ones_like(seam)
    img[..., :3] *= np.where(lit, 1.1, 1.0)[..., None]
    img = despeckle_dark(img, keep=seam)
    L = lum(img) * 255
    cap = W.get("plankstd", 31)
    if L.std() > cap:  # pale woods: the gain stretched the grain; keep the spread inside vanilla's
        mu = img[..., :3].reshape(-1, 3).mean(0)
        img[..., :3] = mu + (img[..., :3] - mu) * (cap / L.std())
    img[..., :3] = np.clip(img[..., :3], 0, 255)
    return img


# ---------------------------------------------------------------- log ends

def treetrunk(W, bk, n=32, debarked_end=False):
    """The log end: vanilla's template recoloured. bk: our bark (for the 1 px border)."""
    tt = W.get("tt", "oak")
    if debarked_end:
        path = f"block/wood/treetrunk/debarked/{tt}"
    else:
        path = f"block/wood/treetrunk/{tt}" + ("-2x2" if n == 64 and tt == "redwood" else "")
    a = _src(path, n)
    l = lum(a) * 255
    inner = np.zeros((n, n), bool); inner[1:-1, 1:-1] = True
    if debarked_end or (n == 64 and tt == "redwood"):
        inner[:] = True
    heart, sap = woodc(W, "heart"), woodc(W, "sap")
    # the dark inner-bark rim: the species' rim colour, or its darkest bark mixed with dark heartwood, never light
    rimc = hexc(W["rim"]) if W.get("rim") else 0.5 * hexc(W["pal"][0]) + 0.5 * 0.42 * heart
    rl = lum(rimc[None, None, :])[0, 0] * 255
    if rl > 52:
        rimc = rimc * 52 / rl
    # rim and cracks: the template's dark pixels
    wood_lo, wood_hi = np.percentile(l[inner], [30, 60])
    wr = _smooth(l, wood_lo * 0.82, wood_lo * 0.55) if not debarked_end else np.zeros((n, n))
    wmask = inner & (wr < 0.2)
    wood = gain(a, heart, contrast=W.get("ttc", 1.0), hue=0.7, mask=wmask)
    # sapwood: a band just inside the rim, on a rounded square like vanilla's wood
    c = (n - 1) / 2
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    rr = ((np.abs(xx - c) ** 4 + np.abs(yy - c) ** 4) ** 0.25) / (n / 2 - 3.2 * n / 32)
    sw = W.get("sapw", 0.1)
    if n == 64:  # the 2 x 2 end (vanilla redwood's) has a broad rim of its own: only a hint of sapwood inside it
        sw = sw * 0.5
    ws = _smooth(rr, 1 - sw - 0.1, 1 - sw + 0.02) * W.get("sapk", 0.5) * (0.45 if n == 64 else 1.0)
    if debarked_end:
        ws = ws * 0.6
    sapc = gain(a, sap, contrast=W.get("ttc", 1.0) * 0.9, hue=0.7, mask=wmask)
    wood[..., :3] = wood[..., :3] * (1 - ws[..., None]) + sapc[..., :3] * ws[..., None]
    if debarked_end:
        rimc = heart * 0.55
    rim = gain(a, rimc, contrast=1.0, hue=0.6, mask=inner & (wr > 0.8))
    out = wood.copy()
    out[..., :3] = wood[..., :3] * (1 - wr[..., None]) + rim[..., :3] * wr[..., None]
    if not debarked_end and not (n == 64 and tt == "redwood"):
        # the 1 px border: our bark's pixels, a little darker (vanilla's pine, larch, birch ends show their bark here)
        rng = np.random.default_rng(5)
        mid = bk[:, n // 4: 3 * n // 4, :3].reshape(-1, 3)
        edge = np.zeros((n, n), bool); edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
        pick = mid[rng.integers(0, len(mid), edge.sum())]
        out[edge, :3] = pick * W.get("border", 0.85)
    out = despeckle_dark(out, keep=~inner | (wr > 0.5), k=0.78)
    # the template's few dark crack pixels inside the face read as specks on pale woods: fill them from the 5x5 median
    L = lum(out) * 255
    med = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(L, 2, mode="edge"), (5, 5)), axis=(-1, -2))
    face = np.zeros((n, n), bool); face[5:-5, 5:-5] = True  # the dark rim and its corner cracks stay
    spk = face & (L < med * 0.62)
    if spk.any():
        out[spk, :3] *= (med[spk] * 0.85 / np.maximum(L[spk], 1))[:, None]
    out[..., 3] = 255
    return np.clip(out, 0, 255)


# ---------------------------------------------------------------- the whole set

# wood colours from the sheets are measured on photos of fresh, lit wood: vanilla's woods sit a little darker and
# richer (its planks are never pastel), so every wood colour goes through this
WOODK, WOODSAT = 0.92, 1.12


def woodc(W, key):
    c = hexc(W[key]) if key in W and W[key] else (woodc(W, "heart") if key == "plank" else None)
    if c is None:
        raise KeyError(key)
    if key in W and W[key]:
        c = _sat(c, WOODSAT) * WOODK
    return c


DEB_FROZEN = {
    "douglasfir": (168.2, 110.9, 65.0),
    "grandfir": (175.2, 147.9, 110.3),
    "noblefir": (178.1, 149.7, 116.6),
    "redcedar": (164.7, 117.4, 82.0),
    "sitkaspruce": (181.6, 154.9, 119.3),
    "westernhemlock": (168.4, 127.8, 89.6),
    "lodgepolepine": (181.0, 145.6, 94.7),
    "mountainhemlock": (164.2, 124.5, 86.3),
    "ponderosapine": (182.8, 146.8, 95.4),
    "shorepine": (161.0, 123.8, 83.2),
    "subalpinefir": (185.2, 163.2, 121.5),
    "westernjuniper": (163.5, 116.2, 84.9),
    "bigleafmaple": (173.1, 137.7, 90.7),
    "cottonwood": (180.4, 163.0, 126.6),
    "madrone": (168.5, 121.3, 86.2),
    "oregonash": (172.9, 145.4, 102.3),
    "redalder": (184.2, 143.8, 102.3),
    "whiteoak": (167.0, 133.6, 83.8),
    "aspen": (183.6, 160.3, 114.6),
    "blackoak": (161.8, 112.1, 74.3),
    "chinquapin": (164.8, 127.6, 83.9),
    "myrtle": (160.5, 132.6, 87.5),
    "tanoak": (162.6, 120.1, 79.1),
    "vinemaple": (181.0, 157.1, 116.2),
    "willow": (173.1, 138.3, 104.6),
    "engelmannspruce": (186.9, 165.0, 124.0),
    "incensecedar": (173.6, 144.1, 100.6),
    "pacificyew": (160.9, 107.1, 67.5),
    "portorfordcedar": (181.4, 155.3, 108.4),
    "redwood": (174.2, 113.5, 75.3),
    "sugarpine": (184.7, 152.7, 109.5),
    "westernlarch": (159.1, 108.0, 68.5),
    "westernwhitepine": (184.8, 151.4, 107.5),
}
# (pass 2: the debarked textures were judged right, so their colours are kept as they were when wood colours changed)


def deb_colour(W):
    sid = next((k for k, v in SPECIES.items() if v is W), None)
    if sid in DEB_FROZEN:
        return np.array(DEB_FROZEN[sid])
    if W.get("deb"):
        return woodc(W, "deb")
    return (0.3 * woodc(W, "sap") + 0.7 * woodc(W, "heart")) * 0.96


def bark_alt(W, seed, a, n=32, match=True):
    """A second bark of the species: another seed's bark, but its top and bottom few rows are a's, cut along a wavy
    line (no blend, so contrast stays), so a, its alternate and either one stacked on itself all join without a seam.
    match=False keeps b's own colour (the mossy bark, whose green must not be averaged away)."""
    b = bark(W, seed, n)
    if match:
        ma, mb = a[..., :3].reshape(-1, 3).mean(0), b[..., :3].reshape(-1, 3).mean(0)
        b = b.copy(); b[..., :3] = np.clip(b[..., :3] * (ma / np.maximum(mb, 1)), 0, 255)  # same mean: no checkerboard
    rng = np.random.default_rng(seed)
    x, y = np.arange(n), np.arange(n)[:, None]
    def edge():
        c = rng.random(5); c[-1] = c[0]  # periodic across the log's width
        return 1 + np.interp(x, np.linspace(0, n, 5), c) * n * 0.12
    keep_b = (y > edge()[None, :]) & (n - 1 - y > edge()[None, :])
    return np.where(keep_b[..., None], b, a)


def write(out, sid, also_2x2=None):
    """Writes the species' wood textures into the folder out."""
    out = Path(out)
    W = SPECIES[sid]
    seed = W.get("seed", sum(map(ord, sid)))
    b = bark(W, seed)
    save(b, out / "bark.png")
    bh = bark(W, seed + 500)
    save(np.rot90(bh, 3).copy(), out / "bark-h.png")
    # the second bark (texture alternate on the log blocks): same species, another seed, so tall trunks don't repeat
    save(bark_alt(W, seed + 1700, b), out / "bark2.png")
    save(np.rot90(bark_alt(W, seed + 2300, bh), 3).copy(), out / "bark2-h.png")
    if W.get("mossy"):
        # a third bark (a further alternate, make_tree.py's "mossyBark"): a thick mat of moss over the same bark
        Wm = dict(W, patches=list(W.get("patches", [])) + [W["mossy"]])
        save(bark_alt(Wm, seed + 4100, b, match=False), out / "bark3.png")
        save(np.rot90(bark_alt(Wm, seed + 4700, bh, match=False), 3).copy(), out / "bark3-h.png")
    save(treetrunk(W, b), out / "treetrunk.png")
    save(treetrunk(W, b, debarked_end=True), out / "treetrunk-debarked.png")
    debsrc = W.get("debsrc", "oak")
    save(gain(vanilla(f"block/wood/debarked/{debsrc}"), deb_colour(W), contrast=W.get("debc", 1.0), hue=0.5), out / "debarked.png")
    plank = woodc(W, "plank")
    psrc = W.get("planksrc", "oak")
    for i in range(1, 5):
        save(planks(W, psrc, i, plank), out / f"planks{i}.png")
    twig = hexc(W.get("twig") or W["pal"][2])
    save(gain(vanilla("block/plant/leaves/large/branch"), twig, contrast=1.0, hue=0.5), out / "branch.png")
    if also_2x2 if also_2x2 is not None else W.get("logSections"):
        b2 = bark(W, seed + 900, n=64)
        save(b2, out / "bark-2x2.png")
        save(bark_alt(W, seed + 3100, b2, n=64), out / "bark2-2x2.png")
        if W.get("mossy"):
            save(bark_alt(dict(W, patches=list(W.get("patches", [])) + [W["mossy"]]), seed + 5300, b2, n=64, match=False),
                 out / "bark3-2x2.png")
        save(treetrunk(W, b2, n=64), out / "treetrunk-2x2.png")
        a = vanilla(f"block/wood/debarked/{debsrc}-2x2") if debsrc == "redwood" else _src(f"block/wood/debarked/{debsrc}", 64)
        save(gain(a, deb_colour(W), contrast=W.get("debc", 1.0), hue=0.5), out / "debarked-2x2.png")


# ---------------------------------------------------------------- the species

# Colours: the reference sheets' estimates (docs/vegetation/species/<id>.md) and reference photos, kept to vanilla's
# saturation. Bark palettes run dark (furrow) to light (lit ridge). "src" picks vanilla's closest bark(s).
SPECIES = {
    # ---- west-side conifers
    "douglasfir": dict(  # thick, deeply furrowed, long interlacing corky ridges; grey-brown, cinnamon furrow walls
        src=[("oak", 1.0), ("walnut", 0.6)], macro=dict(kind="furrows", n=10, stretch=(1.0, 0.18), width=1.5, depth=0.6),
        pal=["#2a1b12", "#4c392c", "#695344", "#83705f", "#a08d7a"],
        pal2=["#2c160c", "#5a3020", "#7a4a34", "#8a6048", "#9a7560"], mix2=0.75,
        heart="#ae6c40", sap="#cfa874", planksrc="pine", debsrc="larch", tt="pine", twig="#5a4030"),
    "grandfir": dict(  # grey-brown, mottled, flattened ridges; young grey-green with blisters
        src=[("maple", 0.8), ("aged", 0.6)], macro=dict(kind="furrows", n=8, stretch=(1.0, 0.3), width=0.8, depth=0.4, mottle=0.4),
        pal=["#2e231c", "#4e4036", "#6c5c4e", "#857462", "#a29280"],
        patches=[dict(cover=0.18, cells=(3, 4), pal=["#5e5048", "#7a6058", "#94786c"], alpha=0.6, ridges=True)],
        heart="#bc9e78", sap="#d2bc96", planksrc="larch", debsrc="larch", twig="#5e5246"),
    "noblefir": dict(  # purplish grey to reddish brown, narrow ridges broken into rectangular scaly blocks
        src=[("walnut", 1.0), ("larch", 0.5)], macro=dict(kind="blocks", n=6, rows=4, width=0.9, depth=0.45, crack=0.7),
        pal=["#2e2426", "#4e4244", "#6c5e5c", "#86766f", "#a2928a"],
        pal2=["#3a2420", "#6a443a", "#7e5a50", "#8e6c60", "#a08078"], mix2=0.5,
        heart="#c0a080", sap="#d4bf9a", planksrc="larch", debsrc="larch", tt="larch", twig="#5a4a46"),
    "redcedar": dict(  # fibrous, stringy, reddish-brown to grey, flat connected ridges, peeling in long strips
        src=[("baldcypress", 1.0), ("redwood", 0.5)],
        macro=dict(kind="strips", n=7, width=0.9, depth=0.42, wander=3.0, seg=3, strand=0.8, lift=0.15),
        pal=["#2e1a12", "#55362a", "#76503e", "#8f6a56", "#a8887a"],
        patches=[dict(cover=0.25, cells=(2, 3), stretch=(2, 1), pal=["#6a5e56", "#8a7e74", "#a0968c"], alpha=0.55, ridges=True)],
        heart="#a86e4c", sap="#d4bc94", planksrc="acacia", debsrc="redwood", tt="redwood", twig="#5e3e30"),
    "sitkaspruce": dict(  # thin, dark purplish-brown to grey, small scaly plates
        src=[("larch", 0.8), ("ebony", 0.7)], macro=dict(kind="scales", n=26, stretch=(1.0, 0.75), width=0.7, depth=0.4, lift=0.15),
        pal=["#2a2224", "#4a3e3e", "#665a58", "#807470", "#9c928a"],
        pal2=["#3a2420", "#5e3a34", "#74504a", "#86645c", "#9a7a70"], mix2=0.45,
        heart="#c4a682", sap="#d8c4a0", planksrc="birch", debsrc="larch", tt="larch", twig="#564a46"),
    "westernhemlock": dict(  # grey-brown, scaly, moderately fissured, flat ridges
        src=[("oak", 0.8), ("aged", 0.6)], macro=dict(kind="furrows", n=9, stretch=(1.0, 0.28), width=0.85, depth=0.42),
        pal=["#2a2019", "#4c3e34", "#685849", "#83725f", "#9e8c78"],
        pal2=["#2e1a14", "#5a3a30", "#704c40", "#806050", "#94786a"], mix2=0.35,
        heart="#b28660", sap="#ccaa82", planksrc="pine", debsrc="oak", twig="#58483c"),
    # ---- pines, mountain conifers, juniper
    "lodgepolepine": dict(  # thin, fine loose scales, grey to orange- and purple-brown
        src=[("larch", 0.9), ("pine", 0.6)], macro=dict(kind="scales", n=30, stretch=(1.0, 0.8), width=0.7, depth=0.38, lift=0.18),
        pal=["#2a2220", "#4c4038", "#6a5c50", "#867464", "#a08e7c"],
        patches=[dict(cover=0.18, cells=(5, 3), oct=3, pal=["#5c3a2a", "#86583c", "#a0704c"], alpha=0.55, ridges=True)],
        heart="#c29a66", plank="#c49e72", sap="#d6bc8a", planksrc="pine", debsrc="pine", tt="pine", twig="#5a4636"),
    "mountainhemlock": dict(  # purplish-brown to grey, square-cracked, deeply furrowed scaly plates
        src=[("walnut", 1.0), ("oak", 0.5)], macro=dict(kind="blocks", n=6, rows=5, width=1.0, depth=0.5, crack=0.85),
        pal=["#241c1c", "#403533", "#5a4c48", "#74645e", "#8e7e76"],
        heart="#ae845e", sap="#c6a27a", planksrc="larch", debsrc="oak", twig="#4e403c"),
    "ponderosapine": dict(  # old: large flat orange to cinnamon plates between deep dark furrows
        src=[("pine", 1.0), ("acacia", 0.6)], macro=dict(kind="plates", n=7, stretch=(1.0, 0.45), width=1.8, depth=0.35, lift=0.14, gamma=0.7, **{"break": 1.0}),
        pal=["#3a2418", "#74442a", "#985e34", "#b07444", "#c48c5c"],
        pal2=["#22160e", "#36241a", "#4a3022", "#5a3a28", "#6a4630"], mix2=0.9,
        heart="#c49c68", sap="#d8bc88", planksrc="pine", debsrc="pine", tt="pine", sapw=0.22, twig="#5e3c28"),
    "shorepine": dict(  # thick, furrowed, small square scaly plates, dark orange-brown to purple-brown
        src=[("pine", 0.6), ("ebony", 1.0)], macro=dict(kind="blocks", n=7, rows=6, width=0.9, depth=0.45, crack=0.8),
        pal=["#21180f", "#3e2e24", "#5a4434", "#755a46", "#8e705a"],
        pal2=["#2a1610", "#5a3424", "#764a30", "#86583c", "#986a4c"], mix2=0.4,
        heart="#a8805a", sap="#c8a878", planksrc="pine", debsrc="pine", tt="pine", twig="#4e3a2c"),
    "subalpinefir": dict(  # thin, smooth grey with resin blisters; older shallowly fissured and scaly
        src=[("maple", 1.0), ("aged", 0.4)], macro=dict(kind="furrows", n=6, stretch=(1.0, 0.35), width=0.6, depth=0.3, mottle=0.5),
        pal=["#2e2b27", "#4c4740", "#68625a", "#837d72", "#a09a8e"], lent=7, lentlen=(2, 4), lentdk=0.72,
        heart="#cab286", sap="#d8c6a0", planksrc="birch", debsrc="birch", tt="birch", twig="#5a5248"),
    "westernjuniper": dict(  # shreddy, reddish-brown weathering grey-brown, broad shallow furrows and flat ridges
        src=[("baldcypress", 1.0), ("redwood", 0.4)],
        macro=dict(kind="strips", n=6, width=1.1, depth=0.4, wander=3.5, wcells=3, seg=3, strand=0.9, lift=0.16),
        pal=["#2e1c14", "#5a3a2a", "#7a5440", "#946c56", "#ac8a76"],
        patches=[dict(cover=0.35, cells=(2, 3), stretch=(3, 1), pal=["#5e5048", "#7e7064", "#9a8c80"], alpha=0.6, ridges=True)],
        heart="#a86e52", sap="#d0b890", planksrc="kapok", debsrc="acacia", tt="redwood", twig="#5a3e30"),
    # ---- broadleaves (broadleaf)
    "bigleafmaple": dict(  # grey or reddish-brown, interlacing ridges and furrows; often mossy
        src=[("maple", 0.8), ("oak", 0.7)], macro=dict(kind="furrows", n=12, stretch=(1.0, 0.25), width=0.9, depth=0.45),
        pal=["#2a1f18", "#4a3c30", "#665648", "#7e6e5e", "#9a8a78"],
        pal2=["#2c1a12", "#583a2c", "#70503e", "#80604e", "#927260"], mix2=0.35,
        patches=[dict(cover=0.1, cells=(4, 4), pal=["#3e4a24", "#56642e", "#6e7c3c"], alpha=0.55, ridges=True)],
        # the westside's mossy maple (Hoh, Quinault, the Coast Range): a third bark, a thick mat of moss and licorice fern
        mossy=dict(cover=0.5, cells=(5, 5), oct=3, seed=11, pal=["#34401c", "#4e5e26", "#687a34"], alpha=0.92, soft=0.05,
                   tspan=0.7, shadow=0.3),
        heart="#b8905f", sap="#d0b68a", planksrc="maple", debsrc="maple", tt="maple", twig="#5a4a3c"),
    "cottonwood": dict(  # (photo) yellow-grey to grey-brown flat-topped ridges between V-shaped grooves
        src=[("oak", 0.8), ("baldcypress", 0.7)], macro=dict(kind="blocks", n=6, rows=3, width=1.1, depth=0.5, crack=0.6),
        pal=["#2c2418", "#54462f", "#776648", "#92805e", "#ab9a76"],
        heart="#c4b08a", sap="#d6caa8", planksrc="birch", debsrc="birch", tt="birch", twig="#665a44"),
    "madrone": dict(  # smooth cinnamon-red, peeling in thin papery flakes over satiny green-tan new bark
        src=[("kapok", 0.7), ("maple", 0.8)], macro=dict(kind="smooth", mottle=0.6, lift=0.1), edge=0.9,
        pal=["#4a2216", "#763626", "#924a30", "#a85e3c", "#bc7652"],
        patches=[dict(cover=0.16, cells=(5, 3), oct=3, pal=["#7a7246", "#928a56", "#a8a068"], alpha=0.7, soft=0.02, shadow=0.35),
                 dict(cover=0.12, cells=(6, 3), oct=3, seed=7, pal=["#3a2018", "#5a3024", "#6e3c2e"], alpha=0.8, soft=0.02,
                      shadow=0.3)],
        heart="#b07c58", sap="#d0aa88", planksrc="acacia", debsrc="acacia", tt="acacia", twig="#7a3a24"),
    "oregonash": dict(  # grey-brown, furrowed with thin flat ridges
        src=[("oak", 0.8), ("walnut", 0.7)], macro=dict(kind="furrows", n=14, stretch=(1.0, 0.3), width=0.8, depth=0.45),
        pal=["#2a251e", "#48413a", "#645b4f", "#7e7464", "#9a907e"],
        heart="#b8986a", sap="#d2c09a", planksrc="oak", debsrc="oak", twig="#5a5246"),
    "redalder": dict(  # smooth, ashy grey mottled with white lichen patches
        src=[("maple", 1.0), ("birch", 0.3)], macro=dict(kind="smooth", mottle=0.5, lift=0.12), edge=0.9,
        pal=["#3e3c36", "#62605a", "#7e7c74", "#98968e", "#b2b0a6"],
        patches=[dict(cover=0.2, cells=(5, 4), oct=3, pal=["#9a9a90", "#bcbcb0", "#d2d2c6"], alpha=0.85, soft=0.025),
                 dict(cover=0.05, cells=(5, 5), seed=5, pal=["#3a4428", "#4e5a30", "#5e6a3a"], alpha=0.5)],
        lent=6, lentlen=(2, 4), lentdk=0.65,
        heart="#c89e74", sap="#d4ae84", planksrc="birch", debsrc="birch", tt="birch", sapk=0.25, twig="#5e5a52"),
    "whiteoak": dict(  # light ashy grey, thick, furrowed and scaly
        src=[("oak", 1.0), ("larch", 0.4)], macro=dict(kind="furrows", n=13, stretch=(1.0, 0.35), width=0.9, depth=0.45, lift=0.15),
        pal=["#2e2924", "#55504a", "#78716a", "#948e84", "#b0aaa0"],
        heart="#b08a55", sap="#ccb488", planksrc="oak", debsrc="oak", tt="oak", twig="#625a50"),
    # ---- broadleaves
    "aspen": dict(  # smooth greenish white to cream, dark lenticel marks, black scars
        src=[("birch", 0.6), ("maple", 0.8)], macro=dict(kind="smooth", mottle=0.4, lift=0.08), edge=0.8, dk=0.6,
        pal=["#8c907e", "#b0b5a2", "#c4c8b4", "#d0d3c0", "#dcdecc"],
        patches=[dict(cover=0.03, cells=(4, 4), seed=3, pal=["#3a3830", "#4c4a40", "#5c5a4e"], alpha=0.85, soft=0.02)],
        lent=10, lentlen=(2, 5), lentdk=0.45,
        heart="#c8ae7e", sap="#d6c49a", planksrc="birch", debsrc="birch", tt="birch", twig="#6a6a5a"),
    "blackoak": dict(  # dark grey to nearly black, deeply fissured, blocky plates
        src=[("walnut", 1.0), ("ebony", 0.5)], macro=dict(kind="blocks", n=6, rows=4, width=1.0, depth=0.45, crack=0.75),
        pal=["#1e1914", "#352c26", "#4c4138", "#64584c", "#857868"], dk=1.2,
        heart="#a86e4c", sap="#c8a878", planksrc="oak", debsrc="oak", tt="oak", twig="#3e342c"),
    "chinquapin": dict(  # grey-brown to reddish-brown, thick and furrowed
        src=[("oak", 1.0), ("walnut", 0.6)], macro=dict(kind="furrows", n=9, stretch=(1.0, 0.22), width=1.0, depth=0.5),
        pal=["#2a1e16", "#4e3a2c", "#6c5442", "#86705c", "#a08c78"],
        pal2=["#2e1a10", "#5c3a26", "#74503a", "#86624c", "#98765e"], mix2=0.5,
        heart="#ae8658", sap="#c8a880", planksrc="oak", debsrc="oak", tt="oak", twig="#5a4434"),
    "myrtle": dict(  # thin, scaly, reddish-brown, shedding; grey-brown young
        src=[("ebony", 0.8), ("kapok", 0.5)], macro=dict(kind="scales", n=20, stretch=(1.0, 0.8), width=0.7, depth=0.35, lift=0.15),
        pal=["#2a2018", "#4c3e32", "#685646", "#827060", "#9c8a78"],
        patches=[dict(cover=0.22, cells=(5, 5), pal=["#5a3422", "#7a4a32", "#8e5c40"], alpha=0.45, ridges=True)],
        heart="#a88a5a", sap="#c8b088", planksrc="kapok", debsrc="kapok", twig="#5a4836"),
    "tanoak": dict(  # (photo) smooth grey-brown, older checked into broad blocks
        src=[("maple", 0.8), ("walnut", 0.6)], macro=dict(kind="blocks", n=5, rows=3, width=0.8, depth=0.4, crack=0.6, mottle=0.3),
        pal=["#2c2620", "#4e463e", "#6c6258", "#887e72", "#a49a8e"],
        heart="#aa7c52", sap="#c8a47c", planksrc="oak", debsrc="oak", tt="oak", twig="#5e544a"),
    "vinemaple": dict(  # thin, smooth, green-grey to reddish brown, mossy and lichened
        src=[("maple", 1.0), ("kapok", 0.5)], macro=dict(kind="smooth", mottle=0.6, lift=0.1), edge=0.9,
        pal=["#2e2c20", "#4e4c38", "#6a6a4e", "#848462", "#9e9c7a"],
        patches=[dict(cover=0.15, cells=(4, 2), pal=["#4a3226", "#6a4634", "#805a44"], alpha=0.35),
                 dict(cover=0.08, cells=(5, 5), seed=4, pal=["#4a5a2c", "#5e7038", "#748646"], alpha=0.4)],
        heart="#c4aa80", sap="#d6c29a", planksrc="maple", debsrc="birch", tt="maple", twig="#5e5a3e"),
    "willow": dict(  # grey-brown and rugged, furrowed with broad flat scaly plates
        src=[("oak", 0.8), ("aged", 0.8)], macro=dict(kind="furrows", n=11, stretch=(1.0, 0.3), width=0.9, depth=0.45),
        pal=["#24211c", "#423d36", "#5e584e", "#787064", "#928a7c"],
        heart="#b8906e", sap="#d2ba98", planksrc="birch", debsrc="birch", tt="birch", twig="#5a5044"),
    # ---- standalone
    "engelmannspruce": dict(  # thin, purplish-brown to russet, loosely attached small scales
        src=[("larch", 0.8), ("ebony", 0.6)], macro=dict(kind="scales", n=26, stretch=(1.0, 0.85), width=0.7, depth=0.4, lift=0.16),
        pal=["#2a201e", "#4a3a36", "#66524c", "#806a62", "#9a847a"],
        patches=[dict(cover=0.2, cells=(5, 5), pal=["#5a3022", "#7a4630", "#925a40"], alpha=0.45, ridges=True)],
        heart="#ccb48a", sap="#dac8a0", planksrc="birch", debsrc="larch", tt="larch", twig="#56443e"),
    "incensecedar": dict(  # cinnamon to reddish orange-brown, fibrous, furrowed, peeling in long strips; weathers grey
        src=[("baldcypress", 1.0), ("redwood", 0.4)],
        macro=dict(kind="strips", n=7, width=1.0, depth=0.42, wander=2.5, seg=3, strand=0.9, lift=0.16),
        pal=["#3a2014", "#66382a", "#8a5034", "#a2684a", "#b88464"],
        patches=[dict(cover=0.3, cells=(2, 3), stretch=(3, 1), pal=["#5a4a42", "#7a6a5e", "#968a80"], alpha=0.55, ridges=True)],
        heart="#b8966a", sap="#d4c094", planksrc="baldcypress", debsrc="baldcypress", tt="baldcypress", twig="#6a4030"),
    "pacificyew": dict(  # thin, papery purplish scales over reddish to rose-red inner bark
        src=[("ebony", 0.7), ("maple", 0.7)], macro=dict(kind="scales", n=14, stretch=(1.0, 0.6), width=0.6, depth=0.3, lift=0.2),
        pal=["#341e20", "#583638", "#764c4c", "#906462", "#aa7e78"],
        patches=[dict(cover=0.2, cells=(5, 3), pal=["#6a2e26", "#88402e", "#a0543e"], alpha=0.6, soft=0.03, shadow=0.25)], dk=1.25, vjit=0.06,
        heart="#a05a38", sap="#d6c48e", planksrc="acacia", debsrc="acacia", tt="acacia", sapw=0.08, twig="#5a3432"),
    "portorfordcedar": dict(  # brown weathering grey-brown, fibrous, ridged, deeply furrowed
        src=[("baldcypress", 1.0), ("oak", 0.5)],
        macro=dict(kind="strips", n=7, width=1.0, depth=0.45, wander=2.5, seg=4, strand=0.7, lift=0.14),
        pal=["#2a1e18", "#4e3e34", "#6c5a4c", "#867464", "#a2907e"],
        heart="#c4a676", sap="#d6c496", planksrc="baldcypress", debsrc="baldcypress", tt="baldcypress", twig="#5a4a3e"),
    "redwood": dict(  # fibrous, very thick, deep furrows between rounded ridges, cinnamon red to grey-brown
        src=[("redwood", 1.0), ("baldcypress", 0.6)],
        macro=dict(kind="strips", n=6, width=1.2, depth=0.5, wander=2.5, seg=3, strand=1.0, lift=0.16),
        pal=["#2e140a", "#5a2c1a", "#7e4228", "#985a3a", "#b07456"],
        patches=[dict(cover=0.2, cells=(2, 3), stretch=(3, 1), pal=["#5a4a44", "#786860", "#94867c"], alpha=0.45, ridges=True)],
        heart="#b46a44", sap="#d8b890", planksrc="larch", plankc=1.0, debsrc="redwood", tt="redwood", sapw=0.1, twig="#6a3a26",
        logSections=True),
    "sugarpine": dict(  # thick, long deep vertical furrows, scaly purplish- to grey-brown ridges, cinnamon furrows
        src=[("acacia", 1.0), ("pine", 0.5)], macro=dict(kind="plates", n=10, stretch=(1.0, 0.22), width=1.3, depth=0.3, lift=0.15),
        pal=["#2e1e1a", "#56403a", "#725a52", "#8c766c", "#a69088"],
        pal2=["#3e1c12", "#7a3e28", "#94543a", "#a46648", "#b47a5c"], mix2=0.85,
        heart="#c8a476", sap="#d8c09a", planksrc="pine", debsrc="pine", tt="pine", sapw=0.16, twig="#5a4038"),
    "westernlarch": dict(  # reddish-brown, thick, furrowed, large flaky cinnamon plates
        src=[("larch", 0.9), ("pine", 0.6)], macro=dict(kind="plates", n=12, stretch=(1.0, 0.55), width=1.0, depth=0.38, lift=0.15),
        pal=["#341c12", "#5e3424", "#7c4a32", "#946042", "#aa7656"],
        patches=[dict(cover=0.15, cells=(5, 4), pal=["#8a5a3a", "#a8744a", "#bc8a5e"], alpha=0.8, shadow=0.3, ridges=True)],
        pal2=["#24160e", "#3e2818", "#523422", "#5e3e2a", "#6c4a34"], mix2=0.85,
        heart="#a0643c", sap="#d0b088", planksrc="larch", debsrc="larch", tt="larch", sapw=0.08, twig="#5a3a28"),
    "westernwhitepine": dict(  # grey-brown, scaly, divided into small rectangular plates
        src=[("walnut", 0.9), ("larch", 0.6)], macro=dict(kind="blocks", n=8, rows=6, width=0.8, depth=0.42, crack=0.75),
        pal=["#26201c", "#463d36", "#62574c", "#7c7062", "#968a7a"],
        heart="#c8a272", sap="#d8c09c", planksrc="pine", debsrc="pine", tt="pine", twig="#544a40"),
}


# ---- pass 2 (independent review, docs/vegetation/reviews/style-pass2-review.md): species stay apart.
# Bark: a mean colour per species ("mean", spread so that confusable species are at least about 25 apart in RGB, inside
# each species' colour family), a roughness ("std"), vanilla's highlight flecks ("hl") on the barks that read blurred,
# and broken plate lines ("gaps") where plates repeated as closed loops. Log ends and planks: a heartwood colour per
# species from its real wood, varied in hue and value like vanilla's ends. Debarked colours are frozen (DEB_FROZEN).
_P2 = {
    "douglasfir": dict(  # dark red-brown, deep wide-spaced furrows between corky ridges
        macro=dict(kind="furrows", n=6, stretch=(1.0, 0.15), width=1.8, depth=0.7, gaps=0.4), chroma=0.4, mean="#46301f", std=30,
        hl=0.06, heart="#b8683a", plank="#b07048", ttc=1.15),
    "grandfir": dict(  # pale ashy grey, smooth, fine vertical cracks (vanilla maple strokes at low contrast)
        src=[("maple", 1.0), ("aged", 0.2)], dk=0.8, patches=[],
        macro=dict(kind="furrows", n=7, stretch=(1.0, 0.2), width=0.5, depth=0.35),
        pal=["#3a3630", "#5e5850", "#7e776c", "#989084", "#b0a89c"], mean="#998f81", std=20,
        heart="#c8ac80", ttc=0.9),
    "noblefir": dict(  # purple-grey plates (vanilla acacia plates recoloured silver-purple), reddish where they flake
        src=[("acacia", 1.0), ("walnut", 0.4)],
        macro=dict(kind="plates", n=6, stretch=(1.0, 0.45), width=1.2, depth=0.35, gaps=0.3),
        pal=["#38343a", "#585258", "#787278", "#928c92", "#aca6ac"],
        pal2=["#3a2a26", "#5a443e", "#6e564e", "#7e665c", "#90766c"], mix2=0.4, chroma=0.15, mean="#767173", std=26,
        heart="#b88e70", plank="#c8b090", ttc=1.0),
    "sitkaspruce": dict(  # dark purple-brown, small round scaly flakes (vanilla larch flecks)
        src=[("larch", 1.0), ("ebony", 0.3)], macro=dict(kind="scales", n=30, stretch=(1.0, 0.9), width=0.6, depth=0.35),
        chroma=0.15, mean="#5c5356", std=26, heart="#d0b090", ttc=1.0),
    "westernhemlock": dict(  # warm cinnamon-brown, deep long furrows, ridges lighter than Douglas-fir's
        src=[("oak", 1.0)], macro=dict(kind="furrows", n=8, stretch=(1.0, 0.15), width=1.3, depth=0.6, gaps=0.2),
        pal=["#2a1810", "#4e3022", "#6a4430", "#825840", "#9a6c52"], mix2=0.3, chroma=0.35, mean="#6c5038", std=23, hl=0.03,
        heart="#b0845c", ttc=1.1),
    "lodgepolepine": dict(  # thin orange-brown scaly flakes, not furrowed (vanilla pine, desaturated)
        src=[("pine", 1.0), ("larch", 0.4)], patches=[],
        macro=dict(kind="scales", n=34, stretch=(1.0, 0.85), width=0.6, depth=0.32),
        pal=["#3a2a1e", "#5e4634", "#7e6248", "#98795c", "#ae9072"], chroma=0.4, mean="#8a6a4a", std=26,
        heart="#d0a85c", ttc=1.05),
    "portorfordcedar": dict(  # silver grey-brown fibrous strips with red furrows (vanilla redwood strips, lightened)
        src=[("redwood", 0.8), ("baldcypress", 0.7)],
        macro=dict(kind="strips", n=7, width=1.0, depth=0.45, wander=2.5, seg=4, strand=0.8, lift=0.14),
        # (r1 batch 5, game b3c: the snag's pale silver bands read as birch: a warmer, darker, flatter red-brown silver)
        # (batch 6, game b4b: still pale pinkish grey in sun, the trunk read birch-like from afar: darker and redder again)
        pal=["#3a2a22", "#5a4234", "#765a48", "#8c705a", "#a0846c"],
        pal2=["#3a1a12", "#6a3020", "#8a4630", "#9a5a42", "#aa6c54"], mix2=0.9, mean="#785e4c", std=20,
        heart="#d0b070", plank="#c8a870", ttc=0.9, planksrc="birch"),
    "oregonash": dict(  # olive grey with a diamond lattice of furrows (vanilla walnut recoloured)
        src=[("walnut", 1.0)], macro=dict(kind="furrows", n=18, stretch=(1.0, 0.5), width=0.9, depth=0.5),
        pal=["#2e2c22", "#4e4c3a", "#6c6a52", "#86846a", "#a09e84"], chroma=0.3, mean="#6a6754", std=26,
        heart="#a88c60", ttc=1.0),
    "willow": dict(  # fibrous grey-brown with long vertical ridges (vanilla baldcypress strips, greyed)
        src=[("baldcypress", 1.0), ("aged", 0.5)],
        macro=dict(kind="strips", n=8, width=0.9, depth=0.5, wander=2.0, seg=2, strand=0.6, lift=0.12),
        mean="#625048", std=24, heart="#b88a72", ttc=1.0),
    "tanoak": dict(  # pale grey-tan with dark tight fissures (vanilla oak, low saturation, lighter)
        src=[("oak", 1.0), ("maple", 0.3)], dk=0.8,
        macro=dict(kind="furrows", n=16, stretch=(1.0, 0.3), width=0.55, depth=0.6, mottle=0.3),
        mean="#7b7a6c", std=24, heart="#b88264", ttc=1.05),
    "engelmannspruce": dict(  # thin grey-purple loose scales, a little russet
        patches=[dict(cover=0.2, cells=(5, 5), pal=["#5a3022", "#7a4630", "#925a40"], alpha=0.3, ridges=True)],
        pal=["#2e2628", "#4e4246", "#6c5e62", "#86787c", "#a09498"], chroma=0.3, mean="#6a5a5c", std=24,
        heart="#dcc898", plank="#d0c4a0", ttc=0.9),
    "westernwhitepine": dict(  # dark blocky grey-black plates (vanilla acacia plates)
        src=[("acacia", 1.0), ("walnut", 0.5)],
        macro=dict(kind="blocks", n=7, rows=5, width=0.9, depth=0.5, crack=0.75),
        pal=["#1e1e1e", "#363636", "#4e4e4c", "#686864", "#82827e"], chroma=0.2, mean="#363838", std=31, hl=0.05,
        heart="#d0b888", ttc=1.0),
    "chinquapin": dict(chroma=0.35, mean="#5c3a2c", std=28, hl=0.06, heart="#a87448", ttc=1.15),
    "myrtle": dict(  # thin, scaly, reddish-brown, shedding in small flakes (no brick layout)
        src=[("kapok", 0.8), ("maple", 0.6)],
        macro=dict(kind="scales", n=14, stretch=(1.0, 0.6), width=0.5, depth=0.28, gaps=0.35, lift=0.15),
        patches=[dict(cover=0.2, cells=(6, 5), pal=["#5a3422", "#7a4a32", "#8e5c40"], alpha=0.4, soft=0.05, ridges=True)],
        chroma=0.35, mean="#7a6454", std=24, heart="#a89058", ttc=1.0),
    "redcedar": dict(mean="#7a5a4a", std=28, hl=0.06, heart="#8e5a40", ttc=1.1),
    "incensecedar": dict(
        patches=[dict(cover=0.22, cells=(6, 3), pal=["#5a4a42", "#7a6a5e", "#968a80"], alpha=0.5, ridges=True)],
        mean="#86523a", std=28, hl=0.06, heart="#a86a48", ttc=1.05, planksrc="larch"),
    "pacificyew": dict(
        patches=[dict(cover=0.16, cells=(8, 6), pal=["#6a3a30", "#80483a", "#94584a"], alpha=0.5, soft=0.05, shadow=0.2)],
        chroma=0.3, mean="#663436", std=26, hl=0.06, heart="#b04e2a", plank="#a8563a", ttc=1.15),
    "sugarpine": dict(macro=dict(kind="plates", n=8, stretch=(1.0, 0.28), width=1.1, depth=0.25, lift=0.15, gaps=0.5),
                      chroma=0.15, mean="#564a4a", std=29, heart="#b89060", ttc=1.0),
    "westernlarch": dict(macro=dict(kind="plates", n=7, stretch=(1.0, 0.35), width=1.0, depth=0.38, lift=0.15, gaps=0.35),
                         mix2=0.6, chroma=0.4, mean="#6a3020", std=28, heart="#9a5a3a", ttc=1.15),
    "ponderosapine": dict(macro=dict(kind="plates", n=6, stretch=(1.0, 0.32), width=1.8, depth=0.35, lift=0.14, gamma=0.7,
                                     gaps=0.3), mean="#6b4429", heart="#b07440", ttc=1.1),
    "madrone": dict(
        patches=[dict(cover=0.14, cells=(8, 6), oct=3, pal=["#7a7246", "#928a56", "#a8a068"], alpha=0.6, soft=0.05, shadow=0.25),
                 dict(cover=0.1, cells=(8, 6), oct=3, seed=7, pal=["#3a2018", "#5a3024", "#6e3c2e"], alpha=0.6, soft=0.05,
                      shadow=0.2)], mean="#6d3c27", heart="#ac644a", ttc=1.05),
    "shorepine": dict(  # final check: read golden in game; dark grey-brown thin scaly plates (Pinus contorta var. contorta)
        pal=["#1e1a16", "#36302a", "#4e463c", "#665c50", "#7e7466"],
        pal2=["#261c16", "#40302a", "#56423a", "#665044", "#786054"], mix2=0.35,
        chroma=0.25, mean="#382f28", std=24, heart="#a0703e", ttc=1.15),
    "blackoak": dict(mean="#30231c", std=27, heart="#8c5638", ttc=1.2),
    "whiteoak": dict(src=[("oak", 1.0), ("larch", 0.6)], chroma=0.6, mean="#5e5c5a", std=30, heart="#8e6c46", ttc=1.15),
    # log ends and planks only
    "redwood": dict(heart="#b45a34", ttc=1.1),
    "westernjuniper": dict(heart="#a85a50", ttc=1.15),
    "bigleafmaple": dict(heart="#bc9464", ttc=1.0),
    "cottonwood": dict(heart="#a49880", ttc=1.0),
    "redalder": dict(heart="#c48462", ttc=1.0),
    "aspen": dict(heart="#d8bc84", plank="#ccbc94", ttc=0.85),
    "vinemaple": dict(heart="#b8a470", ttc=0.95),
    "mountainhemlock": dict(heart="#a07656", ttc=1.1),
    "subalpinefir": dict(heart="#d6c290", ttc=0.85),
}
for _k, _v in _P2.items():
    if "macro" in _v and "macro" in SPECIES[_k]:
        _v = dict(_v, macro=dict(SPECIES[_k]["macro"], **_v["macro"]))
    SPECIES[_k].update(_v)

# ---- pass 3 (look-alike pairs seen in game): Sitka vs Engelmann spruce, western vs mountain hemlock, grand vs noble
# fir, sugar pine vs subalpine fir, Sitka spruce vs white oak. Pattern first (scale, plate and furrow size), then value;
# each stays in its colour family.
_P3 = {
    "sitkaspruce": dict(  # dark purplish-grey, larger thin rounded scales with lit rims
        macro=dict(kind="scales", n=14, stretch=(1.0, 0.8), width=0.8, depth=0.55, lift=0.22), mean="#433b40", std=28),
    "engelmannspruce": dict(  # lighter grey-russet, very fine loose scales, smooth at a distance
        macro=dict(kind="scales", n=40, stretch=(1.0, 0.9), width=0.5, depth=0.25), mean="#6c5856", std=20),
    "mountainhemlock": dict(  # very dark, deep square cracks into small blocks
        macro=dict(kind="blocks", n=5, rows=6, width=1.0, depth=0.65, crack=0.9), mean="#3a3034", std=26),
    "noblefir": dict(  # darker purple-grey, rectangular plates with reddish cracks (grand fir stays pale and smooth)
        macro=dict(kind="blocks", n=5, rows=4, width=1.0, depth=0.5, crack=0.75), mix2=0.5, mean="#58515a", std=30),
    "sugarpine": dict(  # dark reddish-brown long plates between deep furrows
        macro=dict(kind="plates", n=7, stretch=(1.0, 0.2), width=1.6, depth=0.45, lift=0.15, gaps=0.45), chroma=0.2,
        mean="#4c3634", std=32),
    "subalpinefir": dict(mean="#625e58", std=18),  # smooth light grey with resin blisters
    "whiteoak": dict(mean="#73706c", std=30),  # light ashy grey
}
for _k, _v in _P3.items():
    if "macro" in _v and "macro" in SPECIES[_k]:
        _v = dict(_v, macro=dict(SPECIES[_k]["macro"], **_v["macro"]))
    SPECIES[_k].update(_v)


# ---- California pines (graypine, giantsequoia): added after the passes above
SPECIES["graypine"] = dict(  # dark grey-brown, thick irregular ridges between deep furrows, rough and shaggy
    src=[("oak", 0.9), ("aged", 0.6)],
    macro=dict(kind="furrows", n=7, stretch=(1.0, 0.3), width=1.0, depth=0.5, mottle=0.45),
    pal=["#1e1a18", "#3a322d", "#554a41", "#6e6256", "#887a6c"],
    pal2=["#2a1c16", "#4e362a", "#654a3a", "#78594a", "#8a6a5a"], mix2=0.25,
    heart="#c29c6e", sap="#d8c294", planksrc="pine", debsrc="pine", tt="pine", sapw=0.2, twig="#5a4a3c")
SPECIES["giantsequoia"] = dict(  # very thick, spongy fibrous, rounded ridges in cinnamon red, redder and softer than coast redwood
    src=[("redwood", 1.0), ("baldcypress", 0.5)],
    macro=dict(kind="strips", n=5, width=1.4, depth=0.42, wander=2.0, seg=2, strand=1.0, lift=0.2),
    pal=["#34140a", "#68301c", "#904a2a", "#ac643c", "#c27e52"],
    heart="#a85238", sap="#dcc29c", planksrc="larch", plankc=1.0, debsrc="redwood", tt="redwood", sapw=0.1, twig="#6e3a26",
    logSections=True)


# ---- California invasives and desert (own block, so other species' edits do not collide)
SPECIES["eucalyptus"] = dict(  # blue gum: smooth bark shed in long strips: cream, grey-white and tan patches, loose brown ribbons
    src=[("birch", 0.7), ("maple", 0.8)], macro=dict(kind="smooth", mottle=0.7, lift=0.1), edge=0.9, dk=0.7,
    pal=["#7a6a52", "#a29274", "#bfb094", "#d4c8b0", "#e2d9c4"],
    patches=[dict(cover=0.32, cells=(7, 2), oct=3, seed=3, pal=["#8e9488", "#b4b8aa", "#cfd2c4"], alpha=0.8, soft=0.025),
             dict(cover=0.27, cells=(9, 2), oct=3, seed=8, pal=["#5a4430", "#7a5c40", "#92724e"], alpha=0.85, soft=0.02,
                  shadow=0.35)],
    mean="#a69a82", std=26, heart="#c8a876", sap="#dac8a0", planksrc="oak", debsrc="birch", tt="birch", twig="#7a6850")


# ---- California oaks (own block, after the passes)
SPECIES["blueoak"] = dict(  # (photo) pale bluish-grey, thin, shallowly checkered and scaly; smooth on young limbs
    src=[("oak", 0.9), ("birch", 0.4)], macro=dict(kind="blocks", n=7, rows=5, width=0.9, depth=0.35, crack=0.6, mottle=0.4),
    pal=["#4a4a46", "#6c6c68", "#898884", "#a3a29c", "#bab9b2"], chroma=0.35, mean="#8a8986", std=24,
    heart="#a88256", sap="#d0bc92", planksrc="oak", debsrc="oak", tt="oak", twig="#6e6a62", ttc=1.05)
SPECIES["valleyoak"] = dict(  # (photo) thick grey to grey-brown, deeply checkered into square "alligator" blocks between dark furrows
    src=[("oak", 1.0), ("walnut", 0.5)], macro=dict(kind="blocks", n=5, rows=4, width=1.0, depth=0.6, crack=0.8),
    pal=["#26211c", "#464039", "#675f55", "#857c70", "#a0978a"], chroma=0.45, mean="#625b52", std=30,
    heart="#a67c50", sap="#cdb68a", planksrc="oak", debsrc="oak", tt="oak", twig="#554c42", ttc=1.15)
SPECIES["liveoak"] = dict(  # (photo) dark grey-brown, smooth on young trunks, furrowed with narrow scaly ridges when old
    src=[("walnut", 0.8), ("oak", 0.6)], macro=dict(kind="furrows", n=15, stretch=(1.0, 0.3), width=0.7, depth=0.35, mottle=0.4),
    pal=["#1f1c19", "#3a3631", "#554f48", "#716a61", "#8c857a"], chroma=0.3, mean="#4a453f", std=26,
    heart="#9a6a42", sap="#c4a67a", planksrc="oak", debsrc="oak", tt="oak", twig="#443d35", ttc=1.15)


SPECIES["joshuatree"] = dict(  # Joshua tree: the trunk shaggy with dead leaves hanging down in shingles; fibrous, pale stem
    # graphics r3 (coordinator, run e): the old trunk is dark grey-brown, corky and furrowed into small checkered plates, not
    # pale clean grey-tan; the shaggy dead leaves are a separate skirt block under each rosette (DeadWood.BuildJoshuaTree)
    src=[("larch", 0.8), ("baldcypress", 0.6)], macro=dict(kind="plates", n=12, stretch=(1.0, 0.5), width=0.85, depth=0.5, lift=0.15, gaps=0.45),
    pal=["#262019", "#433a30", "#615548", "#7d7062", "#978a7a"], chroma=0.35,
    patches=[dict(cover=0.18, cells=(5, 3), oct=3, pal=["#5e5c56", "#78756c", "#8e8a80"], alpha=0.4, soft=0.04)],
    mean="#5e5346", std=28, heart="#d0b888", sap="#e2d2aa", planksrc="birch", debsrc="birch", tt="birch", twig="#6a5a44")


# ---- Washington and California P2 trees (cloned from their parent species and re-coloured; after every pass above)
def _clone(parent, **kw):
    import copy
    d = copy.deepcopy(SPECIES[parent])
    d.update(kw)
    return d


SPECIES["pacificsilverfir"] = _clone(  # smooth pale grey with resin blisters when young, scaly grey and reddish only when old
    "grandfir", macro=dict(kind="furrows", n=9, stretch=(1.0, 0.25), width=0.7, depth=0.3, mottle=0.5),
    pal=["#3a3430", "#5c544c", "#7c746a", "#989084", "#b2aa9e"], mean="#7c766c", std=22,
    heart="#cfae88", sap="#e0cba6", ttc=0.95)
SPECIES["alaskacedar"] = _clone(  # thin, grey-brown, fibrous and stringy, shreds in long vertical strips; wood bright yellow
    "redcedar", pal=["#2c2824", "#4a423c", "#6a5e54", "#867a6e", "#a09488"],
    patches=[dict(cover=0.25, cells=(2, 3), stretch=(2, 1), pal=["#74706a", "#8e8a82", "#a8a49a"], alpha=0.5, ridges=True)],
    mean="#665a50", heart="#d8b44c", plank="#d0b674", sap="#ecdca4", ttc=1.0)
SPECIES["subalpinelarch"] = _clone(  # thin, grey-brown, scaly and furrowed; much smaller plates than western larch
    "westernlarch", macro=dict(kind="plates", n=9, stretch=(1.0, 0.4), width=0.9, depth=0.32, lift=0.15, gaps=0.4),
    pal=["#2a221e", "#483c34", "#665648", "#826e5e", "#9c8878"], mix2=0.0, chroma=0.3, mean="#564a40", std=24,
    heart="#b07c54", ttc=1.1)
SPECIES["jeffreypine"] = _clone(  # dark purple-brown to cinnamon, narrower plates between deeper furrows than ponderosa
    "ponderosapine", macro=dict(kind="plates", n=7, stretch=(1.0, 0.3), width=1.3, depth=0.42, lift=0.12, gamma=0.7, gaps=0.3),
    mean="#523428", heart="#b88454", ttc=1.15)
SPECIES["whitefir"] = _clone(  # smooth ashy grey with blisters; thick, corky and furrowed in old trees
    "grandfir", macro=dict(kind="furrows", n=10, stretch=(1.0, 0.22), width=0.8, depth=0.4, mottle=0.5),
    pal=["#3c3834", "#605a54", "#827c74", "#a0998f", "#bab3a8"], mean="#8a847a", std=24, heart="#d0b890", sap="#e2d2b0")
SPECIES["redfir"] = _clone(  # deep red-brown, thick, deeply furrowed into broad ridges
    "noblefir", macro=dict(kind="furrows", n=6, stretch=(1.0, 0.18), width=1.3, depth=0.55, mottle=0.3),
    pal=["#2c140e", "#4e281c", "#6e4030", "#8a5842", "#a47258"], pal2=["#2c140e", "#4e281c", "#6e4030", "#8a5842", "#a47258"],
    chroma=0.4, mean="#623a2c", std=28, heart="#bc7e5c", sap="#dcc2a0", ttc=1.1)
SPECIES["pinyon"] = _clone(  # grey-brown, rough, irregularly furrowed into short scaly ridges
    "graypine", macro=dict(kind="furrows", n=8, stretch=(1.0, 0.35), width=1.0, depth=0.42, mottle=0.5),
    pal=["#2a241e", "#463e34", "#665a4c", "#84766a", "#a09386"], mean="#6a5e50", std=26,
    heart="#d4b484", sap="#e4d0a8", ttc=1.05)
SPECIES["sycamore"] = _clone(  # smooth, mottled white, cream and grey where the bark flakes, tan-brown and rough low on the trunk
    "eucalyptus", pal=["#6a645a", "#8e8878", "#aaa492", "#c6c0ae", "#dcd6c4"],
    patches=[dict(cover=0.34, cells=(7, 2), oct=3, seed=3, pal=["#9a9e90", "#bcc0b0", "#d8dacc"], alpha=0.8, soft=0.025),
             dict(cover=0.26, cells=(8, 3), oct=3, seed=8, pal=["#6a5a48", "#86725a", "#9e8a6e"], alpha=0.8, soft=0.02,
                  shadow=0.3)],
    mean="#a29c8a", std=28, heart="#c8a476", sap="#e0d0a8", twig="#7a6c58")

# ---- graphics push r1 (docs/reviews/graphics/conifers-fir-r1.md): the three pale true firs were one near-white grey
# (means 116-141, paler than every vanilla bark but birch). Each now sits in vanilla's value band with its own trait:
# grand fir warm grey-brown with fine cracks and reddish inner bark in them, white fir a darker cool ash-grey with deep
# corky furrows, Pacific silver fir the palest, cool silver-grey and smooth with chalky lichen blotches. Western larch's
# cinnamon plates a touch less saturated (it was the hottest bark of the family).
SPECIES["grandfir"].update(
    pal=["#2e2824", "#4a423a", "#685e52", "#82776a", "#9c9284"],
    pal2=["#3a241c", "#5a3a2c", "#74503e", "#86624e", "#98745e"], mix2=0.55, mean="#776c60", std=22)
SPECIES["whitefir"].update(
    macro=dict(SPECIES["whitefir"]["macro"], n=8, width=1.1, depth=0.55),
    pal=["#2a2828", "#46423f", "#625e5a", "#7e7a74", "#98948e"], mean="#6a6662", std=26, chroma=0.3)
SPECIES["pacificsilverfir"].update(
    macro=dict(SPECIES["pacificsilverfir"]["macro"], depth=0.22),
    pal=["#3e3e3c", "#5e5e5a", "#7e7e78", "#9a9a94", "#b4b4ae"], mean="#807c74", std=26, chroma=0.35,
    patches=[dict(cover=0.16, cells=(5, 4), oct=3, seed=4, pal=["#9c9e98", "#b4b6ae", "#c8cac2"], alpha=0.55, soft=0.03)])
SPECIES["westernlarch"].update(mean="#66382a")
# the flattest, blurriest barks by stylecheck (std and loc far under vanilla's median 36 / 21): subalpine fir keeps its
# smooth grey but gets vanilla's highlight flecks, more spread and its resin blisters (short dark dashes); Douglas-fir's
# corky ridges get brighter flecks; mountain hemlock lifted out of near-black (p98 106) to a dark purplish brown.
SPECIES["subalpinefir"].update(mean="#655d55", std=27, hl=0.07, chroma=0.7, lent=7, lentlen=(2, 4), lentdk=0.6)
SPECIES["douglasfir"].update(std=34, hl=0.1)
SPECIES["mountainhemlock"].update(mean="#483d3e", std=29, hl=0.06)
# the pale fir and spruce planks: board gaps as dark as vanilla's (their darkest 2 % sat at 90-100, vanilla's median 50),
# a little less pale; red fir's boards a light reddish brown of their own instead of noble fir's
for _sid, _pk in (("whitefir", "#b49c76"), ("noblefir", "#ae9878"), ("redfir", "#b48e6c"), ("engelmannspruce", "#b4a684"),
                  ("pacificsilverfir", None), ("grandfir", None), ("subalpinefir", None), ("sitkaspruce", None)):
    SPECIES[_sid].update(seamk=0.56, **({"plank": _pk} if _pk else {}))
# batch 3 (in game, the wood wall): four barks read lavender beside vanilla's browns and neutral greys (blue at or above
# green: noble fir hue 287, Sitka 322, mountain hemlock 355, Engelmann 5). Same value (luma), the hue moved to a warm grey
# or grey-brown like vanilla's: noble fir warm grey (its reddish flakes kept), Sitka a dark grey-brown, mountain hemlock
# a dark reddish brown, Engelmann a light russet grey.
SPECIES["noblefir"].update(mean="#5a534c", pal=["#3a3530", "#5a544d", "#7a736b", "#948d84", "#aea79e"])
SPECIES["sitkaspruce"].update(mean="#443d37")
SPECIES["mountainhemlock"].update(mean="#4b3d36")
SPECIES["engelmannspruce"].update(mean="#6a5a50", pal=["#2e2824", "#4e443e", "#6c605a", "#867a72", "#a0948a"])


# ---- California fan palm (own block): a monocot stem, not wood. Grey-brown, fibrous in fine vertical strands, ringed by
# the scars of old leaf bases (fanpalm.py lays the rings over this bark); the stem's end is a tan fibrous mass dotted with
# vascular bundles, not growth rings (weak rings, dark speckle); light, coarse, fibrous planks
SPECIES["fanpalm"] = dict(
    src=[("baldcypress", 0.9), ("kapok", 0.6)],
    macro=dict(kind="strips", n=10, width=0.7, depth=0.35, wander=1.2, seg=5, strand=1.1, lift=0.12),
    pal=["#2c241c", "#4a3e32", "#66584a", "#827464", "#9e9080"], chroma=0.35, mean="#6c5e4e", std=24,
    heart="#b49a70", sap="#c8b08a", planksrc="kapok", debsrc="kapok", tt="kapok", ttc=0.85, twig="#6a5c48")

# ---- Pacific dogwood: thin, smooth grey-brown bark (photo #433E36), on older stems broken into small squarish scales
# (the "alligator" checks of dogwoods), a little reddish; hard, fine, pale pinkish-tan wood
SPECIES["pacificdogwood"] = dict(
    src=[("maple", 1.0), ("walnut", 0.4)],
    macro=dict(kind="blocks", n=8, rows=7, width=0.6, depth=0.3, crack=0.55, mottle=0.35),
    pal=["#26221c", "#3e3830", "#565048", "#6e675e", "#888076"],
    patches=[dict(cover=0.14, cells=(4, 3), pal=["#4e3a30", "#644a3c", "#785a4a"], alpha=0.35),
             dict(cover=0.06, cells=(5, 5), seed=6, pal=["#8a8a80", "#a4a498", "#b8b8ac"], alpha=0.6, soft=0.02)],
    heart="#c09a78", sap="#d6bc98", planksrc="maple", debsrc="birch", tt="maple", twig="#4e463c")


# ---- graphics push r1, conifers-pine (own block; docs/reviews/graphics/conifers-pine-r1.md). Barks were soft (wide blurred
# furrows, loc at the bottom of vanilla's band) and look-alike (redwood, sequoia and incense-cedar one orange-red). Narrower
# furrows, vanilla's stroke detail up (dk) and highlight flecks (hl) beside the dark gaps, contrast like vanilla pine's;
# each species its own colour: Jeffrey darker and redder than ponderosa, redwood deep red-brown with grey weathering,
# sequoia bright cinnamon and soft, incense-cedar orange-cinnamon in long furrows, lodgepole and shore pine muted
# grey-brown (they read golden in game), gray pine and western white pine warm dark greys.
_CP1 = {
    "ponderosapine": dict(src=[("pine", 1.0), ("acacia", 0.5)], hl=0.07, dk=1.4, mean="#7a4a30", std=33,
                          macro=dict(kind="furrows", n=6, stretch=(1.0, 0.4), width=1.1, depth=0.55, lift=0.22, mottle=0.3)),
    # (r1 batch 2: more, smaller, shallower plates, a flatter tone and no walnut source (its dark hook repeated), so no one plate
    # repeats block after block)
    "jeffreypine": dict(src=[("pine", 1.0), ("oak", 0.4)], hl=0.06, dk=1.4, mean="#66392e", std=33,
                        macro=dict(kind="furrows", n=18, stretch=(1.0, 0.2), width=0.9, depth=0.45, lift=0.08, mottle=0.15)),
    # (batch 2) sugar pine read purple-maroon: cinnamon furrows between long, narrow, scaly grey-brown plates
    "sugarpine": dict(src=[("pine", 1.0), ("acacia", 0.5)], mean="#6c4e3c", std=27, chroma=0.25, hl=0.06, dk=1.3,
                      pal=["#2c1e18", "#523c32", "#705648", "#8c7060", "#a68c7a"],
                      macro=dict(kind="plates", n=14, stretch=(1.0, 0.18), width=0.9, depth=0.5, lift=0.12, gaps=0.4)),
    "lodgepolepine": dict(heart="#c6ab78", src=[("larch", 1.0), ("pine", 0.6)], hl=0.06, dk=1.3, std=30, mean="#7e6046",
                          macro=dict(kind="scales", n=18, stretch=(1.0, 0.7), width=0.8, depth=0.45, lift=0.22, gaps=0.3)),
    # (batch 4: game b3c read near-black with white flecks, too contrasty: a lighter grey-brown, flatter, less walnut)
    "shorepine": dict(src=[("pine", 0.8), ("walnut", 0.5)], hl=0.03, dk=1.3, std=22, mean="#5c4c40",
                      macro=dict(kind="blocks", n=8, rows=7, width=0.9, depth=0.55, crack=0.85, lip=1.2)),
    "graypine": dict(hl=0.07, dk=1.4, std=30, mean="#4a403a",
                     macro=dict(kind="furrows", n=6, stretch=(1.0, 0.25), width=1.3, depth=0.6, lift=0.25, mottle=0.3)),
    # log ends: western white pine and pinyon were washed-out cream discs, Alaska yellow-cedar canary yellow (debarked too);
    # their planks keep the colour they had (plank = the old heart)
    "alaskacedar": dict(heart="#c0a87e", sap="#d6c69c"),
    # log-end saturation at vanilla's (the ground agent's value sheets): lodgepole was canary, the red woods above vanilla
    # redwood's, yew vivid orange; planks keep their colour (plank = the old heart where none was set)
    "pinyon": dict(heart="#b88c5c", plank="#d4b484", ttc=1.1),
    "westernwhitepine": dict(heart="#c09868", plank="#d0b888", hl=0.05, dk=1.3, std=24, mean="#5c524e",
                             pal=["#221e1e", "#3e3836", "#5a524e", "#766c66", "#928880"],
                             macro=dict(kind="blocks", n=9, rows=7, width=0.8, depth=0.5, crack=0.85, lip=1.0)),
    "redwood": dict(heart="#a86440", plank="#b45a34", hl=0.06, dk=1.3, std=28, mean="#5e3426",
                    macro=dict(width=1.4, depth=0.6, strand=1.1, lift=0.2),
                    patches=[dict(cover=0.3, cells=(2, 3), stretch=(3, 1), pal=["#5a4a44", "#786860", "#94867c"], alpha=0.55,
                                  ridges=True)]),
    "giantsequoia": dict(heart="#a05a40", plank="#a85238", hl=0.05, dk=1.2, std=22, mean="#8a4a2c", macro=dict(n=5, width=1.6, depth=0.5, strand=0.9, lift=0.18)),
    "westernjuniper": dict(heart="#986048", plank="#a85a50"),
    # (batch 2) yew bark and log-end rim were magenta: reddish-purple-brown thin scales flaking to red-orange inner bark
    "pacificyew": dict(heart="#965740", pal=["#30201a", "#523830", "#6e4c42", "#8a6456", "#a47c6c"], mean="#66392f", chroma=0.25,
                       hl=0.05, macro=dict(n=12, width=0.7, depth=0.35),
                       patches=[dict(cover=0.22, cells=(8, 5), pal=["#7a3a26", "#904a30", "#a45a3c"], alpha=0.65, soft=0.04,
                                     shadow=0.3)]),
    "incensecedar": dict(src=[("baldcypress", 1.0), ("oak", 0.5)], hl=0.06, dk=1.3, std=30, mean="#7c4c36",
                         macro=dict(kind="furrows", n=10, stretch=(1.0, 0.18), width=1.1, depth=0.55, lift=0.2)),
}
for _k, _v in _CP1.items():
    if "macro" in _v and "macro" in SPECIES[_k]:
        _v = dict(_v, macro=dict(SPECIES[_k]["macro"], **_v["macro"]))
    SPECIES[_k].update(_v)


# ---- graphics push r1, broadleaf family (docs/reviews/graphics/broadleaf-r1.md): own block, after every pass above.
# valley oak: its blocks bark drew a lattice of black crosses; now small irregular grey "alligator" plates, broken edges.
# madrone: the peel was a column of small round khaki blobs; now fewer, larger, ragged sheets of satiny olive underbark
# with dark curled edges, on a smoother, warmer cinnamon. Oregon ash: olive camouflage with pale specks; now grey-brown
# interlacing furrows with a few moss tufts on the ridges (the west-side trees are mossy).
SPECIES["valleyoak"].update(
    macro=dict(kind="plates", n=13, stretch=(1.0, 0.75), width=1.0, depth=0.55, lift=0.18, gaps=0.2, wob=1.5),
    pal=["#24221f", "#45423c", "#68645c", "#8a867c", "#a8a49a"], mean="#67635b", hl=0.06)
SPECIES["madrone"].update(
    macro=dict(kind="smooth", mottle=0.45, lift=0.1), pal=["#4e2416", "#7a3826", "#984e30", "#ae643e", "#c27e56"],
    patches=[dict(cover=0.17, cells=(6, 3), oct=3, pal=["#6e6c38", "#8e8a48", "#aaa45c"], alpha=0.8, soft=0.015, shadow=0.55,
                  tspan=0.95),
             dict(cover=0.06, cells=(8, 3), oct=3, seed=7, pal=["#3e2016", "#5a2e20", "#6a3828"], alpha=0.75, soft=0.015,
                  shadow=0.3, tspan=0.9)])
SPECIES["oregonash"].update(
    src=[("walnut", 0.8), ("oak", 0.6)],
    macro=dict(kind="furrows", n=12, stretch=(1.0, 0.4), width=1.0, depth=0.6, lift=0.18, gaps=0.1, gamma=0.8),
    pal=["#2a2520", "#48423a", "#666056", "#827a6e", "#a0988a"],
    patches=[dict(cover=0.18, cells=(3, 4), oct=3, seed=4, pal=["#3e4a22", "#56642c", "#6e7c38"], alpha=0.7, soft=0.04,
                  ridges=True)], mean="#6a6458", std=28)
# r2 (coordinator review of r1): madrone still showed one peel motif per tile; now a smooth cinnamon-red with thin dark
# curl dashes scattered and soft olive-tan fresh patches, no shape that repeats inside the tile. Cottonwood was low-contrast
# brown streaks; now deep grey-brown furrows between flat ridges at vanilla oak's contrast. Black oak was near-black and
# flat; now dark grey checked plates. Aspen greyer with fewer marks; vine maple grey-green, not olive camouflage; sycamore
# crisper white, grey and tan flakes.
SPECIES["madrone"].update(
    macro=dict(kind="smooth", mottle=0.35, lift=0.08), pal=["#5a2818", "#7e3a24", "#9a4e2e", "#b0643c", "#c47c52"],
    patches=[dict(cover=0.14, cells=(7, 5), oct=3, pal=["#7c6c3c", "#948448", "#aa9a58"], alpha=0.55, soft=0.05, tspan=0.9)],
    lent=14, lentlen=(2, 5), lentdk=0.45)
SPECIES["cottonwood"].update(
    src=[("oak", 1.0), ("walnut", 0.5)],
    macro=dict(kind="furrows", n=9, stretch=(1.0, 0.2), width=1.2, depth=0.65, lift=0.15, gaps=0.1),
    pal=["#241e18", "#433a30", "#655a4c", "#867a68", "#a69a84"], mean="#5e5548", std=30, hl=0.03, chroma=0.35, rim="#5a3a1e")
SPECIES["blackoak"].update(
    macro=dict(kind="plates", n=16, stretch=(1.0, 0.8), width=0.9, depth=0.55, lift=0.18, gaps=0.2, wob=1.5),
    pal=["#1e1c1a", "#38342f", "#544e47", "#706961", "#8c857b"], mean="#4c4741", std=30, dk=1.0)
SPECIES["aspen"].update(pal=["#7e8274", "#a0a496", "#b6baac", "#c4c8ba", "#d2d4c6"], lent=6, lentlen=(3, 5), lentdk=0.4)
SPECIES["vinemaple"].update(
    pal=["#3a3c30", "#585c4a", "#747a64", "#8e947c", "#a8ae96"], mean="#727660",
    patches=[dict(cover=0.12, cells=(4, 2), pal=["#5a4a3c", "#74604e", "#8a7460"], alpha=0.3),
             dict(cover=0.05, cells=(5, 5), seed=4, pal=["#4a5a2c", "#5e7038", "#748646"], alpha=0.35)])
SPECIES["sycamore"].update(
    dk=0.5, patches=[dict(cover=0.34, cells=(6, 3), oct=3, seed=3, pal=["#b0b4a6", "#cdd0c2", "#e2e4d8"], alpha=0.95, soft=0.01),
                     dict(cover=0.24, cells=(7, 3), oct=3, seed=8, pal=["#5e4e3c", "#7a6650", "#927e64"], alpha=0.9, soft=0.01,
                          shadow=0.3)])
# r3: sycamore paler and more mottled (white and cream flakes over half the bark, a little grey-green), pale twigs, so the
# limbs read white against the crown as the real tree's do
SPECIES["sycamore"].update(
    mean="#b4ae9e", twig="#c4c2b4",
    patches=[dict(cover=0.5, cells=(5, 3), oct=3, seed=3, pal=["#bcc0b2", "#d6d8cc", "#eaebe2"], alpha=0.95, soft=0.01),
             dict(cover=0.2, cells=(7, 3), oct=3, seed=8, pal=["#4a3c2e", "#6e5c48", "#8e7a62"], alpha=0.9, soft=0.01, shadow=0.45),
             dict(cover=0.12, cells=(9, 4), oct=2, seed=12, pal=["#8e9a84", "#a8b29c"], alpha=0.8, soft=0.01)])
# r3: black oak read near-black beside vanilla oak in game (cool grey at oak's value, a floor of 17): lifted to walnut's value,
# warmer, a higher floor and softer furrows, so it is a dark grey-brown, not black
SPECIES["blackoak"].update(pal=["#34302b", "#4e4841", "#6a625a", "#867e74", "#a29a8e"], mean="#665f56", std=28, dk=0.7,
                          # taller, deeper plates: in game the fine plates read as granite rather than furrowed bark
                          macro=dict(kind="plates", n=11, stretch=(1.0, 0.35), width=1.1, depth=0.7, lift=0.2, gaps=0.25, wob=1.2))
# r3 (coordinator, full-res 03 shots): blue gum read grey and streaky; now smooth pale grey-white with long peeling strips of
# blue-grey and tan, each tan strip with a dark curled edge (photo eucalyptus-bark-01). Madrone read like rough pine bark;
# now a smooth orange-red with few dark marks and larger green-tan sheets where the bark has peeled
SPECIES["eucalyptus"].update(
    pal=["#5a564e", "#9e9a8e", "#bcb8ac", "#d2cec2", "#e4e0d4"], mean="#b2aea2", std=28, edge=0.6,
    patches=[dict(cover=0.30, cells=(9, 2), oct=3, seed=3, pal=["#8e98a0", "#aab2b6", "#c4cacc"], alpha=0.85, soft=0.012, shadow=0.3),
             dict(cover=0.26, cells=(11, 2), oct=3, seed=8, pal=["#7a5a3c", "#a8845c", "#c09c72"], alpha=0.9, soft=0.01, shadow=0.8)])
SPECIES["madrone"].update(
    macro=dict(kind="smooth", mottle=0.25, lift=0.06), pal=["#6a2c16", "#8e4024", "#aa5630", "#c06c3e", "#d08652"],
    mean="#a85a34", std=24, lent=4, lentlen=(2, 4), lentdk=0.3, dk=0.5,
    patches=[dict(cover=0.22, cells=(4, 3), oct=3, seed=5, pal=["#8e8a52", "#a8a062", "#c0b47a"], alpha=0.9, soft=0.012, shadow=0.45,
                  tspan=0.9),
             dict(cover=0.08, cells=(6, 4), oct=3, seed=9, pal=["#4a2214", "#5e2c1a"], alpha=0.7, soft=0.01, tspan=0.9)])
# r3: aspen bark whiter, with dark eye scars and knots and more horizontal lenticels (photo: Bark close-up, American aspen)
SPECIES["aspen"].update(
    pal=["#8a8e80", "#b2b6a8", "#c8ccbe", "#d6d8cc", "#e2e4d8"], lent=12, lentlen=(2, 5), lentdk=0.5,
    patches=[dict(cover=0.07, cells=(5, 6), oct=2, seed=3, pal=["#2a2822", "#3e3c34", "#545246"], alpha=0.95, soft=0.008),
             dict(cover=0.1, cells=(6, 4), oct=3, seed=11, pal=["#9a9c86", "#a8aa94"], alpha=0.5, soft=0.03)])


if __name__ == "__main__":
    from mods import CONTENT  # noqa: E402
    root = CONTENT / "textures" / "block" / "tree"
    ids = sys.argv[1:] or sorted(SPECIES)
    for sid in ids:
        write(root / sid, sid)
        print("wrote", sid)
