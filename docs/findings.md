# Findings

Each finding is backed by tables generated from `results/raw/` by scripts in `scripts/`.

## Summary of findings F1–F18 (final wording, 2026-11-19) — ★ = headline result

| ID | Finding (one line) |
|---|---|
| F1 | No single run length reproduces Table I's LLC access counts with the default ChampSim 2023-08 configuration; we use Config R (per trace) and Config C (50M + 100M). |
| F2 | 445.gobmk's LLC access rate collapses after about 50M instructions (phase change). |
| F3 | ChampSim 2023-08 matches LLC hits on the address only, so an invalidated block can still hit ("ghost hits"); our RAC clears the address (AS10). |
| F4 | namd and gobmk never fill RAC's data store at Config R (0 random evictions), so they cannot separate replacement policies. |
| F5 | Our IPC is 1.55–2.11× Table I's on all four traces: the paper's core/memory configuration likely differs from the default. |
| F6 | ★ On the paper's own traces RAC does not beat the missing baselines: V-Way beats RAC on astar and mcf, and RAC is 7.1% below LRU on mcf (Table I's mcf hit rate is consistent with LRU-like behaviour, H1). |
| F7 | Case 4 (double eviction) is negligible (≤ 0.015% of fills); B1 dropped. |
| F8 | Random global eviction causes LLC WRITE misses (mcf: 449,790); recency-guided eviction (RAC-RG K=4) removes 97% of them. |
| F9 | RAC-family IPC loss at equal demand misses is tied to the global-eviction mechanism when the data store is full; config, write pressure, translation misses, prefetching and DRAM write locality ruled out; cause unresolved (open limitation). |
| F10 | RAC-RG K=4 removes 95–100% of LLC WRITE misses on every trace but is the lowest geomean policy (0.9879 over 10 traces). |
| F11 | On the 10 development traces RAC has the best geomean (1.0127), driven by xalancbmk (1.300). |
| F12 | libquantum: identical demand MPKI for all policies yet IPC 0.72–0.83; DRAM write locality (H2) explains it there only (open). |
| F13 | ★ Spatial set dueling (DIP-style leader sets) fails under global victim selection: leaders are not isolated (synth_hotset: wrong choice, K=4 for 100% of follower evictions). |
| F14 | No fixed K beats RAC (K=2 0.9977, K=4 0.9879 vs RAC 1.0127 over 10 traces). |
| F15 | RAC-AD epoch (W=262,144): pre-registered verdict PARTIAL (1.0064: above fixed K, below RAC). |
| F16 | Temporal dueling with W=65,536 and epoch2 (2% hysteresis, growing exploit) reaches 1.0111 on the development traces, still below RAC; frozen design epoch2 W=65,536. |
| F17 | ★ Storage: RAC costs +344 KB (+16.8% of the 2 MB data store) over LRU; RAC-RG/RAC-AD add only 84–163 bits on top of RAC. |
| F18 | ★ Held-out (run once after the freeze): no RAC-family policy beats LRU (RAC 0.9703, RAC-RG K=4 0.9820, RAC-AD 0.9718); over all 14 traces RAC 1.0004 and RAC-AD 0.9997 are within 0.1% of LRU, and no single policy dominates. |

### POST-HOC analyses (P6, 2026-11-19; labelled POST-HOC; the frozen result F18 stays official)
| ID | Finding (one line) |
|---|---|
| PH1 | With the held-out Random/V-Way baselines added (T2), **V-Way has the best geomean over LRU: held-out 1.0134, all 14 traces 1.0073** (RAC 0.9703 / 1.0004, Random 0.9705 / 0.9996). |
| PH2 | Per-trace oracle choice of K (max of RAC and RAC-RG K=4, hindsight): dev 1.0149, held-out 0.9829, 14 traces 1.0057 — an upper bound for any K=1/K=4 selector; still below V-Way over 14 traces. |
| PH3 | epoch2-noH (epoch2 without the 2% threshold, AD19): dev 1.0121, held-out 0.9816, 14 traces 1.0033 — closer to the oracle than the frozen epoch2 (0.9997); the hysteresis cost 0.36% over 14 traces (omnetpp 0.9933 vs 0.9837, gcc 0.9496 vs 0.9179). |
| PH4 | Trace classes (rule fixed first): 10 of 14 traces are recency-friendly, where V-Way wins (1.0163) and all RAC-family policies lose (0.966–0.970); RAC wins only the thrash-prone (xalancbmk, 1.300) and streaming (429.mcf, 1.047) classes. |
| PH5 | Seeds 1-3 on the held-out traces: IPC std ≤ 0.0003 for RAC and RAC-AD; seed-mean geomeans equal the seed-1 values within 0.0001 (held-out RAC 0.9703, RAC-AD 0.9719). |


