#!/usr/bin/env bash
# Builds the mod and runs one rig scenario, so parallel workers share the build and take turns per lane
# (docs/VEGETATION.md, "Building and testing").
#   tools/clientrig/rig-locked.sh <scenario.yaml> <out dir> [extra rig.py args]
#   tools/clientrig/rig-locked.sh --build-only      (build under the build lock and print errors; no game)
# Lanes: two runs can be in the game at once, each in its own lane (REALWORLD_RIG_LANE, default 1):
#   lane 1: rig root %LOCALAPPDATA%/realworld-clientrig    port 42797   lock realworld-rig-lane1.lock
#   lane 2: rig root %LOCALAPPDATA%/realworld-clientrig-2  port 42798   lock realworld-rig-lane2.lock
# (REALWORLD_RIG_ROOT / REALWORLD_RIG_PORT override a lane's root and port.) A run holds its lane lock for the whole run.
# Build isolation: the machine-wide build lock (realworld-rig-build.lock) is held only while `dotnet build` runs and
# bin/Debug/Mods is copied to <rig root>/mods-snapshot; the game then runs from that snapshot, so a later build by another
# lane or session never changes the mods under a running client.
# Test hook (dry tests only, never launches the game): RIG_CMD="<command>" replaces dotnet build and rig.py; it is called
# as: $RIG_CMD <scenario> <out dir> <port> <mods snapshot dir>. RIG_BUILD_DIR replaces bin/Debug/Mods for the snapshot.
# The whole body is one { } group, so bash reads all of it before it runs: editing this file while a run waits for a
# lock does not break that run.
set -u
{
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BUILD_ONLY=0
if [ "${1:-}" = "--build-only" ]; then BUILD_ONLY=1; shift; else
  [ $# -ge 2 ] || { echo "usage: rig-locked.sh <scenario.yaml> <out dir> [rig.py args] | --build-only" >&2; exit 2; }
  [ -f "$1" ] || { echo "no scenario file $1" >&2; exit 2; }
  SCEN="$(realpath "$1")"; OUT="$(realpath -m "$2")"; shift 2
fi
LOCALBASE="${LOCALAPPDATA:-$HOME}"
LANE="${REALWORLD_RIG_LANE:-1}"
case "$LANE" in ''|*[!0-9]*|0) echo "bad REALWORLD_RIG_LANE '$LANE' (1, 2, ...)" >&2; exit 2 ;; esac
if [ "$LANE" = 1 ]; then LANE_ROOT="$LOCALBASE/realworld-clientrig"; else LANE_ROOT="$LOCALBASE/realworld-clientrig-$LANE"; fi
RIG_ROOT="${REALWORLD_RIG_ROOT:-$LANE_ROOT}"
export REALWORLD_RIG_ROOT="$RIG_ROOT"
PORT="${REALWORLD_RIG_PORT:-$((42796 + LANE))}"
LANE_LOCK="$LOCALBASE/realworld-rig-lane$LANE.lock"
BUILD_LOCK="$LOCALBASE/realworld-rig-build.lock"
# a lock holds an owner file: this shell's Windows process id and a token of its own
OWNER="$(cat /proc/$$/winpid 2>/dev/null || echo $$) $(date +%s)-$$-$RANDOM"
alive() { [ -n "$1" ] && tasklist //FI "PID eq $1" //NH 2>/dev/null | grep -q " $1 "; }
# acquire <lock dir> <stale after minutes> <name>
acquire() {
  local lock="$1" maxage="$2" name="$3" waited=0 held
  until mkdir "$lock" 2>/dev/null; do
    held="$(cat "$lock/owner" 2>/dev/null)"
    # a stale lock: its owner has exited, or it is older than $maxage minutes (a lock from before owner files has only
    # this rule)
    if { [ -n "$held" ] && ! alive "${held%% *}"; } || [ -n "$(find "$lock" -maxdepth 0 -mmin +"$maxage" 2>/dev/null)" ]; then
      # take it by renaming it (of several waiters only one rename succeeds), then make sure the lock renamed is the one
      # judged stale and not a fresh lock another waiter took in between; if it is fresh, put it back
      if mv "$lock" "$lock.stale.$$" 2>/dev/null; then
        if [ "$(cat "$lock.stale.$$/owner" 2>/dev/null)" = "$held" ]; then rm -rf "$lock.stale.$$"
        else mv "$lock.stale.$$" "$lock" 2>/dev/null || rm -rf "$lock.stale.$$"; fi
      fi
      continue
    fi
    [ $waited -eq 0 ] && echo "waiting for the $name lock ($lock)..."
    waited=1; sleep 5
  done
  echo "$OWNER" > "$lock/owner"
}
# release only a lock that is still this run's
release() { if [ "$(cat "$1/owner" 2>/dev/null)" = "$OWNER" ]; then rm -rf "$1"; fi; return 0; }
HB=""
trap '[ -n "$HB" ] && kill $HB 2>/dev/null; release "$BUILD_LOCK"; release "$LANE_LOCK"' EXIT

[ $BUILD_ONLY -eq 1 ] || acquire "$LANE_LOCK" 45 "rig lane $LANE"
# a heartbeat keeps this lane's lock fresh while the run lives: a run waiting for another project's lock for 45+ minutes was judged
# stale, a second run took the lane and wiped this run's folders under it (run 45546: server crashed, foreign logs in the report)
if [ $BUILD_ONLY -eq 0 ]; then
  ( while kill -0 $$ 2>/dev/null; do sleep 120; [ "$(cat "$LANE_LOCK/owner" 2>/dev/null)" = "$OWNER" ] && touch "$LANE_LOCK"; done ) >/dev/null 2>&1 &
  HB=$!
fi
acquire "$BUILD_LOCK" 20 "build"
cd "$ROOT" || exit 1
SNAP="$RIG_ROOT/mods-snapshot"
if [ -n "${RIG_CMD:-}" ]; then
  sleep "${RIG_FAKE_BUILD_SECONDS:-2}"   # (test: stands for the build, holding the build lock a moment)
  BUILT="${RIG_BUILD_DIR:-$ROOT/bin/Debug/Mods}"
else
  DOTNET="/c/Program Files/dotnet/dotnet.exe" # x64 SDK (PATH may give x86)
  BUILD_LOG="$(mktemp)"
  "$DOTNET" build > "$BUILD_LOG" 2>&1
  # a file deleted or renamed in the shared tree while MSBuild was copying it ("MSB3030: Could not copy ... it was not found") is a
  # race, not a broken build: when those are the only errors, build once more
  if ! grep -q "Build succeeded" "$BUILD_LOG" && grep -q "error MSB3030" "$BUILD_LOG" \
     && [ -z "$(grep -E " error " "$BUILD_LOG" | grep -v "error MSB3030" | head -1)" ]; then
    echo "build hit MSB3030 (a file vanished from the tree during the build): building once more"
    sleep 5; "$DOTNET" build > "$BUILD_LOG" 2>&1
  fi
  grep -E " error | warning CS|Build succeeded" "$BUILD_LOG" | sort -u | head -40
  # a failed build must not go on to test the previous build
  if ! grep -q "Build succeeded" "$BUILD_LOG"; then echo "BUILD FAILED (full log: $BUILD_LOG)"; exit 1; fi
  rm -f "$BUILD_LOG"
  BUILT="$ROOT/bin/Debug/Mods"
fi
if [ $BUILD_ONLY -eq 0 ]; then
  # this lane's own copy of the build: the build lock is released as soon as it is made
  mkdir -p "$RIG_ROOT" && rm -rf "$SNAP" && cp -r "$BUILT" "$SNAP" || { echo "could not copy the build to $SNAP" >&2; exit 1; }
fi
release "$BUILD_LOCK"
[ $BUILD_ONLY -eq 1 ] && exit 0

export REALWORLD_RIG_PARALLEL=1   # (rig.py waits only for clients that are not another rig lane's)
export VINTAGE_STORY="${VINTAGE_STORY:-G:\Games\Vintagestory}"
export REALWORLD_RIG_WORLD="${REALWORLD_RIG_WORLD:-realworldRadiusKm: '60', realworldRoads: 'true', realworldRailways: 'true', realworldRuins: 'true'}"
# Git Bash does not convert a path holding "~" for Windows programs: hand python Windows paths itself
win() { cygpath -m "$1"; }
PY="$(command -v python || command -v python3 || echo "$ROOT/tools/.venv/Scripts/python.exe")"
# lane 2 and up run the client from their own game folder (hard links, a patched pipe name): the client is single-instance
# machine-wide and a second one with -c would take over the first (lane-install.py)
if [ "$LANE" != 1 ] && [ -z "${RIG_CMD:-}" ]; then
  LANE_GAME="$("${PY:-python}" "$(cygpath -m "$ROOT/tools/clientrig/lane-install.py")" "$LANE" "$VINTAGE_STORY")" || { echo "could not make the game folder of lane $LANE" >&2; exit 1; }
  export VINTAGE_STORY="$LANE_GAME"
fi
# Other projects' sessions on this machine take %LOCALAPPDATA%\vs-client.lock (a directory: mkdir to take, rmdir to release,
# an owner file inside) before they start a Vintage Story client of their own. Wait while it is held, so our client never
# starts between their taking the lock and their client appearing (rig.py itself waits while a client not of a rig lane
# runs). At most 25 minutes, so this lane's lock (stale after 45) is never judged stale while we wait.
VS_LOCK="$LOCALBASE/vs-client.lock"
if [ -z "${RIG_CMD:-}" ] && [ -d "$VS_LOCK" ]; then
  echo "waiting for $VS_LOCK (held by: $(tr '\n' ' ' < "$VS_LOCK/owner" 2>/dev/null))..."
  w=0; while [ -d "$VS_LOCK" ] && [ $w -lt 1500 ]; do sleep 10; w=$((w + 10)); done
  [ -d "$VS_LOCK" ] && echo "still held after 25 minutes: going on (rig.py still waits for a running client)"
fi
T0="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
if [ -n "${RIG_CMD:-}" ]; then
  # shellcheck disable=SC2086
  timeout 7200 $RIG_CMD "$SCEN" "$OUT" "$PORT" "$SNAP"
else
  # (REALWORLD_RIG_BACKSTOP_S: a longer backstop for a `live` session)
  timeout "${REALWORLD_RIG_BACKSTOP_S:-7200}" "$PY" "$(win "$ROOT/tools/clientrig/rig.py")" --mods "$(win "$SNAP")" --port "$PORT" --scenario "$(win "$SCEN")" --out "$(win "$(realpath -m "$OUT")")" "$@"
fi
rc=$?
# keep the ShotBot log (it holds the "light ..." lines) beside the report, where rig.py writes it: <out>/<scenario name>/. The
# next run on this lane wipes it. After a timeout rig.py wrote no report at all, so keep the rig's own files there too
# (queue.sh run copies them to <out>/ itself, which is why a timed-out run's files used to land outside its subfolder).
if [ -z "${RIG_CMD:-}" ]; then
  RUN_SUB="$OUT/$(basename "$SCEN" .yaml)"; RUN_DIR="$RIG_ROOT/run"
  mkdir -p "$RUN_SUB/bot" 2>/dev/null
  cp "$RUN_DIR/bot/log.txt" "$RUN_SUB/bot/log.txt" 2>/dev/null
  if [ $rc -eq 124 ]; then
    cp "$RUN_DIR/server/console.txt" "$RUN_SUB/" 2>/dev/null
    cp "$RUN_DIR/bot/chat.txt" "$RUN_DIR/bot/commands.txt" "$RUN_DIR/bot/marks.txt" "$RUN_SUB/bot/" 2>/dev/null
    cp "$RUN_DIR/bot/"*.png "$RUN_SUB/" 2>/dev/null
    cp "$RUN_DIR/client/Logs/client-main.log" "$RUN_SUB/" 2>/dev/null
    cp "$RUN_DIR/server/Logs/server-main.log" "$RUN_SUB/server.log" 2>/dev/null
    echo "timed out after 25 minutes (exit 124): no report.md; the rig's files are in this folder. Split the scenario (docs/reviews/graphics/WORKFLOW.md)." > "$RUN_SUB/TIMEOUT.txt"
    echo "timed-out run: kept its bot log, console and shots in $RUN_SUB"
  fi
fi
# the time limit stops rig.py but not the game it started: stop this run's server and client only, the ones with this
# rig root's data folders on their command line that started after the run began (never the user's own game, which
# uses its default data folder, nor another rig root's)
if [ $rc -eq 124 ] && [ -z "${RIG_CMD:-}" ]; then
  echo "rig.py hit the time limit: stopping this run's server and client"
  RW_ROOT="$(cygpath -w "$RIG_ROOT")" RW_T0="$T0" powershell -NoProfile -c '
    $root = $env:RW_ROOT.ToLower().TrimEnd("\") + "\"; $t0 = ([datetime]$env:RW_T0).ToUniversalTime()
    Get-CimInstance Win32_Process | Where-Object {
      ($_.Name -eq "VintagestoryServer.exe" -or $_.Name -eq "Vintagestory.exe") -and $_.CommandLine -and
      ($_.CommandLine -replace "/", "\").ToLower().Contains($root) -and $_.CreationDate.ToUniversalTime() -ge $t0 } |
      ForEach-Object { Write-Output ("  stopping " + $_.Name + " " + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force }'
fi
exit $rc
}
