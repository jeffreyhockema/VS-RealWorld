"""Blue gum textures (docs/vegetation/species/eucalyptus.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py eucalyptus

Bark: smooth, shedding in long strips, so the trunk is patchy cream, grey-white and tan, with ribbons of loose brown bark
hanging from it (the base keeps a rough, stringy brown bark: not shown, one texture per species). Wood: hard, pale yellow-brown.
Leaves: adult leaves long, narrow, sickle-shaped, dull blue-green, hanging (grey here; the game tints them with the species'
own blue-green colour map, which keeps them the same all year).

Textures: the wood comes from the shared vanilla-based wood style, tools/assets/species/_woodstyle.py
(SPECIES["eucalyptus"]); make_tree.py then writes the leaves from _leafstyle.py (SPECIES["eucalyptus"]).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _woodstyle  # noqa: E402


def make(out):
    """Writes the species' wood textures into the folder out (make_tree.py adds the leaf textures)."""
    _woodstyle.write(Path(out), "eucalyptus")