Headline: over 14 traces RAC is within 0.1% of LRU and below it on the held-out set, at +16.8% storage; the adaptive
RAC-AD stays within 0.15% of RAC (secondary contribution). Tool notes: N1 (DRAM WQ print bug), N2 (no prefetchers),
N3 (latency printer anomaly).

## F1 — No single run length reproduces Table I access counts (T5)
With the ChampSim default configuration at the pinned commit (`2bba2bd4`, AS6/AS7), no single
(warmup, sim) pair from the T5 grid reproduces the Table I LLC access counts for all four traces.
Best single pair by LLC TOTAL ACCESS: (warmup 50M, sim 100M), mean |relative error| 28.0%,
max 53.0% (mcf +53.0%). Sources: `results/tables/calib_best.md`, `results/tables/calib_consistency.md`.
We do **not** claim a cause. Possible explanations include per-trace run lengths in the paper,
prefetchers, or a different ChampSim version/configuration.
Consequence: two configurations (AS4): Config R (per-trace, matched to Table I) for the reproduction,
Config C (common 50M+100M) for baselines and Phase B.

## F2 — gobmk phase change after ~50M instructions (T5)
445.gobmk's LLC access rate collapses after about 50M instructions: warmup 50M + sim 1M gives
20 LLC accesses, versus 2,775 for warmup 0 + sim 1M (`results/tables/calibration.csv`).
With warmup ≤ 10M gobmk matches Table I at ~3M sim instructions; with warmup 50M it needs ~121M.

## F3 — Ghost hits in ChampSim 2023-08 (T4, ISSUE-1)
ChampSim 2023-08 (`2bba2bd4`) `try_hit` matches LLC blocks by address only and ignores `BLOCK::valid`.
A replacement policy that invalidates a block (sets `valid=false`) without clearing its address creates
"ghost hits": later accesses still hit the evicted line. Details and measurements:
`docs/issue_ghost_hits.md`. Our RAC clears the address on random eviction (AS10); the old behaviour is
kept only as the diagnostic `champsim_rac_ghost`.

## F4 — namd and gobmk do not exercise RAC's data-store replacement at Config R (T6)
At the Config R operating point (matched to Table I accesses), namd and gobmk never fill the
32,768-line data store: valid lines 19,305 (namd) and 9,777 (gobmk); case1 only, 0 random evictions,
identical results for all 5 seeds (`results/tables/t6_summary.md`). These two traces therefore cannot
distinguish replacement policies at this operating point. Their hit-rate gap to Table I
(namd 47.33% vs 60.82% = -13.5 pp; gobmk 27.33% vs 33.51% = -6.2 pp) is therefore not caused by RAC.

## F5 — Systematic IPC gap (T6)
Our RAC IPC (Config R) is 1.55x-2.11x the Table I IPC on all four traces:
namd 3.383 vs 1.855 (1.82x), gobmk 1.221 vs 0.787 (1.55x), astar 1.428 vs 0.677 (2.11x),
mcf 0.3185 vs 0.151 (2.11x) (`results/tables/t6_summary.md`). The gap is systematic, so the authors'
core/memory configuration likely differs from the ChampSim 2023-08 default (AS6).

## H1 status (manager wording after T7)
Table I's mcf hit rate (42.72%) is not consistent with a correct RAC implementation (35.81% under
Config R), but is within 1 pp of LRU-like behaviour: plain LRU (41.86%) and RAC with ghost hits
(42.81%). The data cannot distinguish these. With the F5 IPC gap, no claim about the authors'
implementation is made. (Sources: `results/tables/tableA_reproduction.md`.)
- astar: fixed RAC 81.88% is closer to Table I (80.82%) than rac_ghost (83.27%) or LRU (78.24%).
- namd, gobmk: no random evictions (F4); all policies are identical there.
- **Wording rule:** never state that the authors had this bug; only "consistent with".

## F6 — RAC against the missing baselines (T7/T8, Config C)
(`results/tables/tableB_baselines.md`; Random and RAC: 5 seeds.)
- astar: V-Way 65.82% / IPC 1.4530 > RAC 64.92 ± 0.07% / 1.4416 > Random 63.15% / 1.4366 > LRU 59.19% / 1.4260.
  RAC speedup over LRU 1.0109; V-Way 1.0189.
- mcf: LRU 42.01% / 0.3413 and V-Way 40.00% / 0.3417 beat RAC 36.02 ± 0.02% / 0.3172 (speedup 0.9294,
  i.e. -7.1% IPC). RAC has the hit rate of Random (36.15%) but 3.7% lower IPC than Random
  (`results/tables/mcf_gap.md`: higher average LLC miss latency, +4.3%, not explained by the logged
  counters).
- namd, gobmk: all four policies identical (F4).
- So V-Way beats RAC on both traces with replacement activity, and RAC is below LRU on mcf.

