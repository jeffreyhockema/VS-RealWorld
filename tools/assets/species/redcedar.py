"""Western redcedar textures (docs/vegetation/species/redcedar.md). Run through make_tree.py.
Bark: thin, fibrous and stringy, long flat connected ridges peeling in strips, reddish-brown going silver-grey where
weathered. Wood: amber-cinnamon, narrow pale sapwood, fine even grain. Foliage: tiny scale leaves in flat, fan-like,
drooping sprays with upturned tips; the game tints them (glossy yellow-green).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["redcedar"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["redcedar"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "redcedar")
