"""Oregon white oak textures (docs/vegetation/species/whiteoak.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py whiteoak

Bark: thick, light ashy grey, scaly and fissured (vanilla oak's bark recoloured grey with its dark furrows kept), with
pale lichen. Wood: deep chocolate heartwood, pale sapwood, ring-porous. Leaves: 5-15 cm, deeply and roundly lobed, very
dark green and leathery (grey here; the game tints them); the autumn colour is plain brown, which the oak colour map gives.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["whiteoak"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["whiteoak"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "whiteoak")
