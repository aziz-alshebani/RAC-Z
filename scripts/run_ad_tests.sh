#!/usr/bin/env bash
# P4c RAC-AD tests on synth_hotset, seed 1: FORCE=1 (500K,2M) must equal RAC; FORCE=4 (0,2M) must equal RAC-RG rank K=4;
# plus smoke runs: set mode on synth_hotset (500K,2M); epoch mode (P4c-D) on synth_hotset (500K,2M) and synth_loop1p2
# (1M,4M). Then scripts/ad_check.py.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/slots.sh   # max 3 simulations in total (shared with any running queue)
SY=synth_hotset
B=champsim/bin/champsim_rac_ad
wait_slot 3; RAC_SEED=1 RAC_AD_FORCE=1 $B --warmup-instructions 500000 --simulation-instructions 2000000 traces/$SY.champsimtrace.xz \
  > results/raw/adtest_force1_seed1_${SY}_w500000_s2000000.log 2>&1
wait_slot 3; RAC_SEED=1 RAC_AD_FORCE=4 $B --warmup-instructions 0 --simulation-instructions 2000000 traces/$SY.champsimtrace.xz \
  > results/raw/adtest_force4_seed1_${SY}_w0_s2000000.log 2>&1
wait_slot 3; RAC_SEED=1 $B --warmup-instructions 500000 --simulation-instructions 2000000 traces/$SY.champsimtrace.xz \
  > results/raw/adtest_adaptive_seed1_${SY}_w500000_s2000000.log 2>&1
wait_slot 3; RAC_SEED=1 RAC_AD_MODE=epoch $B --warmup-instructions 500000 --simulation-instructions 2000000 traces/$SY.champsimtrace.xz \
  > results/raw/adtest_epoch_seed1_${SY}_w500000_s2000000.log 2>&1
wait_slot 3; RAC_SEED=1 RAC_AD_MODE=epoch $B --warmup-instructions 1000000 --simulation-instructions 4000000 traces/synth_loop1p2.champsimtrace.xz \
  > results/raw/adtest_epoch_seed1_synth_loop1p2_w1000000_s4000000.log 2>&1
python3 scripts/ad_check.py
