"""Makes (or refreshes) the game folder of rig lane N >= 2 and prints its path.

Why: the VS client is single-instance machine-wide. At start it connects to the named pipe
"SingleInstanceVintageStoryWithUriScheme"; if some client already serves it and the new one has -c (connect), the new one
hands the address over and exits, and the running client leaves its world for the new server (VintagestoryLib.dll,
Vintagestory.Client.UriHandler / ClientProgram). There is no flag or setting for it. A lane's own copy of VintagestoryLib.dll
with the pipe name changed (same length: the last character becomes the lane number) makes that lane's clients a separate
single-instance group, so they never hand off to, or take over, another lane's or the user's client.
The folder (next to the real one: <game folder>/../realworld-vs-lane<N>) is made of hard links to the real install (no extra disk space, nothing under the install is changed) except
VintagestoryLib.dll, which is a patched copy (3 MB). It is rebuilt when the real VintagestoryLib.dll or Vintagestory.dll changes.
    python lane-install.py <lane> [game folder]      (game folder default: VINTAGE_STORY or %APPDATA%/Vintagestory)
"""
import os
import shutil
import sys

PIPE = "SingleInstanceVintageStoryWithUriScheme"


def stamp(game):
    return ";".join(f"{n}:{os.stat(os.path.join(game, n)).st_size}:{int(os.stat(os.path.join(game, n)).st_mtime)}"
                    for n in ("VintagestoryLib.dll", "Vintagestory.dll", "Vintagestory.exe"))


def main():
    lane = int(sys.argv[1])
    if not 2 <= lane <= 9:
        sys.exit("lane-install.py: lanes 2 to 9 only (lane 1 uses the real install)")
    game = os.path.normpath(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("VINTAGE_STORY") or os.path.join(os.environ["APPDATA"], "Vintagestory"))
    # beside the game folder (the same volume, so hard links work)
    dest = os.path.join(os.path.dirname(game), f"realworld-vs-lane{lane}")
    marker = os.path.join(dest, "lane-install.stamp")
    want = game + "|" + stamp(game)
    try:
        if open(marker, encoding="utf-8").read() == want:
            print(dest)
            return
    except OSError:
        pass
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    for root, dirs, files in os.walk(game):
        rel = os.path.relpath(root, game)
        os.makedirs(os.path.join(dest, rel), exist_ok=True)
        for f in files:
            src, dst = os.path.join(root, f), os.path.join(dest, rel, f)
            try:
                os.link(src, dst)
            except OSError:  # (another volume: copy)
                shutil.copy2(src, dst)
    lib = os.path.join(dest, "VintagestoryLib.dll")
    os.remove(lib)  # (a hard link: never write through it)
    data = open(os.path.join(game, "VintagestoryLib.dll"), "rb").read()
    old = PIPE.encode("utf-16le")
    new = (PIPE[:-1] + str(lane)).encode("utf-16le")
    if data.count(old) < 1:
        sys.exit("lane-install.py: the pipe name was not found in VintagestoryLib.dll (a new game version?)")
    with open(lib, "wb") as f:
        f.write(data.replace(old, new))
    with open(marker, "w", encoding="utf-8") as f:
        f.write(want)
    print(dest)


main()
