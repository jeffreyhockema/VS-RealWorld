#!/usr/bin/env bash
# The implementation of tools/clientrig/queue.sh (that file is a thin wrapper: scripts are read while they run, so the
# real code lives here and queue.sh stays short).
# A shared queue of rig runs, so several sessions' in-game checks run back to back, up to two at a time (two lanes, see
# rig-locked.sh and queue-lanes.sh). Each request is its own rig run (rig-locked.sh: own build, own world), so one
# request that crashes the client cannot lose another's results.
#   tools/clientrig/queue.sh add <scenario.yaml> <out dir> <from> [world settings] [data folder] [KEY=VALUE ...]
#       from:           who asked (a session name), written into the result so the runner can tell it
#       world settings: REALWORLD_RIG_WORLD text, e.g. "realworldRadiusKm: '60', realworldRoads: 'true'" (default: the rig's)
#       data folder:    REALWORLD_RIG_DATA (default: the user's own %APPDATA% data, read only by the rig's copy rules)
#       KEY=VALUE:      more rig settings, e.g. REALWORLD_RIG_AUTOSAVE=0 (needed with /rwprogen) or REALWORLD_RIG_PLAYSTYLE=surviveandbuild
#   tools/clientrig/queue.sh list            pending requests, running ones (with their lane) and finished results
#   tools/clientrig/queue.sh run [min GB] [lane]
#                                            run pending requests in that lane (default 1), oldest first, until none is left
#                                            (requests added while it runs are picked up too). Refuses while a Vintage Story
#                                            client of the user's own runs (clients of the rig lanes do not count) or under
#                                            [min GB] of free memory (default 12; the 1000 km world needs 20+). Lane 2 and up
#                                            check the memory before every request, lane 1 only at the start.
# The queue lives outside the repository: %LOCALAPPDATA%/realworld-rig-queue/{pending,running,done,logs} (REALWORLD_RIG_QUEUE
# overrides the folder; tests only). A request is a copy of its scenario (later edits to the original do not change it) plus
# a .env file. A worker claims a request by moving its .env to running/ (of several workers only one move succeeds), then
# the yaml, then runs it and moves both to done/ with done/<id>.result. A request left in running/ whose lane is no longer
# working (a crashed worker) stays visible in `list`; to run it again move its .env and .yaml back to pending/.
# Rule for every session: keep the working tree building (rig-locked.sh --build-only) before you queue, because every run
# builds the shared working tree.
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
Q="${REALWORLD_RIG_QUEUE:-${LOCALAPPDATA:-$HOME}/realworld-rig-queue}"
mkdir -p "$Q/pending" "$Q/running" "$Q/done" "$Q/logs"
SELF="$ROOT/tools/clientrig/queue.sh"
cmd="${1:-list}"; shift || true

