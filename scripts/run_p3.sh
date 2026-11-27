#!/usr/bin/env bash
# Phase B P3: characterise the 8 Phase B traces: champsim_lru and champsim_rac, seed 1, warmup 50M + sim 10M
# (16 runs). Table: scripts/p3_table.py.
# Usage: scripts/run_p3.sh | scripts/run_p3.sh --list (print the queue specs only)
set -uo pipefail
cd "$(dirname "$0")/.."
TRACES="623.xalancbmk_s-165B 429.mcf-217B 462.libquantum-1343B 459.GemsFDTD-765B 433.milc-274B 482.sphinx3-234B 450.soplex-92B 470.lbm-1274B"
q=()
for t in $TRACES; do for p in lru rac; do q+=("$p:1:$t:50000000:10000000"); done; done
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; else scripts/run_queue.sh "${q[@]}"; fi
