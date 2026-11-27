# T7 — POST-HOC: trace classes (rule fixed before computing: docs/TASKS.md P6 task 7)

**POST-HOC.** Features from Config C seed-1 logs (ROI): LRU and Random TOTAL hit rate, LRU demand MPKI, LLC WRITE share of LRU's LLC accesses. Priority: insensitive (LRU demand MPKI < 1.0) > streaming (LRU hit < 5%) > thrash-prone (Random hit > LRU hit + 10 pp) > recency-friendly.

| Trace | Set | LRU hit | Random hit | Random − LRU (pp) | LRU demand MPKI | WRITE share | Class |
|---|---|---|---|---|---|---|---|
| xalancbmk | D | 27.93% | 86.74% | +58.81 | 13.713 | 0.0% | thrash-prone |
| mcf (429) | D | 1.78% | 10.43% | +8.65 | 53.008 | 1.7% | streaming |
| libquantum | D | 17.53% | 12.68% | -4.86 | 23.756 | 17.5% | recency-friendly |
| GemsFDTD | D | 37.82% | 29.53% | -8.30 | 10.772 | 35.6% | recency-friendly |
| milc | D | 27.82% | 20.34% | -7.48 | 16.443 | 27.8% | recency-friendly |
| sphinx3 | D | 6.52% | 16.12% | +9.60 | 11.796 | 2.6% | recency-friendly |
| soplex | D | 42.42% | 38.41% | -4.01 | 23.060 | 26.6% | recency-friendly |
| lbm | D | 42.86% | 33.01% | -9.86 | 28.424 | 42.9% | recency-friendly |
| astar | D | 59.19% | 63.11% | +3.92 | 0.784 | 17.6% | insensitive |
| mcf_s (605) | D | 42.01% | 36.15% | -5.87 | 42.750 | 30.1% | recency-friendly |
| omnetpp | H | 39.79% | 32.69% | -7.10 | 13.189 | 22.9% | recency-friendly |
| gcc | H | 71.98% | 64.49% | -7.49 | 6.260 | 19.8% | recency-friendly |
| leslie3d | H | 20.30% | 16.44% | -3.86 | 8.552 | 20.3% | recency-friendly |
| cactuBSSN | H | 0.02% | 0.02% | +0.00 | 0.972 | 0.0% | insensitive |

## Geometric-mean speedup over LRU per class

| Class | Traces | Random | RAC | V-Way | RAC-RG K=4 | RAC-AD | Winner |
|---|---|---|---|---|---|---|---|
| insensitive | 2 (astar, cactuBSSN) | 1.0035 | 1.0056 | 1.0094 | 1.0049 | 1.0049 | V-Way |
| streaming | 1 (mcf (429)) | 1.0454 | 1.0467 | 1.0056 | 0.9946 | 1.0411 | RAC |
| thrash-prone | 1 (xalancbmk) | 1.2967 | 1.3000 | 0.9198 | 1.1612 | 1.2909 | RAC |
| recency-friendly | 10 (libquantum, GemsFDTD, milc, sphinx3, soplex, lbm, mcf_s (605), omnetpp, gcc, leslie3d) | 0.9688 | 0.9691 | 1.0163 | 0.9658 | 0.9695 | V-Way |

Winner = policy with the highest class geomean, or LRU if no policy exceeds 1.0.
