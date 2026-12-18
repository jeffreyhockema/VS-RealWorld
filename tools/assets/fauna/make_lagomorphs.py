"""Makes the West Coast's rabbits and the snowshoe hare (docs/reviews/graphics/FAUNA-2026-12-14.md, lagomorphs-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_lagomorphs.py      (then tools/assets/merge_lang.py)

Vanilla's black-tailed jackrabbit (hare-jackblack) already covers the jackrabbits. Here:
    cottontail-{brush,desert,mountain}   brush rabbit (Sylvilagus bachmani), desert cottontail (S. audubonii), mountain cottontail
                                         (S. nuttallii): one entity, the species as its type
    snowshoehare-{summer,winter}         snowshoe hare (Lepus americanus): brown summer and white winter coats as variants. Vanilla has
                                         no seasonal coat (its arctic hare and fox are separate types): the swap by season needs code
                                         (lagomorphs-r1.md, "For the coordinator"); until then only the summer coat spawns.

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/lagomorph/{cottontail-<kind>,snowshoehare}-{adult,baby}.json   vanilla's hare re-proportioned
                                         (make_lagomorphs_shape.py): its animations, fresh unrotated uv at 2 texels a voxel
    textures/entity/animal/lagomorph/<code>-{adult,baby}.png   painted texel by texel from where the texel sits on the animal
                                         (rest pose): back-to-belly countershading measured across the torso boxes (so the bands
                                         run across the seams), stepped agouti grain, the species' marks
    entities/animal/{cottontail,snowshoehare}-{adult,baby}.json   vanilla's hare-adult / hare-baby: AI, behaviours, sounds; our
                                         sizes, health, vanilla drops, spawn rows (placeholder heights: Wildlife.Own sets real metres)
    itemtypes/creature/creature-{cottontail,snowshoehare}.json   creative spawner items
    patches/lagomorph-prey.json          vanilla's foxes, wolves and bears hunt them wherever they hunt hares ("hare-*")
    lang/parts/lagomorphs.json

Real sizes (1 block = 1 m), nose to tail: brush rabbit 0.32 m, desert cottontail 0.38, mountain cottontail 0.37, snowshoe hare 0.46.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from make_lagomorphs_lib import (DOMAIN, WC, VANILLA, vanilla_entity, dump, game_paths, find_behavior, tasks,  # noqa: E402
                                    write_creature_item, update_lang, save_shape)
import make_lagomorphs_shape as SH  # noqa: E402
from texlib import save  # noqa: E402

D = DOMAIN
SHAPE_DIR = WC / "shapes" / "entity" / "animal" / "lagomorph"
TEX_DIR = WC / "textures" / "entity" / "animal" / "lagomorph"
REF = f"{D}:entity/animal/lagomorph"

KINDS = ["brush", "desert", "mountain"]
COATS = ["summer", "winter"]
NAMES = {"brush": "Brush rabbit", "desert": "Desert cottontail", "mountain": "Mountain cottontail"}
# real nose-to-tail length in metres; the client size is that over the shape's length at size 1
LENGTH = {"brush": 0.32, "desert": 0.38, "mountain": 0.37, "snowshoe": 0.46}
PREDATORS = ["player", "wolf-*", "fox-*", "hyena-*", "bear-*", "coyote-*", "cougar-*", "felinae-*", "caninae-*"]


def size_of(kind):
    return round(LENGTH[kind] / SH.length_m(SH.build(kind, "adult")), 3)


# ---------------------------------------------------------------- palettes
# colours as (r, g, b); every coat: back (dorsal), side, belly, the grain strength, and the marks. Hue and pattern from the
# photos (reference/photos/graphics/lagomorphs/photos/), value and saturation pulled into vanilla's hare band (european-male1
# mean 146 141 113, arctic 186 180 172, jackblack 68 57 49).

PAL = {
    "brush": dict(  # dark, dusky grey-brown, finely grizzled; dull greyish belly; small dark tail, buff feet
        back=(84, 72, 60), side=(112, 98, 82), belly=(168, 160, 146), nape=(118, 92, 66), leg=(128, 106, 80), foot=(140, 120, 94),
        sole=(92, 78, 64), tail_top=(74, 64, 54), tail_under=(206, 202, 192), ear_back=(98, 86, 74), ear_in=(140, 118, 104),
        ear_tip=(62, 54, 46), ear_tip_len=0.18, ring=(138, 124, 104), chin=(170, 162, 148), nose=(112, 90, 84), muzzle=(132, 116, 96),
        grain=0.11, tick=0.14),
    "desert": dict(  # pale buff-grey grizzled, rusty nape and legs, white belly and puff, long ears
        back=(138, 124, 102), side=(164, 152, 128), belly=(204, 198, 184), nape=(168, 126, 90), leg=(164, 126, 92), foot=(184, 162, 130),
        sole=(140, 120, 96), tail_top=(126, 114, 96), tail_under=(222, 219, 210), ear_back=(150, 138, 118), ear_in=(184, 150, 128),
        ear_tip=(76, 66, 56), ear_tip_len=0.1, ring=(196, 186, 164), chin=(204, 198, 184), nose=(150, 116, 106), muzzle=(176, 162, 138),
        grain=0.10, tick=0.12),
    "mountain": dict(  # grey-buff, a little darker and greyer than the desert's; rusty nape and legs, white feet; black ear tips
        back=(120, 110, 94), side=(148, 138, 118), belly=(202, 198, 186), nape=(160, 118, 82), leg=(156, 116, 82), foot=(192, 186, 170),
        sole=(140, 124, 102), tail_top=(112, 102, 88), tail_under=(222, 219, 210), ear_back=(132, 122, 106), ear_in=(176, 148, 126),
        ear_tip=(44, 38, 34), ear_tip_len=0.2, ring=(186, 176, 156), chin=(206, 202, 190), nose=(146, 114, 104), muzzle=(166, 152, 130),
        grain=0.10, tick=0.13),
    "summer": dict(  # snowshoe in summer: rusty brown with dark ticking, white belly and chin, pale big feet, black ear tips
        back=(104, 74, 48), side=(132, 96, 62), belly=(186, 180, 168), nape=(120, 86, 56), leg=(128, 94, 62), foot=(176, 164, 144),
        sole=(194, 186, 170), tail_top=(110, 82, 56), tail_under=(190, 186, 176), ear_back=(116, 86, 58), ear_in=(150, 120, 96),
        ear_tip=(40, 34, 30), ear_tip_len=0.2, ring=(140, 108, 76), chin=(186, 180, 168), nose=(120, 92, 82), muzzle=(150, 120, 90),
        grain=0.10, tick=0.16),
    "winter": dict(  # snowshoe in winter: snow-white, a little warm (coordinator, runs 52200 and 65086: in game the plot light
        # shows a texture at about 0.75 of its value, so 214 read light grey; the base about 242 for 215-235 in game), black ear
        # tips, dark eyes, the feet a faint cream
        back=(232, 229, 222), side=(242, 239, 232), belly=(246, 243, 237), nape=(230, 227, 220), leg=(240, 237, 230), foot=(244, 240, 228),
        sole=(244, 240, 230), tail_top=(238, 235, 228), tail_under=(246, 243, 237), ear_back=(236, 232, 225), ear_in=(238, 226, 218),
        ear_tip=(40, 36, 34), ear_tip_len=0.18, ring=(244, 241, 234), chin=(246, 243, 237), nose=(176, 146, 140), muzzle=(240, 236, 229),
        grain=0.045, tick=0.045),
}
# the cottontail kits and leverets: the adult's colours, plainer (as vanilla's european-baby). Was 0.9 darker: in game (run
# 22095) the brush kit and the leveret read as near-black lumps
BABY_DARKEN = 1.0

# a ledge top (the up face of a box beside a narrower one on it) at 0.74 of the side's value: the game lights up faces 1.35x the
# sides, so at the side's own value a ledge reads as a pale seam (FAUNA brief, 074f80a7)
LEDGE_K = 0.74

TORSO = ("body", "abdomen", "neck", "body cap", "abdomen cap")


def _mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None] if np.ndim(t) else np.clip(t, 0, 1)
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def _step(t, par):
    """A pale field's edge as vanilla paints it (fauna defect checklist 3): solid either side, one row of alternating texels
    where the blend crosses the middle, not a soft gradient."""
    t = np.clip(t, 0, 1)
    return np.where(t < 0.36, 0.0, np.where(t > 0.64, 1.0, par.astype(float)))


def _profile(tx):
    """Top and bottom of the torso along x (rest pose), smoothed: the reference the countershading is measured against."""
    xs, ys = [], []
    for f in tx:
        if f["name"] in TORSO:
            xs.append(f["P"][..., 0].ravel())
            ys.append(f["P"][..., 1].ravel())
    xs, ys = np.concatenate(xs), np.concatenate(ys)
    bins = np.arange(np.floor(xs.min()) - 1, np.ceil(xs.max()) + 2, 0.5)
    top = np.full(len(bins), np.nan)
    bot = np.full(len(bins), np.nan)
    idx = np.clip(np.digitize(xs, bins) - 1, 0, len(bins) - 1)
    for i in range(len(bins)):
        m = idx == i
        if m.any():
            top[i], bot[i] = ys[m].max(), ys[m].min()
    ok = ~np.isnan(top)
    top = np.interp(bins, bins[ok], top[ok])
    bot = np.interp(bins, bins[ok], bot[ok])
    k = np.ones(5) / 5
    top = np.convolve(np.pad(top, 2, mode="edge"), k, "valid")
    bot = np.convolve(np.pad(bot, 2, mode="edge"), k, "valid")
    return lambda x: (np.interp(x, bins, top), np.interp(x, bins, bot))


def paint(shape, pal, kind, age, seed):
    """The skin (float RGBA) for a shape: every texel coloured from where it sits on the animal."""
    W, H = shape["textureWidth"] * SH.PPV, shape["textureHeight"] * SH.PPV
    img = np.zeros((H, W, 4))
    rng = np.random.default_rng(seed)
    tx = SH.texels(shape)
    prof = _profile(tx)
    cotton = kind in ("desert", "mountain")
    baby = age == "baby"
    # a kit's fields are a texel or two across: a dither row there is only noise (and its loc goes past vanilla's band)
    step = (lambda t, par: np.clip(t, 0, 1)) if baby else _step
    eyes = []
    lips = []
    tail_mid = float(np.mean(np.concatenate([f["P"][..., 1].ravel() for f in tx if f["name"] == "tail"])))
    # (FAUNA review 5, paint the volume) the rims: one texel darker just behind the shoulder (the foreleg's back edge) and just in
    # front of the haunch (the painted haunch's front edge), on the torso's sides
    fl = np.concatenate([f["P"].reshape(-1, 3) for f in tx if f["name"] == "L front leg"])
    hb = np.concatenate([f["P"].reshape(-1, 3) for f in tx if f["name"] == "L haunch"])
    rims = (float(fl[:, 0].max()) + 0.25, float(hb[:, 0].min()) - 0.25)   # (batch 10: the crease in front of the haunch box)
    low_y = {}
    for f in tx:
        low_y[f["name"]] = min(low_y.get(f["name"], 1e9), float(f["P"][..., 1].min()))
    for f in tx:
        P, fr, N, name, face = f["P"], f["fr"], f["N"], f["name"], f["face"]
        hh, ww = P.shape[:2]
        par = (np.arange(hh)[:, None] + f["y0"] + np.arange(ww)[None, :] + f["x0"]) % 2   # checkerboard in atlas texels
        top, bot = prof(P[..., 0])
        h = np.clip((P[..., 1] - bot) / np.maximum(top - bot, 1e-3), 0, 1)   # 0 belly .. 1 back
        up, down = N[1] > 0.6, N[1] < -0.6
        # the coat: belly below a soft line a third of the way up, side, the back darker over the top
        coat = _mix(pal["side"], pal["back"], np.clip((h - 0.55) / 0.4, 0, 1))
        # (run 27447, coordinator: pale lines along the flank bottoms.) A sitting rabbit shows no white belly from the side: on the
        # torso's side faces the lowest rows only a third of the way to the belly colour (the white stays underneath and on the chest)
        bk = 0.35 if (name in TORSO and face in ("north", "south")) else 1.0
        coat = _mix(_mix(coat, pal["belly"], bk), coat, step((h - 0.05) / 0.16, par))
        if up and name != "abdomen":
            coat = _mix(coat, pal["back"], 0.6)
        if up and name == "abdomen":
            coat = coat * LEDGE_K
        # (the rump's up face shows only as the ledge beside its cap: the side colour, so the ledge reads as one rounded flank,
        # not a dark seam; checklist 10)
        if down:
            coat = _mix(coat, pal["belly"], 0.85)
        col = coat
        if name == "neck":
            # the rusty nape patch on top and upper sides (the cottontails' and the snowshoe's), throat pale below
            # (a wash over the coat, its lower edge dithered: at full strength it read as a strap across the neck)
            nape = step((h - 0.45) / 0.3, par) * (0.6 if face in ("up", "north", "south") else 0.4)
            col = _mix(col, pal["nape"], nape)
        # (the rump's side once carried a painted haunch oval, runs 52200-44546; from batch 10 the haunch is its own box, shape
        # _haunch, painted below)
        elif "haunch" in name:
            # (run 44546: the folded hind leg read as a flat slab) the haunch shaded by paint, not by its edges. Its sides take the
            # flank's own coat and volume gradient at the same height (h from the profile), so its top and back carry on into
            # the rump with no tonal edge; on that, a soft light over its upper middle (the rounded thigh), a darker crease in its
            # front two columns and a shade along its foot. Its front face is the crease's shade, deeper toward the midline
            # (under the belly); its top a ledge as the rump's; its back face the side coat a step darker.
            # (below the rump's belly line the profile's h is ~0: there the haunch keeps the mid-flank's coat, so its lower half
            # neither greys toward the belly nor darkens into a dark panel; batch 10 renders)
            he = np.maximum(h, 0.3)
            coat = _mix(pal["side"], pal["back"], np.clip((he - 0.55) / 0.4, 0, 1))
            vol = (0.88 + 0.20 * he)[..., None]
            if face in ("north", "south"):
                x, y = fr[..., 0], fr[..., 1]
                u = (x - x.min()) / max(float(x.max() - x.min()), 1e-6)    # 0 front .. 1 back
                v = (y - y.min()) / max(float(y.max() - y.min()), 1e-6)    # 0 foot .. 1 top
                lit = 1 + 0.06 * np.exp(-((u - 0.6) / 0.35) ** 2 - ((v - 0.7) / 0.35) ** 2)
                col = coat * vol * lit[..., None]
                col[x <= x.min() + 1e-6] *= 0.86                            # the crease in front
                second = np.unique(np.round(x, 4))
                if second.size > 3:
                    col[np.abs(x - second[1]) < 1e-4] *= 0.94               # its soft edge
                col[y <= y.min() + 1e-6] *= 0.92                            # the shade along its foot
            elif face == "west":
                z = fr[..., 2]
                zz = (z - z.min()) / max(float(z.max() - z.min()), 1e-6)
                outer = zz if "L " in name else 1 - zz                      # 1 at the outside, 0 at the midline
                col = coat * vol * (0.74 + 0.10 * outer)[..., None]
            elif face == "east":
                col = coat * vol * 0.92
            elif up:
                col = np.broadcast_to(_mix(pal["side"], pal["back"], 0.4) * LEDGE_K, (hh, ww, 3)).copy()
            elif down:
                col = np.broadcast_to(np.asarray(_mix(pal["side"], pal["belly"], 0.5), float), (hh, ww, 3)).copy()
        elif name == "body":
            # chest front pale between the forelegs
            if face == "west":
                col = _mix(col, pal["belly"], np.clip((0.6 - h) / 0.4, 0, 1))
        elif name in ("head", "head cap"):
            # the head: the cheeks (the head box) and the crown cap on them (shape _wedge); the crown the head's top colour
            crown = name == "head cap"
            col = _mix(pal["side"], pal["back"], 0.75 if crown else 0.35 + 0.4 * fr[..., 1])
            if up:
                col = _mix(col, pal["back"], 0.5)
                if not crown:   # the cheeks' top beside the crown: a ledge
                    col = col * LEDGE_K
            if face in ("north", "south") and not crown:
                # pale cheek and throat low on the side of the head
                # (batch 8: at 0.8 the bottom row ran on from the whisker pad to the neck as one pale line in the side views)
                col = _mix(col, pal["chin"], step((0.35 - fr[..., 1]) / 0.3, par) * 0.45)
                eyes.append(f)
            if down:
                col = _mix(col, pal["chin"], 0.9)
        elif name == "mouth":
            col = _mix(pal["muzzle"], pal["side"], 0.3)
            if up:   # (batch 8: a pale muzzle top read as a plate from the front) the bridge the forehead's fur
                col = _mix(_mix(pal["side"], pal["back"], 0.75), pal["back"], 0.5)
            if down:
                col = np.broadcast_to(np.asarray(pal["chin"], float), (hh, ww, 3)).copy()
            # (run 18118: a square box with a pale plate on its front) the whisker pads pale on the lower half only, on the
            # sides and on the front's rim round the nose; the upper half the muzzle's colour
            if face in ("north", "south", "west"):
                col = _mix(col, pal["chin"], step((0.5 - fr[..., 1]) / 0.2 + 0.5, par) * 0.75)
        elif name in ("jaw",):
            col = np.broadcast_to(np.asarray(pal["chin"], float), (hh, ww, 3)).copy()
        elif name == "nose":
            # the nose tip: the muzzle's colour, its front face only a slightly darker greyish-pink top row (the nostril line)
            # over a pale lip row (run 2196: a 2x2 pink pad read as a pig's snout)
            col = np.broadcast_to(np.asarray(_mix(pal["muzzle"], pal["chin"], 0.3), float), (hh, ww, 3)).copy()
            if face == "west":
                top = fr[..., 1] > 0.5
                col[top] = _mix(pal["muzzle"], pal["nose"], 0.55)
                if not baby:   # the split upper lip, painted after the grain (below)
                    lips.append(f)
            elif not baby:
                # the adult's nose stands a texel out of the muzzle's front (shape _wedge): its top the muzzle's top at LEDGE_K,
                # its sides the muzzle above and the whisker pad below
                col = np.broadcast_to(np.asarray(_mix(pal["muzzle"], pal["side"], 0.3), float), (hh, ww, 3)).copy()
                if up:
                    col = np.broadcast_to(np.asarray(_mix(_mix(pal["side"], pal["back"], 0.75), pal["back"], 0.5), float) * LEDGE_K,
                                          (hh, ww, 3)).copy()
                elif down:
                    col = np.broadcast_to(np.asarray(pal["chin"], float), (hh, ww, 3)).copy()
                else:
                    col = _mix(col, pal["chin"], step((0.5 - fr[..., 1]) / 0.2 + 0.5, par) * 0.75)
        elif "ear" in name:
            back_face = face == "east"
            col = np.broadcast_to(np.asarray(pal["ear_back"], float), (hh, ww, 3)).copy()
            if face == "west":
                # the inner ear: paler and pinkish, a rim of coat round it
                rim = (fr[..., 2] < 0.2) | (fr[..., 2] > 0.8) | (fr[..., 1] > 0.92)
                col = _mix(col, pal["ear_in"], 1.0)
                col[rim] = _mix(pal["ear_back"], pal["ear_in"], 0.2)
            elif not back_face:
                col = _mix(col, pal["back"], 0.3)
            # the tip
            tip = np.clip((fr[..., 1] - (1 - pal["ear_tip_len"])) / 0.06, 0, 1)
            col = _mix(col, pal["ear_tip"], tip * (0.75 if baby else 1.0))   # a kit's tip not yet as dark
            if kind in ("summer", "winter"):  # a dark edge down the back rim of the hare's ear
                edge = (fr[..., 2] < 0.18) & (fr[..., 1] > 0.5) & back_face
                col[edge] = _mix(col[edge], pal["ear_tip"], 0.5)
        elif name == "tail":
            # by the world normal (the tail is tipped up 58 degrees, so its local faces do not say which way they look): the
            # faces that look up are the coat, the rest the cotton; the brush rabbit's and the snowshoe's small tail is dark
            # behind too and pale only below
            ny = float(N[1])
            # a kit's puff is not yet the adult's bright white (and its small atlas stays in vanilla's detail band)
            tu = _mix(pal["tail_under"], pal["side"], 0.35) if baby else np.asarray(pal["tail_under"], float)
            if cotton:
                col = _mix(tu, pal["tail_top"], float(np.clip((ny - 0.35) / 0.3, 0, 1)))
            else:
                col = _mix(tu, pal["tail_top"], float(np.clip((ny + 0.55) / 0.3, 0, 1)))
                if abs(ny) < 0.6 and not baby:  # the sides: white below the tail's middle (the flash of a fleeing rabbit shows from the side)
                    col = _mix(pal["tail_top"], pal["tail_under"], step((tail_mid - P[..., 1]) / 0.5 + 0.5, par))
        elif "leg" in name:
            # limbs hang below the torso, so the torso's back-to-belly line would make them all belly: the side colour
            # instead, a little paler on the inner and back faces
            front = "front" in name
            lc = _mix(pal["side"], pal["belly"], 0.15 if face in ("north", "south", "west", "up") else 0.4)
            # the foreleg's rust strongest low (the upper arm a solid rust box read as a patch on the flank)
            col = lc if not front else _mix(lc, pal["leg"], 0.2 + 0.55 * np.clip((0.8 - fr[..., 1]) / 0.6, 0, 1))
            if front and face == "west":
                col = _mix(col, pal["foot"], 0.25)
            if not front:  # the haunch: the coat, rusty low on the outside (cottontails)
                col = _mix(lc, pal["leg"], np.clip((0.5 - fr[..., 1]) / 0.5, 0, 1) * 0.5)
                # (run 65086: the thigh box's edge against the rump read as a flat panel outline, clearest on the winter hare):
                # where it lies over the rump's side it takes the rump's own coat, so its outline does not show
                col = np.where((h > 0.12)[..., None], coat, col)
            if up:   # an exposed limb top is a ledge
                col = _mix(lc, coat, 0.5) * LEDGE_K
        elif "feet" in name:
            col = _mix(pal["leg"], pal["foot"], (0.35 + 0.65 * (1 - fr[..., 1])) * (0.6 if baby else 1.0))   # a kit's feet less pale
            if down:
                col = np.broadcast_to(np.asarray(pal["sole"], float), (hh, ww, 3)).copy()
            if up:   # (run 27447: pale lines along the leg tops) a foot's or paw's top is a ledge: its side's middle at LEDGE_K
                col = _mix(pal["leg"], pal["foot"], (0.6 if baby else 1.0) * (0.65 if "back" in name else 0.5)) * LEDGE_K
            if "back" in name and not baby and not down:
                # (run 18118: the hind leg read as a separate grey plank) a sitting rabbit's hind foot lies under the haunch's
                # fur: above its lowest 0.6 voxel the haunch's coat (its top that coat at LEDGE_K), so the foot reads as the
                # flank running down to the ground; the foot's own colour only low and at the toes
                hc = _mix(pal["side"], pal["leg"], 0.25)
                if up:
                    col = np.asarray(hc, float) * LEDGE_K
                else:
                    col = _mix(hc, col, step((low_y[name] + 0.6 - P[..., 1]) / 0.4 + 0.5, par))
            if "back" in name and kind in ("summer", "winter") and not down and not baby:
                # the snowshoe's great furred hind foot: a pale strip along its underside edge, so it reads from the side when
                # it sits (coordinator, run 22095)
                low = np.clip((low_y[name] + 0.9 - P[..., 1]) / 0.5, 0, 1)
                col = _mix(col, pal["sole"], step(low, par))
        else:
            col = coat
        col = np.broadcast_to(np.asarray(col, float), (hh, ww, 3)).copy()
        if name in TORSO and not up:
            # (FAUNA review 5: paint the volume, don't let box edges do the shading) the trunk +8 % at the back line to -12 % at
            # the belly line, over the whole torso (h from the profile)
            col *= (0.88 + 0.20 * h)[..., None]
            if not baby and name in ("body", "abdomen") and face in ("north", "south"):
                rim = ((np.abs(P[..., 0] - rims[0]) < 0.25) | (np.abs(P[..., 0] - rims[1]) < 0.25)) & (h > 0.2) & (h < 0.8)
                col[rim] *= 0.86
        if name == "mouth" and not baby and not down:
            # the muzzle rounded with paint (run 47411: a box stepping out of the cheek like a snout): its front column on the
            # sides and its outer columns on top a step darker, so its edges turn away instead of standing square
            if face in ("north", "south"):
                col[fr[..., 0] <= fr[..., 0].min() + 1e-6] *= 0.9          # the front column (low x)
            elif up:
                z = fr[..., 2]
                col[(z <= z.min() + 1e-6) | (z >= z.max() - 1e-6)] *= 0.92  # the outer columns (z edges)
        if kind == "winter" and down:   # the white coat's underside a step greyer (as the arctic hare's): it lies in shade
            col *= 0.7
        # grain: stepped light/dark texels in short vertical strands (vanilla's hand-painted fur), plus agouti ticks: dark
        # guard-hair tips and light bands, a texel each, sparse; less on the face, feet and ears
        # (defect checklist 4, flat fur: vanilla's hare has nearly every texel a step off its neighbours and the darks in small
        # clusters, not lone ticks on a smooth field: finer strand levels, 2-texel blobs, softer ticks)
        g = rng.random((hh + 1, ww))
        g = 0.6 * g[1:] + 0.4 * g[:-1]
        g = np.round((g - 0.5) * 6) / 6
        blob = rng.random(((hh + 1) // 2 + 1, (ww + 1) // 2 + 1)).repeat(2, 0).repeat(2, 1)
        oy, ox = rng.integers(0, 2, 2)
        blob = np.round((blob[oy:oy + hh, ox:ox + ww] - 0.5) * 3) / 3
        soft = name in ("nose", "jaw", "mouth") or "ear" in name
        amp = pal["grain"] * (0.6 if soft else 1.0) * (0.55 if baby else 1.0)   # (a kit's coat is plainer: vanilla's leveret is flat)
        col = col * (1 + 2 * amp * g[..., None] + (0 if soft else 1.2 * amp) * blob[..., None])
        t = rng.random((hh, ww))
        tk = pal["tick"] * (0.5 if name in ("nose", "jaw", "mouth", "tail") or "ear" in name else 1.0) * (0.5 if down else 1.0) * (0.45 if baby else 1.0)
        col[t < tk * 0.55] *= 0.88
        col[t > 1 - tk * 0.45] = col[t > 1 - tk * 0.45] * 0.9 + 255 * 0.1 * np.array([0.98, 0.95, 0.88])
        if baby:
            col = col * BABY_DARKEN
        img[f["y0"]:f["y0"] + hh, f["x0"]:f["x0"] + ww, :3] = col
        img[f["y0"]:f["y0"] + hh, f["x0"]:f["x0"] + ww, 3] = 255
    # the eyes: on each side of the head, 1 texel wide and 2 high, dark brown with a catch-light texel; the cottontails and the
    # brush rabbit a pale ring round it (the snowshoe's too, fainter); placed at the texel nearest the eye's spot
    for f in eyes:
        fr = f["fr"]
        # head box: x from front (0) to back (1); the eye a third of the way back, two thirds up
        d = (fr[..., 0] - 0.36) ** 2 + (fr[..., 1] - (0.75 if baby else 0.8)) ** 2   # (high on the cheeks, under the crown)
        j, i = np.unravel_index(np.argmin(d), d.shape)
        y, x = f["y0"] + j, f["x0"] + i
        ring = np.asarray(pal["ring"], float) * (BABY_DARKEN if baby else 1)
        if not baby:
            for dy, dx in ((-1, 0), (2, 0), (0, -1), (1, -1), (0, 1), (1, 1)):
                yy, xx = y + dy, x + dx
                if f["y0"] <= yy < f["y0"] + f["h"] and f["x0"] <= xx < f["x0"] + f["w"]:
                    img[yy, xx, :3] = img[yy, xx, :3] * 0.35 + ring * 0.65
        if baby:  # (FAUNA review 5: a black eye on a small head reads as a hole) one dark-mid texel
            # (run 47411: the leveret's head side is 2 x 3 texels, so at 0.55 its one eye texel still read as a dark square half
            # the head wide) 0.7 of the head ground
            img[y, x, :3] = img[y, x, :3] * 0.7
            continue
        img[y, x, :3] = (64, 54, 48)  # the catch-light: a dull lighter texel at the top, not white
        if y + 1 < f["y0"] + f["h"]:
            img[y + 1, x, :3] = (22, 17, 15)
    # the split upper lip on the nose's front (run 18118, coordinator): a dark Y of one-texel lines, the arms in the top row's
    # corners over the nostril pad, the stem down the middle; the whisker pads pale either side of the stem
    # (run 47411: two dark nostril dots read as a mule's or a dog's) a soft Y: on the 2-texel nose, one mid-dark texel each side
    # in the top row (the arms meeting at the nose's middle), the whisker pad pale below; mid-dark, not dark
    dark = np.asarray(_mix(pal["muzzle"], pal["nose"], 0.4), float) * 0.78
    for f in lips:
        y0, x0, h, w = f["y0"], f["x0"], f["h"], f["w"]
        img[y0 + 1:y0 + h, x0:x0 + w, :3] = _mix(pal["muzzle"], pal["chin"], 0.7)
        img[y0, x0:x0 + w, :3] = dark
        if w % 2:   # an odd width has a middle texel: the stem
            img[y0 + 1:y0 + h, x0 + w // 2, :3] = dark
    return img


# ---------------------------------------------------------------- files

def shape_name(kind):
    return "snowshoehare" if kind in ("snowshoe", "summer", "winter") else f"cottontail-{kind}"


def tex_name(kind, age):
    return (f"snowshoehare-{kind}" if kind in COATS else f"cottontail-{kind}") + f"-{age}"


def build_assets():
    for kind in KINDS + ["snowshoe"]:
        for age in ("adult", "baby"):
            sh = SH.build(kind, age)
            sh["textures"] = {"skin": f"{REF}/{tex_name('summer' if kind == 'snowshoe' else kind, age)}"}
            save_shape(sh, SHAPE_DIR / f"{shape_name(kind)}-{age}.json")
            for coat in (COATS if kind == "snowshoe" else [kind]):
                seed = sum(map(ord, coat + age)) * 7919
                img = paint(sh, PAL[coat], coat, age, seed)
                save(img, TEX_DIR / f"{tex_name(coat, age)}.png")


# ---------------------------------------------------------------- entities

def base_entity(name):
    """Vanilla's hare entity, sound paths in the game domain, without its spawn rows or its rope-leading."""
    e = game_paths(vanilla_entity(name))
    e["server"].pop("spawnconditionsByType", None)
    for side in ("client", "server"):
        e[side]["behaviors"] = [b for b in e[side]["behaviors"] if b["code"] != "ropetieable"]
    ts = tasks(e)
    ts[:] = [t for t in ts if t["code"] != "followleadholder"]
    return e


