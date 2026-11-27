# Case-4 (double eviction) frequency of RAC

RAC_STATS counters cover warmup + sim. Fills = case1 + case2 + case3 + case4. Mean ± std over seeds 1-5.

| Config | Trace | n | Fills | case4 count | case4 share of fills | case3 (random eviction, tag set has space) |
|---|---|---|---|---|---|---|
| R | namd | 5 | 19,305 ± 0 | 0.0 ± 0.0 | 0.00000 ± 0.00000% | 0 ± 0 |
| R | gobmk | 5 | 9,777 ± 0 | 0.0 ± 0.0 | 0.00000 ± 0.00000% | 0 ± 0 |
| R | astar | 5 | 52,697 ± 66 | 5.0 ± 2.3 | 0.00949 ± 0.00445% | 19,918 ± 66 |
| R | mcf | 5 | 5,468,660 ± 1,305 | 24.0 ± 11.9 | 0.00044 ± 0.00022% | 5,435,844 ± 1,292 |
| C | namd | 5 | 19,305 ± 0 | 0.0 ± 0.0 | 0.00000 ± 0.00000% | 0 ± 0 |
| C | gobmk | 5 | 14,438 ± 0 | 0.0 ± 0.0 | 0.00000 ± 0.00000% | 0 ± 0 |
| C | astar | 5 | 93,232 ± 131 | 13.8 ± 4.9 | 0.01480 ± 0.00522% | 60,436 ± 131 |
| C | mcf | 5 | 7,084,976 ± 1,493 | 32.4 ± 14.3 | 0.00046 ± 0.00020% | 7,052,143 ± 1,484 |
