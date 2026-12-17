"""Port Orford cedar textures (docs/vegetation/species/portorfordcedar.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py portorfordcedar

Bark: brown, fibrous, ridged and deeply furrowed, weathering grey-brown. Wood: light yellowish-brown, pale sapwood.
Foliage: tiny scales in flat, lacy, drooping sprays; the game tints them (blue-green tends darker).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["portorfordcedar"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["portorfordcedar"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "portorfordcedar")
