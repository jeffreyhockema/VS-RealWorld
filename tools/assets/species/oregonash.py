"""Oregon ash textures (docs/vegetation/species/oregonash.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py oregonash

Bark: thick on old trees, gray-brown with thin, flat, interlacing ridges (a shallow diamond network) and a grey-green
cast on young stems. Wood: wide nearly white sapwood, yellowish-brown heartwood with a grey cast, visible rings, a
straight grain, textured like oak. Leaves: opposite and pinnately compound, 13-36 cm, 5-9 broad leaflets of 5-10 cm,
green above and paler beneath (grey here; the game tints them); autumn yellow (the walnut colour map).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["oregonash"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["oregonash"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "oregonash")
