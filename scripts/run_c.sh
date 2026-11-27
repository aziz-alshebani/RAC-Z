#!/usr/bin/env bash
# F9 controls on 605.mcf, Config C (50M,100M), seed 1 - run AFTER P4 has finished:
#   C1 rac_nocap        RAC structure with the data-store cap disabled (champsim_rac_rg, RAC_K=1, RAC_NOCAP=1)
#   C2 rac_rg_rank_k16, C3 rac_rg_rank_k32
# Steps: (1) refuse to start while any ChampSim process runs (P4 must be done; rebuilding the binary under a running
# simulation is avoided); (2) rebuild champsim_rac_rg (RAC_NOCAP flag); (3) check that the default behaviour is
# unchanged: the rebuilt binary must reproduce existing logs exactly (scripts/verify_rebuild.py); (4) run C1-C3
# through scripts/run_queue.sh (max 3, valid logs skipped). Table: scripts/c_table.py.
set -euo pipefail
cd "$(dirname "$0")/.."
if pgrep -x "champsim_[a-z_]*" >/dev/null || pgrep -f "champsim/bin/champsim_" >/dev/null; then
  echo "ChampSim simulations are still running (P4?); not starting." >&2; exit 1
fi
ROOT=$(pwd)
( cd champsim && ./config.sh "$ROOT/configs/rac_rg.json" >/dev/null && make -j4 2>&1 | grep -iE "error|warning" || true )
SY=synth_hotset
for spec in "rac_rg_rank_k1:500000:2000000" "rac_rg_rank_k4:0:2000000"; do
  IFS=: read -r p w s <<< "$spec"
  K=${p##*_k}
  RAC_SEED=1 RAC_MODE=rank RAC_K=$K champsim/bin/champsim_rac_rg --warmup-instructions $w --simulation-instructions $s \
    traces/$SY.champsimtrace.xz > results/raw/verify_rebuild_${p}_seed1_${SY}_w${w}_s${s}.log 2>&1
done
python3 scripts/verify_rebuild.py
scripts/run_queue.sh rac_nocap:1:605.mcf_s-1536B:50000000:100000000 rac_rg_rank_k16:1:605.mcf_s-1536B:50000000:100000000 \
  rac_rg_rank_k32:1:605.mcf_s-1536B:50000000:100000000