## F7 — Case 4 (double eviction) is very rare (T8)
(`results/tables/case4.md`; counters cover warmup + sim.) Case 4 happens 5.0 ± 2.3 (astar) and
24.0 ± 11.9 (mcf) times per run in Config R, i.e. 0.009% and 0.0004% of RAC fills; Config C:
13.8 and 32.4 times (0.015%, 0.0005%). namd and gobmk: 0. Almost all evicting fills are case 3
(random eviction while the tag set has space). Phase B item B1 (fix the double eviction) therefore
targets an event that is negligible on these traces.
**Manager decision (2026-11-15):** case 4 is negligible; **B1 is dropped as a Phase B contribution.**

## F8 — Random eviction causes LLC WRITE misses on mcf; RAC-RG removes almost all of them (P2b)
(`results/tables/p2b_breakdown.md`, Config C, seed 1.) On 605.mcf, LLC WRITE misses (writebacks from L2 to lines
that the random data-store eviction already removed) are 449,790 for RAC and 419,233 for Random, but 0 for LRU and
6 for V-Way. RAC-RG rank K=4 reduces them to 12,829 (−97.1% vs RAC). Manager assessment: this explains most of
RAC-RG's TOTAL hit-rate gain (36.05% → 42.86%). Demand misses (LOAD+RFO+TRANSLATION) drop 1.6% vs RAC
(4,268,427 → 4,198,936) and IPC rises 1.7% (0.3172 → 0.3225), which is consistent.
Open question (manager): on mcf RAC-RG has the lowest demand MPKI (41.99) but an IPC 5.6% below V-Way
(0.3225 vs 0.3417; V-Way demand MPKI 44.24). Per-type breakdown: `p2b_breakdown.md`, last section; ChampSim
prints no per-type LLC miss latency.

## F9 — RAC-family IPC loss at equal or lower LLC MPKI (CLOSED as an open limitation, 2026-11-18)
On 605.mcf (Config C, seed 1) RAC-RG rank K=4 has the lowest TRANSLATION MPKI (16.38 vs V-Way 18.71), equal LOAD
MPKI (25.61 vs 25.53) and a lower LLC average miss latency than V-Way (703.3 vs 721.7 cycles), yet its IPC is 5.6%
lower (0.3225 vs 0.3417). All RAC-family policies (RAC, RAC-RG) lose 5–7% IPC vs LRU/V-Way at equal or lower LLC
MPKI. Status: **open**.
Diagnostics (below) rule out (a) a configuration difference and (c) our add_wq writeback path; (b) DRAM write
pressure is not supported. Manager conclusion so far: the IPC gap comes from WHICH lines are evicted, not from
configuration or memory pressure. **Working hypothesis (unproven):** global random eviction hits lines on mcf's
pointer-chasing critical path, so fewer total misses can still cost more cycles. Control runs C1–C3 (mcf) are
queued after P4.
Read-only diagnostics (`results/tables/f9_diagnostics.md`, `scripts/f9_diag.py`):
- Config: the generated build files of RAC, RAC-RG and V-Way differ only in the replacement module; LRU differs
  only in LLC ways (16 vs 32). No difference in latency, sets, queue/MSHR sizes, prefetcher, core or DRAM.
- DRAM writes (ROI) on mcf are equal within 0.03% for LRU, V-Way, RAC and RAC-RG (2,217,134–2,217,601); AVG DBUS
  CONGESTED CYCLE 3.979–3.981. V-Way sends as many dirty evictions through the same add_wq path as RAC (3,309,465
  vs 3,307,359; dropped_wb 0 in both).
- RAC-RG vs V-Way on mcf: fewer LLC misses (4,211,765 vs 4,424,236) and DRAM reads (4,198,930 vs 4,424,223), but a
  higher L2C average miss latency (475.3 vs 456.5) and L1D average miss latency (164.9 vs 159.4), and 6.0% more
  cycles (310,097,872 vs 292,651,735).
- ChampSim print bug found: the DRAM WQ line (src/plain_printer.cc:88) has one argument too many; the value
  printed as "ROW_BUFFER_MISS" is the WQ row-buffer HIT count, "FULL" is the WQ row-buffer MISS count, and WQ_FULL
  is never printed. `p2b_breakdown.md`, `mcf_gap.md` and `phaseA_report.md` §4.4 are corrected (note N1).

Control runs C1–C3 (605.mcf, Config C, seed 1; `scripts/run_c.sh`, table `results/tables/f9_controls.md`,
`scripts/c_table.py`; rebuilt champsim_rac_rg verified IDENTICAL to the previous binary on both reference logs):
- C1 RAC structure with the data-store cap disabled (RAC_NOCAP=1 → 32-way LRU, 4 MB; valid_lines 65,536, 0 random
  evictions): IPC 0.3834, demand MPKI 33.018 (TRANSLATION misses 757,370 vs LRU 1,716,029). Doubling capacity helps
  a lot; the RAC tag/data structure itself does not slow the core (it is the fastest configuration).
