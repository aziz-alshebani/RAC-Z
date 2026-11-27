"""T6/T7: parse results/raw/run_<policy>_seed<k>_<trace>_w<W>_s<S>.log into tables.

Configurations (AS4, manager decision after T5):
  Config R (reproduction): namd (50M,100M), gobmk (10M,3M), astar (1M,100M), mcf (50M,66M)
  Config C (common):       all traces (50M,100M)
A log belongs to every configuration whose (trace, warmup, sim) it matches; namd (50M,100M) is the
same run in R and C, so it appears once per configuration (deterministic; simulated once).
Policies are assigned only to the configurations they were planned for (POLICY_CONFIGS).

Every log is checked with logcheck.check_log (rule 8). INVALID logs are kept in the CSV with
valid=0 and the reason, excluded from the summaries, and listed on stdout.

Outputs
  results/tables/rac_runs.csv     policies rac, rac_ghost   (T6)
  results/tables/baselines.csv    policies lru, random, vway (T7)
  results/tables/t6_summary.md, results/tables/t7_summary.md
     mean and sample std (n-1) over seeds per (config, policy, trace) of IPC, LLC TOTAL accesses,
     hits, misses, hit rate, LLC LOAD accesses and hit rate; for rac_ghost also the ghost-hit share
     (ghost_hits / all_hits, warmup + sim, from RAC_GHOST_STATS); t6_summary.md also lists the RAC fill
     cases (case1..4, random evictions, dropped writebacks, valid lines).
Usage: python3 scripts/parse_results.py
"""
import csv
import glob
import os
import re
import statistics as stt
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from logcheck import check_log  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = 1_000_000
CONFIGS = {
    "R": {"444.namd-120B": (50 * M, 100 * M), "445.gobmk-17B": (10 * M, 3 * M),
          "473.astar-153B": (1 * M, 100 * M), "605.mcf_s-1536B": (50 * M, 66 * M)},
    "C": {t: (50 * M, 100 * M) for t in ["444.namd-120B", "445.gobmk-17B", "473.astar-153B", "605.mcf_s-1536B"]},
}
TRACES = list(CONFIGS["R"])
# which configurations each policy was run for (manager plan for T6/T7); a log is assigned only to these
POLICY_CONFIGS = {"rac": ["R", "C"], "rac_ghost": ["R"], "lru": ["R", "C"], "random": ["C"], "vway": ["C"]}
TABLE1 = {"444.namd-120B": 15835, "445.gobmk-17B": 1541, "473.astar-153B": 266407, "605.mcf_s-1536B": 4821138}
BASE = ["config", "policy", "seed", "trace", "warmup", "sim", "valid", "invalid_reason", "roi_instr", "ipc",
        "llc_total_access", "llc_total_hit", "llc_total_miss", "hit_rate", "llc_load_access", "llc_load_hit",
        "llc_load_miss", "load_hit_rate", "table1_access", "rel_err_access", "wall_clock_s"]
STATS_TAG = {"rac": "RAC_STATS", "rac_ghost": "RAC_GHOST_STATS", "random": "RANDOM_STATS", "vway": "VWAY_STATS"}


def parse(path):
    m = re.search(r"run_([a-z_]+)_seed(\d+)_(.+)_w(\d+)_s(\d+)\.log$", path)
    pol, seed, t, w, s = m.group(1), int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5))
    ok, why = check_log(path)
    txt = open(path, errors="replace").read()
    r = {"policy": pol, "seed": seed, "trace": t, "warmup": w, "sim": s, "valid": int(ok),
         "invalid_reason": "; ".join(why), "table1_access": TABLE1[t]}
    g = re.search(r"^CPU 0 cumulative IPC: (\S+) instructions: (\d+)", txt, re.M)
    if g:
        r["ipc"], r["roi_instr"] = float(g.group(1)), int(g.group(2))
    for row, pre in [("TOTAL", "llc_total"), ("LOAD", "llc_load")]:
        g = re.search(r"^LLC " + row + r"\s+ACCESS:\s+(\d+) HIT:\s+(\d+) MISS:\s+(\d+)", txt, re.M)
        if g:
            a, h, mi = map(int, g.groups())
            r.update({pre + "_access": a, pre + "_hit": h, pre + "_miss": mi})
            r["hit_rate" if row == "TOTAL" else "load_hit_rate"] = round(h / a, 6) if a else ""
    if "llc_total_access" in r:
        r["rel_err_access"] = round((r["llc_total_access"] - TABLE1[t]) / TABLE1[t], 6)
    g = re.search(r"^# wall_clock_s (\d+)", txt, re.M)
    r["wall_clock_s"] = int(g.group(1)) if g else ""
    tag = STATS_TAG.get(pol)
    g = re.search(r"^LLC " + tag + r" (.*)$", txt, re.M) if tag else None
    if g:
        f = g.group(1).split()
        for i in range(0, len(f) - 1, 2):
            r["st_" + f[i]] = f[i + 1]
    return r


