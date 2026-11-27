"""After rebuilding champsim_rac_rg with the RAC_NOCAP flag (F9 C1): its default behaviour must be unchanged.
Compares results/raw/verify_rebuild_*.log with the logs of the previous binary (same normalisation as
scripts/p1_check.py: wall-clock text and RAC_RG lines removed; all '# ' footer lines removed). Exit 1 if any differs.
  rac_rg rank K=1, synth (500K,2M)  vs  run_rac_seed1_synth_hotset_w500000_s2000000.log      (U1 reference)
  rac_rg rank K=4, synth (0,2M)     vs  run_rac_rg_rank_k4_seed1_synth_hotset_w0_s2000000.log (P1 U2 log)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p1_check import norm_lines  # noqa: E402

RAW = Path("results/raw")
PAIRS = [("verify_rebuild_rac_rg_rank_k1_seed1_synth_hotset_w500000_s2000000.log", "run_rac_seed1_synth_hotset_w500000_s2000000.log"),
         ("verify_rebuild_rac_rg_rank_k4_seed1_synth_hotset_w0_s2000000.log", "run_rac_rg_rank_k4_seed1_synth_hotset_w0_s2000000.log")]
ok = True
for new, old in PAIRS:
    strip = lambda f: [x for x in norm_lines(RAW / f) if not x.startswith("# ")]  # noqa: E731 (footers differ)
    same = strip(new) == strip(old)
    ok &= same
    print(f"{'IDENTICAL' if same else 'DIFFERENT'}  {new}  vs  {old}")
sys.exit(0 if ok else 1)
