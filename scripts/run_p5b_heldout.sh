#!/usr/bin/env bash
# P5b step 5: the ONE held-out evaluation (after the design freeze, docs/TASKS.md): LRU, RAC, RAC-RG rank K=4 and the
# frozen RAC-AD policy on the 4 held-out traces, Config C (warmup 50M + sim 100M), seed 1 (16 runs, max 3 at a time).
# Usage: scripts/run_p5b_heldout.sh <frozen RAC-AD policy, e.g. rac_ad_epoch2_w65536> [--list]
set -uo pipefail
cd "$(dirname "$0")/.."
AD=$1
q=()
for t in 620.omnetpp_s-874B 403.gcc-17B 437.leslie3d-271B 607.cactuBSSN_s-4248B; do
  for p in lru rac rac_rg_rank_k4 "$AD"; do q+=("$p:1:$t:50000000:100000000"); done
done
if [ "${2:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
