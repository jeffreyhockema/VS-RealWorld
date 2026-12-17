"""Where the two mods' assets live, for the asset tools (README.md, "Two mods").

    from mods import BASE, CONTENT, CONTENT_DOMAIN, MOD_ROOTS

Real World (mod id and asset domain realworld) is the framework: its assets are in assets/realworld/ at the repository's
root (slabs, road surfaces, rails, river water, the vegetation class table, the vanilla stand-in trees, the UI strings).
Real World Asset Pack (realworldassets) is the content: its 33 tree species, plants, colour maps and places are in
realworldassets/assets/realworldassets/, and every generator in tools/assets writes there.
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

BASE_ROOT = REPO
BASE_DOMAIN = "realworld"
BASE = BASE_ROOT / "assets" / BASE_DOMAIN

CONTENT_ROOT = REPO / "realworldassets"
CONTENT_DOMAIN = "realworldassets"
CONTENT = CONTENT_ROOT / "assets" / CONTENT_DOMAIN

# every mod of the repository, base first (the order the game loads them in: the content depends on the base)
MOD_ROOTS = [BASE_ROOT, CONTENT_ROOT]


def domain_of(root):
    """A mod's own asset domain: its modinfo.json's modid (the game names a mod's assets/<modid>/ folder after it)."""
    with open(Path(root) / "modinfo.json", encoding="utf-8") as f:
        return json.load(f)["modid"]


def assets_of(root):
    """A mod's own asset folder, assets/<modid>/."""
    return Path(root) / "assets" / domain_of(root)
