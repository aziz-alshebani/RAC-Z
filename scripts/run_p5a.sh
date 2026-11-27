#!/usr/bin/env bash
# Phase B P5a (manager, 2026-11-18): RAC-AD mode epoch (policy rac_ad_epoch) on the 10 traces, Config C (warmup 50M +
# sim 100M), seed 1. Order: 605.mcf (longest), the 8 Phase B traces longest first (scripts/p4_order.py), 473.astar.
# Through scripts/run_queue.sh: max 3 simulations; valid logs are skipped (resumable). Table: scripts/p5a_table.py.
# Usage: scripts/run_p5a.sh | scripts/run_p5a.sh --list
set -uo pipefail
cd "$(dirname "$0")/.."
q=("rac_ad_epoch:1:605.mcf_s-1536B:50000000:100000000")
for t in $(python3 scripts/p4_order.py | awk '{print $1}'); do q+=("rac_ad_epoch:1:$t:50000000:100000000"); done
q+=("rac_ad_epoch:1:473.astar-153B:50000000:100000000")
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
