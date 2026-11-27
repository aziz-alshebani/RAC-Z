"""T8: comparison tables, generated only from results/raw via scripts/parse_results.py.

Outputs (results/tables/):
  tableA_reproduction.md  Config R: Table I vs RAC (mean ± std, 5 seeds) vs rac_ghost (3 seeds) vs LRU:
                          IPC, LLC accesses, hits, hit rate, hit-rate diff vs Table I (pp);
                          verdict per trace and overall (CLAUDE.md: full = within ±2 pp hit rate;
                          trend = same rank order of traces by hit rate; else failed).
                          Traces where RAC makes no random eviction are marked F4.
  tableB_baselines.md     Config C: LRU, Random (mean ± std), RAC (mean ± std), V-Way: hit rate, IPC,
                          IPC speedup vs LRU.
  case4.md                RAC case-4 (double eviction) count and share of RAC fills
                          (fills = case1+case2+case3+case4; counters cover warmup + sim) per trace, config.
  mcf_gap.md              RAC vs Random vs LRU on mcf, Config C: LLC misses by type, miss latency,
                          DRAM read row-buffer hits/misses, DRAM WQ misses/full, random_dirty.
Every log is checked with logcheck (rule 8) inside parse_results; invalid runs are excluded and listed.
Usage: python3 scripts/make_tables.py
"""
import os
import re
import statistics as stt
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_results import ROOT, TRACES, rows_for  # noqa: E402

TABLE1 = {  # paper Table I (CLAUDE.md): IPC, accesses, hits, misses, hit rate %
    "444.namd-120B": (1.855, 15835, 9624, 6211, 60.82),
    "445.gobmk-17B": (0.787, 1541, 516, 1025, 33.51),
    "473.astar-153B": (0.677, 266407, 215328, 51079, 80.82),
    "605.mcf_s-1536B": (0.151, 4821138, 2060109, 2761029, 42.72),
}
SHORT = {t: t.split(".")[1].split("-")[0].split("_")[0] for t in TRACES}
OUT = os.path.join(ROOT, "results/tables")


def sel(rows, c, p, t):
    return [r for r in rows if r["config"] == c and r["policy"] == p and r["trace"] == t and r["valid"]]


def ms(v, fmt):
    return format(v[0], fmt) if len(v) == 1 else f"{format(stt.mean(v), fmt)} ± {format(stt.stdev(v), fmt)}"


def col(rs, k, scale=1.0):
    return [float(r[k]) * scale for r in rs]


def rank(d):
    return [t for t, _ in sorted(d.items(), key=lambda kv: -kv[1])]


def table_a(rows):
    out = ["# Table A — Reproduction (Config R: per-trace run length matched to Table I accesses)", "",
           "Hit rate = LLC TOTAL hits / LLC TOTAL accesses (ROI). Diff = ours − Table I, in percentage points.",
           "RAC: mean ± std over seeds 1-5; rac_ghost (diagnostic, pre-AS10 behaviour, NOT our RAC): seeds 1-3; LRU: 1 run.", "",
           "| Trace | Source | n | IPC | LLC accesses | Hits | Hit rate | Diff vs Table I (pp) |", "|---|---|---|---|---|---|---|---|"]
    rac_hr, t1_hr, verdicts = {}, {}, {}
    for t in TRACES:
        ipc, acc, hits, _, hr = TABLE1[t]
        t1_hr[t] = hr
        out.append(f"| {SHORT[t]} | Table I | | {ipc} | {acc:,} | {hits:,} | {hr:.2f}% | |")
        for p, lab in [("rac", "RAC (ours)"), ("rac_ghost", "rac_ghost"), ("lru", "LRU")]:
            rs = sel(rows, "R", p, t)
            if not rs:
                out.append(f"| {SHORT[t]} | {lab} | 0 | missing | | | | |")
                continue
            h = col(rs, "hit_rate", 100)
            out.append(f"| {SHORT[t]} | {lab} | {len(rs)} | {ms(col(rs, 'ipc'), '.4f')} | {ms(col(rs, 'llc_total_access'), ',.0f')} "
                       f"| {ms(col(rs, 'llc_total_hit'), ',.0f')} | {ms(h, '.2f')}% | {stt.mean(h) - hr:+.2f} |")
            if p == "rac":
                rac_hr[t] = stt.mean(h)
                no_repl = all(int(r["st_random_evictions"]) == 0 for r in rs)
                d = stt.mean(h) - hr
                verdicts[t] = ("full (within ±2 pp)" if abs(d) <= 2 else f"outside ±2 pp ({d:+.2f} pp)") + \
                              (" — no replacement activity (F4)" if no_repl else "")
    full = all(abs(rac_hr[t] - t1_hr[t]) <= 2 for t in TRACES)
    same = rank(rac_hr) == rank(t1_hr)
    overall = "FULL reproduction" if full else ("TREND reproduction" if same else "FAILED reproduction")
    t1_ipc = {t: TABLE1[t][0] for t in TRACES}
    rac_ipc = {t: stt.mean(col(sel(rows, "R", "rac", t), "ipc")) for t in TRACES}
    out += ["", "## Verdict (CLAUDE.md criteria, hit rate of RAC vs Table I)", "",
            "| Trace | RAC hit rate | Table I | Verdict |", "|---|---|---|---|"]
    for t in TRACES:
        out.append(f"| {SHORT[t]} | {rac_hr[t]:.2f}% | {t1_hr[t]:.2f}% | {verdicts[t]} |")
    out += ["", f"- Rank order by hit rate, Table I: {' > '.join(SHORT[t] for t in rank(t1_hr))}",
            f"- Rank order by hit rate, ours (RAC): {' > '.join(SHORT[t] for t in rank(rac_hr))}",
            f"- Same rank order: {'yes' if same else 'no'}; all traces within ±2 pp: {'yes' if full else 'no'}",
            f"- **Overall: {overall}**",
            f"- (Information) rank order by IPC, Table I: {' > '.join(SHORT[t] for t in rank(t1_ipc))}; "
            f"ours: {' > '.join(SHORT[t] for t in rank(rac_ipc))}",
            "- (Information) IPC ratio ours/Table I: " + ", ".join(f"{SHORT[t]} {rac_ipc[t] / t1_ipc[t]:.2f}x" for t in TRACES)]
    return out, overall


