# T5 — Multi-seed evidence (mean ± sample std over seeds)

Only randomized policies have seeds (LRU and V-Way are deterministic).

| Study | Trace | Config | Policy | Seeds | IPC | LLC hit rate |
|---|---|---|---|---|---|---|
| Phase A (T6) | namd | R | rac | 5/5 | 3.3830 ± 0.0000 | 47.33 ± 0.00% |
| Phase A (T6) | gobmk | R | rac | 5/5 | 1.2210 ± 0.0000 | 27.33 ± 0.00% |
| Phase A (T6) | astar | R | rac | 5/5 | 1.4280 ± 0.0000 | 81.88 ± 0.02% |
| Phase A (T6) | mcf_s (605) | R | rac | 5/5 | 0.3185 ± 0.0001 | 35.81 ± 0.03% |
| P2 | astar | C | random | 5/5 | 1.4366 ± 0.0005 | 63.15 ± 0.04% |
| P2 | astar | C | rac | 5/5 | 1.4416 ± 0.0005 | 64.92 ± 0.07% |
| P2 | astar | C | rac_rg_rank_k2 | 3/3 | 1.4400 ± 0.0000 | 65.80 ± 0.04% |
| P2 | astar | C | rac_rg_rank_k4 | 3/3 | 1.4397 ± 0.0006 | 66.09 ± 0.06% |
| P2 | astar | C | rac_rg_rank_k8 | 3/3 | 1.4390 ± 0.0000 | 65.53 ± 0.04% |
| P2 | astar | C | rac_rg_ts_k4 | 3/3 | 1.4400 ± 0.0000 | 66.07 ± 0.01% |
| P2 | astar | C | rac_rg_norm_k4 | 3/3 | 1.4403 ± 0.0006 | 66.22 ± 0.12% |
| P2 | mcf_s (605) | C | random | 5/5 | 0.3293 ± 0.0001 | 36.15 ± 0.02% |
| P2 | mcf_s (605) | C | rac | 5/5 | 0.3172 ± 0.0001 | 36.02 ± 0.02% |
| P2 | mcf_s (605) | C | rac_rg_rank_k2 | 3/3 | 0.3214 ± 0.0000 | 41.44 ± 0.01% |
| P2 | mcf_s (605) | C | rac_rg_rank_k4 | 3/3 | 0.3225 ± 0.0001 | 42.86 ± 0.01% |
| P2 | mcf_s (605) | C | rac_rg_rank_k8 | 3/3 | 0.3222 ± 0.0000 | 42.53 ± 0.03% |
| P2 | mcf_s (605) | C | rac_rg_ts_k4 | 3/3 | 0.3228 ± 0.0001 | 42.80 ± 0.02% |
| P2 | mcf_s (605) | C | rac_rg_norm_k4 | 3/3 | 0.3226 ± 0.0001 | 42.92 ± 0.01% |
| P6 (held-out) | omnetpp | C | rac | 3/3 | 0.5572 ± 0.0001 | 33.09 ± 0.02% |
| P6 (held-out) | omnetpp | C | rac_ad_epoch2_w65536 | 3/3 | 0.5613 ± 0.0002 | 35.47 ± 0.04% |
| P6 (held-out) | gcc | C | rac | 3/3 | 0.6825 ± 0.0001 | 65.42 ± 0.02% |
| P6 (held-out) | gcc | C | rac_ad_epoch2_w65536 | 3/3 | 0.6820 ± 0.0003 | 66.28 ± 0.04% |
| P6 (held-out) | leslie3d | C | rac | 3/3 | 1.1200 ± 0.0000 | 15.84 ± 0.01% |
| P6 (held-out) | leslie3d | C | rac_ad_epoch2_w65536 | 3/3 | 1.1200 ± 0.0000 | 16.13 ± 0.01% |
| P6 (held-out) | cactuBSSN | C | rac | 3/3 | 1.4170 ± 0.0000 | 0.02 ± 0.00% |
| P6 (held-out) | cactuBSSN | C | rac_ad_epoch2_w65536 | 3/3 | 1.4170 ± 0.0000 | 0.02 ± 0.00% |

## Geometric-mean speedup over LRU using seed means where several seeds exist

Held-out: RAC and RAC-AD seeds 1-3. Development: seed means where they exist (RAC on astar and 605.mcf: seeds 1-5), otherwise seed 1.

| Policy | Held-out (4) | All 14 |
|---|---|---|
| RAC | 0.9703 | 1.0004 |
| RAC-AD | 0.9719 | 0.9997 |
