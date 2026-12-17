"""Western white pine textures (docs/vegetation/species/westernwhitepine.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py westernwhitepine

Bark: young smooth grey-green; mature grey-brown, divided into small rectangular (checkered) plates by dark furrows, about 3 cm thick.
Wood: light cream-brown, white sapwood, straight-grained. Foliage: five-needle fascicles, 5-10 cm, soft and fine, blue-green; the game tints them.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["westernwhitepine"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["westernwhitepine"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "westernwhitepine")
