#!/usr/bin/env bash
# T3/T4: run champsim_<policy> (seed 1) on the four directed case traces from
# scripts/gen_case_trace.py.  Usage: scripts/run_case_tests.sh [rac|vway|random] [cases...]
# (default cases: case1 case2 case3 case4)
# Logs: results/raw/unit_<policy>_case{1..4}.log
# Warmup 0; simulation = loads + 10000 instructions, which ends inside the first
# pass over the trace (ChampSim restarts a trace at EOF; see gen_case_trace.py).
# Parallelism: at most 2 of these runs at once, and only while fewer than 3
# ChampSim processes are running in total (leaves room for the T2 sanity runs).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh
POL=${1:-rac}
shift || true
CASES=${*:-"case1 case2 case3 case4"}
COMMIT=$(git -C champsim rev-parse HEAD)
SEED=1

run_one() {
  local c=$1 log=results/raw/unit_${POL}_$1.log s
  local n=$(( $(cat traces/unit/rac_$c.nloads) + 10000 ))
  s=$(date +%s)
  RAC_SEED=$SEED champsim/bin/champsim_$POL --warmup_instructions 0 \
    --simulation_instructions $n traces/unit/rac_$c.champsimtrace.xz > "$log" 2>&1
  local rc=$?
  { echo "# champsim_commit $COMMIT"; echo "# policy $POL"; echo "# rac_seed $SEED"; echo "# exit_code $rc";
    echo "# wall_clock_s $(( $(date +%s) - s ))"; } >> "$log"
  echo "$POL $c exit=$rc"
}

mine=()
for c in $CASES; do
  while :; do
    running=0; for p in "${mine[@]}"; do kill -0 "$p" 2>/dev/null && running=$((running+1)); done
    (( running < 2 )) && break
    sleep 2
  done
  wait_slot 3
  run_one "$c" & mine+=($!)
  sleep 1
done
wait
