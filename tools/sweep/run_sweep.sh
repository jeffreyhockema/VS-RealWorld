#!/usr/bin/env bash
# Runs the scenario file(s) make_sweep.py wrote into <sweep dir> through tools/clientrig/rig-locked.sh, one after the other (each
# boots the world once, so each fits the lock script's 25 minute limit), then writes the report and contact sheets.
#   tools/sweep/run_sweep.sh <sweep dir>
# Refuses to start while a game client is running or when under 20 GB of memory is free (the 1000 km world takes about 24 GB).
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SW="$(realpath "$1")" || exit 2
[ -f "$SW/world.env" ] || { echo "no $SW/world.env: run make_sweep.py first" >&2; exit 2; }
if tasklist //FI "IMAGENAME eq Vintagestory.exe" 2>/dev/null | grep -qi vintagestory; then echo "a Vintage Story client is running: not starting" >&2; exit 3; fi
FREE=$(powershell -NoProfile -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)" | tr -d '\r')
[ "${FREE:-0}" -ge 20 ] || { echo "only ${FREE:-?} GB of memory free (need 20): not starting" >&2; exit 3; }
export REALWORLD_RIG_DATA="${REALWORLD_RIG_DATA:-D:/RealWorld/rig-sweep}"
export REALWORLD_RIG_WORLD="$(cat "$SW/world.env")"
start=$(date +%s)
for y in "$SW"/sweep*.yaml; do
  n="$(basename "$y" .yaml)"
  echo "== $n ($(date +%H:%M:%S))"
  "$ROOT/tools/clientrig/rig-locked.sh" "$y" "$SW/run-$n" || echo "rig exited with an error on $n (the report keeps what was captured)"
done
PY="$ROOT/tools/.venv/Scripts/python.exe"
"$PY" "$(cygpath -m "$ROOT/tools/sweep/summarize.py")" "$(cygpath -m "$SW")"
echo "total $(( ($(date +%s) - start) / 60 )) min"