def table_b(rows):
    out = ["# Table B — Baselines on the common configuration (Config C: warmup 50M, sim 100M, all traces)", "",
           "Random and RAC: mean ± std over seeds 1-5; LRU and V-Way: 1 run (deterministic).",
           "Speedup = IPC / IPC(LRU) (mean IPC for Random and RAC).", "",
           "| Trace | Policy | n | Hit rate | IPC | Speedup vs LRU | LLC accesses |", "|---|---|---|---|---|---|---|"]
    for t in TRACES:
        base = stt.mean(col(sel(rows, "C", "lru", t), "ipc"))
        for p, lab in [("lru", "LRU"), ("random", "Random"), ("rac", "RAC"), ("vway", "V-Way")]:
            rs = sel(rows, "C", p, t)
            if not rs:
                out.append(f"| {SHORT[t]} | {lab} | 0 | missing | | | |")
                continue
            ipc = col(rs, "ipc")
            out.append(f"| {SHORT[t]} | {lab} | {len(rs)} | {ms(col(rs, 'hit_rate', 100), '.2f')}% | {ms(ipc, '.4f')} "
                       f"| {stt.mean(ipc) / base:.4f} | {ms(col(rs, 'llc_total_access'), ',.0f')} |")
    return out


def case4(rows):
    out = ["# Case-4 (double eviction) frequency of RAC", "",
           "RAC_STATS counters cover warmup + sim. Fills = case1 + case2 + case3 + case4. Mean ± std over seeds 1-5.", "",
           "| Config | Trace | n | Fills | case4 count | case4 share of fills | case3 (random eviction, tag set has space) |",
           "|---|---|---|---|---|---|---|"]
    for c in ["R", "C"]:
        for t in TRACES:
            rs = sel(rows, c, "rac", t)
            if not rs:
                continue
            fills = [sum(int(r["st_case" + k]) for k in "1234") for r in rs]
            c4 = [int(r["st_case4"]) for r in rs]
            share = [a / b * 100 for a, b in zip(c4, fills)]
            out.append(f"| {c} | {SHORT[t]} | {len(rs)} | {ms(fills, ',.0f')} | {ms(c4, ',.1f')} | {ms(share, '.5f')}% "
                       f"| {ms(col(rs, 'st_case3'), ',.0f')} |")
    return out


