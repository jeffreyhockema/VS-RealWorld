"""Makes Real World Asset Pack's loose volcanic ground: pumice and cinders (docs/VEGETATION.md, "Volcanic ground").

    tools/.venv/Scripts/python.exe tools/assets/make_volcanic.py [--sheet OUT.png]

Writes, in realworldassets/assets/realworldassets/:
    textures/block/stone/pumice.png, cinder-red.png, cinder-black.png   vanilla's gravel textures recoloured by luminance
                                                                       (the pebble pattern stays vanilla's)
    blocktypes/stone/pumice.json, cinder.json   realworldassets:pumice, realworldassets:cinder-{red,black}: vanilla's gravel (falls, gravel
                                     sounds and material), not pannable, in the general and terrain tabs as vanilla's gravel
    lang/parts/volcanic.json         names (then run merge_lang.py)

Real World's soil rewrite (src/Worldgen/SoilPass.cs) lays them: pumice over Mount Mazama's and Newberry's pumice fields,
cinders on the lava fields' cinder ground, when this mod is installed (vanilla's gravel and scoria stand in without it).
Colours: Mazama pumice is pale cream-grey (photos of the Pumice Desert and Newberry's Big Obsidian Flow trail), the cinders of
Lava Butte rust-red at the top and black lower down.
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

TYPES = {
    # code: (vanilla gravel to derive from, colour stops dark..light, spread of the lightness in standard deviations, name)
    # The stops are walked by the source's lightness as a z-score (not stretched min..max, which left the cinders at a third of
    # vanilla gravel's contrast): t = 0.5 + z * SPREAD, so the grain keeps vanilla's strength (stylecheck gravel).
    "pumice": ("andesite", [(0, (104, 98, 86)), (0.5, (160, 153, 137)), (1, (214, 207, 190))], 0.22, "Pumice"),
    "cinder-red": ("slate", [(0, (38, 22, 18)), (0.5, (96, 52, 38)), (1, (150, 92, 68))], 0.27, "Red cinders"),
    "cinder-black": ("basalt", [(0, (26, 22, 22)), (0.5, (62, 53, 51)), (1, (118, 100, 94))], 0.28, "Black cinders"),
}


def derive(src, stops, spread):
    base = vanilla(f"block/stone/gravel/{src}")
    l = lum(base)
    z = (l - l.mean()) / max(l.std(), 1e-6)
    out = gradient(0.5 + z * spread, stops)
    out[..., 3] = base[..., 3]
    return out


# vanilla gravel's falling (survival/blocktypes/stone/gravel.json); the sound in the game domain, or it resolves in ours
FALLING = {"fallSound": "game:effect/rockslide", "dustIntensity": 1, "fallSidewaysChance": 0.75}
# vanilla gravel's held-block fields: carried in both hands like a block of gravel
HELD = {"heldTpIdleAnimation": "holdbothhandslarge", "heldRightReadyAnimation": "heldblockready", "heldTpUseAnimation": "twohandplaceblock",
        "tpHandTransform": {"translation": {"x": -1.23, "y": -0.91, "z": -0.8}, "rotation": {"x": -2, "y": 25, "z": -78}, "scale": 0.4}}


def falling_patch():
    """Vanilla's patches/fallingblocks.json makes gravel fall sideways in the "sand, gravel and soil" block gravity world
    setting; a patch only reaches the files it names, so ours get the same one."""
    return [{"op": "add", "path": "/behaviors/0/properties",
             "value": {"fallSound": "game:effect/rockslide", "fallSideways": True, "dustIntensity": 0.75, "fallSidewaysChance": 0.75},
             "file": f"realworldassets:blocktypes/stone/{code}.json",
             "condition": {"when": "blockGravity", "isValue": "sandgravelsoil"}, "side": "Server"} for code in ("pumice", "cinder")]


def blocktypes():
    return [
        {
            "code": "pumice",
            "behaviors": [{"name": "UnstableFalling", "properties": FALLING}],
            "creativeinventory": {"general": ["*"], "terrain": ["*"]},
            "shape": {"base": "game:block/basic/cube", "alternates": [{"base": "game:block/basic/cube", "rotateY": r} for r in (90, 180, 270)]},
            "drawtype": "json",
            "blockmaterial": "Gravel",
            "textures": {"all": {"base": "realworldassets:block/stone/pumice"}},
            "attributes": {"mapColorCode": "desert", "preventsDecay": True, "allowUnstablePlacement": True,
                           "inContainerTexture": {"base": "realworldassets:block/stone/pumice"}},
            "replaceable": 400, "fertility": 5, "resistance": 1.8,
            "sounds": {"place": "game:block/gravel", "break": "game:block/gravel", "hit": "game:block/gravel", "walk": "game:walk/gravel"},
            **HELD,
        },
        {
            "code": "cinder",
            "variantgroups": [{"code": "color", "states": ["red", "black"]}],
            "behaviors": [{"name": "UnstableFalling", "properties": FALLING}],
            "creativeinventory": {"general": ["*"], "terrain": ["*"]},
            "shape": {"base": "game:block/basic/cube", "alternates": [{"base": "game:block/basic/cube", "rotateY": r} for r in (90, 180, 270)]},
            "drawtype": "json",
            "blockmaterial": "Gravel",
            "textures": {"all": {"base": "realworldassets:block/stone/cinder-{color}"}},
            "attributes": {"mapColorCode": "desert", "preventsDecay": True, "allowUnstablePlacement": True,
                           "handbook": {"groupBy": ["cinder-*"]},
                           "inContainerTexture": {"base": "realworldassets:block/stone/cinder-{color}"}},
            "replaceable": 400, "fertility": 3, "resistance": 2.4,
            "sounds": {"place": "game:block/gravel", "break": "game:block/gravel", "hit": "game:block/gravel", "walk": "game:walk/gravel"},
            **HELD,
        },
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", help="also write a side-by-side sheet (vanilla gravel, then ours, 3x3 tiles at 4x)")
    a = ap.parse_args()
    tex = CONTENT / "textures" / "block" / "stone"
    made = []
    for code, (src, stops, contrast, _) in TYPES.items():
        img = derive(src, stops, contrast)
        save(img, tex / f"{code}.png")
        made.append((src, code))
    folder = CONTENT / "blocktypes" / "stone"
    folder.mkdir(parents=True, exist_ok=True)
    for b in blocktypes():  # one blocktype a file, as the game and validate.py read them
        (folder / f"{b['code']}.json").write_text(
            "// GENERATED by tools/assets/make_volcanic.py: loose volcanic ground (docs/VEGETATION.md, \"Volcanic ground\")\n"
            + json.dumps(b, indent="\t") + "\n", encoding="utf-8", newline="\n")
    # (plain JSON, no comment line: patches/falling-volcanic.json is GENERATED by this script, see falling_patch)
    (CONTENT / "patches" / "falling-volcanic.json").write_text(
        json.dumps(falling_patch(), indent="\t") + "\n", encoding="utf-8", newline="\n")
    old = folder / "volcanic.json"
    if old.exists():
        old.unlink()
    lang = CONTENT / "lang" / "parts" / "volcanic.json"
    names = {"block-pumice": TYPES["pumice"][3], "block-cinder-red": TYPES["cinder-red"][3], "block-cinder-black": TYPES["cinder-black"][3]}
    lang.write_text(json.dumps(names, indent="\t") + "\n", encoding="utf-8", newline="\n")
    print("wrote", ", ".join(c for _, c in made), "+ blocktypes/stone/pumice.json, cinder.json + lang/parts/volcanic.json")
    if a.sheet:
        from PIL import Image
        tiles = []
        for src, code in made:
            for p in (Path(__import__("texlib").VANILLA) / "textures" / "block" / "stone" / "gravel" / f"{src}.png", tex / f"{code}.png"):
                im = Image.open(p).convert("RGBA")
                w, h = im.size
                big = Image.new("RGBA", (w * 3, h * 3))
                for i in range(3):
                    for j in range(3):
                        big.paste(im, (i * w, j * h))
                tiles.append(big.resize((w * 12, h * 12), Image.NEAREST))
        W = sum(t.width for t in tiles[:2]) + 8
        sheet = Image.new("RGBA", (W, sum(t.height for t in tiles[::2]) + 8 * len(made)), (40, 40, 40, 255))
        y = 0
        for k in range(len(made)):
            sheet.paste(tiles[2 * k], (0, y)); sheet.paste(tiles[2 * k + 1], (tiles[2 * k].width + 8, y))
            y += tiles[2 * k].height + 8
        sheet.save(a.sheet)
        print("sheet", a.sheet)


if __name__ == "__main__":
    main()
