"""Ponderosa pine textures (docs/vegetation/species/ponderosapine.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py ponderosapine

Bark: large flat jigsaw plates, orange to cinnamon, separated by deep dark furrows, with paler patches where flakes just
shed. Wood: reddish-brown heartwood with abrupt darker latewood, yellowish-white sapwood. Needles: 13-25 cm, three to a
fascicle, crowded into long yellow-green tufts at the twig ends (the game tints them).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["ponderosapine"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["ponderosapine"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "ponderosapine")
