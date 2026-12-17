"""giantsequoia textures (docs/vegetation/species/giantsequoia.md). Run through make_tree.py.

Vanilla's redwood already matches the reference sheet (fibrous, deeply furrowed red-brown bark; pinkish to deep
reddish-brown heartwood with pale sapwood; flat needles), so its textures are the base: bark, log end, debarked wood,
planks and the 2 x 2 trunk set as they are, the bark nudged a little toward the sheet's young-bark red (#94503A) so a
redwood log reads apart from a vanilla one, and vanilla's pine needles (what vanilla's redwood leaves use) for the leaves.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["redwood"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["redwood"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "giantsequoia")
