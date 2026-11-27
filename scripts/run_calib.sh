#!/usr/bin/env bash
# T5: calibration runs of champsim_rac (seed 1).
# Usage: scripts/run_calib.sh <trace>:<warmup>:<sim> ...   (warmup/sim in instructions)
# Log: results/raw/calib_rac_<trace>_w<warmup>_s<sim>.log (+ seed/commit/exit/wall footer).
# A run whose log already exists and passes logcheck.py is skipped.
# Every launch waits for a slot (scripts/slots.sh, max 3 ChampSim simulations in total).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh
COMMIT=$(git -C champsim rev-parse HEAD)
SEED=1

run_one() {
  local t=$1 w=$2 s=$3
  local log=results/raw/calib_rac_${t}_w${w}_s${s}.log
  local st=$(date +%s)
  RAC_SEED=$SEED champsim/bin/champsim_rac --warmup-instructions "$w" \
    --simulation-instructions "$s" "traces/$t.champsimtrace.xz" > "$log" 2>&1
  local rc=$?
  { echo "# rac_seed $SEED"; echo "# champsim_commit $COMMIT"; echo "# exit_code $rc";
    echo "# wall_clock_s $(( $(date +%s) - st ))"; } >> "$log"
  echo "$(date +%T) done $t w=$w s=$s exit=$rc wall=$(( $(date +%s) - st ))s"
}

for spec in "$@"; do
  IFS=: read -r t w s <<< "$spec"
  log=results/raw/calib_rac_${t}_w${w}_s${s}.log
  if [ -f "$log" ] && python3 scripts/logcheck.py "$log" > /dev/null; then
    echo "skip $spec (valid log exists)"; continue
  fi
  wait_slot 3
  run_one "$t" "$w" "$s" &
  sleep 3   # let the process appear before the next slot check
done
wait
