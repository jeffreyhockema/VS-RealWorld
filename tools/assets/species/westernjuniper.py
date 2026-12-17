"""Western juniper textures (docs/vegetation/species/westernjuniper.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py westernjuniper

Bark: shreddy vertical ribbons, shallow furrows, reddish-brown weathering to grey-brown. Wood: pinkish-orange to reddish
heartwood, pale sapwood. Foliage: scale-like, pressed to the twig, dense grey-green with small gaps, with pale
blue-grey berries (greyscale here, so they read as a light bloom through the game's tint).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["westernjuniper"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["westernjuniper"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "westernjuniper")
