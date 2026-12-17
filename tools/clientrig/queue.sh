#!/usr/bin/env bash
# Shared rig queue: add <scenario.yaml> <out dir> <from> [world] [data] [KEY=VALUE ...] | list | run [min GB] [lane]
# Usage and the queue layout are in queue-impl.sh (this wrapper stays short because bash reads a script while it runs).
# `add` first runs scenariocheck.py (every entity a scenario spawns must exist) and shapecheck.py (no animation key at or past its frame count, which crashes the client), here and not in queue-impl.sh, which running workers are reading.
if [ "${1:-}" = add ] && [ -f "${2:-}" ]; then
  d="$(dirname "$0")"; mods="${REALWORLD_RIG_MODS:-}"
  for kv in "$@"; do case "$kv" in REALWORLD_RIG_MODS=*) mods="${kv#*=}" ;; esac; done
  py="$d/../.venv/Scripts/python.exe"; [ -x "$py" ] || py=python
  "$py" "$d/scenariocheck.py" "$2" ${mods:+--mods "$mods"} || { echo "queue.sh: scenario refused (unknown entity code above); fix it, or skip this check with REALWORLD_RIG_NOCHECK=1" >&2; [ -n "${REALWORLD_RIG_NOCHECK:-}" ] || exit 1; }
  "$py" "$d/shapecheck.py" --scenario "$2" || { echo "queue.sh: refused, a shape above would crash the client; fix it, or skip with REALWORLD_RIG_NOCHECK=1" >&2; [ -n "${REALWORLD_RIG_NOCHECK:-}" ] || exit 1; }
fi
exec bash "$(dirname "$0")/queue-impl.sh" "$@"
