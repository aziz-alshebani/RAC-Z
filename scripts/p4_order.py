"""Phase B P4: order the 8 Phase B traces longest first, estimated from the P3 logs (warmup 50M + sim 10M):
estimate = warmup time + 10 x ROI time (ChampSim "Simulation time" lines), max over the lru and rac logs.
Prints "<trace> <estimate_s>" lines, longest first. Usage: python3 scripts/p4_order.py"""
import re
from pathlib import Path

TRACES = ["623.xalancbmk_s-165B", "429.mcf-217B", "462.libquantum-1343B", "459.GemsFDTD-765B", "433.milc-274B",
          "482.sphinx3-234B", "450.soplex-92B", "470.lbm-1274B"]


def secs(line):
    h, m, s = map(int, re.search(r"Simulation time: (\d+) hr (\d+) min (\d+) sec", line).groups())
    return 3600 * h + 60 * m + s


est = {}
for t in TRACES:
    e = []
    for p in ("lru", "rac"):
        txt = Path(f"results/raw/run_{p}_seed1_{t}_w50000000_s10000000.log").read_text(errors="replace")
        w = secs(re.search(r"^Warmup complete.*$", txt, re.M).group(0))
        s = secs(re.search(r"^Simulation complete.*$", txt, re.M).group(0))
        e.append(w + 10 * (s - w))
    est[t] = max(e)
for t in sorted(est, key=est.get, reverse=True):
    print(t, est[t])
