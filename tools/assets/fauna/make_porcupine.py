"""North American porcupine (Erethizon dorsatum): shapes and skins, adult and young (porcupette). Uses the badger family's rig, leg solver and
brush (make_badger_lib.py). Measures and photos: docs/reviews/graphics/porcupine-f2.md.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_porcupine.py            writes the shapes and skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_porcupine_entity.py     entities, creature items, lang
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_porcupine_sheet.py      offline sheets

The coat: shingles. Every fur plane is the same thing, a flat piece hinged at its FRONT edge on the body, its rear edge free, ragged and lifted
a little, so all hair sweeps back. Its own x runs along the hair, its own z across; r = (roll about the body's long axis, lean of the hair in the
plane, lift). Adding to the lift (rotationZ) raises the quills. One drawn face each (an entity draws it from both sides).

Model units; client size 0.75 (43 texels a block). The animal faces -x, its left side is +z, the ground is y = 0.
"""
import numpy as np

import make_badger_lib as L
from make_badger_lib import WC, mirror, part, ramp, smooth, strokes

SHAPES = WC / "shapes/entity/animal/porcupine"
TEX = WC / "textures/entity/animal/porcupine"

FANS = ("top", "side", "corner", "crest", "fan", "cheek", "skirt", "brow")


def fur(name, parent, at, length, width, roll, lean, lift, centred=False):
    return part(name, parent, at, (length, 0, width), (0, 0, -width / 2 if centred else 0), (roll, lean, lift), faces=["up"])


