"""Lodgepole pine textures (docs/vegetation/species/lodgepolepine.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py lodgepolepine

Bark: thin, fine scaly flakes (not ponderosa's big plates), orange- to purple-brown, grey where weathered. Wood: pale
yellowish-red heartwood, yellowish-white sapwood. Needles: 5-8 cm, two to a fascicle, stiff, yellow-green, sparse.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["lodgepolepine"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["lodgepolepine"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "lodgepolepine")
