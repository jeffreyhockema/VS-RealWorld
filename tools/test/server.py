"""Headless test server for Real World.

Starts VintagestoryServer on a fresh world with the Real World play style and the mod from bin/Debug/Mods, runs console
commands, prints the log lines that matter, and stops the server.

    python tools/test/server.py --ordinary [--only realworldassets] [--also biomes.zip] ["/rw census 6" "wait:[census] animals"]
    python tools/test/server.py [--data DIR] [--keep] [--port 42851] [--seed 12345] [--wait 600] [cmd ...]

Each cmd is a server console line (e.g. "/rw pregen 6"). A cmd "wait:<text>" waits until a log line contains <text>;
"sleep:<seconds>" waits. Default commands: pregen 4 around spawn, stats, a 40 km model map.
Windows-only (VintagestoryServer.exe). Needs the Debug build first: dotnet build RealWorld.csproj (Debug).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def find_game():
    for p in (os.environ.get("VINTAGE_STORY"), r"G:\Games\Vintagestory", os.path.join(os.environ.get("APPDATA", ""), "Vintagestory")):
        if p and os.path.exists(os.path.join(p, "VintagestoryServer.exe")):
            return p
    sys.exit("Vintage Story not found: set VINTAGE_STORY")


class Server:
    def __init__(self, data, port, seed, extra_world="", play_style="realworld", mods=None):
        game = find_game()
        mods = mods or os.path.join(ROOT, "bin", "Debug", "Mods")
        if not os.path.isdir(mods):
            sys.exit("Mods folder not found (%s): build first: dotnet build RealWorld.csproj (Debug)" % mods)
        mods = mods.replace("\\", "/")
        cfg = ("{ Port: %d, WorldConfig: { Seed: '%s', WorldType: 'standard', PlayStyle: '%s', WorldConfiguration: { %s } } }"
               % (port, seed, play_style, extra_world))
        self.lines = []
        self.lock = threading.Lock()
        self.p = subprocess.Popen([os.path.join(game, "VintagestoryServer.exe"), "--dataPath", data, "--addModPath", mods, "--withconfig", cfg],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        buf = b""
        while True:
            ch = self.p.stdout.read(4096)
            if not ch:
                break
            buf += ch
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                s = line.decode("utf-8", "replace").rstrip("\r")
                with self.lock:
                    self.lines.append(s)
                if any(k in s for k in ("Real World", "Flora & Fauna", "[census]", "iomes", "rror", "xception", "pregen", "running", "Map written", "terrain:")):
                    print(s, flush=True)

    def wait(self, text, timeout, start=0):
        t0 = time.time()
        while time.time() - t0 < timeout:
            with self.lock:
                for s in self.lines[start:]:
                    if text in s:
                        return True
            if self.p.poll() is not None:
                return False
            time.sleep(0.5)
        return False

    def cmd(self, c):
        print(">>> " + c, flush=True)
        self.p.stdin.write((c + "\r\n").encode("utf-8"))
        self.p.stdin.flush()

    def stop(self):
        try:
            self.cmd("/stop")
            self.p.wait(120)
        except Exception:
            self.p.kill()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # (a character the console lacks would end the reading thread)
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None)
    ap.add_argument("--keep", action="store_true", help="keep the data folder (default: a fresh temp one, deleted after)")
    ap.add_argument("--port", type=int, default=42851)
    ap.add_argument("--seed", default="12345")
    ap.add_argument("--wait", type=int, default=900, help="seconds to wait for each wait: step")
    ap.add_argument("--world", default="", help="extra WorldConfiguration entries, e.g. \"realworldRadiusKm: '60'\"")
    ap.add_argument("--ordinary", action="store_true", help="an ordinary world (vanilla's Survive and build), not Real World's")
    ap.add_argument("--only", default="", help="only these of our mods, comma-separated (realworldassets: Flora & Fauna alone; none: only those of --also)")
    ap.add_argument("--also", default="", help="other mods' zips or folders, comma-separated (copied beside ours)")
    ap.add_argument("cmds", nargs="*")
    a = ap.parse_args()
    # a log line the console cannot encode (×, °) must not end the reader thread: the server would then block on a full pipe
    sys.stdout.reconfigure(errors="replace")
    data = os.path.normpath(a.data or tempfile.mkdtemp(prefix="rw-server-"))
    os.makedirs(data, exist_ok=True)
    # the server reads the baked cells from its own data path: link the real ones in
    real_cells = os.path.join(os.environ["APPDATA"], "VintagestoryData", "ModData", "realworld")
    target = os.path.join(data, "ModData", "realworld")
    if os.path.exists(real_cells) and not os.path.exists(target):
        os.makedirs(os.path.dirname(target), exist_ok=True)
        subprocess.call(["cmd", "/c", "mklink", "/J", target, real_cells], stdout=subprocess.DEVNULL)
    print("data:", data)
    # a copy of exactly the mods asked for, so a build meanwhile does not find them in use
    mods = os.path.join(data, "TestMods")
    shutil.rmtree(mods, ignore_errors=True)
    os.makedirs(mods)
    built = os.path.join(ROOT, "bin", "Debug", "Mods")
    for m in ([] if a.only == "none" else a.only.split(",") if a.only else os.listdir(built)):
        shutil.copytree(os.path.join(built, m), os.path.join(mods, m))
    for m in filter(None, a.also.split(",")):
        (shutil.copytree if os.path.isdir(m) else shutil.copy)(m, os.path.join(mods, os.path.basename(m)))
    srv = Server(data, a.port, a.seed, a.world, "surviveandbuild" if a.ordinary else "realworld", mods)
    try:
        if not srv.wait("Dedicated Server now running", 600):
            print("SERVER DID NOT START")
            print("\n".join(srv.lines[-60:]))
            return 1
        cmds = a.cmds or ["/rw census 6", "wait:[census] animals"] if a.ordinary else a.cmds or ["/rw pregen 4", "wait:pregen: 81/81", "/rw stats", "/rw map 40 40"]
        for c in cmds:
            if c.startswith("wait:"):
                if not srv.wait(c[5:], a.wait):
                    print("TIMEOUT waiting for", c[5:])
            elif c.startswith("sleep:"):
                time.sleep(float(c[6:]))
            else:
                mark = len(srv.lines)
                srv.cmd(c)
                time.sleep(2)
        time.sleep(3)
    finally:
        srv.stop()
        with open(os.path.join(data, "server-output.log"), "w", encoding="utf-8") as f:
            f.write("\n".join(srv.lines))
        print("full output:", os.path.join(data, "server-output.log"))
        if not a.keep and not a.data:
            # remove the junction first so the real cells are never touched
            if os.path.exists(target):
                os.rmdir(target)
            if not os.path.exists(target):
                shutil.rmtree(data, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