def parts(kit=False):
    """The adult; the young one is shorter and rounder, its coat short (scaled down by the entity)."""
    P = []
    a = P.append
    dx = -2.6 if kit else 0.0
    q = 0.75 if kit else 1.0                 # length of the hair
    # trunk: a hump of two slabs that meet at its highest point, behind the shoulder
    a(part("body", None, (5.6, 4.6, 8), (6.5, 5.0, 5.0), (-3.0, -2.6, -2.5), (0, 0, 23)))
    a(part("abdomen", "body", (8.2, 5.2, 8), (6.0 + dx, 6.0, 6.0), (-0.8, -3.0, -3.0), (0, 0, -7)))
    a(part("rump", "abdomen", (13.2 + dx, 5.0 - 0.1 * kit, 8), (3.5, 5.0, 5.42), (-1.2, -2.7, -2.71), (0, 0, -34)))
    # head: small, blunt, low
    a(part("head", "body", (2.9, 4.6, 8), (3.0, 3.0, 3.5), (-2.3, -1.7, -1.75), (0, 0, 12)))
    a(part("mouth", "head", (0.9, 3.7, 8), (1.0, 1.5, 2.5), (-0.5, -1.0, -1.25), (0, 0, 14)))
    a(part("nose", "mouth", (0.9, 3.7, 8), (1.0, 1.0, 1.5), (-0.95, -0.65, -0.75), (0, 0, 14)))
    a(part("jaw", "mouth", (0.9, 2.7, 8), (1.0, 0.5, 1.5), (-0.6, -0.35, -0.75), (0, 0, 14)))
    ear = part("L ear", "head", (3.0, 5.4, 9.75), (0.5, 1.0, 1.0), (-0.25, -0.3, -0.5), (14, 20, 8))
    P += [ear, mirror(ear)]
    # tail: thick, dragging
    a(part("tail", "rump", (14.6 + dx, 4.4, 8), (3.5 + dx * 0.3, 2.5, 3.0), (-0.6, -1.4, -1.5), (0, 0, -40)))
    tx, ty = 16.3 + dx + dx * 0.2, 2.75
    a(part("tail end", "tail", (tx, ty, 8), (3.0 + dx * 0.3, 2.0, 2.5), (-0.1, -1.05, -1.25), (0, 0, -30)))
    legs = [
        part("L front leg", "body", (4.6, 4.2, 9.7), (2.5, 3.0, 1.5), (-1.25, -2.5, -0.4), (-4, 0, 12)),
        part("L front shin", "L front leg", (5.0, 2.2, 9.95), (1.5, 2.0, 1.5), (-0.75, -1.7, -0.75), (-2, 0, -14)),
        part("L front feet", "L front shin", (4.6, 0.65, 9.95), (2.0, 0.5, 1.5), (-1.4, -0.65, -0.75), (0, 8, 0)),
        part("L front claws", "L front feet", (3.3, 0.35, 10.1), (1.0, 0, 1.5), (-1.0, 0, -0.75), (0, 8, 14), faces=["up"]),
        part("L back leg", "rump", (12.6 + dx, 4.4, 9.9), (3.5, 3.5, 1.5), (-1.9, -3.0, -0.3), (-4, 0, -10)),
        part("L back shin", "L back leg", (12.3 + dx, 2.1, 10.3), (2.0, 2.0, 1.5), (-0.8, -1.6, -0.75), (0, 0, 12)),
        part("L back feet", "L back shin", (12.8 + dx, 0.65, 10.3), (3.0, 0.5, 1.5), (-2.1, -0.65, -0.75), (0, 8, 0)),
        part("L back claws", "L back feet", (10.8 + dx, 0.35, 10.55), (1.0, 0, 1.5), (-1.0, 0, -0.75), (0, 8, 14), faces=["up"]),
    ]
    for p in legs:
        P += [p, mirror(p)]
    # ---- the coat, from the nape back; each layer's rear edge lies over the next one's front
    F = []
    # along the back in pairs that fall away from the midline like a low roof; the ragged ends of the second pair break the hump's edge
    F.append(fur("L top 1", "body", (2.6, 6.3, 8), 5.0 * q, 2.5, 12, 0, 28))
    F.append(fur("L top 2", "body", (5.0, 7.45, 8), 5.5 * q, 3.0, 12, 0, 20))
    F.append(fur("L top 3", "abdomen", (7.6 + dx * 0.2, 8.75, 8), 5.5 * q, 3.0, 12, 0, 2))
    F.append(fur("L top 4", "rump", (11.2 + dx, 8.35, 8), 5.0 * q, 3.0, 12, 0, -14))
    F.append(fur("L corner 1", "body", (3.2, 6.1, 10.1), 5.0 * q, 2.5, 58, 12, 12))
    F.append(fur("L corner 2", "body", (6.0, 7.5, 10.4), 5.5 * q, 3.0, 56, 6, 9))
    F.append(fur("L corner 3", "abdomen", (9.6 + dx * 0.8, 8.2, 10.6), 5.0 * q, 3.0, 58, -10, 6))
    F.append(fur("L side 1", "body", (3.6, 5.4, 10.8), 5.0 * q, 3.5, 84, -14, 7))
    F.append(fur("L side 2", "abdomen", (7.4, 6.8, 11.3), 5.5 * q, 4.5, 84, -20, 7))
    F.append(fur("L side 3", "rump", (11.2 + dx, 6.7, 11.1), 5.0 * q, 4.5, 82, -30, 8))
    F.append(fur("L skirt", "abdomen", (6.6, 3.6, 10.9), 7.0 + dx, 1.5, 78, -4, 3))
    F.append(fur("L cheek", "head", (2.0, 5.3, 9.8), 3.0 * q, 2.5, 84, -10, 16))
    F.append(fur("L tail side", "tail", (14.6 + dx, 5.0, 9.45), 5.5 * q, 2.5, 80, -36, 5))
    for p in F:
        P += [p, mirror(p)]
    # long dark guard hairs: small upright tufts whose hairs lean back, steeper than the coat they stand in, on the midline and beside it
    for i, (par, x, y, lift, lg) in enumerate((("body", 3.4, 6.0, 42, 3.0), ("body", 4.9, 6.7, 36, 3.5), ("body", 6.5, 7.6, 29, 4.0),
                                               ("abdomen", 8.3, 8.2, 20, 4.0), ("abdomen", 10.0, 8.2, 9, 4.0))):
        a(part(f"crest {i + 1}", par, (x + dx * 0.25 * (i > 2), y, 8 + 0.12 * (i % 2)), (lg * q, 1.5, 0), (0, 0, 0), (6 - 12 * (i % 2), 0, lift), faces=["south"]))
    for n, par, x, y, lift in (("L crest 6", "body", 4.3, 6.4, 38), ("L crest 7", "abdomen", 7.6, 7.8, 21)):
        c = part(n, par, (x, y, 9.1), (3.5 * q, 1.5, 0), (0, 0, 0), (26, 0, lift), faces=["south"])
        P += [c, mirror(c)]
    # the white-tipped quills of the forehead: two short layers and one over each eye
    a(fur("brow", "head", (1.0, 5.6, 8), 2.5 * q, 3.5, 0, 0, 56, True))
    a(fur("brow 2", "head", (1.8, 5.9, 8), 3.0 * q, 3.0, 0, 0, 42, True))
    b3 = fur("L brow 3", "head", (1.5, 5.45, 9.3), 3.0 * q, 1.5, 48, 6, 34)
    b4 = part("L brow 4", "head", (1.9, 5.2, 8.7), (3.0 * q, 1.5, 0), (0, -0.5, 0), (20, 0, 42), faces=["south"])
    P += [b3, mirror(b3), b4, mirror(b4)]
    a(fur("fan 1", "rump", (14.0 + dx, 6.0, 8), 4.0 * q, 4.0, 0, 0, -34, True))
    a(fur("fan 2", "tail", (15.4 + dx, 4.6, 8), 4.0 * q, 3.5, 0, 0, -28, True))
    return P


