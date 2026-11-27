# RAC-Z: Reproducing, Evaluating and Improving the Random Adaptive Cache (RAC) Replacement Policy

This repository holds the code, configurations, raw simulation logs and analysis scripts for the paper.
It does three things:

1. **Reproduces** the RAC last-level-cache placement policy (Ahire, Menon, Muley, Prasad, IEEE HiPC 2024,
   arXiv:2502.02349) in ChampSim, implemented literally from the paper. The tag store is 2048 sets × 32 ways
   with LRU, and the data store is 2048 × 16 with random eviction.
2. **Evaluates** RAC against LRU, Random, V-Way and SHiP, all on the same setup over 14 SPEC CPU traces
   (10 development and 4 held-out).
3. **Improves** it with **RAC-Z**, which switches between RAC's random data-store eviction (K=1) and
   recency-guided sampled eviction (K=4). The switch uses set dueling with epochs (`rac_ad`, mode
   `epoch2noh`, W = 65,536).

## Main results

The setup is ChampSim `2bba2bd`, a 2 MB LLC (2048 × 16), warmup 50M and simulation 100M instructions.
Results are given as geometric-mean IPC speedup over LRU. RAC-Z is the mean of seeds 1–3, and the other
policies use seed 1. For RAC, the mean over all its seeds gives the same 14-program value
(`results/tables/seed_compare.md`).

| Policy | All 14 programs | Development (10) | Held-out (4) |
|---|---|---|---|
| RAC | **+0.04%** | +1.27% | −2.97% |
| RAC-Z (mean of 3 seeds) | **+0.16%** | +1.18% | −2.36% |
| V-Way | **+0.73%** | +0.49% | +1.34% |
| SHiP | **+1.86%** | +2.55% | +0.16% |

- **DRRIP is excluded.** ChampSim `2bba2bd` DRRIP samples 64 leader sets, but its code uses only one leader
  set per policy, and the other 62 sampled sets get no insertion priority. On gcc, that single set drives the
  policy selector to BIP, and IPC drops 40%. A writeback fix (`drrip_wbfix`) does not change this. See
  `docs/findings.md` (X3) and `results/tables/drrip_check.md`.
- **Per-program tables, seed spreads and the ablation** are in `results/tables/extra_results.md`,
  `results/tables/seed_compare.md` and `results/tables/ablation.md`. The ablation steps are
  LRU → RAC → K=4 only → RAC-Z.
- **The paper's Table I reproduction** is in `results/paper/T1_tableI_reproduction.md`.
- **All paper tables and figures** (T1–T8, F1–F5) are in `results/paper/`.

## Repository layout

| Path | Contents |
|---|---|
| `src/rac` | RAC as published (tag store 32-way LRU, data store 16-way random) |
| `src/rac_rg` | RAC + recency-guided sampled eviction (K = number of sampled data lines) |
| `src/rac_ad` | RAC-Z / RAC-AD: adaptive choice between K=1 and K=4 (set or epoch dueling) |
| `src/vway` | V-Way cache with reuse replacement (baseline) |
| `src/random_repl` | Random replacement (baseline) |
| `src/srrip_inc` | ChampSim SRRIP plus the missing `#include <algorithm>` (the `2bba2bd` file does not compile) |
| `src/drrip_diag`, `src/drrip_wbfix` | ChampSim DRRIP with counters only, and with a writeback-hit fix (used only for the DRRIP check) |
| `src/rac_ghost` | Diagnostic copy of RAC *without* the ghost-hit fix (not a result policy) |
| `configs/` | ChampSim JSON configurations: `lru.json` with only the LLC replacement changed |
| `scripts/` | build, run, log-check and table/figure scripts |
| `results/raw/` | every ChampSim log (551 files, 5 MB) with its policy, seed, commit, exit code and wall-clock footer. 535 are at the top level. `ghost_affected/` holds logs from before the ghost-hit fix, and `interrupted/` holds 6 interrupted runs that were rerun. No table uses either folder. |
| `results/tables/`, `results/paper/` | generated tables and figures |
| `docs/assumptions.md` | every ambiguity in the RAC paper, with our choice and the alternative |
| `docs/findings.md` | all findings, including the ghost-hit fix and the DRRIP defect |

**Patches to ChampSim:** none in ChampSim's own source. All changes are replacement modules in `src/`, which
are linked into `champsim/replacement/`. The **ghost-hit fix** (`assumptions.md` AS10) is part of `src/rac`,
`src/rac_ad` and `src/vway`. A block's address is cleared whenever it is invalidated, and every hit asserts
that the block is valid. The **SRRIP include fix** is `src/srrip_inc`.

## Build

The build targets Ubuntu/Debian/WSL2.

