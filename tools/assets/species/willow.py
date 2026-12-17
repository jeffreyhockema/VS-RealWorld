"""Willow textures (docs/vegetation/species/willow.md): Pacific, Sitka and Scouler's willow blended. Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py willow

Bark: grey-brown, rugged, furrowed into broad flat scaly ridges (smoother grey on young stems); wood: pinkish light brown,
soft and fine-grained. Leaves: narrow, lance-shaped, pointed, finely toothed, hanging, dark green above and pale or silvery
beneath (a scatter of lighter leaves); the game tints them (birch colour map: bright green, then yellow in autumn).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["willow"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["willow"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "willow")
