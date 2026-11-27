# T1 — Table I reproduction (Config R)

RAC: mean ± std over seeds 1-5; LRU: 1 run. Hit rate = LLC TOTAL hits / accesses (ROI). Diff = ours − paper (pp).

| Trace | Source | IPC | LLC accesses | Hits | Misses | Hit rate | Diff (pp) |
|---|---|---|---|---|---|---|---|
| namd | Paper (Table I) | 1.855 | 15,835 | 9,624 | 6,211 | 60.82% | |
| namd | RAC (ours, n=5) | 3.3830 ± 0.0000 | 17,046 | 8,068 | 8,978 | 47.33 ± 0.00% | -13.49 |
| namd | LRU (ours) | 3.383 | 17,046 | 8,068 | 8,978 | 47.33% | -13.49 |
| gobmk | Paper (Table I) | 0.787 | 1,541 | 516 | 1,025 | 33.51% | |
| gobmk | RAC (ours, n=5) | 1.2210 ± 0.0000 | 1,577 | 431 | 1,146 | 27.33 ± 0.00% | -6.18 |
| gobmk | LRU (ours) | 1.221 | 1,577 | 431 | 1,146 | 27.33% | -6.18 |
| astar | Paper (Table I) | 0.677 | 266,407 | 215,328 | 51,079 | 80.82% | |
| astar | RAC (ours, n=5) | 1.4280 ± 0.0000 | 273,250 | 223,733 | 49,517 | 81.88 ± 0.02% | +1.06 |
| astar | LRU (ours) | 1.414 | 273,251 | 213,780 | 59,471 | 78.24% | -2.58 |
| mcf_s (605) | Paper (Table I) | 0.151 | 4,821,138 | 2,060,109 | 2,761,029 | 42.72% | |
| mcf_s (605) | RAC (ours, n=5) | 0.3185 ± 0.0001 | 4,831,088 | 1,730,009 | 3,101,080 | 35.81 ± 0.03% | -6.91 |
| mcf_s (605) | LRU (ours) | 0.3426 | 4,831,617 | 2,022,582 | 2,809,035 | 41.86% | -0.86 |