- C2 / C3 RAC-RG rank K=16 / K=32: IPC 0.3218 / 0.3219 (K=4 0.3225), mean victim rank 14.99 / 15.46. With K=32 the
  LLC LOAD and TRANSLATION misses equal LRU's within 0.2% (LOAD 2,557,267 vs 2,558,927; TRANSLATION 1,713,474 vs
  1,716,029; demand MPKI 42.707 vs 42.750), yet cycles are 6.0% higher (310,639,292 vs 292,995,108) and the LLC
  average miss latency is 722.4 vs 677.3 (L2C 478.5 vs 450.2).
- So better victim choice (K 4 → 32) reaches LRU's miss counts by type but not LRU's IPC: the F9 gap is **not**
  explained by the number or type of LLC misses, and the 6% residual remains with capacity-limited random global
  eviction. H2 (DRAM write locality) does not explain it either (WQ row-buffer hit rate ≤0.53% for all policies).
  The working hypothesis (which lines are evicted matters beyond their count) is consistent with this; the higher
  per-miss latency at equal miss and DRAM traffic counts is the open question. F9 remains OPEN.

**Closure (manager wording, 2026-11-18):** C1 (RAC structure without the data cap, 4 MB 32-way LRU) IPC 0.3834, so
the structure itself is not slow. Larger samples do not help (K=16 0.3218, K=32 0.3219). At K=32 LOAD and
TRANSLATION miss counts match LRU within 0.2% yet cycles are 6.0% higher, so the cost is tied to the global eviction
mechanism when the data store is full, not to miss counts. Ruled out: config, DRAM write pressure, add_wq path,
translation misses, prefetching (none enabled), DRAM write locality. Cause unresolved.
Code review before closing (read-only; `src/rac_rg/rac_rg.cc` vs `src/vway/vway.cc`, global-eviction paths, and
ChampSim `src/cache.cc` handle_fill): **no timing-relevant difference found.** Both modules run the global eviction
inside `update_replacement_state`, after ChampSim has written the new block; both issue one `lower_level->add_wq`
per dirty victim with the same packet fields and no retry (a refused writeback is counted as dropped; 0 in all
mcf runs); neither checks MSHRs, in-flight requests or tag checks before invalidating the victim; neither has a
per-cycle limit; both invalidate the victim tag the same way (valid/dirty cleared, address set to GHOST_ADDR,
last_used = 0). Differences are functional only: (1) victim choice (K random valid lines ranked by LRU rank vs the
reuse-counter pointer); (2) when the tag set is full, RAC/RAC-RG may evict two lines (case 4) while V-Way reuses the
LRU tag's data line, but this path is almost unused on mcf (RAC case4 43, RAC-RG K=4/K=32 case2 = case4 = 0, V-Way
fill_local 84); (3) V-Way updates a reuse counter on hits. Both differ from LRU in one way: ChampSim's own fill path
stalls the fill when the writeback of a dirty set victim is refused by the lower WQ (back-pressure), while the
modules' global-eviction writebacks bypass that check; this is common to RAC, RAC-RG and V-Way, so it does not
explain the RAC-RG vs V-Way gap.

## F10 — RAC-RG K=4 removes LLC WRITE misses everywhere but is not a general improvement (P4)
On all 8 P4 traces (and astar, 605.mcf) RAC-RG rank K=4 cuts LLC WRITE misses relative to RAC by 95–100% (F8 is
general, e.g. lbm 562,069 → 10,234; milc 177,596 → 3,968; xalancbmk 14 → 0). But its geometric-mean speedup over LRU
is **0.9907 (8 traces) / 0.9879 (10 traces)**, the lowest of all policies. It moves RAC toward LRU: it helps the
LRU-friendly 605.mcf (0.9449 vs RAC 0.9294) and loses RAC's thrash resistance on xalancbmk (1.161 vs 1.300). As a
fixed policy it is not a general improvement. Source: `results/tables/p4_summary.md` (`scripts/p4_table.py`).

## F11 — RAC is the best policy on the broader suite, driven by xalancbmk (P4)
Geometric-mean speedup over LRU (8 / 10 traces): Random 1.0180 / 1.0114, **RAC 1.0238 / 1.0127**, V-Way 1.0036 /
1.0049, RAC-RG K=4 0.9907 / 0.9879. RAC's gain comes mainly from 623.xalancbmk (1.300); it loses on
462.libquantum (0.872) and 433.milc (0.909). On the paper's own traces the paper's claim is not supported (F6);
on the broader suite RAC gives a small average gain (+1.3% over 10 traces).

