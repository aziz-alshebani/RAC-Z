#!/usr/bin/env bash
# P6: Random (seed 1) and V-Way on the 4 held-out traces, Config C (8 runs; for paper table T2). Usage: [--list]
set -uo pipefail
cd "$(dirname "$0")/.."
q=()
for t in 620.omnetpp_s-874B 403.gcc-17B 437.leslie3d-271B 607.cactuBSSN_s-4248B; do
  for p in random vway; do q+=("$p:1:$t:50000000:100000000"); done
done
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
