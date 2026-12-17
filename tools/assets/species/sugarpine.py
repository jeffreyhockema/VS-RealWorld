"""Sugar pine textures (docs/vegetation/species/sugarpine.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py sugarpine

Bark: thick, deeply furrowed into long scaly plates, dark purplish-brown with cinnamon-pink furrow bottoms. Wood: pale creamy heartwood,
near-white sapwood. Foliage: five-needle fascicles, long (about 7.5 cm) and wispy, in drooping tufts; the game tints them.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["sugarpine"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["sugarpine"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "sugarpine")
