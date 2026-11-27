# T4 — LLC WRITE misses (ROI), Config C, seed 1, 14 traces

WRITE misses = writebacks from L2 that miss in the LLC (F8, F10). Reduction = 1 − RG/RAC.

| Trace | Set | LRU | RAC | RAC-RG K=4 | RG vs RAC |
|---|---|---|---|---|---|
| xalancbmk | D | 0 | 14 | 0 | −100.0% |
| mcf (429) | D | 695 | 20,294 | 1,591 | −92.2% |
| libquantum | D | 0 | 129,567 | 2,010 | −98.4% |
| GemsFDTD | D | 9 | 133,573 | 2,679 | −98.0% |
| milc | D | 3 | 177,596 | 3,968 | −97.8% |
| sphinx3 | D | 42 | 6,343 | 235 | −96.3% |
| soplex | D | 336 | 205,868 | 7,233 | −96.5% |
| lbm | D | 0 | 562,069 | 10,234 | −98.2% |
| astar | D | 0 | 2,590 | 53 | −98.0% |
| mcf_s (605) | D | 0 | 449,790 | 12,829 | −97.1% |
| omnetpp | H | 1,613 | 98,086 | 6,330 | −93.5% |
| gcc | H | 53 | 107,283 | 1,994 | −98.1% |
| leslie3d | H | 0 | 57,569 | 1,143 | −98.0% |
| cactuBSSN | H | 5 | 7 | 5 | −28.6% |
