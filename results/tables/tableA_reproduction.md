# Table A — Reproduction (Config R: per-trace run length matched to Table I accesses)

Hit rate = LLC TOTAL hits / LLC TOTAL accesses (ROI). Diff = ours − Table I, in percentage points.
RAC: mean ± std over seeds 1-5; rac_ghost (diagnostic, pre-AS10 behaviour, NOT our RAC): seeds 1-3; LRU: 1 run.

| Trace | Source | n | IPC | LLC accesses | Hits | Hit rate | Diff vs Table I (pp) |
|---|---|---|---|---|---|---|---|
| namd | Table I | | 1.855 | 15,835 | 9,624 | 60.82% | |
| namd | RAC (ours) | 5 | 3.3830 ± 0.0000 | 17,046 ± 0 | 8,068 ± 0 | 47.33 ± 0.00% | -13.49 |
| namd | rac_ghost | 3 | 3.3830 ± 0.0000 | 17,046 ± 0 | 8,068 ± 0 | 47.33 ± 0.00% | -13.49 |
| namd | LRU | 1 | 3.3830 | 17,046 | 8,068 | 47.33% | -13.49 |
| gobmk | Table I | | 0.787 | 1,541 | 516 | 33.51% | |
| gobmk | RAC (ours) | 5 | 1.2210 ± 0.0000 | 1,577 ± 0 | 431 ± 0 | 27.33 ± 0.00% | -6.18 |
| gobmk | rac_ghost | 3 | 1.2210 ± 0.0000 | 1,577 ± 0 | 431 ± 0 | 27.33 ± 0.00% | -6.18 |
| gobmk | LRU | 1 | 1.2210 | 1,577 | 431 | 27.33% | -6.18 |
| astar | Table I | | 0.677 | 266,407 | 215,328 | 80.82% | |
| astar | RAC (ours) | 5 | 1.4280 ± 0.0000 | 273,250 ± 0 | 223,733 ± 66 | 81.88 ± 0.02% | +1.06 |
| astar | rac_ghost | 3 | 1.4310 ± 0.0000 | 273,250 ± 0 | 227,538 ± 25 | 83.27 ± 0.01% | +2.45 |
| astar | LRU | 1 | 1.4140 | 273,251 | 213,780 | 78.24% | -2.58 |
| mcf | Table I | | 0.151 | 4,821,138 | 2,060,109 | 42.72% | |
| mcf | RAC (ours) | 5 | 0.3185 ± 0.0001 | 4,831,088 ± 2,291 | 1,730,009 ± 2,017 | 35.81 ± 0.03% | -6.91 |
| mcf | rac_ghost | 3 | 0.3421 ± 0.0002 | 4,832,989 ± 1,799 | 2,069,230 ± 1,628 | 42.81 ± 0.02% | +0.09 |
| mcf | LRU | 1 | 0.3426 | 4,831,617 | 2,022,582 | 41.86% | -0.86 |

## Verdict (CLAUDE.md criteria, hit rate of RAC vs Table I)

| Trace | RAC hit rate | Table I | Verdict |
|---|---|---|---|
| namd | 47.33% | 60.82% | outside ±2 pp (-13.49 pp) — no replacement activity (F4) |
| gobmk | 27.33% | 33.51% | outside ±2 pp (-6.18 pp) — no replacement activity (F4) |
| astar | 81.88% | 80.82% | full (within ±2 pp) |
| mcf | 35.81% | 42.72% | outside ±2 pp (-6.91 pp) |

- Rank order by hit rate, Table I: astar > namd > mcf > gobmk
- Rank order by hit rate, ours (RAC): astar > namd > mcf > gobmk
- Same rank order: yes; all traces within ±2 pp: no
- **Overall: TREND reproduction**
- (Information) rank order by IPC, Table I: namd > gobmk > astar > mcf; ours: namd > astar > gobmk > mcf
- (Information) IPC ratio ours/Table I: namd 1.82x, gobmk 1.55x, astar 2.11x, mcf 2.11x
