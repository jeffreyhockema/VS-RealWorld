"""Shore pine textures (docs/vegetation/species/shorepine.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py shorepine

Bark: thick for the species, broken into small square or rectangular scaly plates, purple-brown to orange-brown, in
dark furrows. Wood as lodgepole's. Needles: short (2.5-5 cm), stiff, twisted, dark green, dense.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["shorepine"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["shorepine"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "shorepine")
