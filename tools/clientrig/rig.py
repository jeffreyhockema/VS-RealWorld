"""Client test rig: runs the real game client against a dedicated test server, off-screen, from a scenario file.

    python tools/clientrig/rig.py --mods bin/Debug/Mods --scenario tools/clientrig/scenarios/look.yaml
                                  [--seed 424242] [--port 42797] [--out review/clientrig/<date>] [--keep-open] [--dry-run]

Prefer tools/clientrig/rig-locked.sh (builds, takes the machine-wide lock, sets the world options). Needs PyYAML for
.yaml scenarios (tools/baker/requirements.txt). The game folder is VINTAGE_STORY (default %APPDATA%/Vintagestory); the
world's play style comes from REALWORLD_RIG_PLAYSTYLE (default realworld; surviveandbuild gives a vanilla world, for baselines), 
REALWORLD_RIG_VIEW=<blocks> raises the server's chunk radius and the client's view distance (showcase shots; default 128),
REALWORLD_RIG_AUTOSAVE=0 turns autosave off (for /rwprogen pregeneration: an autosave in the middle of one crashed the server's chunk
thread, in vanilla worlds too), its
settings from REALWORLD_RIG_WORLD (WorldConfiguration text, e.g. "realworldRadiusKm: '60', realworldRoads: 'true'"; temporal storms and
stability are off unless it names them).
The server's ModData/realworld is a junction to the rig's data, D:/RealWorld/rig-data (REALWORLD_RIG_DEFAULT_DATA; cells/<region>
junctions to the bakes), else to the player's own (%APPDATA%/VintagestoryData/ModData/realworld), or to
REALWORLD_RIG_DATA when that names a folder (a copy of the data, or an empty folder for the data download; the server
writes into it), and REALWORLD_RIG_MODCONFIG names a realworld.json to put in the server's ModConfig (e.g. a
DataBaseUrl on 127.0.0.1). REALWORLD_RIG_MODS names a Mods dir to run in place of --mods (a scratch build, e.g. the
two sides of an A/B comparison, queued with tools/clientrig/queue.sh, which passes no arguments). REALWORLD_RIG_SAVE names
a saved world (.vcdbs, closed) to load a copy of instead of making a new one; the seed and world settings are then the save's.
The client never takes over the screen: a plain window (gameWindowMode 0), moved off-screen once the world is in, never
activated, and a minimized window is never restored (docs/VEGETATION.md, "Building and testing").

The steps of a scenario (a YAML or JSON list; check one without launching anything with --dry-run):

    bot: <shotbot line>                 any shotbot command (cmd /rw tp ..., tp, look, ready, wait, shot, ...)
    cmd: /rw column 44.5 -123.2         a chat line from the client, then wait for its reply (shorthand for bot cmd + waitchat); fails when the game refuses it ("For help, type ...")
    server: <console line>              a line on the server console (commands run as the server; /time ...)
    expect_chat: <text>  [timeout=N]    a chat line (tags stripped, case ignored) containing text arrives; N seconds, default 15
    expect_log: <text>   [timeout=N]    a line of the server log or the client log contains text
    expect_no_startup_issues:           the client log has no "Captured N issues during startup"
    expect_no_log: <text>               no line of the server or client log contains text (case ignored unless text has a
                                        capital: "Exception" must not match the rig player's name, eXception386)
    expect_shot: <name>                 SHOTBOT_DIR/<name>.png exists and is bigger than 20 KB
    shot: <name>                        screenshot (a bot shot, with a pause for the frame to settle)
    sleep: <ms>                         wait
    note: <text>                        a line in the report
Any step may instead be a mapping: {expect_chat: "text", timeout: 70}, and may carry known: <finding> (a failure is then
reported as a known mod finding and does not fail the run).
"""
import argparse
import ctypes
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "shotbot"))
import batch  # noqa: E402  (make_sheet, save_shot, the game paths)

GAME = batch.GAME
CLIENT, SERVER = batch.CLIENT, batch.SERVER
RIG_ROOT = os.environ.get("REALWORLD_RIG_ROOT") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "realworld-clientrig")
MUTED = ("masterSoundLevel", "soundLevel", "entitySoundLevel", "ambientSoundLevel", "weatherSoundLevel", "musicLevel")


def running_clients():
    """Process ids of every game client (Vintagestory.exe) running on this machine. With REALWORLD_RIG_PARALLEL=1 (set by
    rig-locked.sh) the clients of rig lanes (command line holding a realworld-clientrig root) are left out: the other
    lane's client must not block this one; only a client of the user's own does."""
    if os.environ.get("REALWORLD_RIG_PARALLEL") == "1":
        try:
            ps = ('Get-CimInstance Win32_Process | Where-Object { $_.Name -eq "Vintagestory.exe" -and '
                  '-not ($_.CommandLine -and ($_.CommandLine -replace "/", "\\").ToLower().Contains("realworld-clientrig")) } | '
                  'ForEach-Object { $_.ProcessId }')
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            return []
        return [l.strip() for l in out.splitlines() if l.strip().isdigit()]
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Vintagestory.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [line.split('","')[1] for line in out.splitlines() if line.lower().startswith('"vintagestory.exe"')]


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# Time spent waiting for another project's lock is not the run's: the 25-minute limit counts the rest. (Another project holds
# vs-client.lock for its whole run, and a wait for it inside the old `timeout 1500` cost a pinnipeds run its limit with no client.)
RUN_LIMIT_S = int(os.environ.get("REALWORLD_RIG_LIMIT_MIN") or 25) * 60   # REALWORLD_RIG_LIMIT_MIN: a longer limit (showcase runs with long view distances)
_T_START = time.time()
_WAIT = {"total": 0.0, "since": None, "notes": []}


def waited_s():
    return _WAIT["total"] + (time.time() - _WAIT["since"] if _WAIT["since"] else 0.0)


def lock_owner(path):
    try:
        with open(os.path.join(path, "owner"), errors="replace") as f:
            return f.read().strip().lstrip("\ufeff")[:160] or "?"
    except OSError:
        return "?"


