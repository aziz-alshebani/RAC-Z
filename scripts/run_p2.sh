#!/usr/bin/env bash
# Phase B P2: RAC-RG on astar and mcf, Config C (50M,100M), seeds 1-3:
#   rank K=2,4,8; ts K=4; norm K=4 (15 runs per trace). Table: scripts/p2_table.py.
# Usage: scripts/run_p2.sh          run them (scripts/run_queue.sh, max 3 simulations)
#        scripts/run_p2.sh --list   only print the queue specs (used to queue P2 before P3 in one queue)
set -uo pipefail
cd "$(dirname "$0")/.."
q=()
for seed in 1 2 3; do
  for t in 473.astar-153B 605.mcf_s-1536B; do
    for p in rac_rg_rank_k2 rac_rg_rank_k4 rac_rg_rank_k8 rac_rg_ts_k4 rac_rg_norm_k4; do q+=("$p:$seed:$t:50000000:100000000"); done
  done
done
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
