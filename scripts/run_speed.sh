#!/usr/bin/env bash
# T5 speed check (manager): champsim_lru and champsim_rac (seed 1) on mcf, warmup 10M + sim 10M,
# started together so both run under the same machine load. Measure only; rac.cc is not changed.
# Logs: results/raw/speed_<policy>_605.mcf_s-1536B.log (+ commit/exit/wall footer).
# Both launches go through scripts/slots.sh (max 3 ChampSim simulations in total).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh
COMMIT=$(git -C champsim rev-parse HEAD)
T=605.mcf_s-1536B
run_one() {
  local p=$1 log=results/raw/speed_$1_$T.log st=$(date +%s)
  RAC_SEED=1 champsim/bin/champsim_$p --warmup-instructions 10000000 --simulation-instructions 10000000 \
    traces/$T.champsimtrace.xz > "$log" 2>&1
  local rc=$?
  { echo "# rac_seed 1"; echo "# champsim_commit $COMMIT"; echo "# exit_code $rc";
    echo "# wall_clock_s $(( $(date +%s) - st ))"; } >> "$log"
  echo "$(date +%T) done speed $p exit=$rc wall=$(( $(date +%s) - st ))s"
}
for p in lru rac; do wait_slot 3; run_one $p & sleep 3; done
wait