## F12 — libquantum: identical demand MPKI, different IPC (OPEN; same pattern as F9)
On 462.libquantum demand MPKI is 23.756 for all 5 policies and DRAM reads are equal (2,375,626–2,375,628), yet
IPC ranges 0.7239 (RAC) – 0.8304 (LRU). The LLC average miss latency differs: LRU 924.5, V-Way 917, RAC-RG 1248,
Random 1533, RAC 1668 cycles (L2C 1030–1038 vs 1224–1361); DRAM RQ row-buffer hit share 54.80% (LRU) vs 52.40% (RAC).
**Prefetch hypothesis ruled out:** no prefetcher is enabled at L1D, L2C or LLC in any config (L1I: `no_instr`),
and all PREFETCH counters are 0 in every log (`results/tables/p4_diagnostics.md`, `scripts/p4_diag.py`). The
random-eviction policies (Random, RAC, RAC-RG) all have the higher latency; the cause is open.

## V-Way on 623.xalancbmk — real global-FIFO behaviour (CONFIRMED; "do not use" lifted by the manager, 2026-11-18)
P4: V-Way TOTAL hit rate 0.05% (LRU 27.93%), IPC 1.113 (LRU 1.21). Read-only diagnostics (`p4_diagnostics.md` §1)
point to real behaviour of our V-Way model, not a code bug, but this is not yet confirmed:
- VWAY_STATS: fill_local 0, fill_global 2,819,848, avg_scan 6.2e-05, max_scan 1, ctr0 32,766 / ctr3 2 of 32,768
  lines, ptr_errors 0. Lines are (almost) never reused before the pointer returns, so the reuse replacement scans
  no counters and degenerates into a **global FIFO** over the 32,768 data lines.
- A cyclic working set larger than the data store gives ~0 hits under global FIFO; LRU keeps 28% because some sets'
  loops fit in 16 ways (per-set locality that a global FIFO does not keep); random replacement keeps ~87%.
- 429.mcf shows the same counter state (ctr0 32,754) but there LRU is also ~2% hit, so V-Way matches LRU.
- Code review of `src/vway/vway.cc`: the just-inserted line cannot be the victim (the pointer moves past the victim,
  so a new line survives 32,767 further global fills; assertion `t != idx`); no path invalidates on a hit.
- Depends on VW1 (counter 0 at insertion). Not yet confirmed with a synthetic cyclic trace. Module unchanged.
- Manager (2026-11-18): accepted as likely real behaviour; confirm with a synthetic read-only looping trace
  (working set ~1.2x LLC; expect V-Way ~0% hits, LRU low, Random high) after C1–C3. "Do not use" until confirmed.
- Confirmation (`scripts/vway_loop.py` → `results/tables/vway_loop.md`; trace `synth_loop1p2`: 39,322-line read-only
  loop = 1.2 x LLC, ~19.2 lines per set; warmup 1M, sim 4M): V-Way 0 hits of 3,999,926 (0.00%; avg_scan 4.0e-07,
  max_scan 1, ctr0 = all 32,768 lines), LRU 0.00% (every set's loop exceeds 16 ways), Random 68.12 ± 0.01% and
  RAC 68.67 ± 0.01% (5 seeds); IPC 0.0902 / 0.0902 / 0.1598 / 0.1617. As predicted: with counters starting at 0
  (VW1), V-Way degenerates into a global FIFO and gets no hits on a cyclic working set larger than the cache.
  This is real behaviour of the model, not a code bug.

## F13 — Spatial set dueling fails under global victim selection (P4c, RAC-AD mode "set")
RAC-AD mode "set" (DIP-style leader sets, `src/rac_ad`, AD1-AD7) on synth_hotset (seed 1, 500K + 2M,
`results/raw/adtest_adaptive_seed1_synth_hotset_w500000_s2000000.log`): the two leader groups had almost equal demand
misses (K=1 leaders 19,671, K=4 leaders 19,628), PSEL ended at 555 and followers used K=4 for 100% of their evictions —
the wrong choice: RAC (K=1) has 20,183 LLC hits on this trace vs 678 for RAC-RG K=4; RAC-AD set mode had 656
(IPC 0.1324 = RAC-RG K=4; RAC 0.1339). Cause: the victim is global, so the K used on a leader set's fill evicts lines
in any set, while a leader set's own misses depend mostly on evictions triggered by the follower sets — leaders are
not fully isolated. Mode "set" is kept unchanged for the paper (negative result); a temporal-dueling mode
("epoch", AD8-AD13) is added.

## F14 — No fixed K beats RAC (P4b)
Geometric-mean speedup over LRU (8 Phase B traces / all 10): RAC-RG rank K=2 **1.0034 / 0.9977**, K=4 0.9907 /
0.9879, RAC 1.0238 / 1.0127 (`results/tables/p4_summary.md`). K=2 keeps more of RAC's thrash resistance (xalancbmk
1.2372 vs K=4 1.1612, RAC 1.3000; synth_loop1p2 hit rate 56.93% vs 39.76%, RAC 68.67%) but still loses to RAC on
average. No fixed K evaluated beats RAC; this motivates the adaptive RAC-AD (F13, epoch mode, P5a).

