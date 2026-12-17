"""Engelmann spruce textures (docs/vegetation/species/engelmannspruce.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py engelmannspruce

Bark: very thin, purplish-brown to russet, in small loose scales that flake to reddish patches. Wood: pale cream. Foliage: stiff,
sharp, four-angled needles pointing forward all round the twig, blue-green (grey here, tinted by the game).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["engelmannspruce"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["engelmannspruce"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "engelmannspruce")
