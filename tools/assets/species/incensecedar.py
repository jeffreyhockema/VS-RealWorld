"""Incense-cedar textures (docs/vegetation/species/incensecedar.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py incensecedar

Bark: thick, fibrous, ridged, orange-brown (cinnamon) weathering grey-brown, with dark furrows, in long shreds. Wood: reddish-brown
heartwood, off-white sapwood. Foliage: scale-like leaves in flat, vertical, feathery sprays; the game tints them (bright green).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["incensecedar"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["incensecedar"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "incensecedar")