## F15 — RAC-AD epoch on 10 traces: PARTIAL by the pre-registered criteria (P5a)
`results/tables/p5a_summary.md` (`scripts/p5a_table.py`; criteria in TASKS.md P5a, fixed before the runs).
Geometric-mean speedup over LRU, 8 / 10 traces: RAC-AD epoch **1.0140 / 1.0064**; RAC 1.0238 / 1.0127; RG K=2
1.0034 / 0.9977; RG K=4 0.9907 / 0.9879. Verdict: **PARTIAL** (above both fixed K, below RAC).
- Within 0.7% of max(RAC, RG K=4) on 9 of 10 traces (0.9940–1.0013); xalancbmk 1.3017 (RAC 1.3000).
- The loss vs RAC is mostly 482.sphinx3: the one epoch chose K=4 (87.24% of evictions under K=4), speedup 0.9550 vs
  RAC 1.0194 (ratio to max(RAC, RG K=4) 0.9369). 605.mcf chose K=4 in 3/3 epochs (0.9440 vs RAC 0.9294, RG K=4 0.9449).
- Few epochs: one epoch = 10W = 2,621,440 demand accesses, so the runs had 0–3 decisions (astar 0: the run ended inside
  the sampling phase, 29.83% of evictions under K=4). The fixed sample windows (2W of every 10W, AD8-AD10) are a
  large share of short runs: e.g. libquantum 72.01% of evictions under K=4 with 1 of 2 epochs choosing K=4.
- No AD value was changed (AD8-AD13 as fixed before results).

## F16 — W sweep and epoch2 on the 10 development traces (P5b; W values post-hoc)
`results/tables/p5b_summary.md` (`scripts/p5b_table.py`). Geometric-mean speedup over LRU, 8 / 10 traces: epoch
W=262,144 1.0140 / 1.0064; W=65,536 1.0196 / 1.0102 (best W, AD17); W=32,768 1.0173 / 1.0082; **epoch2 W=65,536
1.0219 / 1.0111**; RAC 1.0238 / 1.0127. Smaller W gives more decisions (W=32,768: up to 24 per run) and fixes the
sphinx3 misdecision of P5a (0.9550 → 1.0176 at W=65,536, 1.0273 with epoch2). epoch2's 2% threshold toward K=1 and
the growing exploit phase reduce the time spent under K=4 (e.g. 605.mcf 89% at W=262,144 → 3%), which costs
605.mcf (0.9300, now RAC-like) but helps sphinx3, 429.mcf and lbm. Frozen design: epoch2, W=65,536 (TASKS.md P5b
step 4). All adaptive variants remain below RAC on the 10 development traces.

## F17 — Storage overhead (P5b step 6, analytic; `results/tables/storage_overhead.md`)
Metadata vs the 2 MB data store (ST1-ST9): LRU 16-way 148.00 KB (7.23%); RAC 492.00 KB (24.02%; +344 KB = +16.80%
over LRU, from the 32-way tag store, forward and reverse pointers); V-Way 500.00 KB (24.41%); RAC-RG K=4, RAC-AD set,
epoch and epoch2 (W=65,536) add only registers on top of RAC: +84, +94, +137 and +163 bits respectively (all 492.02 KB).
The adaptive mechanism is essentially free in storage; RAC's own overhead dominates.

## F18 — Held-out evaluation (P5b step 5, run once after the freeze)
`results/tables/heldout_summary.md` (`scripts/heldout_table.py rac_ad_epoch2_w65536`); 4 held-out traces, Config C,
seed 1, frozen design RAC-AD epoch2 W=65,536. Geometric-mean speedup over LRU, 4 held-out traces / all 14 traces:
RAC **0.9703 / 1.0004**; RAC-RG K=4 0.9820 / 0.9862; RAC-AD frozen **0.9718 / 0.9997**.
- On all 4 held-out traces no RAC-family policy beats LRU (cactuBSSN: all 1.0000, it barely fills).
- RAC-AD ≈ RAC on the held-out set (+0.15% geomean): omnetpp 0.9837 vs RAC 0.9767 (RG 0.9944); gcc-17B 0.9179 vs
  0.9188 (RG 0.9503; RAC-AD chose K=4 in 1 of 4 epochs, 36% of evictions); leslie3d 0.9877 = RAC (RG 0.9841).
- RAC-RG K=4 is the best RAC-family policy on the held-out set (0.9820), the reverse of the development set, where it
  was the worst (0.9879). The 2% threshold toward K=1 (AD15) kept RAC-AD close to RAC where K=4 would have helped
  (gcc-17B, omnetpp).
- Over all 14 traces, RAC (1.0004) and RAC-AD (0.9997) are both within 0.1% of LRU.
The held-out result does not support a general benefit of RAC or of the adaptive design over LRU.

