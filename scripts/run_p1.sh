#!/usr/bin/env bash
# Phase B P1: unit-check runs for RAC-RG (docs/unit_test_rac_rg.md, scripts/p1_check.py).
#   U1: rac vs rac_rg K=1 (modes rank/ts/norm), seed 1, on the synthetic smoke trace (500K,2M) and astar (1M,10M)
#   U3: rac_rg rank K=2,4,8 on astar (1M,10M)
#   U2: rac_rg K=4 (rank/ts/norm) with warmup 0 on synth (0,2M) and astar (0,10M): fill cases vs LLC misses
#   Supplementary (astar (1M,10M) has no random evictions): U1/U3 on astar (1M,100M) = Config R, whose rac seed-1
#   log exists from T6, and U3 on the synthetic trace (500K,2M).
# All through scripts/run_queue.sh (slots.sh, max 3 simulations).
set -uo pipefail
cd "$(dirname "$0")/.."
SY=synth_hotset:500000:2000000 AS=473.astar-153B:1000000:10000000
q=()
for p in rac rac_rg_rank_k1 rac_rg_ts_k1 rac_rg_norm_k1; do q+=("$p:1:$SY"); done
for p in rac rac_rg_rank_k1 rac_rg_ts_k1 rac_rg_norm_k1 rac_rg_rank_k2 rac_rg_rank_k4 rac_rg_rank_k8; do q+=("$p:1:$AS"); done
q+=("rac:1:synth_hotset:0:2000000")   # reference for the U2 fill-case check (added after the first U2 run)
for m in rank ts norm; do q+=("rac_rg_${m}_k4:1:synth_hotset:0:2000000" "rac_rg_${m}_k4:1:473.astar-153B:0:10000000"); done
AR=473.astar-153B:1000000:100000000
for p in rac rac_rg_rank_k1 rac_rg_ts_k1 rac_rg_norm_k1 rac_rg_rank_k2 rac_rg_rank_k4 rac_rg_rank_k8; do q+=("$p:1:$AR"); done
for k in 2 4 8; do q+=("rac_rg_rank_k$k:1:$SY"); done
scripts/run_queue.sh "${q[@]}"
