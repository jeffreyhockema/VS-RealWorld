"""Joshua tree textures (docs/vegetation/species/joshuatree.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py joshuatree

Bark: dark grey-brown, corky, furrowed into small checkered plates (fibrous cream-tan wood). Leaves: the yucca rosette (the
shape realworldassets/assets/realworldassets/shapes/block/tree/yucca/rosette.json crosses planes of this texture: a star of
stiff dagger leaves radiating from the centre), blue-green from the species' colour map; the same texture style is meant for
the Mojave yucca. Skirt (graphics r3e): the dead leaves fold down below each rosette in a shaggy straw-brown skirt; its own
block, realworldassets:joshuaskirt (blocktypes/tree/joshuatree/skirt.json, shape block/tree/yucca/skirt), which
DeadWood.BuildJoshuaTree sets on the log just under each rosette. skirt.png is the sleeve round the branch (opaque), skirt-hang.png
the ragged fringe hanging past it (alpha), both untinted. bark-under.png: the bark-all-round block's down face, lifted.

Textures: the wood from the shared vanilla-based wood style, tools/assets/species/_woodstyle.py (SPECIES["joshuatree"]); the
rosette stars from the shared leaf style, tools/assets/species/_leafstyle.py (SPECIES["joshuatree"], motif "rosette").
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402

# dead Joshua leaves: grey straw to brown, darkest in the shade under the leaf above (vanilla-style: a few flat tones)
SKIRT_PAL = [(46, 37, 27), (74, 60, 43), (104, 86, 60), (134, 113, 80), (160, 139, 101), (182, 163, 124)]


def _leaves(w, h, seed, rows, alpha):
    """Rows of narrow dead leaves hanging tip down, each row over the one below it (drawn bottom row first, so an upper
    row's leaves cover the bases of the lower one). Returns tone indices (-1 = empty)."""
    rng = np.random.default_rng(seed)
    t = np.full((h, w), -1 if alpha else 0, int)
    step = h / rows
    for r in reversed(range(rows)):
        y0 = int(round(r * step)) - 2
        x = rng.uniform(-2, 0)
        while x < w + 2:
            lw = rng.integers(2, 4)                     # 2-3 px wide at the base
            ln = int(rng.integers(7, 12) * (1.4 if alpha and r == rows - 1 else 1.0))
            tone = int(rng.choice([2, 3, 3, 4, 4, 5]))
            lean = rng.uniform(-0.12, 0.12)
            for i in range(ln):
                y = y0 + i
                if y < 0 or y >= h:
                    continue
                k = 1.0 - i / ln                        # tapers to a point at the tip
                half = max(0.5, lw * k / 2)
                cx = x + lean * i
                for xx in range(int(np.floor(cx - half)), int(np.ceil(cx + half))):
                    tone_i = tone - (1 if i < 2 else 0) - (1 if xx < cx - half + 1 and lw > 2 else 0)
                    t[y, xx % w] = max(1, tone_i)
            # the shadow line the leaf casts at its base on what lies below
            if 0 <= y0 + ln < h and not alpha:
                t[y0 + ln, int(x) % w] = 1
            x += rng.uniform(2.6, 4.4) if alpha else rng.uniform(2.0, 3.4)
    return t


def _png(t, path):
    h, w = t.shape
    a = np.zeros((h, w, 4), np.uint8)
    for i, c in enumerate(SKIRT_PAL):
        a[t == i, :3] = c
        a[t == i, 3] = 255
    Image.fromarray(a, "RGBA").save(path)


def skirt(out):
    _png(_leaves(32, 32, 1051, 4, alpha=False), out / "skirt.png")
    hang = _leaves(32, 32, 1052, 4, alpha=True)
    _png(hang, out / "skirt-hang.png")


def bark_under(out):
    """bark-under.png, the down face of the bark-all-round block (realworldassets:joshuabark): the game shades a down face to
    about half, so an arm's out step reaching toward the viewer showed its underside as a dark band across the trunk (r3i);
    the bark lifted by 1.5 brings that face back near the sides' value."""
    a = np.asarray(Image.open(out / "bark.png").convert("RGBA")).astype(float)
    a[..., :3] = np.clip(a[..., :3] * 1.5, 0, 255)
    Image.fromarray(a.round().astype(np.uint8), "RGBA").save(out / "bark-under.png")


def make(out):
    """Writes the species' wood textures and the skirt into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "joshuatree")
    skirt(Path(out))
    bark_under(Path(out))


if __name__ == "__main__":
    skirt(Path(sys.argv[1]))
