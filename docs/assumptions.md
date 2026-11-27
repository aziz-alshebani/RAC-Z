# Assumptions log

Every point where the paper is ambiguous. Format: ID · paper text · our choice · reason · alternative to test later.

| ID | Paper says | Our choice | Reason | Alternative |
|---|---|---|---|---|
| AS1 | "random element from the data directory is evicted" | Uniform random over **all** valid data lines (global) | Follows V-Way / MIRAGE global data store | Random within the 16 data ways of the same set index |
| AS2 | "shared pool mechanism" (not specified) | Not implemented | No definition given | — |
| AS3 | RNG not specified | `std::mt19937_64`, seed from run config | Reproducible | — |
| AS4 | Warmup / sim instruction counts not given | Calibrated to match Table I LLC access counts (T5 grid: `results/tables/calibration.csv`, `calib_best.md`, `calib_consistency.md`). **Manager decision after T5 (2026-11-14):** metric = LLC TOTAL ACCESS (LOAD kept in tables). **Config R** (reproduction, per-trace match to Table I): namd (50M,100M), gobmk (10M,3M), astar (1M,100M), mcf (50M,66M). **Config C** (common; baselines and Phase B): all traces (50M,100M). No single pair matches all traces (finding F1, `docs/findings.md`) | Only available signal | ChampSim defaults |
| AS5 | Case 4: LRU tag eviction AND random data eviction | Literal: both happen (possible double eviction) | Phase A must be literal | Reuse freed data line (Phase B, B1) |
| AS6 | Core / L1 / L2 / DRAM config not given | ChampSim default config at pinned commit | Most likely what authors used | — |
| AS7 | ChampSim version not given | Release tag `2023-08` (commit 2bba2bd) | Newest release before the HiPC 2024 submission | Tag `2024-12` |
| AS8 | Writeback of a dirty randomly-evicted line not discussed | Send writeback to DRAM; if the queue is full, drop it and count it (`dropped_wb`) | Keeps the model simple; counted so its effect is visible | Stall until queue frees |
| AS9 | Extra latency of tag->data pointer indirection not discussed | No extra latency (LLC latency 20 cycles as default) | Paper reports none | +1..2 cycles LLC hit latency |
| AS10 | Case 3/4: random data eviction, then invalidate its tag via the reverse pointer (CLAUDE.md summary of Sec. II-B, not a verbatim quote) | On random eviction set `valid=false` **and** overwrite the block's `address`/`v_address` with `~0`; every hit asserts the block is valid (also in Random and V-Way) | ChampSim 2bba2bd4 matches LLC hits by address only and ignores `valid`. Without this the "invalidated" tag still hits (ISSUE-1, `docs/issue_ghost_hits.md`), so the old code was not literal. Approved by the manager 2026-11-13. This is a modelling fix, not an algorithm change | Pre-fix behaviour kept only as the diagnostic `champsim_rac_ghost` (NOT our RAC), used to test H1 |

## V-Way baseline (T4) — Qureshi, Thompson, Patt, ISCA 2005

Source of the design: TASKS.md T4 spec (tag store 2048x32, 32768 data lines, 2-bit reuse counter,
rotating-pointer reuse replacement, LRU tag + reuse of its data line when the tag set is full).
The V-Way paper text was not re-read verbatim during T4. On 2026-11-13 the **manager checked**
VW1, VW2, VW3, VW5 and VW8 against the V-Way paper and its ISCA 2005 slides (marked below).
VW4, VW6 and VW7 are modelling choices not covered by that check.

