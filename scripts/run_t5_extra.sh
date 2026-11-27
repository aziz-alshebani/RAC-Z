#!/usr/bin/env bash
# T5 extra runs (manager review of Part A), queued AFTER the Part B runner so that only one
# launcher uses scripts/slots.sh at a time (avoids two launchers racing for the same slot).
# 1. gobmk fine points: warmup {0, 10M} x sim {2M, 3M, 5M}   2. speed check (scripts/run_speed.sh)
# Usage: scripts/run_t5_extra.sh [pid of the Part B runner to wait for]
set -uo pipefail
cd "$(dirname "$0")/.."
if [ -n "${1:-}" ]; then while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
G=445.gobmk-17B
scripts/run_calib.sh $G:0:2000000 $G:0:3000000 $G:0:5000000 $G:10000000:2000000 $G:10000000:3000000 $G:10000000:5000000
# wait until the machine is idle so LRU and RAC run under identical load
while [ "$(pgrep -c '^champsim_' || true)" -gt 0 ]; do sleep 10; done
scripts/run_speed.sh
