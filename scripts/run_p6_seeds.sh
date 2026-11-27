#!/usr/bin/env bash
# P6 task 1: seeds 2 and 3 for RAC and the frozen RAC-AD (rac_ad_epoch2_w65536) on the 4 held-out traces, Config C
# (16 runs, max 3 at a time, valid logs skipped). Usage: scripts/run_p6_seeds.sh [--list]
set -uo pipefail
cd "$(dirname "$0")/.."
q=()
for t in 620.omnetpp_s-874B 403.gcc-17B 437.leslie3d-271B 607.cactuBSSN_s-4248B; do
  for s in 2 3; do for p in rac rac_ad_epoch2_w65536; do q+=("$p:$s:$t:50000000:100000000"); done; done
done
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