def rows_for(policies):
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "results/raw/run_*_seed*_*_w*_s*.log"))):
        # Phase A traces and policies only (Phase B logs: other traces, rac_rg_* policies, synthetic unit runs)
        m = re.search(r"run_([a-z_]+)_seed\d+_(.+)_w\d+_s\d+\.log$", p)
        if not m or m.group(1) not in policies or m.group(2) not in TRACES:
            continue
        r = parse(p)
        if r["policy"] not in policies:
            continue
        for cname, cfg in CONFIGS.items():
            if cname in POLICY_CONFIGS[r["policy"]] and cfg.get(r["trace"]) == (r["warmup"], r["sim"]):
                out.append(dict(r, config=cname, log=os.path.relpath(p, ROOT)))
    out.sort(key=lambda r: (r["config"], policies.index(r["policy"]), TRACES.index(r["trace"]), r["seed"]))
    return out


def write_csv(rows, name):
    extra = sorted({k for r in rows for k in r if k.startswith("st_")})
    with open(os.path.join(ROOT, "results/tables", name), "w", newline="") as f:
        w = csv.DictWriter(f, BASE + extra + ["log"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in BASE + extra + ["log"]})


def ms(v, fmt):
    if len(v) == 1:
        return format(v[0], fmt)
    return f"{format(stt.mean(v), fmt)} ± {format(stt.stdev(v), fmt)}"


def summary(rows, policies):
    out = ["| Config | Policy | Trace | n valid | IPC | LLC acc | LLC hits | LLC misses | Hit rate | "
           "LOAD acc | LOAD hit rate | acc vs Table I | ghost share |", "|" + "---|" * 13]
    for c in CONFIGS:
        for p in policies:
            for t in TRACES:
                rs = [r for r in rows if r["config"] == c and r["policy"] == p and r["trace"] == t and r["valid"]]
                if not rs:
                    continue
                col = lambda k: [float(r[k]) for r in rs]  # noqa: E731
                gs = ""
                if p == "rac_ghost":
                    gs = ms([int(r["st_ghost_hits"]) / int(r["st_all_hits"]) * 100 for r in rs], ".1f") + "%"
                acc = col("llc_total_access")
                out.append(f"| {c} | {p} | {t} | {len(rs)} | {ms(col('ipc'), '.4f')} | {ms(acc, ',.0f')} "
                           f"| {ms(col('llc_total_hit'), ',.0f')} | {ms(col('llc_total_miss'), ',.0f')} "
                           f"| {ms([x * 100 for x in col('hit_rate')], '.2f')}% | {ms(col('llc_load_access'), ',.0f')} "
                           f"| {ms([x * 100 for x in col('load_hit_rate')], '.2f')}% "
                           f"| {(stt.mean(acc) - TABLE1[t]) / TABLE1[t]:+.1%} | {gs} |")
    return out


def rac_stats(rows):
    keys = ["case1", "case2", "case3", "case4", "random_evictions", "random_dirty", "dropped_wb", "valid_lines"]
    out = ["", "RAC fill cases (RAC_STATS / RAC_GHOST_STATS, warmup + sim), mean ± std over seeds", "",
           "| Config | Policy | Trace | n | " + " | ".join(keys) + " |", "|" + "---|" * (4 + len(keys))]
    for c in CONFIGS:
        for p in ["rac", "rac_ghost"]:
            for t in TRACES:
                rs = [r for r in rows if r["config"] == c and r["policy"] == p and r["trace"] == t and r["valid"]]
                if rs:
                    out.append(f"| {c} | {p} | {t} | {len(rs)} | "
                               + " | ".join(ms([float(r["st_" + k]) for r in rs], ",.0f") for k in keys) + " |")
    return out


def main():
    os.makedirs(os.path.join(ROOT, "results/tables"), exist_ok=True)
    for pols, csvname, mdname in [(["rac", "rac_ghost"], "rac_runs.csv", "t6_summary.md"),
                                  (["lru", "random", "vway"], "baselines.csv", "t7_summary.md")]:
        rows = rows_for(pols)
        write_csv(rows, csvname)
        bad = [r for r in rows if not r["valid"]]
        print(f"{csvname}: {len(rows)} rows, {len(bad)} INVALID")
        for r in bad:
            print(f"  INVALID {r['log']}: {r['invalid_reason']}")
        md = "\n".join(summary(rows, pols) + (rac_stats(rows) if "rac" in pols else [])) + "\n"
        open(os.path.join(ROOT, "results/tables", mdname), "w").write(md)
        print(md)


if __name__ == "__main__":
    main()
