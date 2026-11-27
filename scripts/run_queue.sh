#!/usr/bin/env bash
# T6/T7: one launcher for a mixed queue of runs (keeps all 3 slots busy across policies/seeds).
# Usage: scripts/run_queue.sh <policy>:<seed>:<trace>:<warmup>:<sim> ...   (run in the given order)
# Same logs, footer and skip rule as scripts/run_policy.sh (it delegates each run to it).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh
for spec in "$@"; do
  IFS=: read -r p seed t w s <<< "$spec"
  log=results/raw/run_${p}_seed${seed}_${t}_w${w}_s${s}.log
  if [ -f "$log" ] && python3 scripts/logcheck.py "$log" > /dev/null; then
    echo "skip $spec (valid log exists)"; continue
  fi
  wait_slot "${MAX_SLOTS:-3}"   # MAX_SLOTS env overrides the default limit of 3
  scripts/run_policy.sh "$p" "$seed" "$t:$w:$s" &
  sleep 5   # run_policy.sh does its own wait_slot; let the process appear before the next check
done
wait
