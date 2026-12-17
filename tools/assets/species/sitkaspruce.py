"""Sitka spruce textures (docs/vegetation/species/sitkaspruce.md). Run through make_tree.py.
Bark: thin, dark purplish-brown, broken into round scaly flakes, greyer where the flakes lift. Wood: cream to pale
yellow, a faint pink tinge, very fine rings. Needles: stiff, sharp, long (1.5-2.5 cm), standing out all round the twig
in radial bursts; the game tints them blue-green (climateDarkerPlantTint and a blue cast here).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["sitkaspruce"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["sitkaspruce"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "sitkaspruce")
