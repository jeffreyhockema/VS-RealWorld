"""Vine maple textures (docs/vegetation/species/vinemaple.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py vinemaple

Bark: thin and smooth all its life, bright reddish brown on sunlit stems and green-grey on shaded ones, patched with moss
and lichen; wood: pale. Leaves: nearly circular with 7 shallow fan-like lobes, 5-10 cm; the game tints them (maple colour
map: green, then yellow, orange and red in autumn).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["vinemaple"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["vinemaple"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "vinemaple")
