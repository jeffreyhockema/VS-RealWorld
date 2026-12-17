"""Blue oak textures (docs/vegetation/species/blueoak.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py blueoak

Wood: from the shared vanilla-based wood style, tools/assets/species/_woodstyle.py (SPECIES["blueoak"]); make_tree.py then
writes the leaves from the shared leaf style, tools/assets/species/_leafstyle.py (SPECIES["blueoak"]).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "blueoak")
