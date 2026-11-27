# T8 — POST-HOC: per-trace oracle choice of K and epoch2-noH

**POST-HOC** analysis (chosen after the held-out result); the official result is the frozen RAC-AD (T2, F18).
Oracle = max(RAC, RAC-RG K=4) speedup over LRU per trace, chosen with hindsight: an upper bound for any selector between K=1 and K=4.

| Trace | Set | RAC | RAC-RG K=4 | RAC-AD frozen | Oracle (POST-HOC) | epoch2-noH (POST-HOC) |
|---|---|---|---|---|---|---|
| xalancbmk | D | 1.3000 | 1.1612 | 1.2909 | 1.3000 | 1.2909 |
| mcf (429) | D | 1.0467 | 0.9946 | 1.0411 | 1.0467 | 1.0390 |
| libquantum | D | 0.8717 | 0.8728 | 0.8717 | 0.8728 | 0.8717 |
| GemsFDTD | D | 1.0901 | 1.0944 | 1.0902 | 1.0944 | 1.0902 |
| milc | D | 0.9085 | 0.9047 | 0.9081 | 0.9085 | 0.9081 |
| sphinx3 | D | 1.0194 | 0.9568 | 1.0273 | 1.0194 | 1.0273 |
| soplex | D | 1.0090 | 0.9980 | 0.9996 | 1.0090 | 0.9996 |
| lbm | D | 0.9992 | 0.9740 | 0.9984 | 0.9992 | 0.9992 |
| astar | D | 1.0112 | 1.0098 | 1.0098 | 1.0112 | 1.0098 |
| mcf_s (605) | D | 0.9294 | 0.9449 | 0.9300 | 0.9449 | 0.9405 |
| omnetpp | H | 0.9767 | 0.9944 | 0.9837 | 0.9944 | 0.9933 |
| gcc | H | 0.9188 | 0.9503 | 0.9179 | 0.9503 | 0.9496 |
| leslie3d | H | 0.9877 | 0.9841 | 0.9877 | 0.9877 | 0.9841 |
| cactuBSSN | H | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

| Geometric mean | LRU | RAC | RAC-RG K=4 | RAC-AD frozen | Oracle (POST-HOC) | epoch2-noH (POST-HOC) |
|---|---|---|---|---|---|---|
| Development (10) | 1.0000 | 1.0127 | 0.9879 | 1.0111 | 1.0149 | 1.0121 |
| Held-out (4) | 1.0000 | 0.9703 | 0.9820 | 0.9718 | 0.9829 | 0.9816 |
| All 14 | 1.0000 | 1.0004 | 0.9862 | 0.9997 | 1.0057 | 1.0033 |
