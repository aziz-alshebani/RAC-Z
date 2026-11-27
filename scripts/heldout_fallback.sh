#!/usr/bin/env bash
# P5b held-out fallback (manager decision, docs/TASKS.md): download ONE trace at a time, fill-check it (LRU + RAC,
# 50M + 10M, seed 1), stop as soon as one fills (only 1 more trace is needed) or at the 18:00 cutoff (no download after).
set -uo pipefail
cd "$(dirname "$0")/.."
for t in 437.leslie3d-271B 410.bwaves-945B 434.zeusmp-10B 481.wrf-1254B 436.cactusADM-1804B; do
  [ "$(date +%H%M)" -ge 1800 ] && { echo "$(date +%T) cutoff 18:00 reached before $t"; exit 0; }
  scripts/fetch_heldout.sh "$t"
  [ -f "traces/$t.champsimtrace.xz" ] || { echo "$(date +%T) download failed: $t"; continue; }
  scripts/run_queue.sh "lru:1:$t:50000000:10000000" "rac:1:$t:50000000:10000000" | grep -v "^skip"
  python3 - "$t" <<'PY'
import re, sys
t = sys.argv[1]
d = {}
for p in ["lru", "rac"]:
    txt = open(f"results/raw/run_{p}_seed1_{t}_w50000000_s10000000.log").read()
    roi = txt[txt.index("Region of Interest"):]
    a, h = map(int, re.search(r"^LLC TOTAL\s+ACCESS:\s+(\d+) HIT:\s+(\d+)", roi, re.M).groups())
    d[p] = (f"{100 * h / a:.2f}" if a else "0.00", re.search(r"random_evictions (\d+)", txt))
fills = d["rac"][1] and int(d["rac"][1].group(1)) > 0 and d["lru"][0] != d["rac"][0]
print(f"{t} fills={'yes' if fills else 'no'}")
sys.exit(0 if fills else 1)
PY
  [ $? -eq 0 ] && { echo "$(date +%T) held-out set complete with $t"; exit 0; }
done
echo "$(date +%T) fallback list exhausted"
