"""Black cottonwood textures (docs/vegetation/species/cottonwood.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py cottonwood

Bark: dark grey-brown, deeply furrowed, flat-topped ridges separated by V-shaped grooves running up the trunk (long
plates, like a tall straight tree's). Wood: light, pale yellowish-white, uniform. Leaves: broadly ovate with a rounded
or heart-shaped base and a pointed tip, finely toothed, 7-12 cm, dark green above (grey here; the game tints them);
yellow in autumn (the larch colour map (golden)).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["cottonwood"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["cottonwood"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "cottonwood")
