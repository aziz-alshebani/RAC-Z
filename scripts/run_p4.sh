#!/usr/bin/env bash
# Phase B P4: full evaluation on the 8 Phase B traces, Config C (warmup 50M + sim 100M), seed 1:
# lru, random, rac, vway, rac_rg_rank_k4 (40 runs). Traces longest first (scripts/p4_order.py, from P3 logs).
# Through scripts/run_queue.sh: max 3 simulations (slots.sh); valid logs are skipped, so it is resumable.
# Usage: scripts/run_p4.sh | scripts/run_p4.sh --list (print the queue specs only). Table: scripts/p4_table.py.
set -uo pipefail
cd "$(dirname "$0")/.."
q=()
for t in $(python3 scripts/p4_order.py | awk '{print $1}'); do
  for p in lru random rac vway rac_rg_rank_k4; do q+=("$p:1:$t:50000000:100000000"); done
done
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
