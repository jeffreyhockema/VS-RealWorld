"""Helpers the client rig (tools/clientrig/rig.py) shares with the screenshot bot: the game paths, copying the
shotbot build into a Mods folder, saving a shot as png or jpg, and a contact sheet of shots.

The bot itself is ShotBot.cs (build it with `dotnet build tools/shotbot`); rig.py writes its commands and drives it.
"""
import filecmp
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("VINTAGE_STORY", os.path.join(os.environ.get("APPDATA", ""), "Vintagestory"))
CLIENT = os.path.join(GAME, "Vintagestory.exe")
SERVER = os.path.join(GAME, "VintagestoryServer.exe")
SHOTBOT_BUILD = os.path.join(HERE, "out", "Mods", "shotbot")


def ensure_shotbot(mods):
    src = SHOTBOT_BUILD
    if not os.path.exists(os.path.join(src, "shotbot.dll")):
        sys.exit("no shotbot build: run  %LOCALAPPDATA%/Microsoft/dotnet/dotnet.exe build tools/shotbot")
    dst = os.path.join(mods, "shotbot")
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(src):
        s, d = os.path.join(src, f), os.path.join(dst, f)
        # any difference, not only a newer source: the rig's mods snapshot is a fresh copy of bin/Debug/Mods, so a stale
        # shotbot there looked newer than this build and the client ran without the verbs added since (mammals run 62083:
        # `unknown command cmdseq`)
        if not os.path.exists(d) or not filecmp.cmp(s, d, shallow=False):
            shutil.copy2(s, d)


def save_shot(src, dst_stem, fmt_):
    from PIL import Image
    if fmt_ == "png":
        shutil.copyfile(src, dst_stem + ".png")
        stale, kept = dst_stem + ".jpg", dst_stem + ".png"
    else:
        Image.open(src).convert("RGB").save(dst_stem + ".jpg", quality=90)
        stale, kept = dst_stem + ".png", dst_stem + ".jpg"
    if os.path.exists(stale):
        os.remove(stale)  # an earlier run in the other format: the contact sheet would prefer it
    return kept


def make_sheet(folder, names, out, cols=3, w=640, h=360):
    """A contact sheet of the shots in folder, in the order given, with their names."""
    from PIL import Image, ImageDraw
    files = []
    for n in names:
        p = next((os.path.join(folder, n + e) for e in (".jpg", ".png") if os.path.exists(os.path.join(folder, n + e))), None)
        files.append((n, p))
    if not files:
        return None
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, (h + 20) * rows), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, (n, p) in enumerate(files):
        x, y = (i % cols) * w, (i // cols) * (h + 20)
        if p:
            sheet.paste(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), (x, y + 20))
        else:
            d.rectangle((x, y + 20, x + w - 1, y + 20 + h - 1), outline=(255, 0, 255))
            d.text((x + 8, y + 30), "MISSING", fill=(255, 0, 255))
        d.text((x + 4, y + 4), n, fill=(255, 255, 255))
    sheet.save(out, quality=88)
    return out
