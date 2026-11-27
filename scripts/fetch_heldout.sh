#!/usr/bin/env bash
# P5b: download the held-out traces in parallel (scripts/fetch_trace.sh each: size check + xz -t), then sha256.
# Usage: scripts/fetch_heldout.sh <trace> ...   Log: results/raw/heldout_download.log
set -uo pipefail
cd "$(dirname "$0")/.."
LOG=results/raw/heldout_download.log
for t in "$@"; do
  ( r=$(scripts/fetch_trace.sh "$t" 2>&1 | tail -1)
    if [ -f "traces/$t.champsimtrace.xz" ]; then
      echo "$(date +%F_%T) $r sha256=$(sha256sum "traces/$t.champsimtrace.xz" | cut -d' ' -f1) instr=$(( $(xz -l --robot "traces/$t.champsimtrace.xz" | awk '$1=="totals"{print $5}') / 64 ))" >> $LOG
    else echo "$(date +%F_%T) $t FAILED: $r" >> $LOG; fi ) &
done
wait