# prints how many Vintage Story clients are running that belong to nobody's rig lane (the user's own game): a client whose
# command line holds no rig root (realworld-clientrig... or REALWORLD_RIG_ROOT)
user_clients() {
  RW_ROOT="${REALWORLD_RIG_ROOT:+$(cygpath -w "$REALWORLD_RIG_ROOT" 2>/dev/null)}" powershell -NoProfile -c '
    $marks = @("realworld-clientrig"); if ($env:RW_ROOT) { $marks += $env:RW_ROOT.ToLower().TrimEnd("\") + "\" }
    @(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq "Vintagestory.exe" } | Where-Object {
      $c = if ($_.CommandLine) { ($_.CommandLine -replace "/", "\").ToLower() } else { "" }
      -not ($c -and ($marks | Where-Object { $c.Contains($_) }))
    }).Count' | tr -d '\r'
}
free_gb() { powershell -NoProfile -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)" | tr -d '\r'; }

case "$cmd" in
add)
  [ $# -ge 3 ] || { echo "usage: queue.sh add <scenario.yaml> <out dir> <from> [world settings] [data folder]" >&2; exit 2; }
  [ -f "$1" ] || { echo "no scenario file $1" >&2; exit 2; }
  id="$(date +%Y%m%d-%H%M%S)-$$-$(basename "$1" .yaml)"
  while [ -e "$Q/pending/$id.env" ] || [ -e "$Q/running/$id.env" ] || [ -e "$Q/done/$id.env" ]; do id="$id-$RANDOM"; done
  cp "$1" "$Q/pending/$id.yaml"
  # the .env is written under a temporary name and renamed, so a worker never claims a half-written request
  {
    printf 'OUT=%q\n' "$(realpath -m "$2")"
    printf 'FROM=%q\n' "$3"
    [ -n "${4:-}" ] && printf 'REALWORLD_RIG_WORLD=%q\n' "$4"
    [ -n "${5:-}" ] && printf 'REALWORLD_RIG_DATA=%q\n' "$5"
    shift 5 2>/dev/null || shift $#
    for kv in "$@"; do
      case "$kv" in REALWORLD_RIG_*=*) printf '%s=%q\nexport %s\n' "${kv%%=*}" "${kv#*=}" "${kv%%=*}" ;; *) echo "ignored (not REALWORLD_RIG_*=...): $kv" >&2 ;; esac
    done
  } > "$Q/pending/$id.env.tmp"
  mv "$Q/pending/$id.env.tmp" "$Q/pending/$id.env"
  echo "queued $id"
  ;;
list)
  echo "pending:"; for e in "$Q"/pending/*.env; do [ -f "$e" ] && ( . "$e"; echo "  $(basename "$e" .env)  ($FROM)" ); done
  echo "running:"
  for e in "$Q"/running/*.env; do
    [ -f "$e" ] || continue
    id="$(basename "$e" .env)"
    echo "  $id  ($( . "$e"; echo "$FROM" ))  $(tr '\n' ' ' < "$Q/running/$id.lane" 2>/dev/null)"
  done
  echo "done:";    for r in "$Q"/done/*.result; do [ -f "$r" ] && echo "  $(basename "$r" .result): $(tr '\n' ' ' < "$r")"; done; true
  ;;
run)
  MIN="${1:-12}"; LANE="${2:-${REALWORLD_RIG_LANE:-1}}"
  n="$(user_clients)"
  if [ "${n:-1}" != "0" ]; then echo "a Vintage Story client of the user's own is running: not starting" >&2; exit 3; fi
  FREE=$(free_gb)
  [ "${FREE:-0}" -ge "$MIN" ] || { echo "only ${FREE:-?} GB of memory free (need $MIN): not starting" >&2; exit 3; }
  first=1
  while :; do
    # lane 2 and up look at the memory again before each request (lane 1's own run is what the others have to leave room for)
    if [ "$first" = 0 ] && [ "$LANE" != 1 ]; then
      FREE=$(free_gb); [ "${FREE:-0}" -ge "$MIN" ] || { echo "lane $LANE: only ${FREE:-?} GB free (need $MIN): stopping" >&2; break; }
    fi
    first=0
    # claim the oldest request: the move of its .env is the claim, only one worker's move succeeds
    [ -n "${REALWORLD_RIG_STOP:-}" ] && [ -e "$REALWORLD_RIG_STOP" ] && { echo "== lane $LANE: stop file present, not claiming more"; break; }
    id=""
    for e in $(ls "$Q"/pending/*.env 2>/dev/null | sort); do
      cid="$(basename "$e" .env)"
      if mv "$e" "$Q/running/$cid.env" 2>/dev/null; then id="$cid"; break; fi
    done
    [ -n "$id" ] || break
    mv "$Q/pending/$id.yaml" "$Q/running/$id.yaml"
    e="$Q/running/$id.env"; y="$Q/running/$id.yaml"
    start=$(date +%s)
    echo "lane=$LANE since=$(date +%H:%M:%S)" > "$Q/running/$id.lane"
    # each request's settings stay inside its own subshell
    ( unset REALWORLD_RIG_WORLD REALWORLD_RIG_DATA REALWORLD_RIG_AUTOSAVE REALWORLD_RIG_PLAYSTYLE REALWORLD_RIG_MODCONFIG OUT FROM
      # shellcheck disable=SC1090
      . "$e"
      [ -n "${REALWORLD_RIG_WORLD:-}" ] && export REALWORLD_RIG_WORLD
      [ -n "${REALWORLD_RIG_DATA:-}" ] && export REALWORLD_RIG_DATA
      export REALWORLD_RIG_LANE="$LANE"
      echo "== claim lane $LANE $id for $FROM ($(date +%H:%M:%S)) -> $OUT"
      "$ROOT/tools/clientrig/rig-locked.sh" "$y" "$OUT" > "$Q/logs/$id.log" 2>&1; rc=$?   # on a timeout it stops the game it started
      # no $id/report.md (stopped by the time limit): keep the rig's own logs (the next run wipes them)
      if [ ! -f "$OUT/$id/report.md" ]; then
        if [ "$LANE" = 1 ]; then RUN="${REALWORLD_RIG_ROOT:-${LOCALAPPDATA:-$HOME}/realworld-clientrig}/run"
        else RUN="${REALWORLD_RIG_ROOT:-${LOCALAPPDATA:-$HOME}/realworld-clientrig-$LANE}/run"; fi
        mkdir -p "$OUT" && cp -r "$RUN/server/console.txt" "$RUN/bot" "$OUT/" 2>/dev/null && echo "no rig report (exit $rc): copied the server console and bot logs to $OUT"
        cp "$Q/logs/$id.log" "$OUT/rig-run.log" 2>/dev/null
      fi
      mins=$(( ($(date +%s) - start) / 60 ))
      printf 'from=%s exit=%s minutes=%s out=%s lane=%s\n' "$FROM" "$rc" "$mins" "$OUT" "$LANE" > "$Q/done/$id.result"
      echo "== finish lane $LANE $id exit=$rc minutes=$mins ($(date +%H:%M:%S))"
    )
    mv "$y" "$e" "$Q/done/" 2>/dev/null || { echo "could not move $id to done: stopping" >&2; break; }
    rm -f "$Q/running/$id.lane"
  done
  "$SELF" list
  ;;
*) echo "usage: queue.sh add|list|run" >&2; exit 2 ;;
esac