def common(e, code, group, age):
    e["code"] = code
    e["tags"] = ["animal", "huntable", age, "habitat-land"]
    e["variantgroups"] = [{"code": group, "states": KINDS if code == "cottontail" else COATS},
                          {"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    grp = "creaturegroup-" + code
    e["attributes"]["handbook"] = {"groupcode": grp, "trappableGroupCode": f"{grp}-{{age}}"}
    ts = tasks(e)
    for t in ts:
        if t["code"] == "fleeentity":
            t["entityCodes"] = PREDATORS
        if t["code"] == "idle" and "stopOnNearbyEntityCodes" in t:
            t["stopOnNearbyEntityCodes"] = PREDATORS
        if t["code"] == "stayclosetoentity":
            t["entityCode"] = f"{code}-{{{group}}}-adult-male"
    pitch = (1.2, 0.2) if code == "cottontail" else (1.05, 0.2)
    e["sounds"] = {"hurt": "game:creature/hare-hurt", "death": "game:creature/hare-hurt",
                   "idle": {"path": "game:creature/hare-idle", "pitch": {"avg": pitch[0], "var": pitch[1]}}}
    e["idleSoundChance"] = 0.03
    return e


def climate(kind):
    """Flat climate fields (as the marmot's); heights are placeholders: Wildlife.Own sets real metres (lagomorphs-r1.md)."""
    return {
        "brush": {"minTemp": 8, "maxTemp": 20, "minRain": 0.3, "maxRain": 1.0, "maxForest": 0.7, "minForestOrShrubs": 0.2},
        "desert": {"minTemp": 12, "maxTemp": 28, "minRain": 0.0, "maxRain": 0.5, "maxForest": 0.3},
        "mountain": {"minTemp": -6, "maxTemp": 16, "minRain": 0.05, "maxRain": 0.55, "maxForest": 0.5},
        "summer": {"minTemp": -14, "maxTemp": 10, "minRain": 0.3, "maxRain": 1.0, "minForest": 0.4},
    }[kind] | {"minY": 0.99, "maxY": 99}


def spawn(code, group, kind):
    comp = [f"{D}:{code}-{{{group}}}-adult-female", f"{D}:{code}-{{{group}}}-baby-male", f"{D}:{code}-{{{group}}}-baby-female"]
    block = ["game:air", "game:tallgrass-*", "game:snowlayer-1"]
    gs = {"dist": "verynarrowgaussian", "avg": 1, "var": 3}
    clim = climate(kind)
    wg = {"TriesPerChunk": {"avg": 0.12, "var": 0}, "tryOnlySurface": True, "groupSize": gs, "insideBlockCodes": block,
          "companions": comp, **clim}
    rt = {"group": "neutral", "chance": 0.005, "maxQuantity": 3, "maxQuantityByGroup": {"code": f"{D}:{code}-*", "maxQuantity": 9},
          "MinDistanceToPlayer": 16, "tryOnlySurface": True, "maxLightLevel": 6, "lightLevelType": "onlyBlockLight",
          "groupSize": gs, "insideBlockCodes": block, "companions": comp, **clim}
    return {"worldgen": wg, "runtime": rt}


def by_type(code, group, fn):
    states = KINDS if code == "cottontail" else COATS
    return {f"*-{s}-*": fn(s) for s in states}


def adult(code):
    group = "type" if code == "cottontail" else "coat"
    e = common(base_entity("hare-adult"), code, group, "adult")
    kinds = KINDS if code == "cottontail" else ["snowshoe"]
    sizes = {k: size_of(k) for k in kinds}
    shp = "snowshoe" if code == "snowshoehare" else None
    e["weight"] = 1.0 if code == "cottontail" else 1.5
    hb = lambda k: {"x": round(0.75 * sizes[k], 2), "y": round(0.5 * sizes[k] + 0.02, 2)}
    if code == "cottontail":
        e["hitboxSizeByType"] = by_type(code, group, hb)
        e["deadHitboxSizeByType"] = by_type(code, group, lambda k: {"x": round(0.7 * sizes[k], 2), "y": round(0.3 * sizes[k], 2)})
        e["eyeHeightByType"] = by_type(code, group, lambda k: round(0.6 * sizes[k], 2))
        e.pop("hitboxSize", None)
        e.pop("eyeHeight", None)
    else:
        e["hitboxSize"] = hb("snowshoe")
        e["deadHitboxSize"] = {"x": round(0.7 * sizes["snowshoe"], 2), "y": round(0.3 * sizes["snowshoe"], 2)}
        e["eyeHeight"] = round(0.6 * sizes["snowshoe"], 2)
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.55, "trapDestroyChance": 0.01}}
    c = e["client"]
    if code == "cottontail":
        c["shapeByType"] = by_type(code, group, lambda k: {"base": f"{REF}/cottontail-{k}-adult"})
        c["textures"] = {"skin": {"base": f"{REF}/cottontail-{{type}}-adult"}}
        c["sizeByType"] = by_type(code, group, lambda k: sizes[k])
    else:
        c["shapeByType"] = {"*": {"base": f"{REF}/snowshoehare-adult"}}
        c["textures"] = {"skin": {"base": f"{REF}/snowshoehare-{{coat}}-adult"}}
        c["size"] = sizes[shp]
    hp = 2 if code == "cottontail" else 3
    find_behavior(e, "server", "health").update({"currenthealth": hp, "maxhealth": hp})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-tiny"
    meat = 1 if code == "cottontail" else 1.5
    find_behavior(e, "server", "harvestable")["drops"] = [
        {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": meat, "var": 0}},
        {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 0.4 if code == "cottontail" else 0.5, "var": 0}}]
    m = find_behavior(e, "server", "multiply")
    m["spawnEntityCodes"] = [{"code": f"{D}:{code}-{{{group}}}-baby-male"}, {"code": f"{D}:{code}-{{{group}}}-baby-female"}]
    m["requiresNearbyEntityCode"] = f"{D}:{code}-{{{group}}}-adult-male"
    m["spawnQuantityMin"], m["spawnQuantityMax"] = (2, 5) if code == "cottontail" else (1, 4)
    m["growthCapEntityCodes"] = [f"{D}:{code}-{{{group}}}-{k}" for k in ("adult-male", "adult-female", "baby-male", "baby-female")]
    m["growthCapQuantity"] = 10
    if code == "cottontail":
        rows = {f"*-{k}-adult-male": spawn(code, group, k) for k in KINDS}
    else:
        # the winter coat does not spawn by itself: vanilla has no season in spawn conditions (see the module docstring)
        rows = {"*-summer-adult-male": spawn(code, group, "summer")}
    e["server"]["spawnconditionsByType"] = {**rows, "*": None}
    return e


