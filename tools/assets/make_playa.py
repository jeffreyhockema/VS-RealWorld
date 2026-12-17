"""Makes Real World Asset Pack's dry lake bed ground: playa clay and salt crust (docs/VEGETATION.md, "Playa").

    tools/.venv/Scripts/python.exe tools/assets/make_playa.py [--sheet OUT.png]

Writes, in realworldassets/assets/realworldassets/:
    textures/block/soil/playa.png, saltcrust.png   vanilla's dry packed dirt grain recoloured by luminance (the fine grain stays
                                                   vanilla's), with a seamless crack network drawn over it
    blocktypes/soil/playa.json      realworldassets:playa: vanilla's dry packed dirt (soil material and sounds, fertility 0, so
                                    nothing grows on it), drops itself
    blocktypes/soil/saltcrust.json  realworldassets:saltcrust: a brittle crust over the playa clay that drops vanilla salt
    lang/parts/playa.json           names (then run merge_lang.py)

Real World's soil rewrite (src/Worldgen/SoilPass.cs) lays them on LANDFIRE's playa class: clay everywhere, crusted with salt where
the climate is hot and dry enough to leave it (Badwater, Soda Lake, Searles and Owens Lakes; Rogers and Racetrack stay clay).
Without this mod a playa keeps vanilla's layers, like bare ground.
Colours and cracks from photos of Racetrack Playa (pale buff-grey clay, mud cracks a hand or two across) and Badwater Basin
(white salt in polygons a metre or two across, the raised ridges greyer and dirtier than the cells).
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mods import CONTENT  # noqa: E402
import numpy as np  # noqa: E402
from texlib import gradient, lum, save, vanilla  # noqa: E402

SIZE = 32
JIT_L, JIT_C = 3.2, 1.6   # lightness and colour jitter per pixel (0..255)
TYPES = {
    # code: (colour stops dark..light, grain spread in standard deviations, crack cells per tile, seed, name)
    "playa": ([(0, (80, 73, 62)), (0.5, (124, 114, 99)), (1, (164, 153, 135))], 0.09, 7, 23, "Playa clay"),
    "saltcrust": ([(0, (156, 158, 158)), (0.5, (214, 215, 214)), (1, (240, 240, 238))], 0.12, 3, 5, "Salt crust"),
}


def voronoi(n, seed):
    """Distances to the nearest and second-nearest of n seed points, on a torus (the tile wraps), plus the nearest point's index."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0, SIZE, (n, 2))
    y, x = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    d = np.empty((n, SIZE, SIZE))
    for i, (px, py) in enumerate(pts):
        dx = np.abs(x - px); dx = np.minimum(dx, SIZE - dx)
        dy = np.abs(y - py); dy = np.minimum(dy, SIZE - dy)
        d[i] = np.hypot(dx, dy)
    s = np.sort(d, axis=0)
    return s[0], s[1], d.argmin(axis=0)


def grain(stops, spread):
    base = vanilla("block/soil/flooring/drypackeddirt1a")
    l = lum(base)
    z = (l - l.mean()) / max(l.std(), 1e-6)
    out = gradient(0.5 + z * spread, stops)
    # vanilla's hand-painted look: nearly every pixel its own colour. Per-pixel jitter (a lightness part shared by the
    # channels and a small warm/cool part), the same on every run (seeded), tiles because it is per pixel.
    rng = np.random.default_rng(97)
    n = rng.normal(0, 1, (SIZE, SIZE))
    tint = rng.normal(0, 1, (SIZE, SIZE, 3))
    out[..., :3] += n[..., None] * JIT_L + tint * JIT_C
    return np.clip(out, 0, 255)


def playa(stops, spread, n, seed):
    """Mud cracks: one-pixel dark lines along the cell borders, the cell's edge on the lit (upper-left) side a touch lighter where it curls."""
    out = grain(stops, spread)
    d1, d2, idx = voronoi(n, seed)
    rng = np.random.default_rng(seed + 40)
    wscale = rng.uniform(0.55, 1.6, n)[idx]      # line weight differs from cell to cell
    d2 = d2 + rng.normal(0, 0.28, d2.shape)       # wobble: the crack is never a ruled 1 px line
    edge = (d2 - d1) < 0.7 * wscale
    edge &= rng.uniform(size=edge.shape) > 0.07   # a few gaps where the crust has not parted
    curl = ~edge & ((d2 - d1) < 1.9)
    out[..., :3][edge] *= 0.80 + 0.1 * rng.uniform(size=edge.sum())[:, None]
    up = np.roll(edge, 1, axis=0) | np.roll(edge, 1, axis=1)      # just below or right of a crack
    out[..., :3][curl & up] = np.minimum(out[..., :3][curl & up] * 1.08, 255)
    return out


