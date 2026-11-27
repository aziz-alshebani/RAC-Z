"""P4c RAC-AD exactness tests on the synthetic hotset trace (seed 1) -> printed IDENTICAL / DIFFERENT; exit 1 if any differs.
  RAC_AD_FORCE=1, synth (500K, 2M)  vs  run_rac_seed1_synth_hotset_w500000_s2000000.log            (pure RAC)
  RAC_AD_FORCE=4, synth (0, 2M)     vs  run_rac_rg_rank_k4_seed1_synth_hotset_w0_s2000000.log      (RAC-RG rank K=4)
Normalisation as scripts/p1_check.py norm_lines (wall-clock text and RAC_RG lines removed), plus RAC_AD lines and all
'# ' footer lines removed. The logs are produced by scripts/run_ad_tests.sh.
Usage: python3 scripts/ad_check.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p1_check import norm_lines  # noqa: E402

RAW = Path("results/raw")
PAIRS = [("adtest_force1_seed1_synth_hotset_w500000_s2000000.log", "run_rac_seed1_synth_hotset_w500000_s2000000.log"),
         ("adtest_force4_seed1_synth_hotset_w0_s2000000.log", "run_rac_rg_rank_k4_seed1_synth_hotset_w0_s2000000.log")]
ok = True
for new, old in PAIRS:
    strip = lambda f: [x for x in norm_lines(RAW / f) if not x.startswith("# ") and "RAC_AD" not in x]  # noqa: E731
    a, b = strip(new), strip(old)
    same = a == b
    ok &= same
    print(f"{'IDENTICAL' if same else 'DIFFERENT'}  {new}  vs  {old}  ({len(a)} vs {len(b)} lines)")
    if not same:
        for x, y in zip(a, b):
            if x != y:
                print("   first diff:\n   new:", x, "\n   old:", y)
                break
sys.exit(0 if ok else 1)