| ID | Spec / paper says | Our choice | Reason | Alternative |
|---|---|---|---|---|
| VW1 | Reuse counter value of a newly inserted line | 0 | A line has shown no reuse yet; matches "counter == 0 -> evict" semantics. **Checked by manager:** the paper resets the counter to 0 when a line is loaded | Initialise to 1 (protects a new line for one sweep) |
| VW2 | "On a hit, increment the counter" (2-bit saturating) | Increment, **saturating at 3**, on every hit **except writeback (WRITE) hits**; LRU stamp likewise | Same rule as ChampSim LRU and our RAC module, so policies see the same "use" events. **Checked by manager.** Saturation verified by unit test `sat` (all 256 lines end at 3, no counter > 3, 410 saturated hits; `docs/unit_test_baselines.md`) | Count writeback hits too |
| VW3 | Pointer position after choosing a victim | Advance one past the victim | Otherwise the next search starts on a line that was just filled with counter 0 and would evict it immediately. **Checked by manager:** PTR advances | Leave pointer on the victim |
| VW4 | Data store initially empty; how free lines are chosen not stated | Free lines handed out in index order 0..32767 until the store is full; after that no line becomes free again (only RAC-style invalidation would free one, V-Way never does) | Simplest; position only matters for the pointer walk | Pointer-driven allocation from the start |
| VW5 | Bound on pointer search length. **Paper (checked by manager): the search is limited to five cycles, with negligible impact on miss rate** | **Main V-Way: unbounded** (terminates within 3 x 32768 + 1 steps with 2-bit counters); `avg_scan`/`max_scan` are reported | An unbounded search always finds a counter-0 line, so it can only help V-Way's hit rate compared with the paper's 5-cycle limit (and the paper reports the limit costs almost nothing). Latency is not modelled (VW6). So the choice favours the baseline, which makes our RAC-vs-V-Way comparison **conservative**. Manager decision 2026-11-13 | 5-cycle limit (evict the line at the pointer after the limit) as a sensitivity variant |
| VW6 | Extra latency of tag->data indirection and of the pointer search | None (LLC latency 20 cycles, as AS9 for RAC) | Same treatment as RAC so the comparison is fair | +1..2 cycles hit latency |
| VW7 | Dirty data line chosen by global replacement | Writeback to DRAM; dropped and counted if the queue is full (`dropped_wb`) | Same as AS8 for RAC | Stall |
| VW8 | Counter of the data line reused by local (tag-LRU) replacement | Reset to 0 (new block) | The line now holds a different block. **Checked by manager:** counter reset to 0 when a line is loaded | Keep the old counter |

## RAC-RG (Phase B, P1) — recency-guided data-store eviction
Spec: `docs/TASKS.md` P1 (manager). Only the data-store victim changes; everything else is `src/rac/rac.cc`.

| ID | Spec says | Our choice | Reason | Alternative |
|---|---|---|---|---|
| RG1 | "sample K distinct valid data lines uniformly (excluding the line just inserted)" | K rejection-sampling draws with rac.cc's distribution over all 2048x32 tag entries; a draw is rejected if invalid, the new line, or already sampled | For K = 1 the RNG sequence is exactly rac.cc's, so K = 1 reproduces RAC (U1) | Sample K at once without replacement (different RNG use) |
| RG2 | mode norm: "rank divided by (valid tags in its set − 1)" | 0 when the candidate is the only valid tag in its set (0/0) | Same value as its rank (0); such a set has no pressure | 1 (it is also the LRU of its set) |
| RG3 | rank = valid tags in its set "used more recently" | Uses rac.cc's LRU timestamps (`last_used`, cycle of the last non-WRITE access or the fill); equal timestamps do not count as more recent; mode ts uses the same timestamps | This is exactly the order the tag-store LRU uses | Separate access counter |
| RG4 | "mean victim rank, victim-rank histogram" | Counted over all random evictions of the run (warmup + simulation), like the RAC_STATS counters | Same scope as the other RAC counters | ROI only |
| RG5 | U2: "sum of fill cases == LLC misses" | **Manager decision after P1:** with warmup 0 the check passes when miss − sum(cases) is 0 or equals unmodified rac's gap on the same point (seed 1) | A small gap also occurs in unmodified rac (synth (0,2M): 14); consistent with misses counted but still in flight (not yet filled) when the simulation stops (not verified) | Strict equality; or bound the gap by the LLC MSHR size |

## RAC-AD (Phase B, P4c) — adaptive RAC / RAC-RG rank K=4 by set dueling
Spec: `docs/TASKS.md` P4c (manager, 2026-11-18). Copy of `src/rac_rg/rac_rg.cc`; only the choice of K per data-store
eviction changes (`src/rac_ad/rac_ad.cc`).

