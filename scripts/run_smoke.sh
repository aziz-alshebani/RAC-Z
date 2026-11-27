#!/usr/bin/env bash
# Smoke test on the synthetic trace (T1 settings): 500K warmup + 2M sim, seed 1.
# Usage: scripts/run_smoke.sh <policy>...   e.g. random vway racdiag
# Logs: results/raw/smoke_<policy>.log. At most 2 of these at once, and only
# while fewer than 3 ChampSim processes run in total.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh
COMMIT=$(git -C champsim rev-parse HEAD)
T=traces/synth_hotset.champsimtrace.xz
SEED=1

run_one() {
  local p=$1 log=results/raw/smoke_$1.log s=$(date +%s)
  RAC_SEED=$SEED champsim/bin/champsim_$p --warmup_instructions 500000 \
    --simulation_instructions 2000000 $T > "$log" 2>&1
  local rc=$?
  { echo "# champsim_commit $COMMIT"; echo "# policy $p"; echo "# rac_seed $SEED"; echo "# exit_code $rc";
    echo "# wall_clock_s $(( $(date +%s) - s ))"; } >> "$log"
  echo "$p exit=$rc"
}

mine=()
for p in "$@"; do
  while :; do
    running=0; for q in "${mine[@]}"; do kill -0 "$q" 2>/dev/null && running=$((running+1)); done
    (( running < 2 )) && break
    sleep 2
  done
  wait_slot 3
  run_one "$p" & mine+=($!)
  sleep 1
done
wait
