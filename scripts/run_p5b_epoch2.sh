#!/usr/bin/env bash
# P5b step 3: RAC-AD epoch2 (policy rac_ad_epoch2_w<W>, AD15-AD18) with W = best W from step 2 (AD17) on the 10
# development traces, Config C, seed 1 (10 runs). Order: 605.mcf, the 8 Phase B traces longest first, 473.astar.
# Usage: scripts/run_p5b_epoch2.sh <W> | scripts/run_p5b_epoch2.sh <W> --list
set -uo pipefail
cd "$(dirname "$0")/.."
W=$1
q=()
for t in 605.mcf_s-1536B $(python3 scripts/p4_order.py | awk '{print $1}') 473.astar-153B; do
  q+=("rac_ad_epoch2_w$W:1:$t:50000000:100000000")
done
if [ "${2:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
