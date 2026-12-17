"""Tanoak textures (docs/vegetation/species/tanoak.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py tanoak

Bark: grey-brown, smooth when young, furrowed into broad flat ridges with dark furrows when old (3-8 cm thick); wood: pale
reddish-brown, thick cream sapwood. Leaves: evergreen, stiff, leathery, long and oblong with a toothed edge, dark glossy
green above (grey here, the game tints it with the evergreen needle colour map), dense.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["tanoak"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["tanoak"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "tanoak")
