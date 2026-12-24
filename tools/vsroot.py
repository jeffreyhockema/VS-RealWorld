"""Where Vintage Story is installed: env VINTAGE_STORY, else G:/Games/Vintagestory. Shared by the dev tools."""
import os
from pathlib import Path


def vs_root():
    return Path(os.environ.get("VINTAGE_STORY") or "G:/Games/Vintagestory")
