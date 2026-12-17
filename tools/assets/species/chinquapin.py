"""Golden chinquapin textures (docs/vegetation/species/chinquapin.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py chinquapin

Bark: thick, furrowed into long ridges, grey-brown to reddish-brown; wood: pale brown heartwood, light sapwood. Leaves:
evergreen, narrow and long (5-15 cm), entire, yellow-green above with golden fuzzy undersides: the grey texture shows
both a darker upper face and a scatter of much lighter leaves (the underside turned to the light), which the game tints.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["chinquapin"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["chinquapin"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "chinquapin")
