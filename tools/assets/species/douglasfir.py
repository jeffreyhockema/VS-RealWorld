"""Douglas-fir textures (docs/vegetation/species/douglasfir.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py douglasfir

Bark: thick, deeply furrowed; long interlacing corky ridges, red-brown, with near-black furrows and weathered grey-brown
ridge tops. Wood: light orange-brown heartwood with sharp latewood rings, pale sapwood. Needles: flat, about 2-3 cm,
standing out all round the twig, in flat drooping sprays; the game tints them (dark yellow-green).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["douglasfir"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["douglasfir"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "douglasfir")
