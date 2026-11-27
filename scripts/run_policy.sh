#!/usr/bin/env bash
# T6/T7: run a policy binary on (trace, warmup, sim) points.
# Usage: scripts/run_policy.sh <policy> <seed> <trace>:<warmup>:<sim> ...
#   policy = lru | rac | rac_ghost | random | vway  (binary champsim/bin/champsim_<policy>)
#            | rac_rg_<mode>_k<K>  (Phase B: binary champsim_rac_rg, RAC_MODE=<mode>, RAC_K=<K>)
#            | rac_nocap           (F9 C1: champsim_rac_rg, RAC_K=1, RAC_NOCAP=1)
#            | rac_ad_<set|epoch>  (P4c/P5a: champsim_rac_ad, RAC_AD_MODE=<set|epoch>)
#            | rac_ad_epoch_w<W>   (P5b: champsim_rac_ad, RAC_AD_MODE=epoch, RAC_AD_W=<W>)
#            | rac_ad_epoch2_w<W>  (P5b: champsim_rac_ad, RAC_AD_MODE=epoch2, RAC_AD_W=<W>)
#            | rac_ad_epoch2noh_w<W> (POST-HOC, AD19: RAC_AD_MODE=epoch2noh)
#   seed   = value of RAC_SEED (read by rac, rac_ghost, random; ignored by lru, vway)
# Log: results/raw/run_<policy>_seed<seed>_<trace>_w<warmup>_s<sim>.log (+ seed/commit/exit/wall footer).
# Existing logs that pass logcheck.py are skipped. Every launch waits for a slot (scripts/slots.sh, max 3).
# The run's config (R and/or C) is derived from (trace, warmup, sim) by scripts/parse_results.py.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh
COMMIT=$(git -C champsim rev-parse HEAD)
POL=$1 SEED=$2; shift 2
BIN=$POL
if [[ $POL =~ ^rac_rg_(rank|ts|norm)_k([0-9]+)$ ]]; then
  BIN=rac_rg; export RAC_MODE=${BASH_REMATCH[1]} RAC_K=${BASH_REMATCH[2]}
fi
if [[ $POL =~ ^rac_ad_(set|epoch)$ ]]; then   # RAC-AD (src/rac_ad, AD1-AD13)
  BIN=rac_ad; export RAC_AD_MODE=${BASH_REMATCH[1]}
fi
if [[ $POL =~ ^rac_ad_(epoch|epoch2|epoch2noh)_w([0-9]+)$ ]]; then   # RAC-AD epoch / epoch2 with W override (AD14, AD15-AD18)
  BIN=rac_ad; export RAC_AD_MODE=${BASH_REMATCH[1]} RAC_AD_W=${BASH_REMATCH[2]}
fi
if [ "$POL" = rac_nocap ]; then   # F9 control C1: RAC structure with the data-store cap disabled (32-way LRU, 4 MB)
  BIN=rac_rg; export RAC_MODE=rank RAC_K=1 RAC_NOCAP=1
fi

run_one() {
  local t=$1 w=$2 s=$3
  local log=results/raw/run_${POL}_seed${SEED}_${t}_w${w}_s${s}.log st=$(date +%s)
  RAC_SEED=$SEED champsim/bin/champsim_$BIN --warmup-instructions "$w" \
    --simulation-instructions "$s" "traces/$t.champsimtrace.xz" > "$log" 2>&1
  local rc=$?
  { echo "# policy $POL"; echo "# rac_seed $SEED"; [ "$BIN" = rac_rg ] && echo "# rac_mode $RAC_MODE rac_k $RAC_K rac_nocap ${RAC_NOCAP:-0}"; [ "$BIN" = rac_ad ] && echo "# rac_ad_mode $RAC_AD_MODE rac_ad_w ${RAC_AD_W:-262144}"; echo "# champsim_commit $COMMIT"; echo "# exit_code $rc";
    echo "# wall_clock_s $(( $(date +%s) - st ))"; } >> "$log"
  echo "$(date +%T) done $POL seed=$SEED $t w=$w s=$s exit=$rc wall=$(( $(date +%s) - st ))s"
}

for spec in "$@"; do
  IFS=: read -r t w s <<< "$spec"
  log=results/raw/run_${POL}_seed${SEED}_${t}_w${w}_s${s}.log
  if [ -f "$log" ] && python3 scripts/logcheck.py "$log" > /dev/null; then
    echo "skip $POL seed=$SEED $spec (valid log exists)"; continue
  fi
  wait_slot "${MAX_SLOTS:-3}"   # MAX_SLOTS env overrides the default limit of 3
  run_one "$t" "$w" "$s" &
  sleep 3
done
wait
