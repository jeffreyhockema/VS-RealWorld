"""Subalpine fir textures (docs/vegetation/species/subalpinefir.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py subalpinefir

Bark: thin, smooth pale grey with small dark resin blisters; shallow scaly fissures with age. Wood: pale straw, almost
white. Needles: 2-3 cm, blunt, flat, curving upward in a brush along the twig, blue-green with a silvery cast (a faint
blue cast in the grey, so the game's tint comes out blue-green).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["subalpinefir"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["subalpinefir"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "subalpinefir")
