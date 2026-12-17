#!/usr/bin/env bash
# The runner of the shared rig queue: keeps up to N lane workers busy (default 2), each one `queue.sh run <min GB> <lane>`,
# so two rig runs are in the game at once. Run it in the background, one instance only:
#   tools/clientrig/queue-lanes.sh [lanes=2]
# Stop it with the stop file (it lets the runs in progress finish, claims nothing new, then exits):
#   touch "$REALWORLD_RIG_STOP"        default: %LOCALAPPDATA%/realworld-rig-queue/queue-lanes.stop   (delete it before a restart)
# Logs one line per claim and per finish ("== claim lane 2 <id> for <from> ..." / "== finish lane 2 <id> exit=0 ..."), plus
# a line when a lane could not start (the user's own game is running, or too little free memory). Lane 1 starts with
# 10 GB free (REALWORLD_LANE1_MIN_GB), lane 2 and up with 12 GB (REALWORLD_LANEN_MIN_GB).
# Lane workers refuse to start only while a Vintage Story client of the user's own runs; the clients of the lanes never
# block each other (see queue.sh, rig-locked.sh). REALWORLD_RIG_QUEUE overrides the queue folder (tests only).
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
LANES="${1:-2}"
Q="${REALWORLD_RIG_QUEUE:-${LOCALAPPDATA:-$HOME}/realworld-rig-queue}"
export REALWORLD_RIG_STOP="${REALWORLD_RIG_STOP:-$Q/queue-lanes.stop}"
MIN1="${REALWORLD_LANE1_MIN_GB:-10}"; MINN="${REALWORLD_LANEN_MIN_GB:-12}"
POLL="${REALWORLD_LANES_POLL:-30}"
mkdir -p "$Q/pending"
declare -A pid next
echo "$(date +%H:%M:%S) queue-lanes: $LANES lane(s), queue $Q, stop file $REALWORLD_RIG_STOP"
while [ ! -e "$REALWORLD_RIG_STOP" ]; do
  now=$(date +%s)
  for lane in $(seq 1 "$LANES"); do
    if [ -n "${pid[$lane]:-}" ] && kill -0 "${pid[$lane]}" 2>/dev/null; then continue; fi
    [ "${next[$lane]:-0}" -le "$now" ] || continue
    ls "$Q"/pending/*.env >/dev/null 2>&1 || continue
    if [ "$lane" = 1 ]; then min="$MIN1"; else min="$MINN"; fi
    ( "$ROOT/tools/clientrig/queue.sh" run "$min" "$lane" 2>&1 | grep --line-buffered -E "^==|not starting|stopping|could not|no rig report" ) &
    pid[$lane]=$!
    next[$lane]=$(( now + 60 ))   # a worker that exits at once (refused) is tried again in a minute, not at every poll
    sleep 5                        # (lanes start a few seconds apart)
  done
  sleep "$POLL"
done
echo "$(date +%H:%M:%S) queue-lanes: stop file present, waiting for the runs in progress"
wait
echo "$(date +%H:%M:%S) queue-lanes: stopped"
