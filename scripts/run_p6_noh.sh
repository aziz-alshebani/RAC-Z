#!/usr/bin/env bash
# POST-HOC (P6 task 6): RAC-AD epoch2noh, W=65,536 (AD19) on all 14 traces, Config C, seed 1 (14 runs).
# Usage: scripts/run_p6_noh.sh [--list]
set -uo pipefail
cd "$(dirname "$0")/.."
q=()
for t in 605.mcf_s-1536B $(python3 scripts/p4_order.py | awk '{print $1}') 620.omnetpp_s-874B 403.gcc-17B 437.leslie3d-271B \
         473.astar-153B 607.cactuBSSN_s-4248B; do
  q+=("rac_ad_epoch2noh_w65536:1:$t:50000000:100000000")
done
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