## H2 — Random global eviction destroys DRAM write locality (hypothesis for F9/F12; read-only test 2026-11-18)
Hypothesis (manager): random global eviction scatters dirty writebacks across DRAM rows, destroying the sequential
write locality that LRU and V-Way keep on streaming traces; writes take longer and delay reads.
Test: `scripts/h2_dram.py` → `results/tables/h2_dram.md` (existing P4/P2b logs, WQ values de-shifted per N1).
WQ row-buffer hit rate (LRU / V-Way / RAC-RG K=4 / Random / RAC) and IPC:
- 462.libquantum: WQ 42.40 / 44.06 / 2.05 / 2.13 / 1.32%; IPC 0.8304 / 0.8238 / 0.7248 / 0.746 / 0.7239; equal
  DRAM reads (2,375,626–2,375,628) and writes (528,461–529,298). **Supports H2** (F12): the locality loss and the
  IPC loss occur together, and RAC-RG (global eviction among K random candidates) loses the locality too.
- 605.mcf: WQ 0.53 / 0.44 / 0.40 / 0.34 / 0.34% — near 0 for every policy. **H2 does not explain F9.**
- 459.GemsFDTD: WQ 1.86 / 32.16 / 0.57 / 0.59 / 0.40%; IPC 0.7338 / 0.756 / 0.8031 / 0.7244 / 0.7999. LRU is
  already low and RAC (lowest WQ hit rate) has a higher IPC than LRU; Random and RAC have equal WQ locality but IPC
  0.7244 vs 0.7999. **Contradicts H2 as a general explanation.**
- 470.lbm: WQ 4.92 / 4.82 / 0.90 / 0.56 / 0.68%; IPC 0.3647 / 0.3608 / 0.3552 / 0.362 / 0.3644. Locality falls with
  randomness but IPC hardly changes. **Not supported.**
- 623.xalancbmk: < 800 DRAM writes per policy — not relevant.
Status: H2 is supported on libquantum only; F9 (605.mcf) remains open. The WQ locality loss is general to
global-eviction policies, but it costs IPC only on libquantum here.

## N2 — No prefetchers in the default ChampSim 2023-08 config (tool note)
The default config used for all runs enables no prefetcher at L1D, L2C or LLC (`"prefetcher": "no"`; L1I
`no_instr`), and all PREFETCH counters are 0 in every log (`results/tables/p4_diagnostics.md`). This rules out
prefetch effects for F9/F12. It is a possible contributor to F5 (IPC gap vs the RAC paper); no claim is made.

## N3 — Implausible average-miss-latency values on 623.xalancbmk (printer anomaly, to check later)
`LLC/cpu0_L2C AVERAGE MISS LATENCY` print 1.283e+05 (LRU L2C), 1.846e+05 (V-Way L2C) and 1.845e+05 (V-Way LLC)
cycles on xalancbmk. These values are ignored in all findings until checked.

## N1 — ChampSim 2023-08 DRAM write-queue print bug (tool note)
ChampSim commit `2bba2bd44e32fdeeb030ceded02a97ce9273ff91`, file `champsim/src/plain_printer.cc`, **line 88**
(function `champsim::plain_printer::print(DRAM_CHANNEL::stats_type)`):
`fmt::print(stream, "WQ ROW_BUFFER_HIT: {:10}\n  ROW_BUFFER_MISS: {:10}\n  FULL: {:10}\n", stats.name,
stats.WQ_ROW_BUFFER_HIT, stats.WQ_ROW_BUFFER_MISS, stats.WQ_FULL);`
The format string has 3 placeholders but receives 4 arguments, starting with `stats.name`. So the log shows
`WQ ROW_BUFFER_HIT: Channel 0` (no number), the value printed after `ROW_BUFFER_MISS:` is WQ_ROW_BUFFER_HIT, the
value printed after `FULL:` is WQ_ROW_BUFFER_MISS, and WQ_FULL is never printed (fmt ignores the extra argument).
The counters are incremented when a request is issued on the data bus (`src/dram_controller.cc` lines 129–137), so
DRAM writes = printed `ROW_BUFFER_MISS` + printed `FULL`. All our parsers (`make_tables.py`, `p2b_table.py`,
`f9_diag.py`) now read the values this way. The RQ line (line 83) is correct. We do not patch ChampSim (pinned
commit, AS7).


