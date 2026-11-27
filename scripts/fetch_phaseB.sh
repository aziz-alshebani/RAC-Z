#!/usr/bin/env bash
# Phase B prep: download the proposed traces one at a time with scripts/fetch_trace.sh,
# smallest first. Before each download, require that at least 10 GB stay free on C: (the WSL disk
# holding traces/ grows there) after it; otherwise stop. Log: results/raw/phaseB_download.log
# Usage: scripts/fetch_phaseB.sh <trace> ...
set -uo pipefail
cd "$(dirname "$0")/.."
URL=https://dpc3.compas.cs.stonybrook.edu/champsim-traces/speccpu/
LOG=results/raw/phaseB_download.log
MIN_FREE=$((10 * 1000 * 1000 * 1000))
for t in "$@"; do
  if [ -f "traces/$t.champsimtrace.xz" ]; then echo "$t.champsimtrace.xz already present" >> "$LOG"; continue; fi
  size=$(curl -sIL "$URL$t.champsimtrace.xz" | tr -d '\r' | awk 'tolower($1)=="content-length:"{v=$2} END{print v}')
  part=$(stat -c%s "traces/$t.champsimtrace.xz.part" 2>/dev/null || echo 0)
  # the WSL virtual disk (traces/) grows on C:, so the real limit is the free space of C: (/mnt/c)
  free=$(( $(df --output=avail -B1 /mnt/c | tail -1) ))
  if [ $(( free - (size - part) )) -lt $MIN_FREE ]; then
    echo "$(date +%F_%T) STOP before $t: free=$free size=$size would leave < 10 GB" >> "$LOG"; exit 1
  fi
  echo "$(date +%F_%T) start $t size=$size free=$free" >> "$LOG"
  scripts/fetch_trace.sh "$t" >> "$LOG" 2>&1 || { echo "$(date +%F_%T) FAILED $t" >> "$LOG"; exit 1; }
done
echo "$(date +%F_%T) all done" >> "$LOG"