```bash
sudo apt-get install -y build-essential git python3 xz-utils wget libfmt-dev libcli11-dev \
     libbz2-dev liblzma-dev zlib1g-dev nlohmann-json3-dev
scripts/build_champsim.sh                    # clone ChampSim, checkout 2bba2bd, link src/*, build all configs
scripts/build_champsim.sh configs/rac.json   # or build just one
```

Binaries are written to `champsim/bin/champsim_<name>`. Asserts stay on (no `-DNDEBUG`).

## Traces (not included)

The traces are DPC-3 ChampSim traces from `https://dpc3.compas.cs.stonybrook.edu/champsim-traces/speccpu/`.
Download one with `scripts/fetch_trace.sh <name>`. It resumes partial downloads and runs `xz -t` on the
file, which is saved to `traces/<name>.champsimtrace.xz`.

- **14 evaluation traces:**
  - Development: 623.xalancbmk_s-165B, 429.mcf-217B, 462.libquantum-1343B, 459.GemsFDTD-765B,
    433.milc-274B, 482.sphinx3-234B, 450.soplex-92B, 470.lbm-1274B, 473.astar-153B, 605.mcf_s-1536B
  - Held-out: 620.omnetpp_s-874B, 403.gcc-17B, 437.leslie3d-271B, 607.cactuBSSN_s-4248B
- **RAC paper Table I:** 444.namd-120B, 445.gobmk-17B, 473.astar-153B, 605.mcf_s-1536B
- **Held-out selection screening only:** 403.gcc-48B, 453.povray-887B, 454.calculix-104B, 603.bwaves_s-5359B,
  638.imagick_s-4128B, 648.exchange2_s-1699B, 649.fotonik3d_s-1B, 654.roms_s-1021B, 657.xz_s-56B
- **Synthetic traces:** `synth_hotset` and `synth_loop1p2` come from `scripts/gen_synth_trace.py`, and the
  unit-test traces come from `scripts/gen_case_trace.py`.

## Run one experiment

```bash
# <policy> <seed> <trace>:<warmup>:<sim>
scripts/run_policy.sh rac_ad_epoch2noh_w65536 1 403.gcc-17B:50000000:100000000   # RAC-Z
scripts/run_policy.sh lru 1 403.gcc-17B:50000000:100000000                       # LRU
python3 scripts/logcheck.py results/raw/run_lru_seed1_403.gcc-17B_w50000000_s100000000.log
```

The policy name selects the binary and its environment:

| Policy name | Binary and environment |
|---|---|
| `lru`, `rac`, `vway`, `random`, `ship`, `srrip`, `drrip` | `champsim_<name>` |
| `rac_rg_rank_k4` | `champsim_rac_rg`, `RAC_K=4` |
| `rac_ad_epoch2noh_w65536` | `champsim_rac_ad`, `RAC_AD_MODE=epoch2noh`, `RAC_AD_W=65536` |

The seed is passed as `RAC_SEED`.

- **Log location:** `results/raw/run_<policy>_seed<seed>_<trace>_w<warmup>_s<sim>.log`.
- **Validity:** a run is invalid if the trace looped (`Reached end of trace`), the exit code is non-zero,
  or "Simulation complete" is missing. `scripts/logcheck.py` checks this, and every table script excludes
  invalid runs.
- **Batches:** `scripts/run_queue.sh` runs a list of jobs in parallel. Set `MAX_SLOTS` for the number of
  jobs (default 3).

## Regenerate the tables

Every number comes from a log in `results/raw/`. The scripts only read logs and need no simulation.

```bash
python3 scripts/paper.py           # results/paper/ T1-T8, F1-F5, README
python3 scripts/extra_tables.py    # results/tables/extra_results.md, ablation.md
python3 scripts/seed_compare.py    # results/tables/seed_compare.md
python3 scripts/drrip_check.py     # results/tables/drrip_check.md
python3 scripts/racz_hitrate.py    # results/tables/racz_hitrate.md
python3 scripts/storage_table.py 65536   # results/tables/storage_overhead.md
python3 scripts/parse_results.py && python3 scripts/make_tables.py   # Phase A tables
```

`scripts/paper.py` needs matplotlib (`pip install matplotlib`). The extra runs from 2026-11-27 (RAC-Z seeds 2–3,
SHiP, DRRIP, SRRIP and the DRRIP variants) were added after `results/paper/` and `racz_hitrate.md` were generated.
Re-running `paper.py` therefore files those runs under older phases in the T6 run counts, and
`racz_hitrate.py` adds RAC-Z seeds 2–3. Verified byte-identical on regeneration: T1–T5, T7, T8, the PNG
figures, `extra_results.md`, `ablation.md`, `seed_compare.md`, `drrip_check.md` and `storage_overhead.md`.

Each intermediate table in `results/tables/` names the script that wrote it in its header. Examples are
`calib_table.py`, `p2_table.py` to `p5b_table.py`, `heldout_table.py`, `f9_diag.py` and `vway_loop.py`.

## License

MIT, see `LICENSE`.
