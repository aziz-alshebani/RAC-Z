#!/usr/bin/env bash
# T2 sanity check: run champsim_lru on each DPC-3 trace, 1M warmup + 1M sim.
# Each run starts as soon as its trace exists (fetch_trace.sh only creates the
# final file after the size check and xz -t pass). The log ends with the
# wall-clock time and the ChampSim commit.
# Usage: scripts/run_sanity.sh [trace names...]
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh
TRACES=${*:-"444.namd-120B 445.gobmk-17B 473.astar-153B 605.mcf_s-1536B"}
COMMIT=$(git -C champsim rev-parse HEAD)

run_one() {
  local t=$1 f=traces/$1.champsimtrace.xz log=results/raw/sanity_lru_$1.log
  until [ -f "$f" ]; do sleep 30; done
  wait_slot 3   # max 3 ChampSim simulations in total (scripts/slots.sh)
  local s=$(date +%s)
  champsim/bin/champsim_lru --warmup_instructions 1000000 \
    --simulation_instructions 1000000 "$f" > "$log" 2>&1
  local rc=$?
  { echo "# champsim_commit $COMMIT"; echo "# exit_code $rc";
    echo "# wall_clock_s $(( $(date +%s) - s ))"; } >> "$log"
  echo "$t exit=$rc wall=$(( $(date +%s) - s ))s"
}

for t in $TRACES; do run_one "$t" & sleep 1; done
wait
