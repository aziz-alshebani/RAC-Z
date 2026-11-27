#!/usr/bin/env bash
# Phase B P5b part 2 (user, 2026-11-19; post-hoc): RAC-AD epoch with W = 32,768 and 65,536 (policies
# rac_ad_epoch_w32768, rac_ad_epoch_w65536; AD14) on the 10 development traces, Config C, seed 1 (20 runs).
# Order: 605.mcf, the 8 Phase B traces longest first (scripts/p4_order.py), 473.astar; both W per trace.
# Through scripts/run_queue.sh (max 3 simulations; valid logs skipped). Usage: scripts/run_p5b.sh | --list
set -uo pipefail
cd "$(dirname "$0")/.."
q=()
for t in 605.mcf_s-1536B $(python3 scripts/p4_order.py | awk '{print $1}') 473.astar-153B; do
  for w in 32768 65536; do q+=("rac_ad_epoch_w$w:1:$t:50000000:100000000"); done
done
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