def saltcrust(stops, spread, n, seed):
    """Salt polygons: two-pixel raised ridges, lit on top and shaded below, greyer than the white cells; cells a touch uneven."""
    out = grain(stops, spread)
    d1, d2, idx = voronoi(n, seed)
    rng = np.random.default_rng(seed + 1)
    tone = rng.uniform(0.95, 1.02, n)
    out[..., :3] *= tone[idx][..., None]
    gap = d2 - d1
    ridge = gap < 2.0
    out[..., :3][ridge] = out[..., :3][ridge] * 0.88   # dust caught in the ridges
    crest = gap < 0.8
    out[..., :3][crest] = np.minimum(out[..., :3][crest] * 1.09, 255)
    shade = ~ridge & (np.roll(ridge, 1, axis=0) | np.roll(ridge, 1, axis=1))
    out[..., :3][shade] *= 0.86
    return np.clip(out, 0, 255)


def blocktypes():
    hand = {"heldTpIdleAnimation": "holdbothhandslarge", "heldRightReadyAnimation": "heldblockready", "heldTpUseAnimation": "twohandplaceblock"}
    alts = {"base": "game:block/basic/cube", "alternates": [{"base": "game:block/basic/cube", "rotateY": r} for r in (90, 180, 270)]}
    return [
        {
            "code": "playa",
            "creativeinventory": {"general": ["*"], "terrain": ["*"]},
            "shape": alts,
            "drawtype": "json",
            "blockmaterial": "Soil",
            "textures": {"all": {"base": "realworldassets:block/soil/playa*"}},
            "attributes": {"mapColorCode": "desert", "preventsDecay": True},
            "replaceable": 400, "fertility": 0, "resistance": 2.0,
            "sounds": {"place": "game:block/dirt", "break": "game:block/dirt", "hit": "game:block/dirt", "walk": "game:walk/grass"},
            **hand,
        },
        {
            "code": "saltcrust",
            "creativeinventory": {"general": ["*"], "terrain": ["*"]},
            "shape": alts,
            "drawtype": "json",
            "blockmaterial": "Soil",
            "textures": {"all": {"base": "realworldassets:block/soil/saltcrust"}},
            "attributes": {"mapColorCode": "desert", "preventsDecay": True},
            "replaceable": 400, "fertility": 0, "resistance": 1.4,
            # the crust breaks up into rock salt: Death Valley's and Saline Valley's salt was dug from such crusts
            "drops": [{"type": "item", "code": "game:salt", "quantity": {"avg": 1.5, "var": 0.5}}],
            "sounds": {"place": "game:block/gravel", "break": "game:block/gravel", "hit": "game:block/gravel", "walk": "game:walk/gravel"},
            **hand,
        },
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", help="also write a side-by-side sheet (vanilla dry packed dirt, then ours, 3x3 tiles at 4x)")
    a = ap.parse_args()
    tex = CONTENT / "textures" / "block" / "soil"
    makers = {"playa": playa, "saltcrust": saltcrust}
    for code, (stops, spread, n, seed, _) in TYPES.items():
        if code == "playa":   # three variants (the block picks one per position): the crack net does not repeat across a flat
            for k, sd in enumerate((seed, seed + 8, seed + 24), 1):
                save(makers[code](stops, spread, n, sd), tex / f"playa{k}.png")
            (tex / "playa.png").unlink(missing_ok=True)
        else:
            save(makers[code](stops, spread, n, seed), tex / f"{code}.png")
    folder = CONTENT / "blocktypes" / "soil"
    folder.mkdir(parents=True, exist_ok=True)
    for b in blocktypes():  # one blocktype a file, as the game and validate.py read them
        (folder / f"{b['code']}.json").write_text(
            "// GENERATED by tools/assets/make_playa.py: dry lake bed ground (docs/VEGETATION.md, \"Playa\")\n"
            + json.dumps(b, indent="\t") + "\n", encoding="utf-8", newline="\n")
    lang = CONTENT / "lang" / "parts" / "playa.json"
    lang.write_text(json.dumps({f"block-{c}": t[4] for c, t in TYPES.items()}, indent="\t") + "\n", encoding="utf-8", newline="\n")
    print("wrote", ", ".join(TYPES), "+ blocktypes/soil/playa.json, saltcrust.json + lang/parts/playa.json")
    if a.sheet:
        from PIL import Image
        import texlib
        tiles = []
        for p in [Path(texlib.VANILLA) / "textures" / "block" / "soil" / "flooring" / "drypackeddirt1a.png"] + [tex / ("playa1.png" if c == "playa" else f"{c}.png") for c in TYPES]:
            im = Image.open(p).convert("RGBA")
            big = Image.new("RGBA", (SIZE * 3, SIZE * 3))
            for i in range(3):
                for j in range(3):
                    big.paste(im, (i * SIZE, j * SIZE))
            tiles.append(big.resize((SIZE * 12, SIZE * 12), Image.NEAREST))
        sheet = Image.new("RGBA", (len(tiles) * (SIZE * 12 + 8), SIZE * 12), (40, 40, 40, 255))
        for k, t in enumerate(tiles):
            sheet.paste(t, (k * (SIZE * 12 + 8), 0))
        sheet.save(a.sheet)
        print("sheet", a.sheet)


if __name__ == "__main__":
    main()
