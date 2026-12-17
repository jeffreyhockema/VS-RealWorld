"""Western larch textures (docs/vegetation/species/westernlarch.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py westernlarch

Bark: reddish-brown, scaly when young, thick with large flaky plates and fresh cinnamon flaking when mature. Wood: the densest Northwest
conifer, reddish-brown heartwood, narrow yellowish sapwood. Foliage: soft needles in rosettes on spur shoots, light green; deciduous, so
the season colour map (seasonalLarch) turns them gold in autumn.

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["westernlarch"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["westernlarch"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "westernlarch")
