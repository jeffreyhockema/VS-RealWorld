"""Red alder textures (docs/vegetation/species/redalder.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py redalder

Bark: thin, smooth, ashy grey-white and mottled, with white round lichen patches and a moss cast (vanilla birch's bark
pattern with the black marks taken out). Wood: pale, almost white when cut, ageing to a light reddish tan, no heartwood
band. Leaves: ovate, pointed, coarsely toothed, 7-13 cm, dull dark green (grey here; the game tints them); they do not
turn yellow in autumn, so the oak colour map (browning) is used.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["redalder"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["redalder"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "redalder")
