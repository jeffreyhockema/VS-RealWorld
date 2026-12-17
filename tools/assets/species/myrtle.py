"""Oregon myrtle textures (docs/vegetation/species/myrtle.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py myrtle

Bark: thin, scaly, reddish-brown, continually shed (small plates, some freshly shed and lighter), grey-brown when young;
wood: golden to yellowish brown with smoky mottling ("myrtlewood"). Leaves: evergreen, thick, lance-shaped, entire, 5-15
cm, dark glossy green above (a dense dome), paler beneath; the game tints them (evergreen colour map).

Textures: the wood (bark, bark-h, bark2, bark2-h, log ends, debarked, planks, branch) comes from the shared vanilla-based
wood style, tools/assets/species/_woodstyle.py (SPECIES["myrtle"]); make_tree.py then writes the leaves from the shared
leaf style, tools/assets/species/_leafstyle.py (SPECIES["myrtle"]). Change the species' look there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "myrtle")