| ID | Spec says | Our choice | Reason | Alternative |
|---|---|---|---|---|
| AD1 | "32 leader sets always K=1, 32 always RG rank K=4; leaders chosen by a fixed rule (e.g. set index bits, as in DIP)" | DIP complement-select: 2048 sets = 32 constituencies of 64; c = set >> 6, o = set & 63; K=1 leader if o == c, K=4 leader if o == 63 − c (never equal since c ≤ 31) | Fixed, spread over the whole index range, no extra storage; the DIP rule | Random leader choice; leaders at fixed stride |
| AD2 | "global victim choice depends on the tag set whose fill triggers the eviction" | The set of the filled block decides K (case 3 and case 4 evictions alike). The victim itself is still sampled globally | As specified; the victim may lie in any set | Role of the victim's set |
| AD3 | "PSEL 10-bit saturating, initial 512" | 0..1023, starts at 512, saturates at both ends | As specified | — |
| AD4 | "demand miss (LOAD, RFO, TRANSLATION; not WRITE) in a leader" | Counted when the miss is filled (`update_replacement_state` with hit = 0, type LOAD/RFO/TRANSLATION). ChampSim reports no miss event to the replacement module before the fill; misses merged in one MSHR entry count once; misses still in flight at the end are not counted | Only point where the module sees a miss | Hook in cache.cc (changes ChampSim, AS7) |
| AD5 | "followers use K=4 if PSEL > 511, else K=1" | As specified; PSEL read at each follower eviction | As specified | — |
| AD6 | "FORCE=1 must equal RAC exactly; FORCE=4 must equal RG rank K=4 exactly" | Mode fixed to rank; for a given K the sampling code and RNG draws are identical to rac_rg; PSEL updates never consume RNG draws | Makes the forced modes bit-exact (tested by `scripts/ad_check.py`) | — |
| AD7 | (not specified) order of PSEL update and eviction on the same fill | The fill's own demand miss updates PSEL first; then K is chosen for the eviction this fill triggers | The miss happened before its fill | Choose K first |

**Observed limitation (smoke run, 2026-11-18; not a decision):** the victim is global, so the K used on a leader set's
fill evicts lines in *any* set, while a leader set's own misses depend mostly on evictions triggered by the other
(follower) sets. On synth_hotset (seed 1, 500K + 2M) the two leader groups had almost equal demand misses
(leader_miss_k1 19,671 vs leader_miss_k4 19,628), PSEL ended at 555 and followers used K=4 for 100% of evictions,
although RAC (K=1) has 20,183 LLC hits there vs 678 for RAC-RG K=4. The adaptive run gave 656 hits (IPC 0.1324,
= RAC-RG K=4). Leader misses may therefore not measure the leader policy's effect (see the manager's "known
limitation" note, still to be received in full).