def baby(code):
    group = "type" if code == "cottontail" else "coat"
    e = common(base_entity("hare-baby"), code, group, "baby")
    kinds = KINDS if code == "cottontail" else ["snowshoe"]
    sizes = {k: size_of(k) for k in kinds}
    e["weight"] = 0.15 if code == "cottontail" else 0.25
    hb = lambda k: {"x": round(0.4 * sizes[k] + 0.02, 2), "y": round(0.3 * sizes[k] + 0.02, 2)}
    c = e["client"]
    c.pop("shape", None)
    c.pop("texture", None)
    if code == "cottontail":
        e["hitboxSizeByType"] = by_type(code, group, hb)
        e["eyeHeightByType"] = by_type(code, group, lambda k: round(0.4 * sizes[k], 2))
        e.pop("hitboxSize", None)
        e.pop("eyeHeight", None)
        c["shapeByType"] = by_type(code, group, lambda k: {"base": f"{REF}/cottontail-{k}-baby"})
        c["textures"] = {"skin": {"base": f"{REF}/cottontail-{{type}}-baby"}}
        c["sizeByType"] = by_type(code, group, lambda k: sizes[k])
    else:
        e["hitboxSize"] = hb("snowshoe")
        e["eyeHeight"] = round(0.4 * sizes["snowshoe"], 2)
        c["shape"] = {"base": f"{REF}/snowshoehare-baby"}
        c["textures"] = {"skin": {"base": f"{REF}/snowshoehare-{{coat}}-baby"}}
        c["size"] = sizes["snowshoe"]
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.6, "trapDestroyChance": 0.0}}
    find_behavior(e, "server", "health").update({"currenthealth": 1, "maxhealth": 1})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-tiny"
    find_behavior(e, "server", "harvestable")["drops"] = [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 0.3, "var": 0.2}}]
    find_behavior(e, "server", "grow").update({"adultEntityCodes": [f"{D}:{code}-{{{group}}}-adult-{{gender}}"]})
    e["server"].pop("spawnconditionsByType", None)
    e["server"].pop("spawnconditions", None)
    return e


