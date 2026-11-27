#!/usr/bin/env bash
# Phase B P4b (manager, 2026-11-18): RAC-RG rank K=2 on the 8 Phase B traces, Config C (warmup 50M + sim 100M),
# seed 1 (8 runs, traces longest first, scripts/p4_order.py), plus the synthetic loop trace synth_loop1p2 with
# RAC-RG rank K=2 and K=4, seed 1 (warmup 1M, sim 4M; table scripts/vway_loop.py).
# Through scripts/run_queue.sh: max 3 simulations; valid logs are skipped (resumable).
# Usage: scripts/run_p4b.sh | scripts/run_p4b.sh --list
set -uo pipefail
cd "$(dirname "$0")/.."
q=()
for t in $(python3 scripts/p4_order.py | awk '{print $1}'); do q+=("rac_rg_rank_k2:1:$t:50000000:100000000"); done
q+=("rac_rg_rank_k2:1:synth_loop1p2:1000000:4000000" "rac_rg_rank_k4:1:synth_loop1p2:1000000:4000000")
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
