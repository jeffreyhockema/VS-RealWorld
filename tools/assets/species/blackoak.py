"""California black oak textures (docs/vegetation/species/blackoak.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py blackoak

Bark: dark grey to nearly black, deeply fissured into blocky plates (thin and smooth when young); wood: light reddish-brown
heartwood (red oak group), pale tan sapwood. Leaves: deciduous, deeply lobed with bristle-tipped lobes, 10-20 cm; the game
tints them (oak colour map: green, then golden-orange and brown in autumn).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["blackoak"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["blackoak"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "blackoak")