# ---------------------------------------------------------------- skin

DARK = [(33, 26, 22), (46, 36, 30), (61, 48, 39), (77, 61, 49), (95, 77, 61), (116, 95, 75)]
TIP = [(122, 98, 66), (152, 125, 82), (182, 152, 100), (207, 178, 122), (226, 202, 152)]                  # straw-coloured ends of the guard hairs
YELLOW = [(140, 108, 56), (178, 142, 78), (208, 172, 100), (230, 200, 132)]                               # the quills of the rump
QUILL = [(176, 158, 126), (204, 188, 156), (224, 211, 183), (238, 228, 206)]
SKIN = [(36, 27, 24), (49, 37, 32), (64, 49, 42), (82, 64, 54)]
CLAW = [(52, 44, 40), (84, 74, 66), (122, 110, 98)]


def hairs(w, h, rng, reach):
    """Rows of hair one texel wide, running along x: end (h,), the column where each hair stops, neighbours never level for more than two rows."""
    end = w - rng.integers(0, reach + 1, h)
    for k in range(1, h):
        if end[k] == end[k - 1]:
            end[k] = end[k] - 1 if end[k] > w - reach else w - int(rng.integers(0, max(1, reach)))
    return end


def quills(free, much, rng, phase):
    """Quills as lines one texel wide and 4 to 6 long, back along every other row, so that dark hair always parts them: 0 nothing, 1 the dark
    root, 2 the shaft, 3 the paler middle, 4 the end. free (h, w): where one may lie, much (h, w): how many (0..1)."""
    h, w = free.shape
    out = np.zeros((h, w), int)
    for j in range(phase % 2, h, 2):
        e = w - 1 - int(rng.integers(0, 4))
        while e >= 1:
            lg = int(rng.integers(4, 7))
            a = e - lg + 1
            if free[j, max(0, a):e + 1].all() and rng.random() < much[j, max(0, a):e + 1].mean():
                out[j, max(0, a):e + 1] = 3
                if a >= 0:
                    out[j, a] = 1
                if a + 1 >= 0:
                    out[j, a + 1] = 2
                out[j, e] = 4
                e -= lg
            else:
                e -= 1 if not free[j, e] else int(rng.integers(2, 5))
    return out


def zone(x, y, kit):
    """How many quills (0..1) and how yellow (0..1) at a place of the coat: few and brown on shoulder and belly, a rosette on the lower back, the rump
    and the upper tail."""
    back = smooth(7.6, 11.6, x) * smooth(1.6, 4.2 - 1.4 * smooth(12.5, 15, x), y)
    many = 0.13 + 0.85 * back
    return many * (0.35 if kit else 1.0), back * (0.6 if kit else 1.0)


