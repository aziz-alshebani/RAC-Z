# Table B — Baselines on the common configuration (Config C: warmup 50M, sim 100M, all traces)

Random and RAC: mean ± std over seeds 1-5; LRU and V-Way: 1 run (deterministic).
Speedup = IPC / IPC(LRU) (mean IPC for Random and RAC).

| Trace | Policy | n | Hit rate | IPC | Speedup vs LRU | LLC accesses |
|---|---|---|---|---|---|---|
| namd | LRU | 1 | 47.33% | 3.3830 | 1.0000 | 17,046 |
| namd | Random | 5 | 47.33 ± 0.00% | 3.3830 ± 0.0000 | 1.0000 | 17,046 ± 0 |
| namd | RAC | 5 | 47.33 ± 0.00% | 3.3830 ± 0.0000 | 1.0000 | 17,046 ± 0 |
| namd | V-Way | 1 | 47.33% | 3.3830 | 1.0000 | 17,046 |
| gobmk | LRU | 1 | 35.03% | 1.4020 | 1.0000 | 1,179 |
| gobmk | Random | 5 | 35.03 ± 0.00% | 1.4020 ± 0.0000 | 1.0000 | 1,179 ± 0 |
| gobmk | RAC | 5 | 35.03 ± 0.00% | 1.4020 ± 0.0000 | 1.0000 | 1,179 ± 0 |
| gobmk | V-Way | 1 | 35.03% | 1.4020 | 1.0000 | 1,179 |
| astar | LRU | 1 | 59.19% | 1.4260 | 1.0000 | 192,129 |
| astar | Random | 5 | 63.15 ± 0.04% | 1.4366 ± 0.0005 | 1.0074 | 192,135 ± 13 |
| astar | RAC | 5 | 64.92 ± 0.07% | 1.4416 ± 0.0005 | 1.0109 | 192,131 ± 1 |
| astar | V-Way | 1 | 65.82% | 1.4530 | 1.0189 | 192,130 |
| mcf | LRU | 1 | 42.01% | 0.3413 | 1.0000 | 7,372,410 |
| mcf | Random | 5 | 36.15 ± 0.02% | 0.3293 ± 0.0001 | 0.9649 | 7,372,361 ± 762 |
| mcf | RAC | 5 | 36.02 ± 0.02% | 0.3172 ± 0.0001 | 0.9294 | 7,373,517 ± 2,813 |
| mcf | V-Way | 1 | 40.00% | 0.3417 | 1.0012 | 7,373,648 |
