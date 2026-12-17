"""Grand fir textures (docs/vegetation/species/grandfir.md). Run through make_tree.py.
Bark: grey-brown, mottled, flattened ridges with resin blisters (the young smooth grey-green bark has blisters too).
Wood: soft, near white to pale reddish brown, sapwood not distinct. Needles: flat, shiny, in two flat rows at right
angles to the twig (a flat spray); the game tints them dark yellow-green.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["grandfir"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["grandfir"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "grandfir")