## X1 — Extra Config C runs (2026-11-27, local): RAC-Z seeds 1-3, DRRIP, SHiP (`results/tables/extra_results.md`)
56 new runs, all VALID (`scripts/start_extra.sh`, `scripts/extra_tables.py`). Geomean speedup over LRU, 14 / 10 dev /
4 held-out: RAC-Z seed mean 1-3 1.0016 / 1.0118 / 0.9764 (seed 1 alone: 1.0033 / 1.0121 / 0.9816, so seed 1 was
slightly favourable on held-out); RAC 1.0004 / 1.0127 / 0.9703; V-Way 1.0073 / 1.0049 / 1.0134;
**SHiP 1.0186 / 1.0255 / 1.0016 (best over 14)**; DRRIP 1.0046 / 1.0655 / 0.8672.
RAC-Z seed std is large on gcc (IPC 0.6899 ± 0.0135, hit rate 68.25 ± 3.44%) and on GemsFDTD/leslie3d WRITE misses.
**Open (not investigated):** DRRIP on gcc IPC 0.4434 vs LRU 0.7428 (−40.3%), LLC hit rate 7.23% vs 71.98%, WRITE
misses 438,249 vs 53. The log is VALID; the cause (set dueling picking BRRIP, or a ChampSim 2bba2bd DRRIP issue) is
unknown. DRRIP also gains +45.5% on xalancbmk and +27.7% on 429.mcf. Check before citing DRRIP numbers.

## X2 — Ablation LRU → RAC → K=4 only → RAC-Z (existing logs, seed 1; `results/tables/ablation.md`)
Geomeans reproduce T8 exactly. K=4 only vs RAC (IPC, tie < 0.1%): better/tie/worse 5/1/8 over 14, 3/0/7 dev,
2/1/1 held-out. K=4 alone cuts WRITE misses by 1-2 orders of magnitude vs RAC but loses IPC on xalancbmk (−10.7%),
sphinx3 (−6.1%), 429.mcf (−5.0%); RAC-Z keeps RAC's gains there and K=4's gains on gcc/omnetpp.

## X3 — DRRIP anomaly on gcc is a ChampSim DRRIP set-dueling defect, not writeback handling (`results/tables/drrip_check.md`)
ChampSim 2bba2bd `replacement/drrip/drrip.cc`: 64 sets are sampled (32 per policy), but `update_replacement_state`
treats only `rand_sets[0]` as the BIP leader and `rand_sets[1]` as the SRRIP leader (`leader == begin`,
`leader == std::next(begin)`); the other 62 sampled sets match no branch and get no RRPV on insertion. The 10-bit
PSEL is therefore driven by ONE set per policy. Writeback: a WRITE hit sets RRPV = 2 (demotes the line) despite the
comment "do not update replacement state for writebacks" (LRU skips WB hits; SHiP sets RRPV only on WB miss).
Tests (seed 1, all VALID): `drrip_diag` (counters only) is identical to `drrip` on gcc/xalancbmk/429.mcf.
`drrip_wbfix` (WB hit keeps RRPV) changes nothing material: gcc 0.4434 → 0.4437, 429.mcf 0.7762 → 0.7778,
xalancbmk identical (only ~5.6k WB hits on gcc). SRRIP (no dueling) on gcc: 0.7232 (−2.6% vs LRU, hit 66.6%).
On gcc PSEL saturates at 1023 and 80.8% of follower misses insert with BIP (leader-set misses 1,290 BIP vs 1,528
SRRIP: one set decides for 2,046) → hit rate 7.2%, 438k WRITE misses. The 429.mcf gain (+27.7%) is the same BIP
choice (90.1%); the xalancbmk gain (+45.5%) is pure SRRIP (0% BIP). Note: ChampSim 2bba2bd `srrip.cc` does not
compile (missing `<algorithm>`); `src/srrip_inc` adds only that include.
**Conclusion:** implementation issue (dueling on 1 leader set per policy), not writeback handling and not DRRIP as
published (32 leader sets per policy). Recommendation: drop DRRIP from the paper (SHiP covers the RRIP family);
`drrip_wbfix` must not be cited (same defect).

## X4 — Fair seed comparison RAC (all seeds) vs RAC-Z (seeds 1-3) (`results/tables/seed_compare.md`)
RAC seeds at Config C: astar, 605.mcf 5; omnetpp, gcc, leslie3d, cactuBSSN 3; other 8 programs 1.
Geomean speedup over LRU (14 / 10 dev / 4 held-out): RAC 1.0004 / 1.0127 / 0.9703; RAC-Z 1.0016 / 1.0118 / 0.9764.
RAC-Z vs RAC (tie < 0.1%): better/tie/worse 4/5/5 (14), 2/4/4 (dev), 2/1/1 (held-out). RAC std ≤ 0.0005 everywhere;
RAC-Z std ≤ 0.0023 except sphinx3 0.0066 and gcc 0.0135. gcc is bimodal: seed 1 K=4 won 3/3 epochs (IPC 0.7054 ≈
K=4-only 0.7059), seeds 2-3 K=1 won 3/4 epochs (0.6818/0.6824 ≈ RAC 0.6825). Leader-set misses K=1 vs K=4 differ
by only 0.2-0.5% (e.g. 30,779 vs 30,659), so each epoch decision is near a coin flip, while the follower outcome
differs by 3.4% IPC (mostly WRITE misses 1,895 vs 87,769): the selector's signal (leader demand misses) does not
see the cost that separates the modes on gcc.
