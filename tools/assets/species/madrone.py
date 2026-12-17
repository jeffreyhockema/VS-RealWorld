"""Pacific madrone textures (docs/vegetation/species/madrone.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py madrone

Bark: thin, smooth, cinnamon red-orange that peels in papery flakes, showing satiny green-tan wood beneath (patches of
red-orange and green-tan with dark curled edges); the lower trunk of old trees is dark red-brown and fissured (not
shown: one texture per species). Wood: pinkish light-brown heartwood, cream sapwood. Leaves: evergreen, thick, leathery,
glossy, plain oval 7-15 cm (grey here; the game tints them, and the olive colour map keeps them green all year). The
twig texture of branchy leaves carries the red-orange berries, because the leaf texture is tinted.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["madrone"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["madrone"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "madrone")