def items():
    for code, states in (("cottontail", KINDS), ("snowshoehare", COATS)):
        codes, shape_by, tex_by = [], {}, {}
        for st in states:
            for age in ("adult", "baby"):
                for g in ("male", "female"):
                    c = f"{code}-{st}-{age}-{g}"
                    codes.append(c)
                    shp = f"cottontail-{st}" if code == "cottontail" else "snowshoehare"
                    shape_by[f"creature-{c}"] = {"base": f"{REF}/{shp}-{age}"}
                    tex_by[f"creature-{c}"] = f"{REF}/{tex_name(st, age)}"
        gui = {f"creature-{code}-*": {"rotate": True, "translation": {"x": 1, "y": 0, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                      "origin": {"x": 0.5, "y": 0.2, "z": 0.5}, "scale": 3.4 if code == "cottontail" else 2.8}}
        hand = {f"creature-{code}-*": {"translation": {"x": -1.3, "y": -0.8, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156},
                                       "scale": 1.4 if code == "cottontail" else 1.1}}
        write_creature_item(code, codes, shape_by, tex_by, gui, hand)


def prey_patch():
    """Vanilla's predators name hares as prey by wildcard ("hare-*", matched on the code's path without a domain, as the equids'
    patch): add ours beside it in every such list (make_equid.prey_patch's pattern)."""
    import vsjson
    out = []
    for fname in ("fox-adult", "fox-baby", "wolf-adult", "bear-adult"):
        data = vsjson.load(str(VANILLA / "entities" / "animal" / "mammal" / (fname + ".json")))

        def scan(o, path):
            if isinstance(o, list):
                if "hare-*" in o and all(isinstance(x, str) for x in o):
                    for add in ("cottontail-*", "snowshoehare-*"):
                        out.append({"file": f"game:entities/animal/mammal/{fname}.json", "op": "add", "path": path + "/-", "value": add, "side": "Server"})
                for i, x in enumerate(o):
                    scan(x, f"{path}/{i}")
            elif isinstance(o, dict):
                for k, v in o.items():
                    scan(v, f"{path}/{k}")
        scan(data, "")
    return out


def lang():
    k = {}
    for code, states in (("cottontail", KINDS), ("snowshoehare", COATS)):
        for st in states:
            nm = NAMES[st] if code == "cottontail" else f"Snowshoe hare ({st} coat)"
            young = (nm + " kit") if code == "cottontail" else f"Snowshoe hare leveret ({st} coat)"
            for age, an in (("adult", nm), ("baby", young)):
                for g in ("male", "female"):
                    c = f"{code}-{st}-{age}-{g}"
                    if code == "cottontail":
                        k[f"item-creature-{c}"] = f"{an} ({g})"
                        k[f"item-dead-creature-{c}"] = f"Dead {an[0].lower() + an[1:]} ({g})"
                    else:
                        base = "Snowshoe hare" if age == "adult" else "Snowshoe hare leveret"
                        k[f"item-creature-{c}"] = f"{base} ({g}, {st} coat)"
                        k[f"item-dead-creature-{c}"] = f"Dead {base[0].lower() + base[1:]} ({g}, {st} coat)"
                    k[f"deathmsg-{c.replace('-', '')}-1"] = "Player {0} was kicked by a " + ("rabbit." if code == "cottontail" else "hare.")
        k[f"itemdesc-creature-{code}-*"] = ("A small brown rabbit with a white tail, at the edge of every thicket. Runs in zigzags for cover." if code == "cottontail" else
                                                 "A hare of the mountain forest with great furry feet. Brown in summer, white in winter where the snow is deep.")
        gname, gl = ("Cottontail", "cottontail") if code == "cottontail" else ("Snowshoe hare", "snowshoe hare")
        young = "kit" if code == "cottontail" else "leveret"
        for key, val in ((f"creaturegroup-{code}", gname), (f"creaturegroup-{code}-adult", "Adult " + gl),
                         (f"creaturegroup-{code}-baby", f"{gname} {young}")):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{code}-*"] = "a " + gl
    update_lang(k, part="lagomorphs")


if __name__ == "__main__":
    build_assets()
    for code in ("cottontail", "snowshoehare"):
        dump(adult(code), WC / "entities/animal" / f"{code}-adult.json")
        dump(baby(code), WC / "entities/animal" / f"{code}-baby.json")
    items()
    dump(prey_patch(), WC / "patches" / "lagomorph-prey.json")
    lang()
    print("sizes:", {k: size_of(k) for k in LENGTH})
    print("lagomorphs done; run tools/assets/merge_lang.py")