def dram(log):
    txt = open(os.path.join(ROOT, log)).read()
    roi = txt[txt.index("Region of Interest Statistics"):]
    g = lambda rx: int(re.search(rx, roi, re.M).group(1))  # noqa: E731
    d = {"rq_hit": g(r"RQ ROW_BUFFER_HIT:\s+(\d+)"), "rq_miss": g(r"RQ ROW_BUFFER_HIT:.*\n\s+ROW_BUFFER_MISS:\s+(\d+)"),
         # ChampSim print bug (src/plain_printer.cc:88, one argument too many): the value printed as
         # "ROW_BUFFER_MISS" in the WQ block is WQ_ROW_BUFFER_HIT, the value printed as "FULL" is WQ_ROW_BUFFER_MISS,
         # and WQ_FULL is not printed (corrected after F9).
         "wq_hit": g(r"WQ ROW_BUFFER_HIT:.*\n\s+ROW_BUFFER_MISS:\s+(\d+)"), "wq_miss": g(r"WQ ROW_BUFFER_HIT:.*\n.*\n\s+FULL:\s+(\d+)"),
         "llc_lat": float(re.search(r"^LLC AVERAGE MISS LATENCY: (\S+)", roi, re.M).group(1)),
         "l2_lat": float(re.search(r"^cpu0_L2C AVERAGE MISS LATENCY: (\S+)", roi, re.M).group(1))}
    for typ in ["LOAD", "RFO", "WRITE", "TRANSLATION"]:
        d["miss_" + typ] = g(r"^LLC " + typ + r"\s+ACCESS:\s+\d+ HIT:\s+\d+ MISS:\s+(\d+)")
    d["dram_reads"] = d["rq_hit"] + d["rq_miss"]
    d["dram_writes"] = d["wq_hit"] + d["wq_miss"]
    return d


def mcf_gap(rows):
    t = "605.mcf_s-1536B"
    keys = [("IPC", None), ("LLC misses total", "llc_total_miss"), ("LLC LOAD misses", "miss_LOAD"),
            ("LLC RFO misses", "miss_RFO"), ("LLC WRITE misses", "miss_WRITE"), ("LLC TRANSLATION misses", "miss_TRANSLATION"),
            ("LLC avg miss latency (cycles)", "llc_lat"), ("L2C avg miss latency (cycles)", "l2_lat"),
            ("DRAM reads (RQ row hit + miss)", "dram_reads"), ("DRAM RQ row-buffer hits", "rq_hit"),
            ("DRAM RQ row-buffer misses", "rq_miss"), ("DRAM writes (WQ row hit + miss)", "dram_writes"), ("DRAM WQ row-buffer hits", "wq_hit"),
            ("DRAM WQ row-buffer misses", "wq_miss"),
            ("RAC random_dirty evictions (warmup+sim)", "st_random_dirty")]
    data = {}
    for p in ["lru", "random", "rac"]:
        rs = sel(rows, "C", p, t)
        vals = {}
        for lab, k in keys:
            if lab == "IPC":
                vals[lab] = col(rs, "ipc")
            elif k.startswith("st_"):
                vals[lab] = [float(r[k]) for r in rs if r.get(k)]
            elif k == "llc_total_miss":
                vals[lab] = col(rs, k)
            else:
                vals[lab] = [float(dram(r["log"])[k]) for r in rs]
        data[p] = vals
    out = ["# mcf, Config C: RAC vs Random vs LRU (existing logs only, ROI statistics)", "",
           "Mean ± std over seeds (Random, RAC: 5; LRU: 1). RAC − Random in % of Random.",
           "Note (corrected after F9): ChampSim 2023-08's DRAM WQ print line (src/plain_printer.cc:88) has one argument",
           "too many: the value printed as `ROW_BUFFER_MISS` is the WQ row-buffer HIT count, the value printed as `FULL` is",
           "the WQ row-buffer MISS count, and WQ_FULL is not printed. DRAM writes = WQ hits + misses. An earlier version of",
           "this table listed the printed values as \"WQ row-buffer misses\" and \"WQ full events\".", "",
           "| Metric | LRU | Random | RAC | RAC − Random |", "|---|---|---|---|---|"]
    for lab, _ in keys:
        cells = []
        for p in ["lru", "random", "rac"]:
            v = data[p][lab]
            cells.append(ms(v, ".4f" if lab == "IPC" else ",.1f") if v else "n/a")
        a, b = data["rac"][lab], data["random"][lab]
        diff = f"{(stt.mean(a) - stt.mean(b)) / stt.mean(b):+.2%}" if a and b else "n/a"
        out.append(f"| {lab} | " + " | ".join(cells) + f" | {diff} |")
    return out


def main():
    rows = rows_for(["rac", "rac_ghost", "lru", "random", "vway"])
    bad = [r for r in rows if not r["valid"]]
    print(f"{len(rows)} rows, {len(bad)} INVALID (excluded)")
    for r in bad:
        print(f"  INVALID {r['log']}: {r['invalid_reason']}")
    a, overall = table_a(rows)
    for name, lines in [("tableA_reproduction.md", a), ("tableB_baselines.md", table_b(rows)),
                        ("case4.md", case4(rows)), ("mcf_gap.md", mcf_gap(rows))]:
        txt = "\n".join(lines) + "\n"
        open(os.path.join(OUT, name), "w").write(txt)
        print(txt)


if __name__ == "__main__":
    main()
