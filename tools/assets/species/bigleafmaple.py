"""Bigleaf maple textures (docs/vegetation/species/bigleafmaple.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py bigleafmaple

Bark: grey to reddish brown with interlacing ridges and furrows (vanilla maple's bark recoloured warmer), with mats of
moss and licorice fern (green patches) on the trunk. Wood: light reddish-brown heartwood, pale sapwood. Leaves: the
largest of any maple, 20-30 cm, five deeply cut lobes, so the leaf shapes here are about twice the size of vanilla's;
grey, the game tints them. The autumn colour is yellow to gold, not red, so the birch colour map is used.

Textures: the wood (bark, bark-h, bark2, bark2-h, bark3, bark3-h, log ends, debarked, planks, branch; bark3 is the third,
moss-covered bark alternate of the spec's "mossyBark", 2026-12-12: the westside's mossy maples) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["bigleafmaple"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["bigleafmaple"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "bigleafmaple")
