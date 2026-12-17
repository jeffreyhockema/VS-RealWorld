"""Pacific yew textures (docs/vegetation/species/pacificyew.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py pacificyew

Bark: very thin, papery, purplish scales flaking off to show rose-red inner bark. Wood: orange-red heartwood, yellow sapwood.
Needles: 1-3 cm, flat, soft, two-ranked in flat sprays, dark yellow-green; the game tints them.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["pacificyew"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["pacificyew"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "pacificyew")