def painter(rig, kit, seed):
    H = np.linalg.inv(rig.matrices()["head"])
    rx = rig.parts["rump"]["pivot"][0]

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        x, y, dz = P[..., 0], P[..., 1], np.abs(P[..., 2] - 8)
        side, top = f in ("north", "south"), f == "up"
        base = n.replace("L ", "").replace("R ", "")
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s = strokes(w, h, rng, slant=0, length=(3, 6), horizontal=side or top or f == "down", mix=0.15)

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        def lay(free, much, yellow, tip=None, brown=0.22):
            """Brown strokes first, then the pale ones over them."""
            ph = int(rng.integers(0, 2))
            b = quills(free, np.full((h, w), brown), rng, ph + 1)
            put(b == 2, ramp(DARK, 0.50))
            put(b >= 3, ramp(DARK, 0.66))
            q = quills(free, much, rng, ph)
            put(q == 1, ramp(DARK, 0.0))
            put(q == 2, ramp(DARK, 0.85))
            if tip is None:
                put(q >= 3, ramp(TIP, 0.10 + 0.35 * yellow + 0.25 * (q == 4)))
                put((q >= 3) & (rng.random((h, 1)) < 1.1 * yellow), ramp(YELLOW, 0.20 + 0.40 * yellow + 0.35 * (q == 4)))
            else:
                put(q >= 3, tip[0])
                put(q == 4, tip[1])

        kind = base.split()[0]
        if kind in FANS:
            put(True, ramp(DARK, 0.30 + 0.12 * F[..., 0] + 0.16 * s))
            if kind == "crest":
                # single guard hairs one texel wide along the plane, black-brown, of uneven length, the shaft between them short
                rear = x[0, -1] > x[0, 0]
                put(True, ramp(DARK, 0.14 + 0.14 * s))
                out[..., 3] = 0
                long = [1.0, 0.35, 0.72] if int(rng.integers(0, 2)) else [0.72, 0.35, 1.0]
                for j in range(h):
                    lg = max(2, int(round(w * long[j % 3] - rng.random())))
                    cols = np.arange(lg) if rear else w - 1 - np.arange(lg)
                    out[j, cols, 3] = 255
                    if j % 3 != 1 and rng.random() < (0.55 if not kit else 0.7):
                        out[j, cols[-1], :3] = ramp(TIP, 0.75)
                        out[j, cols[-2], :3] = ramp(TIP, 0.1)
                return out
            ends = hairs(w, h, rng, max(2, int(w * 0.36)))
            free = np.arange(w)[None] < ends[:, None]
            many, yellow = zone(x, y, kit)
            if base.startswith("tail side"):
                many, yellow = many * smooth(rx + 6.4, rx + 4.4, x), yellow * 0.9
            if kind == "brow":
                # thin quills: every other hair stands out alone at its end, only its last texel or two white
                odd = int(rng.integers(0, 2)) if base != "brow" else 0
                out[..., 3] = 0
                for j in range(h):
                    quill = j % 2 == odd
                    lg = w - (int(rng.integers(0, 2)) if quill else int(rng.integers(2, 4)))
                    lg = max(2, lg)
                    at = np.arange(lg) if x[0, -1] > x[0, 0] else w - 1 - np.arange(lg)
                    out[j, at, 3] = 255
                    if quill and rng.random() < (0.9 if not kit else 0.5):
                        two = rng.random() < 0.6 and not kit
                        out[j, at[-3 if two and lg > 3 else -2], :3] = DARK[5]
                        if two and lg > 3:
                            out[j, at[-2], :3] = QUILL[0]
                        out[j, at[-1], :3] = QUILL[int(rng.integers(1, 4))] if not kit else TIP[3]
                return out
            elif base == "cheek":
                lay(free, np.full((h, w), 0.05), 0, brown=0.15)
            else:
                lay(free, many + (0.18 if base == "top 1" and not kit else 0), yellow)
            if kit and base.split()[0] in ("top", "corner", "side"):
                for j in range(int(rng.integers(0, 3)), h, 3):                  # the young one: single pale ends in the dark coat
                    e = int(ends[j]) - 1
                    if y[j, e] > 5.0 and rng.random() < 0.75:
                        out[j, e, :3] = ramp(TIP, 0.55 + 0.3 * rng.random())
                        out[j, max(0, e - 1), :3] = ramp(TIP, 0.05)
            out[..., 3] = np.where(free, 255, 0)
            return out
        if base in ("body", "abdomen", "rump") or base.startswith("tail"):
            put(True, ramp(DARK, 0.32 + 0.16 * s))
            if side or top:
                many, yellow = zone(x, y, kit)
                if base.startswith("tail"):
                    many, yellow = many * smooth(rx + 6.2, rx + 4.2, x), yellow * 0.9
                back = x[0, 0] > x[0, -1]                                   # the hair runs back whichever way the face's columns do
                if back:
                    out, s, many, yellow = out[:, ::-1], s[:, ::-1], many[:, ::-1], yellow[:, ::-1]
                lay(np.ones((h, w), bool), many, yellow)
                if back:
                    out = out[:, ::-1]
                    s = s[:, ::-1]
            if base == "tail end":
                put(x + 0.6 * s > rx + 5.6, ramp(DARK, 0.3 + 0.2 * s))
        if any(k in base for k in ("leg", "shin", "feet")):
            put(True, ramp(DARK, 0.48 + 0.30 * s + 0.12 * (F[..., 0] < 0.3)))
            if "leg" in base:
                put((s > 0.45) & (y > 1.6), ramp(TIP, 0.30 + 0.3 * s))
            if "feet" in base:
                put(True, ramp(SKIN, 0.35 + 0.3 * s + 0.25 * top))
        if "claws" in base:
            on = (np.arange(h) % 2 == 0)[:, None]
            put(True, ramp(CLAW, 0.3 + 0.7 * F[..., 0]))
            out[..., 3] = np.where(on, 255, 0)
        if base in ("head", "mouth", "nose", "jaw", "ear"):
            q = P @ H[:3, :3].T + H[:3, 3]
            hx, hy = q[..., 0], q[..., 1]
            put(True, ramp(SKIN, 0.45 + 0.35 * s))
            if base == "head":
                put((hx > 1.4) & (hy > 0.6), ramp(DARK, 0.55 + 0.35 * s))
                # the eye sits on the skull's corner, on both faces: black with a light in it, paler brown round it
                edge = (hx < 0.5) if side else (np.abs(q[..., 2] - 1.75) > 1.25)
                near = (hx < 1.0) if side else (np.abs(q[..., 2] - 1.75) > 0.75)
                if side or f == "west":
                    put(near & (hy > 1.0) & (hy < 3.0), ramp(SKIN, 0.95 + 0.05 * s))
                    if kit:
                        put(edge & (hy > 1.5) & (hy < 2.0), (21, 17, 16))
                    else:
                        put(edge & (hy > 1.5) & (hy < 2.5), (7, 6, 6))
                        if f == "west":
                            put(edge & (hy > 2.0) & (hy < 2.5), (104, 98, 94))
                if f == "west":
                    put((hy > 2.5) & (np.abs(q[..., 2] - 1.75) < 1.25), ramp(DARK, 0.7 + 0.3 * s))
            if base in ("mouth", "nose"):
                put(True, ramp(SKIN, 0.78 + 0.22 * s))
                if base == "nose" and f in ("west", "up"):
                    put((F[..., 1] > 0.45) if f == "west" else (F[..., 0] < 0.5), ramp(SKIN, 0.26))                                              # a soft dark pad
                if base == "mouth" and (side or f == "west"):
                    put(F[..., 1] < 0.3, ramp(SKIN, 0.22 + 0.2 * s))
            if base == "jaw":
                put(True, ramp(SKIN, 0.35 + 0.3 * s))
            if base == "ear":
                put(True, ramp(DARK, 0.55 + 0.3 * s))
        return out
    return paint


def build(kit=False):
    rig = L.Rig(parts(kit))
    at = L.Atlas(rig)
    return rig, at, at.image(painter(rig, kit, 21 if not kit else 27))


def main():
    done = []
    for kit in (False, True):
        rig, at, img = build(kit)
        name = "baby" if kit else "adult"
        from make_porcupine_anim import animations
        an = animations(rig, kit)
        done.append((name, img, rig.shape(at, f"realworldassets:entity/animal/porcupine/{name}", an)))
        c = np.concatenate(list(rig.corners().values()))
        print(name, "skin", img.size, "elements", len(rig.order), "low", c[:, 1].min().round(2), "high", c[:, 1].max().round(2), "x", c[:, 0].min().round(2), c[:, 0].max().round(2),
              "z", (c[:, 2] - 8).max().round(2))
    TEX.mkdir(parents=True, exist_ok=True)
    for name, img, sh in done:
        img.save(TEX / f"{name}.png")
        L.save(sh, SHAPES / f"{name}.json")


if __name__ == "__main__":
    main()