class LockWait:
    """with LockWait("vs-client.lock", path): ... marks the time as waiting (not counted against the limit) and logs each minute."""
    def __init__(self, name, path):
        self.name, self.path, self.t0, self.last = name, path, time.time(), 0

    def __enter__(self):
        _WAIT["since"] = self.t0
        return self

    def tick(self):
        m = int((time.time() - self.t0) // 60)
        if m > self.last or m == 0 and self.last == 0 and time.time() - self.t0 < 6:
            self.last = max(m, self.last)
            log(f"waiting for {self.name} held by {lock_owner(self.path)} ({m} min so far; not counted against the run's time limit)")

    def __exit__(self, *a):
        dt = time.time() - self.t0
        _WAIT["total"] += dt
        _WAIT["since"] = None
        if dt >= 5:
            note = f"waited {dt / 60:.1f} min for {self.name} (held by {lock_owner(self.path) if os.path.isdir(self.path) else 'a run that has ended'})"
            _WAIT["notes"].append(note)
            log(note)


def start_watchdog():
    """The run's own time limit (RUN_LIMIT_S of active time, lock waits left out): exits 124 like `timeout` did, so rig-locked.sh
    stops this run's game. rig-locked.sh keeps a long outer `timeout` only as a backstop."""
    def watch():
        while True:
            time.sleep(10)
            if time.time() - _T_START - waited_s() > RUN_LIMIT_S:
                log(f"time limit: {RUN_LIMIT_S // 60} minutes of run time (plus {waited_s() / 60:.1f} min waiting for locks); stopping")
                os._exit(124)
    threading.Thread(target=watch, daemon=True).start()


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""



TAGS = re.compile(r"<[^>]+>")


def clean(s):
    return TAGS.sub("", s).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")


# ---------------------------------------------------------------- windows

user32 = ctypes.windll.user32
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetShellWindow.restype = wintypes.HWND
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
ENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE = 0x1, 0x4, 0x10
user32.GetForegroundWindow.restype = wintypes.HWND


def windows_of(pid):
    """(hwnd, title) of the visible top-level windows of a process."""
    found = []

    def cb(hwnd, _):
        p = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            found.append((hwnd, buf.value))
        return True

    user32.EnumWindows(ENUMPROC(cb), 0)
    return found


def move_offscreen(pid, timeout=20, restore_to=None):
    """HARD RULE: call this only once the world is in (the level has finalized, ready.txt exists), always with SWP_NOACTIVATE, and
    follow it with the focus handed to the shell. A move during the loading screen crashed a client (vanilla shader error,
    2026-10-25), and a window left on-screen takes the user's keyboard. Never minimize the window, and never restore a
    minimized one (it would pop up on the user's screen): a minimized client is left alone and reported (False).
    Moves the client's window to x = -4000 without activating it, hands focus back. True if it is off-screen, not
    minimized and without focus.
    """
    t0 = time.time()
    while time.time() - t0 < timeout:
        wins = windows_of(pid)
        if wins:
            hwnd = max(wins, key=lambda w: len(w[1]))[0]
            if user32.IsIconic(hwnd):
                log("the client window is minimized: not restoring it (it would pop up on screen); shots will fail until it is restored off-screen")
                return False
            # left of the whole virtual screen (a monitor to the left of the primary would show x = -4000)
            vx, vw = user32.GetSystemMetrics(76), user32.GetSystemMetrics(78)
            x = min(-4000, vx - 2000)
            user32.SetWindowPos(hwnd, 0, x, 200, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
            target = restore_to if restore_to else user32.GetShellWindow()
            user32.SetForegroundWindow(target)
            if user32.GetForegroundWindow() == hwnd:
                user32.SetForegroundWindow(user32.GetShellWindow())
            time.sleep(0.5)
            r = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            iconic = bool(user32.IsIconic(hwnd))
            has_focus = user32.GetForegroundWindow() == hwnd
            log(f"window moved off-screen: left {r.left}, iconic {iconic}, still foreground {has_focus}")
            return (r.right < vx) and not iconic and not has_focus
        time.sleep(0.5)
    return False


def kill_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


# ---------------------------------------------------------------- server

class Server:
    def __init__(self, mods, data, port, seed):
        self.lines, self.lock, self.ready = [], threading.Lock(), threading.Event()
        world = os.environ.get("REALWORLD_RIG_WORLD", "")
        # no temporal storms or stability loss: a "/time setmonth" jump runs past the first storm and its red overlay covers every shot
        for key, value in (("temporalStorms", "off"), ("temporalStability", "false")):
            if key not in world:
                world = ("%s: '%s', %s" % (key, value, world)).rstrip(", ")
        # REALWORLD_RIG_VIEW=<blocks> (showcase screenshots): the server sends chunks that far (MaxChunkRadius, default 12 chunks =
        # 384 blocks, which cut every vista short) and the client starts at that view distance
        radius = ", MaxChunkRadius: %d" % -(-int(os.environ["REALWORLD_RIG_VIEW"]) // 32) if os.environ.get("REALWORLD_RIG_VIEW") else ""
        cfg = "{ Port: %d%s, WorldConfig: { Seed: '%s', WorldType: 'standard', PlayStyle: '%s', WorldConfiguration: { %s } } }" % (port, radius, seed, os.environ.get("REALWORLD_RIG_PLAYSTYLE", "realworld"), world)
        if os.environ.get("REALWORLD_RIG_SAVE"):
            # an existing world: always a copy of it, so the save named is never written to
            save = os.path.join(data, "Saves", "loaded.vcdbs")
            os.makedirs(os.path.dirname(save), exist_ok=True)
            shutil.copyfile(os.environ["REALWORLD_RIG_SAVE"], save)
            cfg = "{ Port: %d%s, WorldConfig: { SaveFileLocation: '%s' } }" % (port, radius, save.replace("\\", "/"))
        if os.environ.get("REALWORLD_RIG_AUTOSAVE") != "1":
            # no autosave (REALWORLD_RIG_AUTOSAVE=1 turns it back on): every autosave pauses the server and resumes it with "A client
            # reconnected, resuming game calendar", which starts a calendar that /time stop had stopped (plates fell from 201 to 92 over
            # a run); one in the middle of a long /rwprogen pregeneration also stalls the server's chunk thread and stops it
            with open(os.path.join(data, "servermagicnumbers.json"), "w") as f:
                # (a showcase session needs a kilometre of land at each stop: six worldgen threads instead of one)
                f.write('{ "ServerAutoSave": 86400%s }' % (', "MaxWorldgenThreads": 6, "ChunksColumnsToRequestPerTick": 16'
                                                           if os.environ.get("REALWORLD_RIG_SHOWCASE") == "1" else ""))
        self.out = open(os.path.join(data, "console.txt"), "w", encoding="utf-8")
        self.p = subprocess.Popen([SERVER, "--dataPath", data, "--addModPath", mods, "--withconfig", cfg], cwd=GAME,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for raw in iter(self.p.stdout.readline, b""):
            s = raw.decode("utf-8", "replace").rstrip()
            with self.lock:
                self.lines.append(s)
            self.out.write(s + "\n")
            self.out.flush()
            if "Dedicated Server now running" in s:
                self.ready.set()

    def cmd(self, c):
        with self.lock:
            self.lines.append(">>> " + c)
        self.p.stdin.write((c + "\r\n").encode("utf-8"))
        self.p.stdin.flush()

    def text(self):
        with self.lock:
            return "\n".join(self.lines)

    def stop(self):
        try:
            self.cmd("/stop")
            self.p.wait(120)
        except Exception:  # noqa: BLE001
            kill_tree(self.p.pid)


# ---------------------------------------------------------------- setup

def prepare_client_data(data):
    os.makedirs(data, exist_ok=True)
    shutil.rmtree(os.path.join(data, "Logs"), ignore_errors=True)
    src = os.path.join(os.environ.get("APPDATA", ""), "VintagestoryData", "clientsettings.json")
    if not os.path.exists(src):
        sys.exit(f"no clientsettings.json at {src}; run the game once")
    with open(src, encoding="utf-8-sig") as f:
        s = json.load(f)
    s.setdefault("stringListSettings", {})["modPaths"] = ["Mods"]
    ints = s.setdefault("intSettings", {})
    ints["viewDistance"] = int(os.environ.get("REALWORLD_RIG_VIEW") or 128)
    # a rig client must start beside another one (another lane's, or the user's): without this it shows a "Multiple
    # Instances" box and waits for someone to click it (the game's Mutex "Vintagestory"). Handing a connect address to a
    # running client is a second, separate check: lane-install.py gives lanes 2 and up their own pipe name for that.
    s.setdefault("boolSettings", {})["multipleInstances"] = True
    # always a plain window, whatever the player uses: a fullscreen client takes over the screen, minimizes itself when it
    # loses focus (and then every screenshot fails), and cannot be moved off-screen
    ints["gameWindowMode"] = 0
    ints["screenWidth"], ints["screenHeight"] = 1920, 1080
    for k in MUTED:
        ints[k] = 0
    if os.environ.get("REALWORLD_RIG_GUISCALE"):
        # the GUI scale (clientsettings floatSettings.guiScale), for checking dialogs at 1.5 or 2 on 1080p
        s.setdefault("floatSettings", {})["guiScale"] = float(os.environ["REALWORLD_RIG_GUISCALE"])
    if os.environ.get("REALWORLD_RIG_SHOWCASE"):
        # showcase screenshots: the game's default colours, not the player's own taste (sepia 0.31 and extra contrast 0.5 made every
        # forest of the 2026-12-16 ModDB runs a dark olive), and the detail settings turned up
        f = s.setdefault("floatSettings", {})
        f["sepiaLevel"], f["extraContrastLevel"], f["lodBias"], f["lodBiasFar"] = 0.2, 0.0, 1.0, 1.0
        ints["shadowMapQuality"], ints["ssaoQuality"], ints["godRays"] = 4, 2, 1
        ints["chunkVerticesUploadRateLimiter"] = 0
    if os.environ.get("REALWORLD_RIG_UNCAPPED"):
        # frame-rate measurements (shotbot's `fps`): a vsync or fps cap hides the cost of a level behind the cap
        ints["vsyncMode"] = 0
        ints["maxFps"] = 1000
    with open(os.path.join(data, "clientsettings.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)


def has_build(mods):
    """Real World or, for runs without it, Flora & Fauna alone."""
    return any(os.path.exists(os.path.join(mods, m, "modinfo.json")) for m in ("realworld", "realworldassets"))


def prepare_mods(mods, root):
    """The client's mods dir gets the shotbot beside the builds. The server gets a dir with every mod build in it but the
    shotbot (a client mod): Real World and, when it is there, Real World Asset Pack (the default bin/Debug/Mods has both).
    For Real World alone, pass --mods a folder holding only a copy of realworld/ (a later --mods wins over
    rig-locked.sh's)."""
    if not has_build(mods):
        sys.exit(f"no realworld build in {mods}")
    dll = os.path.join(batch.SHOTBOT_BUILD, "shotbot.dll")
    src = os.path.join(REPO, "tools", "shotbot", "ShotBot.cs")
    # rebuilt when the source is newer: a dll built once and kept missed verbs added later (camyaw ran as a no-op)
    if not os.path.exists(dll) or os.path.getmtime(src) > os.path.getmtime(dll):
        log("building the shotbot")
        # the x64 SDK first: on PATH, Git Bash can find the x86 dotnet, which has no SDKs
        x64 = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "dotnet", "dotnet.exe")
        dn = x64 if os.path.exists(x64) else (shutil.which("dotnet") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "dotnet", "dotnet.exe"))
        subprocess.run([dn, "build", os.path.join(REPO, "tools", "shotbot"), "-nologo", "-clp:NoSummary"], check=True)
    batch.ensure_shotbot(mods)
    smods = os.path.join(root, "servermods")
    shutil.rmtree(smods, ignore_errors=True)
    for name in sorted(os.listdir(mods)):
        if name != "shotbot" and os.path.exists(os.path.join(mods, name, "modinfo.json")):
            shutil.copytree(os.path.join(mods, name), os.path.join(smods, name))
        elif name.lower().endswith(".zip"):
            # a zipped mod: unpacked into the run's server mods (the folder name is the zip's), never ignored silently
            try:
                with zipfile.ZipFile(os.path.join(mods, name)) as z:
                    if "modinfo.json" not in z.namelist():
                        raise ValueError("no modinfo.json at the zip's top level")
                    z.extractall(os.path.join(smods, name[:-4]))
            except Exception as e:
                sys.exit(f"cannot unpack zipped mod {name} in {mods}: {e}. Unpack it into a folder holding modinfo.json, or remove the zip.")
            log("unpacked zipped mod " + name)
    log("server mods: " + ", ".join(sorted(os.listdir(smods))))
    return smods


# ---------------------------------------------------------------- the run

LOGIN_LOCK = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "realworld-rig-login.lock")


def take_login_lock(maxwait=900):
    """Machine-wide, one rig client logs in at a time: two clients started in the same second with the same account were told
    "Bad game session, try relogging" by the server (whales run 49602, lagomorphs 47411). A directory made atomically; a lock older
    than 6 minutes is taken as stale. Released when this client is in the world (or has failed): release_login_lock()."""
    end = time.time() + maxwait
    with LockWait("the rig login lock", LOGIN_LOCK) as w:
        while True:
            try:
                os.mkdir(LOGIN_LOCK)
                with open(os.path.join(LOGIN_LOCK, "owner"), "w") as f:
                    f.write(f"{os.getpid()} {int(time.time())} lane root {RIG_ROOT}\n")
                return True
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(LOGIN_LOCK) > 360:
                        shutil.rmtree(LOGIN_LOCK, ignore_errors=True)
                        continue
                except OSError:
                    continue
            if time.time() > end:
                log("login lock still held after %d s: going on without it" % maxwait)
                return False
            w.tick()
            time.sleep(3)


def release_login_lock():
    try:
        with open(os.path.join(LOGIN_LOCK, "owner")) as f:
            mine = f.read().startswith(f"{os.getpid()} ")
        if mine:
            shutil.rmtree(LOGIN_LOCK, ignore_errors=True)
    except OSError:
        pass


VS_LOCK = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "vs-client.lock")


def take_vs_lock(maxwait=5400):
    """The other projects' protocol (%LOCALAPPDATA%\\vs-client.lock: mkdir to take, an owner file inside, rmdir to release) before
    anyone starts a Vintage Story client: a client started while another one runs hands its arguments to it and exits with code 0
    (and the running one leaves its world), so rig and other projects take the lock for the seconds of a start. Not taken after
    maxwait: the caller goes on (the running-client check still applies)."""
    end = time.time() + maxwait
    with LockWait("vs-client.lock", VS_LOCK) as w:
        while True:
            try:
                os.mkdir(VS_LOCK)
                with open(os.path.join(VS_LOCK, "owner"), "w") as f:
                    f.write(f"realworld rig {RIG_ROOT} {time.strftime('%Y-%m-%d %H:%M:%S')} pid {os.getpid()}\n")
                return True
            except FileExistsError:
                pass
            except OSError:
                return False
            if time.time() > end:
                log("vs-client.lock still held after %d s: going on without it" % maxwait)
                return False
            w.tick()
            time.sleep(5)


def wait_vs_free(maxwait=5400):
    """Before the server starts: wait (without taking it) until vs-client.lock is free, so a lane stuck behind another project's long
    run holds no server and starts its timer only when it can go on."""
    if not os.path.isdir(VS_LOCK):
        return
    end = time.time() + maxwait
    with LockWait("vs-client.lock", VS_LOCK) as w:
        while os.path.isdir(VS_LOCK) and time.time() < end:
            w.tick()
            time.sleep(10)


def release_vs_lock():
    try:
        with open(os.path.join(VS_LOCK, "owner"), errors="replace") as f:
            mine = f"pid {os.getpid()}" in f.read()
        if mine:
            shutil.rmtree(VS_LOCK, ignore_errors=True)
    except OSError:
        pass


class Run:
    def __init__(self, a):
        self.a = a
        self.root = os.path.join(RIG_ROOT, "run")
        self.botdir = os.path.join(self.root, "bot")
        self.sdata = os.path.join(self.root, "server")
        self.cdata = os.path.join(self.root, "client")
        self.steps = []
        self.notes = []
        self.time_set = self.time_stopped = None   # the scenario's last /time set <t> and stop (True) / start (False)
        self.time_resumed = 0
        self.weather = {}      # the scenario's last /weather set <pattern>, setev <event>, setprecip <n>
        self.moved = False     # teleported since the weather was last re-applied
        self.marks = 0
        self.chat_off = 0
        self.player = None
        self.srv = self.client = None
        self.crash = None

    # -- bot
    def bot(self, line, timeout=90):
        """Appends a line (and a mark behind it); waits until the bot has done both."""
        self.marks += 1
        tag = f"__s{self.marks}__"
        for attempt in range(20):
            try:
                with open(os.path.join(self.botdir, "commands.txt"), "a", encoding="utf-8") as f:
                    f.write(line + "\nmark " + tag + "\n")
                break
            except PermissionError:
                # the client holds the file for a moment while it reads it (4 steps in 3700 failed so in one long run)
                if attempt == 19:
                    raise
                time.sleep(0.1)
        end = time.time() + timeout
        while time.time() < end:
            if tag in read(os.path.join(self.botdir, "marks.txt")):
                return True
            if self.client.poll() is not None:
                self.crash = self.crash or f"the client exited (code {self.client.returncode}) during: {line}"
                return False
            time.sleep(0.3)
        return False

    def chat_text(self):
        return read(os.path.join(self.botdir, "chat.txt"))

    def chat_since(self):
        # (the bot's own "#mark" lines are not chat)
        return chr(10).join(l for l in clean(self.chat_text()[self.chat_off:]).splitlines() if not l.startswith("#mark"))

    def mark_chat(self):
        self.chat_off = len(self.chat_text())

    def client_log(self):
        if self.client is None:
            return ""   # our client never started: whatever is in the folder is not ours
        return self.own(os.path.join(self.cdata, "Logs", "client-main.log"))

    def own(self, path):
        """The file's text only when it was written during this run (a log of another session's earlier run is not ours)."""
        try:
            if os.path.getmtime(path) < getattr(self, "t_start", 0) - 2:
                return ""
        except OSError:
            return ""
        return read(path)

    def server_log(self):
        return self.own(os.path.join(self.sdata, "Logs", "server-main.log")) + "\n" + (self.srv.text() if self.srv else "")

    # -- start up
    def start(self):
        a = self.a
        wait_vs_free()   # first of all: a lane stuck behind another project's long run starts (and wipes) nothing until it can go on
        self.t_start = time.time()
        link = os.path.join(self.sdata, "ModData", "realworld")
        if os.path.exists(link):
            os.rmdir(link)  # the junction to the real data: removed first, so the rmtree below never reaches the data
        if os.path.exists(link):
            raise RuntimeError("could not remove the data junction " + link)
        shutil.rmtree(self.root, ignore_errors=True)
        for d in (self.botdir, self.sdata):
            os.makedirs(d, exist_ok=True)
        # a previous run's frames and status must never be taken for this run's (an rmtree that failed on a locked file is silent)
        for f in glob.glob(os.path.join(self.botdir, "*")):
            try:
                shutil.rmtree(f) if os.path.isdir(f) else os.remove(f)
            except OSError as e:
                raise RuntimeError(f"cannot clear the previous run's file {f}: {e}")
        # the rig's own data (D:/RealWorld/rig-data: cells/us-or, us-wa, us-ca are junctions to the three bakes), so the player's
        # %APPDATA% data folder can be what a player has (the mod's own download) without changing what rig runs read
        own = os.environ.get("REALWORLD_RIG_DEFAULT_DATA", "D:/RealWorld/rig-data")
        real = os.environ.get("REALWORLD_RIG_DATA") or (own if os.path.isdir(os.path.join(own, "cells")) else
                                                        os.path.join(os.environ["APPDATA"], "VintagestoryData", "ModData", "realworld"))
        if not os.path.isdir(real):
            raise RuntimeError(f"no baked map data at {real}; run the baker (tools/baker/README.md) or play once so the mod creates it")
        os.makedirs(os.path.dirname(link), exist_ok=True)
        subprocess.call(["cmd", "/c", "mklink", "/J", os.path.normpath(link), os.path.normpath(real)], stdout=subprocess.DEVNULL)
        self.notes.append("server data folder" + (" (REALWORLD_RIG_DATA)" if os.environ.get("REALWORLD_RIG_DATA") else "") + ": " + real)
        modcfg = os.environ.get("REALWORLD_RIG_MODCONFIG")
        if modcfg:
            os.makedirs(os.path.join(self.sdata, "ModConfig"), exist_ok=True)
            shutil.copyfile(modcfg, os.path.join(self.sdata, "ModConfig", "realworld.json"))
            self.notes.append("server ModConfig/realworld.json (REALWORLD_RIG_MODCONFIG): " + modcfg)
        prepare_client_data(self.cdata)
        smods = prepare_mods(a.mods, self.root)
        # the mods the server loads: copied just now, after any wait, and checked (a server without them dies in selectPlayStyle)
        mods_in = [n for n in os.listdir(smods) if os.path.exists(os.path.join(smods, n, "modinfo.json"))]
        if "realworld" not in mods_in and "realworldassets" not in mods_in:
            raise RuntimeError(f"the server mods folder {smods} holds no realworld mod (has: {mods_in}); the mods snapshot {a.mods} was empty or being rewritten")
        log("starting the server")
        self.srv = Server(smods, self.sdata, a.port, a.seed)
        # watch the server while it starts: an exit or a server-crash.log fails the run at once with the crash's first lines
        t_srv = time.time()
        while not self.srv.ready.wait(2):
            crash_log = os.path.join(self.sdata, "Logs", "server-crash.log")
            code = self.srv.p.poll()
            if code is not None or (os.path.exists(crash_log) and os.path.getmtime(crash_log) >= t_srv - 2):
                time.sleep(1)
                first = read(crash_log).strip().splitlines()[:8] if os.path.exists(crash_log) else self.srv.text().strip().splitlines()[-8:]
                raise RuntimeError(f"the server {'exited (code %s)' % code if code is not None else 'wrote server-crash.log'} while starting: " + " | ".join(l.strip() for l in first))
            if time.time() - t_srv > 600:
                raise RuntimeError("the server did not come up in 10 minutes; see " + os.path.join(self.sdata, "console.txt"))
        log("server ready")
        self.fore = user32.GetForegroundWindow()  # (the user's terminal: focus goes back to it)
        env = dict(os.environ, SHOTBOT_DIR=self.botdir)
        args = [CLIENT, "--dataPath", self.cdata, "--addModPath", a.mods, "-c", f"localhost:{a.port}"]
        # The game client is single-instance: a second Vintagestory.exe hands its arguments to the one already running
        # (which then leaves its own server for ours) and exits with code 0. Wait for any other client (another rig,
        # another session) to close first.
        # one client logs in at a time machine-wide (take_login_lock). A start is also taken under vs-client.lock with no other client
        # running; a client that nevertheless exits at once with code 0 (it handed itself to another running client: the single-instance
        # pipe) is relaunched once that client is gone, and "Bad game session" (another client of the same account logged in in the same
        # moment) relaunches the client at once instead of waiting out the 15 minutes. Up to 5 attempts.
        have_lock = take_login_lock()
        try:
            for attempt in range(1, 6):
                have_vs = take_vs_lock()
                try:
                    t_wait = time.time()
                    with LockWait("another game client to close (single-instance)", "-") as w:
                        while running_clients():
                            if time.time() - t_wait > 5400:
                                raise RuntimeError("another game client kept running for 90 minutes; it would be taken over by ours")
                            w.tick()
                            time.sleep(5)
                    log("starting the client" + ("" if attempt == 1 else f" (attempt {attempt})") + " (its window takes focus once; it is moved off-screen when the world has loaded)")
                    log0 = self.client_log(); bad0 = log0.count("Bad game session")
                    self.client = subprocess.Popen(args, env=env, cwd=GAME, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    # in the world = the bot has written ready.txt (the level finalized; status.txt only appears after its first command)
                    t0 = time.time()
                    why = None
                    while time.time() - t0 < 900:
                        if have_vs and time.time() - t0 > 25:
                            release_vs_lock(); have_vs = False   # (the client has taken its pipe by now)
                        if self.client.poll() is not None:
                            if self.client.returncode == 0 and time.time() - t0 < 90 and not os.path.exists(os.path.join(self.botdir, "ready.txt")):
                                why = "the client exited at once with code 0 (handed itself to another running client)"
                                break
                            raise RuntimeError(f"the client exited (code {self.client.returncode}) before the world loaded; {self.crash_info()}")
                        if os.path.exists(os.path.join(self.botdir, "ready.txt")):
                            break
                        if self.crash_info():
                            raise RuntimeError("the client crashed while loading; " + self.crash)
                        cl = self.client_log()
                        if cl.count("Bad game session") > bad0 or (len(cl) < len(log0) and "Bad game session" in cl):   # (a new log file starts again)
                            why = "login refused (Bad game session)"
                            break
                        time.sleep(1)
                    else:
                        raise RuntimeError("the client did not reach the world in 15 minutes")
                finally:
                    if have_vs:
                        release_vs_lock()
                if why is None:
                    break
                if self.client.poll() is None:
                    kill_tree(self.client.pid)
                self.notes.append(f"client start attempt {attempt}: {why}; relaunched")
                log(f"{why}; relaunching")
                time.sleep(8 + 7 * attempt)
            else:
                raise RuntimeError("the client could not be started or logged in in 5 attempts (last: " + str(why) + ")")
        finally:
            if have_lock:
                release_login_lock()
        log("the client is in the world")
        time.sleep(6)
        if not move_offscreen(self.client.pid, restore_to=getattr(self, "fore", None)):
            self.notes.append("WARNING: the window could not be confirmed off-screen, not minimized and without focus")
        self.find_player()
        if self.player:
            self.srv.cmd("/op " + self.player)
            time.sleep(1.5)
        else:
            self.notes.append("WARNING: no player name found in the server log; /op not sent")
        self.bot("closeguis")
        self.mark_chat()

    def crash_info(self):
        for p in glob.glob(os.path.join(self.cdata, "Logs", "*crash*")):
            self.crash = self.crash or "client crash log: " + p
            return self.crash
        return None

    def find_player(self):
        text = self.server_log()
        for pat in (r"identification\. Name: (\S+)", r"(\S+) \[[^\]]*\] joins", r"(\S+) joins", r"Player (\S+) joined", r"(\S+) \[[^\]]*\] .*?joined"):
            m = re.search(pat, text)
            if m:
                self.player = m.group(1)
                log("player " + self.player)
                return

    # -- steps
    def run_step(self, n, step):
        items = dict(step)
        timeout = items.pop("timeout", None)
        known = items.pop("known", None)
        kind, text = next(iter(items.items()))
        text = "" if text is None else str(text)
        m = re.search(r"\s+timeout=(\d+)\s*$", text)
        if m:
            timeout = int(m.group(1))
            text = text[:m.start()]
        t0 = time.time()
        try:
            self.reapply_time()
            if kind == "shot":
                self.reapply_weather()
            ok, detail = self.do(kind, text, timeout)
            self.note_time(kind, text)
            self.note_weather(kind, text)
        except Exception as e:  # noqa: BLE001
            ok, detail = False, "error: %r" % e
        if not ok and known:
            detail = "KNOWN MOD FINDING (" + str(known) + "): " + detail
        self.steps.append(dict(n=n, kind=kind, text=text, ok=ok, known=bool(known) and not ok, detail=detail, secs=time.time() - t0))
        log(f"step {n} {kind}: {text}  ->  {'ok' if ok else ('KNOWN' if known else 'FAIL')} {detail}")

    RESUMED = "resuming game calendar"

    def note_time(self, kind, text):
        """Remembers the scenario's last /time set and /time stop|start (any step kind, chained commands too)."""
        if kind not in ("bot", "cmd", "server"):
            return
        found = re.findall(r"/time\s+(set\s+\S+|stop|start)\b", text)
        if not found:
            return
        for f in found:
            if f.startswith("set"):
                self.time_set = f.split(None, 1)[1]
            else:
                self.time_stopped = f == "stop"
        self.time_resumed = self.server_log().count(self.RESUMED)

    def note_weather(self, kind, text):
        """Remembers the scenario's /weather set|setev|setprecip, and whether the player has teleported since."""
        if kind not in ("bot", "cmd", "server"):
            return
        for verb, arg in re.findall(r"/weather\s+(set|seti|setev|setevr|setprecip)\s+(\S+)", text):
            self.weather["set" if verb.startswith("seti") or verb == "set" else verb] = arg
            self.moved = False
        if re.search(r"/weather\s+setprecipa\b", text):
            self.weather.pop("setprecip", None)
        if self.weather and re.search(r"/(rw\s+tp|tp|teleport)\b", text):
            self.moved = True

    def reapply_weather(self):
        """Weather is simulated per region (512 blocks) and a region first loaded after the scenario's /weather set has a random
        pattern, event (heavythunder) and rain: walking north along the lagomorph plots blended in clouds 0 -> 78% and 73%
        precipitation, so the plates went from grey 210 to 103 with identical block light. Before a shot taken after a teleport,
        set the scenario's weather again for the regions loaded by now (clear sky: also no event, no rain). A scenario that never sets weather is left alone."""
        if not self.weather or not self.moved:
            return
        self.moved = False
        w = dict(self.weather)
        if w.get("set", "").startswith("clearsky"):
            # a clear scenario means no event and no rain: regions loaded since carry their own random thunder and 73% precipitation
            w.setdefault("setev", "noevent")
            w.setdefault("setprecip", "-1")   # not 0: that still leaves half the rain clouds (cloudiness = value + 0.5)
        if "set" in w:
            self.bot("cmd /weather set " + w["set"], 30)   # as the player: `set` = every loaded region; `seti`/`setir` change only the current one
        for verb in ("setev", "setevr", "setprecip"):
            if verb in w:
                self.bot(f"cmd /weather {verb} {w[verb]}", 30)
        time.sleep(3.0)   # the clouds blend over a couple of seconds
        log("re-applied the weather after a teleport: " + str(self.weather))

    def reapply_time(self):
        """A server pause/resume (autosave, a rejoin) logs "A client reconnected, resuming game calendar" and restarts a calendar
        that /time stop had stopped, so the light drifts plot by plot. After such a line, re-send the scenario's own time state.
        A scenario that never sets the time is left alone."""
        if self.time_set is None and self.time_stopped is None:
            return
        n = self.server_log().count(self.RESUMED)
        if n <= self.time_resumed:
            return
        self.time_resumed = n
        if self.time_set is not None:
            self.srv.cmd("/time set " + self.time_set)
            time.sleep(0.5)
        if self.time_stopped is not None:
            self.srv.cmd("/time stop" if self.time_stopped else "/time start")
        time.sleep(0.5)
        self.notes.append(f"re-applied the time state (set {self.time_set}, {'stopped' if self.time_stopped else 'running'}) after a calendar resume")
        log("calendar resumed by the server: re-applied " + str(self.time_set) + (" + stop" if self.time_stopped else ""))

    def do(self, kind, text, timeout):
        if self.client.poll() is not None:
            self.crash = self.crash or self.crash_info() or f"the client exited (code {self.client.returncode}) before step: {kind} {text}"
            return False, "the client is not running"
        if kind == "bot":
            return self.bot(text, timeout or 90), ""
        if kind == "cmd":
            self.mark_chat()
            ok = self.bot("cmd " + text, 30)
            got = self.bot("waitchat " + str((timeout or 15) * 1000), 40 + (timeout or 15)) and bool(self.chat_since().strip())
            reply = self.chat_since()
            # the game ends every command error with "For help, type /help <command>": a refused command is a failed step
            refused = "For help, type" in reply
            ok = ok and got and not refused
            return ok, ("REFUSED " if refused else "reply: " if got else "NO REPLY ") + " | ".join(reply.strip().splitlines()[:3])[:300]
        if kind == "server":
            self.srv.cmd(text)
            time.sleep(1.0)
            return True, ""
        if kind == "expect_chat":
            needle = text.lower()
            end = time.time() + (timeout or 15)
            while time.time() < end:
                since = self.chat_since()
                for line in since.splitlines():
                    if needle in line.lower():
                        raw = self.chat_text()
                        k = raw.find(line.strip()[:20], self.chat_off)
                        k = raw.find(chr(10), k) if k >= 0 else -1
                        if k >= 0:
                            self.chat_off = k + 1
                        return True, line.strip()[:200]
                if self.client.poll() is not None:
                    return False, "the client exited"
                time.sleep(0.5)
            return False, "no such chat line; chat was: " + " | ".join(self.chat_since().strip().splitlines()[-4:])[:300]
        if kind == "expect_log":
            needle = text.lower()
            end = time.time() + (timeout or 15)
            while True:
                for name, body in (("server", self.server_log()), ("client", self.client_log())):
                    for line in body.splitlines():
                        if needle in line.lower() and not line.startswith(">>>"):
                            return True, f"{name}: {line.strip()[:200]}"
                if time.time() > end:
                    return False, "not in the server or client log"
                time.sleep(1)
        if kind == "expect_no_startup_issues":
            issues = self.startup_issues()
            if not issues:
                return True, "0 captured issues"
            first = next((r.strip() for r in issues[0][1] if "Exception" in r or "Error" in r), "")
            return False, f"Captured {issues[0][0]} issues during startup; first: {first[:200]}"
        if kind == "expect_no_log":
            smart = text != text.lower()
            needle = text if smart else text.lower()
            for name, body in (("server", self.server_log()), ("client", self.client_log())):
                bush = False
                for line in body.splitlines():
                    # two lanes writing the same second's screenshot name: the game logs this pair, ShotBot retakes the shot
                    # (a shot it could not retake has no file, so its own step fails); not a mod exception
                    if "Screenshot failed" in line or re.search(r"cannot access the file '[^']*\.png'", line):
                        continue
                    # vanilla's race: a wild berry bush's mesh puts its texture into the block atlas from the tesselation
                    # thread while the atlas grows (TextureAtlasManager.AllocateTextureSpace, index out of range); seen with
                    # vanilla bushes in other projects' runs too. The pair (the bush line, then its "Exception: Index was out
                    # of range") is not a mod exception; it still shows under the report's client error lines
                    if "OnTesselation() of block entity Vintagestory.GameContent.BlockEntityWildFruitingBush" in line:
                        bush = True
                        continue
                    if bush and "] Exception: Index was out of range" in line:
                        bush = False
                        continue
                    bush = False
                    if needle in (line if smart else line.lower()) and not line.startswith(">>>"):
                        return False, f"{name}: {line.strip()[:200]}"
            return True, ""
        if kind in ("expect_shot", "shot"):
            if kind == "shot":
                self.bot("wait 700")
                if not self.bot("shot " + text, 60):
                    return False, "the bot did not finish the shot"
                time.sleep(0.5)
            p = os.path.join(self.botdir, text + ".png")
            # ShotBot moves the frame in about 2.5 s after the key press, later while another lane holds the screenshot
            # folder's lock: wait for the file (up to 25 s) instead of failing a shot that lands a moment later
            deadline = time.time() + (25 if kind == "shot" else 0)
            size = os.path.getsize(p) if os.path.exists(p) else 0
            while size <= 20 * 1024 and time.time() < deadline:
                time.sleep(0.5)
                size = os.path.getsize(p) if os.path.exists(p) else 0
            return size > 20 * 1024, f"{size // 1024} KB"
        if kind == "sleep":
            time.sleep(float(text) / 1000)
            return True, ""
        if kind == "live":
            return self.live(float(text or 30))
        if kind == "note":
            self.notes.append(text)
            return True, ""
        return False, "unknown step kind " + kind

    def live(self, idle_min):
        """Interactive session: steps ("kind: text", one per line) are read from <run>/live.txt as they are appended and each result
        goes to <run>/live-out.txt, until a line "end" or idle_min minutes without one. tools/clientrig/live.py is the other end:
        scouting a camera spot takes seconds this way instead of a whole run per try."""
        path, outp = os.path.join(self.root, "live.txt"), os.path.join(self.root, "live-out.txt")
        open(outp, "w").close()
        open(path, "w").close()
        log("live session: append steps to " + path)
        done, n, last = 0, 0, time.time()
        while time.time() - last < idle_min * 60:
            if self.client.poll() is not None:
                return False, "the client exited"
            lines = read(path).split("\n")[:-1]   # whole lines only
            if len(lines) <= done:
                time.sleep(0.2)
                continue
            for line in lines[done:]:
                done += 1
                last = time.time()
                line = line.strip()
                if line == "end":
                    return True, f"{n} live steps"
                k, _, v = line.partition(":")
                if k.strip() not in KINDS - {"live"}:
                    res = "FAIL unknown step: " + line
                else:
                    n += 1
                    self.run_step(f"live{n}", {k.strip(): v.strip()})
                    s = self.steps[-1]
                    res = ("ok " if s["ok"] else "FAIL ") + s["detail"].replace("\n", " ")
                with open(outp, "a", encoding="utf-8") as f:
                    f.write(res + "\n")
                last = time.time()
        return True, f"idle for {idle_min:g} min; {n} live steps"

    # -- end
    def finish(self, keep_open):
        if keep_open:
            log("--keep-open: leaving the client and server running (client pid %s, server pid %s)"
                % (self.client and self.client.pid, self.srv and self.srv.p.pid))
            return
        if self.client and self.client.poll() is None:
            kill_tree(self.client.pid)
        if self.srv and self.srv.p.poll() is None:
            self.srv.stop()
            if self.srv.p.poll() is None:
                kill_tree(self.srv.p.pid)

    def startup_issues(self):
        lines = self.client_log().splitlines()
        out = []
        for i, line in enumerate(lines):
            m = re.search(r"Captured (\d+) issues? during startup", line)
            if m:
                rest = lines[i + 1:i + 41]
                end = next((k for k, r in enumerate(rest) if "=====" in r), len(rest))
                out.append((int(m.group(1)), rest[:end]))
        return out

    @staticmethod
    def error_lines(text, limit=60):
        out = []
        for line in text.splitlines():
            if re.search(r"\[(Error|Fatal)\]|Exception", line) and "Captured" not in line:
                out.append(line.strip()[:300])
        return out[:limit]


def load_scenario(path):
    with open(path, encoding="utf-8") as f:
        body = f.read()
    if path.lower().endswith((".yaml", ".yml")):
        import yaml
        data = yaml.safe_load(body)
    else:
        data = json.loads(body)
    meta = {}
    if isinstance(data, dict):
        meta, data = data, data.get("steps", [])
    steps = []
    for s in data:
        if isinstance(s, str):
            k, _, v = s.partition(":")
            s = {k.strip(): v.strip()}
        steps.append(s)
    return meta, steps


KNOWN_KEY = "known"  # a step may carry known: <finding>; if it fails it is reported as a known mod finding and does not fail the run
KINDS = {"bot", "cmd", "server", "expect_chat", "expect_log", "expect_no_log", "expect_no_startup_issues", "expect_shot",
         "shot", "sleep", "note", "live"}
NEEDS_TEXT = KINDS - {"expect_no_startup_issues", "note"}


def validate(steps):
    """Problems in a scenario, without launching anything."""
    problems, shots = [], set()
    for n, st in enumerate(steps, 1):
        if not isinstance(st, dict):
            problems.append(f"step {n}: not a mapping: {st!r}")
            continue
        extra = [k for k in st if k not in ("timeout", "known")]
        if len(extra) != 1:
            problems.append(f"step {n}: needs exactly one step key, has {extra}")
            continue
        kind, text = extra[0], st[extra[0]]
        text = "" if text is None else str(text).strip()
        if kind not in KINDS:
            problems.append(f"step {n}: unknown step kind {kind!r}")
            continue
        if kind in NEEDS_TEXT and not text:
            problems.append(f"step {n}: {kind} needs a value")
        if kind == "sleep" and not re.fullmatch(r"\d+(\.\d+)?", text):
            problems.append(f"step {n}: sleep wants milliseconds")
        if kind in ("cmd", "server") and not text.startswith("/"):
            problems.append(f"step {n}: {kind} line should start with /: {text!r}")
        if kind == "shot":
            shots.add(re.sub(r"\s+timeout=\d+$", "", text))
        if kind == "expect_shot" and re.sub(r"\s+timeout=\d+$", "", text) not in shots:
            problems.append(f"step {n}: expect_shot {text!r} has no earlier shot step")
    return problems


def write_report(run, meta, name, out, boot_error):
    os.makedirs(out, exist_ok=True)
    shots = []
    names = [s["text"] for s in run.steps if s["kind"] in ("shot", "expect_shot")]
    for text in names:
        src = os.path.join(run.botdir, text + ".png")
        if os.path.exists(src):
            batch.save_shot(src, os.path.join(out, text), "png")
            if text not in shots:
                shots.append(text)
    # frames the bot took by itself (`bot: mega <name>`, `bot: shot <name>`, a scenario's bot lines): copied as they are, full
    # size; left in the lane's bot folder they were wiped by its next run (the moddb landscape runs of 2026-12-16 lost all)
    for src in glob.glob(os.path.join(run.botdir, "*.png")):
        base = os.path.splitext(os.path.basename(src))[0]
        if base not in names:
            try:
                shutil.copyfile(src, os.path.join(out, base + ".png"))
            except OSError as e:
                run.notes.append(f"bot frame {base} not copied: {e}")
    try:
        sheet = batch.make_sheet(out, shots, os.path.join(out, "sheet.jpg")) if shots else None
    except Exception as e:  # noqa: BLE001
        sheet = None
        run.notes.append("no contact sheet: %r" % e)
    chat = os.path.join(run.botdir, "chat.txt")
    if run.client is not None and os.path.exists(chat):
        shutil.copyfile(chat, os.path.join(out, "chat.txt"))
    clog, slog = run.client_log(), run.server_log()
    with open(os.path.join(out, "client-main.log"), "w", encoding="utf-8") as f:
        f.write(clog)
    with open(os.path.join(out, "server.log"), "w", encoding="utf-8") as f:
        f.write(slog)
    failed = [s for s in run.steps if not s["ok"] and not s.get("known")]
    known = [s for s in run.steps if s.get("known")]
    issues = run.startup_issues()
    lines = [f"# Client rig: {name}", "", str(meta.get("description", "")), "",
             f"Run {time.strftime('%Y-%m-%d %H:%M:%S')}, build `{run.a.mods}`, seed {run.a.seed}, port {run.a.port}, player {run.player}.", ""]
    if boot_error:
        lines += ["## Did not run", "", boot_error, ""]
    if run.crash:
        lines += ["## CRASH", "", run.crash, "", "The Vintage Story crash reporter window may still be open on the desktop.", ""]
    lines += [f"## Steps: {len(run.steps) - len(failed) - len(known)} passed, {len(failed)} failed, {len(known)} known mod findings", "",
              "| # | step | result | secs | detail |", "|---|---|---|---|---|"]
    for s in run.steps:
        d = s["detail"].replace("|", "/").replace("\n", " ")
        lines.append(f"| {s['n']} | `{s['kind']}: {s['text']}` | {'ok' if s['ok'] else ('KNOWN' if s.get('known') else '**FAIL**')} | {s['secs']:.1f} | {d} |")
    lines += ["", "## Client startup issues", ""]
    if not issues:
        lines.append("None captured (no \"Captured N issues during startup\" line in client-main.log).")
    for n, rest in issues:
        lines += [f"**Captured {n} issues during startup.** The log after it:", "", "```"] + [r[:260] for r in rest] + ["```", ""]
    errs = run.error_lines(slog)
    lines += ["", "## Server error lines", ""] + ((["```"] + errs + ["```"]) if errs else ["None."])
    cerrs = run.error_lines(clog)
    lines += ["", "## Client error lines", ""] + ((["```"] + cerrs + ["```"]) if cerrs else ["None."])
    if run.notes:
        lines += ["", "## Notes", ""] + [f"- {n}" for n in run.notes]
    if sheet:
        lines += ["", "## Screenshots", "", "![sheet](sheet.jpg)", ""] + [f"- {s}" for s in shots]
    lines += ["", "## Chat log", "", "```"] + [clean(x) for x in run.chat_text().splitlines()][-200:] + ["```", ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return failed, issues


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mods", default=None, help="the Mods dir holding realworld/ (tools/locked.sh mod <tag>)")
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--seed", default="424242")
    ap.add_argument("--port", type=int, default=42797)
    ap.add_argument("--out", default=None)
    ap.add_argument("--keep-open", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="validate the scenario and print its steps; launches nothing")
    a = ap.parse_args()
    meta, steps = load_scenario(a.scenario)
    problems = validate(steps)
    if a.dry_run:
        for n, st in enumerate(steps, 1):
            print(n, st)
        for p in problems:
            print("PROBLEM:", p)
        if a.mods and not has_build(a.mods):
            print(f"PROBLEM: no realworld build in {a.mods}")
            problems.append("mods")
        print("scenario ok" if not problems else f"{len(problems)} problem(s)")
        sys.exit(1 if problems else 0)
    # a queued run (queue.sh passes settings, not arguments) names other builds this way; it wins over --mods
    if os.environ.get("REALWORLD_RIG_MODS"):
        a.mods = os.environ["REALWORLD_RIG_MODS"]
    if os.environ.get("REALWORLD_RIG_SEED"):   # a queued run's world seed (queue.sh passes no arguments)
        a.seed = os.environ["REALWORLD_RIG_SEED"]
    if not a.mods:
        sys.exit("--mods is required")
    if not os.path.exists(CLIENT):
        sys.exit(f"no game at {GAME}: set VINTAGE_STORY to the Vintage Story folder")
    if problems:
        sys.exit("scenario problems:\n  " + "\n  ".join(problems))
    a.mods = os.path.abspath(a.mods)
    name = os.path.splitext(os.path.basename(a.scenario))[0]
    base = a.out or os.path.join(REPO, "review", "clientrig", time.strftime("%Y-%m-%d"))
    out = os.path.join(os.path.abspath(base), name)
    run = Run(a)
    start_watchdog()
    boot_error = None
    failed = []
    try:
        run.start()
        for n, step in enumerate(steps, 1):
            run.run_step(n, step)
        time.sleep(1)
    except Exception as e:  # noqa: BLE001
        boot_error = repr(e)
        log("FAILED: " + boot_error)
    finally:
        try:
            run.notes.extend(_WAIT["notes"])
            failed, _ = write_report(run, meta, name, out, boot_error)
        except Exception as e:  # noqa: BLE001
            log("report failed: %r" % e)
            failed = [1]
        finally:
            run.finish(a.keep_open)
    log(f"report: {os.path.join(out, 'report.md')}")
    sys.exit(1 if (failed or boot_error or run.crash) else 0)


if __name__ == "__main__":
    main()