### RAC-AD mode "epoch" (temporal dueling, P4c-D; manager 2026-11-18). Values fixed before any result; not tuned.
| ID | Spec says | Our choice | Reason | Alternative |
|---|---|---|---|---|
| AD8 | "W = 262,144 demand accesses" | W = 262,144 LLC demand accesses (LOAD, RFO, TRANSLATION) | As specified | — |
| AD9 | "ignore the first W/4 of each window; count demand misses in the remaining 3W/4" | Position within the window ≥ 65,536 → the miss is counted | As specified | — |
| AD10 | "exploit the K with fewer counted misses for 8W, then repeat sample + exploit" | Epoch = K=1 sample (W) → K=4 sample (W) → exploit (8W) = 10W accesses; counters reset at the start of each epoch; counting starts at the first access (warmup included) | As specified; one epoch boundary per 2,621,440 demand accesses | Start epochs at the ROI |
| AD11 | "count demand accesses at the LLC" | Demand hits are counted at the hit (`update_replacement_state`, hit = 1); demand misses at their fill (hit = 0), as AD4; misses still in flight at a window edge count in the window where they are filled; WRITE/PREFETCH not counted | The replacement module sees misses only at the fill | Hook in cache.cc (changes ChampSim) |
| AD12 | (not specified) tie | Equal counted misses → K=1 (RAC, the paper's design) | Default to the original policy | K=4 |
| AD13 | (not specified) scope | In epoch mode all sets use the K of the current phase (no leader sets); a miss's fill updates the counters before the K for the eviction it triggers is read; PSEL is still updated but unused; RAC_AD_FORCE overrides the mode | Temporal instead of spatial dueling (F13) | — |
| AD14 | P5b (user, 2026-11-19; **post-hoc**, chosen after P5a): "RAC-AD epoch, W = 32,768 and 65,536" | Env `RAC_AD_W=<W>` (positive multiple of 4) overrides W; skip = W/4, exploit = 8W, epoch = 10W as before; default 262,144 unchanged; policies `rac_ad_epoch_w32768`, `rac_ad_epoch_w65536` | Smaller W gives more decisions per run (P5a had 0-3) | W = 131,072 (dropped for time) |

### RAC-AD mode "epoch2" (P5b step 3, user 2026-11-19). Values fixed before any epoch2 result; not tuned.
| ID | Spec says | Our choice | Reason | Alternative |
|---|---|---|---|---|
| AD15 | "choose K=4 only if its counted misses are >= 2% lower than K=1's, else K=1" | K=4 iff m4 × 100 ≤ m1 × 98 and m4 < m1 (integer arithmetic; m1 = m4 = 0 → K=1) | Exactly "≥ 2% lower"; avoids choosing K=4 when both are 0 | Floating-point ratio |
| AD16 | "exploit 8W, doubled when the decision repeats (max 64W), reset to 8W on change" | First decision: 8W. Each later decision: same K as the previous decision → exploit = min(2 × previous, 64W); different K → 8W. Epoch = 2W (sampling) + exploit | As specified | Count repeats over more than one epoch |
| AD17 | "W = best W from step 2" | Best of the epoch-mode runs on the 10 development traces by 10-trace geometric-mean speedup over LRU, over W ∈ {32,768, 65,536 (step 2), 262,144 (P5a)} | All three are epoch mode on the same traces and configuration | Only the two step-2 values |
| AD18 | (not specified) sampling in epoch2 | Same as epoch: K=1 for W, then K=4 for W, first W/4 of each window ignored (AD8-AD11, AD13); RAC_AD_W sets W; statistics line `RAC_AD_EPOCH2_STATS` (doublings, resets, max/last exploit); modes set/epoch unchanged | Only the decision rule and exploit length differ | — |

## Storage overhead (P5b step 6, analytic; `scripts/storage_table.py`)
| ID | Question | Our choice | Reason | Alternative |
|---|---|---|---|---|
| ST1 | Address width | 48-bit physical address, 64 B lines (6 offset bits), 2048 sets (11 index bits) → 31-bit tag | Typical x86-64 physical address width | 52-bit (tag 35) |
| ST2 | Baseline LRU state | 16-way LRU as a 4-bit recency rank per line; tag + valid + dirty per line | ChampSim's LRU keeps a full order; a rank per way is the usual hardware estimate | Tree-PLRU (15 bits per set) |
| ST3 | RAC structures | Tag store 2048 x 32 entries: tag + valid + dirty + 5-bit LRU + 15-bit forward pointer; data store 32,768 lines: 16-bit reverse pointer + valid | Paper: forward pointer per tag, reverse pointer per data line, LRU in the tag store | Dirty bit in the data store (same total) |
| ST4 | Random source | One 16-bit LFSR (RAC, RAC-RG, RAC-AD, Random) | Common hardware choice; the simulator's mt19937_64 is not hardware | 32-bit LFSR |
| ST5 | V-Way | RAC structures + 2-bit reuse counter per data line + 15-bit global replacement pointer | Qureshi et al. 2005 | — |
| ST6 | RAC-RG K candidates | K x (16-bit tag-entry index + 5-bit rank) registers; ranks read from existing LRU bits (no new per-line state) | Victim chosen among K sampled lines; only temporary registers | Sequential compare (fewer registers) |
| ST7 | RAC-AD epoch counters | Position counter up to 10W, two miss counters up to 3W/4, 1-bit chosen K | AD8-AD13 | — |
| ST8 | RAC-AD epoch2 counters | Position counter up to 66W, two miss counters up to 3W/4, 1-bit chosen K, exploit-length register up to 64W | AD15-AD18 | — |
| ST9 | RAC-AD set | RAC-RG K=4 + 10-bit PSEL; leader sets identified by fixed index logic (no storage) | AD1, AD3 | Leader table |
Data bits (2 MB = 16,777,216 bits) are not counted as overhead; percentages are relative to them. Logic (comparators,
muxes) is not counted.
| AD19 | **POST-HOC** (manager 2026-11-19): "epoch2 without the 2% threshold (fewer counted misses wins; tie → K=1)" | Mode `epoch2noh`: K=4 iff m4 < m1; exploit 8W, doubling on repeat (max 64W), reset on change, as AD16; W = 65,536 (policy `rac_ad_epoch2noh_w65536`); modes set/epoch/epoch2 unchanged | As specified; isolates the effect of the hysteresis (AD15) | — |
