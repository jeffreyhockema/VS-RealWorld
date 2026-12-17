"""Mountain hemlock textures (docs/vegetation/species/mountainhemlock.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py mountainhemlock

Bark: thick, square-cracked into scaly plates, purplish-brown to grey, dark furrows. Wood: light reddish-brown with
paler sapwood. Needles: 1.3-2.5 cm, blunt, the same colour all round, standing out radially like a bottlebrush (short
shoots like stars), blue-green (a faint blue cast in the grey, so the game's tint comes out blue-green).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["mountainhemlock"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["mountainhemlock"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "mountainhemlock")
