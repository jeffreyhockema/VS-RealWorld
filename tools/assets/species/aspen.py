"""Quaking aspen textures (docs/vegetation/species/aspen.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py aspen

Bark: thin and smooth, greenish-white to cream, with dark horizontal lenticels and black scars (branch scars as dark
chevrons); wood: pale cream, soft. Leaves: nearly round with a short point, on flat stalks, thin and lustrous; the game
tints them (birch colour map: bright green, then clear gold in autumn).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["aspen"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["aspen"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "aspen")
