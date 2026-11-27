"""T5: calibration tables from results/raw/calib_rac_<trace>_w<W>_s<S>.log.

Every log is checked with logcheck.check_log (rule 8). Invalid logs are excluded from the
analysis (they stay in calibration.csv with valid=0 and the reason) and listed on stdout.

Outputs
  results/tables/calibration.csv       one row per run (all numbers parsed from the logs)
  results/tables/calib_partA.md        Part A: r = ROI accesses / ROI instructions and
                                       predicted sim length S = Table-I accesses / r (TOTAL, LOAD)
                                       for the pilots (w0,s10M) and (w10M,s10M)
  results/tables/calib_best.md         Part B: (a) best single (warmup, sim) pair for all 4 traces
                                       = min mean |rel. error| of LLC TOTAL ACCESS vs Table I
                                       (only pairs with a valid run on all 4 traces);
                                       (b) best pair per trace = min |rel. error|
                                       Both are done twice: with LLC TOTAL ACCESS and with LLC LOAD
                                       ACCESS compared to the Table-I access count.
  results/tables/calib_consistency.md implied sim length S* per trace and warmup (linear interpolation
                                       of accesses between the two grid sims that bracket the Table-I
                                       count), for TOTAL and LOAD; spread = max S* / min S* over traces
  results/tables/speed_check.md        LRU vs RAC speed on mcf (results/raw/speed_<policy>_*.log):
                                       sim-phase instr/s from the "Warmup finished" and "Simulation
                                       finished" timestamps
Usage: python3 scripts/calib_table.py [--partA]
"""
import csv
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from logcheck import check_log  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE1 = {  # CLAUDE.md, paper Table I: LLC accesses
    "444.namd-120B": 15835,
    "445.gobmk-17B": 1541,
    "473.astar-153B": 266407,
    "605.mcf_s-1536B": 4821138,
}
TRACES = list(TABLE1)
PILOTS = [(0, 10_000_000), (10_000_000, 10_000_000)]
FIELDS = ["trace", "warmup", "sim", "valid", "invalid_reason", "roi_instr", "ipc", "llc_total_access",
          "llc_total_hit", "llc_total_miss", "llc_hit_rate", "llc_load_access", "table1_access",
          "rel_err_total", "rel_err_load", "wall_clock_s", "seed", "log"]


def parse(path):
    m = re.search(r"calib_rac_(.+)_w(\d+)_s(\d+)\.log$", path)
    t, w, s = m.group(1), int(m.group(2)), int(m.group(3))
    ok, why = check_log(path)
    row = {"trace": t, "warmup": w, "sim": s, "valid": int(ok), "invalid_reason": "; ".join(why),
           "log": os.path.relpath(path, ROOT), "table1_access": TABLE1[t]}
    txt = open(path, errors="replace").read()
    g = lambda rx: (re.search(rx, txt, re.M) or [None, None])[1]  # noqa: E731
    row["roi_instr"] = g(r"^CPU 0 cumulative IPC: \S+ instructions: (\d+)")
    row["ipc"] = g(r"^CPU 0 cumulative IPC: (\S+)")
    tot = re.search(r"^LLC TOTAL\s+ACCESS:\s+(\d+) HIT:\s+(\d+) MISS:\s+(\d+)", txt, re.M)
    if tot:
        a, h, mi = map(int, tot.groups())
        row.update(llc_total_access=a, llc_total_hit=h, llc_total_miss=mi,
                   llc_hit_rate=f"{h / a:.4f}" if a else "", rel_err_total=f"{(a - TABLE1[t]) / TABLE1[t]:.4f}")
    row["llc_load_access"] = g(r"^LLC LOAD\s+ACCESS:\s+(\d+)")
    if row["llc_load_access"] is not None:
        la = int(row["llc_load_access"])
        row["llc_load_access"] = la
        row["rel_err_load"] = f"{(la - TABLE1[t]) / TABLE1[t]:.4f}"
    row["wall_clock_s"] = g(r"^# wall_clock_s (\d+)")
    row["seed"] = g(r"^# rac_seed (\d+)")
    return row


def fmt_m(x):
    return f"{x / 1e6:,.1f}M"


def part_a(rows):
    idx = {(r["trace"], r["warmup"], r["sim"]): r for r in rows}
    out = ["| Trace | Pilot (warmup, sim) | ROI instr | LLC TOTAL acc | LLC LOAD acc | r_TOTAL (acc/instr) "
           "| r_LOAD | Table-I acc | S from TOTAL | S from LOAD |", "|" + "---|" * 10]
    for t in TRACES:
        for w, s in PILOTS:
            r = idx.get((t, w, s))
            if not r or not r["valid"]:
                out.append(f"| {t} | ({fmt_m(w)}, {fmt_m(s)}) | missing or INVALID | | | | | | | |")
                continue
            n = int(r["roi_instr"])
            rt, rl = r["llc_total_access"] / n, int(r["llc_load_access"]) / n
            st = TABLE1[t] / rt if rt else float("inf")
            sl = TABLE1[t] / rl if rl else float("inf")
            out.append(f"| {t} | ({fmt_m(w)}, {fmt_m(s)}) | {n:,} | {r['llc_total_access']:,} | {int(r['llc_load_access']):,} "
                       f"| {rt:.6f} | {rl:.6f} | {TABLE1[t]:,} | {fmt_m(st)} | {fmt_m(sl)} |")
    return out


def best(rows, metric):
    acc_key, err_key = {"TOTAL": ("llc_total_access", "rel_err_total"),
                        "LOAD": ("llc_load_access", "rel_err_load")}[metric]
    ok = [r for r in rows if r["valid"]]
    pairs = {}
    for r in ok:
        pairs.setdefault((r["warmup"], r["sim"]), {})[r["trace"]] = r
    out = [f"# Metric: LLC {metric} ACCESS vs Table-I accesses", "",
           f"## (a) Best single pair (min mean |rel. error| of LLC {metric} ACCESS over the 4 traces)", "",
           "| Rank | Warmup | Sim | mean abs rel err | max abs rel err | " + " | ".join(TRACES) + " |",
           "|" + "---|" * (5 + len(TRACES))]
    full = []
    for (w, s), d in pairs.items():
        if len(d) == len(TRACES):
            e = [abs(float(d[t][err_key])) for t in TRACES]
            full.append((sum(e) / len(e), max(e), w, s, d))
    full.sort()
    for i, (me, mx, w, s, d) in enumerate(full, 1):
        cells = " | ".join(f"{d[t][acc_key]:,} ({float(d[t][err_key]):+.1%})" for t in TRACES)
        out.append(f"| {i} | {fmt_m(w)} | {fmt_m(s)} | {me:.1%} | {mx:.1%} | {cells} |")
    out += ["", "## (b) Best pair per trace (min |rel. error|)", "",
            f"| Trace | Table-I acc | Warmup | Sim | LLC {metric} acc | rel err | 2nd best (warmup, sim, rel err) |",
            "|---|---|---|---|---|---|---|"]
    for t in TRACES:
        c = sorted([r for r in ok if r["trace"] == t], key=lambda r: abs(float(r[err_key])))
        if not c:
            out.append(f"| {t} | {TABLE1[t]:,} | no valid run | | | | |")
            continue
        b = c[0]
        sec = f"({fmt_m(c[1]['warmup'])}, {fmt_m(c[1]['sim'])}, {float(c[1][err_key]):+.1%})" if len(c) > 1 else ""
        out.append(f"| {t} | {TABLE1[t]:,} | {fmt_m(b['warmup'])} | {fmt_m(b['sim'])} | {b[acc_key]:,} "
                   f"| {float(b[err_key]):+.1%} | {sec} |")
    return out


def implied(rows, metric):
    acc_key = {"TOTAL": "llc_total_access", "LOAD": "llc_load_access"}[metric]
    out = [f"## Implied sim length S* (LLC {metric} ACCESS = Table-I accesses)", "",
           "| Warmup | " + " | ".join(TRACES) + " | spread max/min |", "|" + "---|" * (len(TRACES) + 2)]
    for w in sorted({r["warmup"] for r in rows}):
        cells, vals = [], []
        for t in TRACES:
            pts = sorted((r["sim"], r[acc_key]) for r in rows if r["valid"] and r["trace"] == t and r["warmup"] == w)
            pts = [(0, 0)] + pts
            sv = None
            for (s0, a0), (s1, a1) in zip(pts, pts[1:]):
                if a0 <= TABLE1[t] <= a1 and a1 > a0:
                    sv = s0 + (TABLE1[t] - a0) * (s1 - s0) / (a1 - a0)
                    break
            if sv is None:
                cells.append("> grid" if pts[-1][1] < TABLE1[t] else "not monotone")
            else:
                cells.append(fmt_m(sv))
                vals.append(sv)
        sp = f"{max(vals) / min(vals):.1f}x" if len(vals) == len(TRACES) else "n/a"
        out.append(f"| {fmt_m(w)} | " + " | ".join(cells) + f" | {sp} |")
    return out


def tsec(line):
    h, m, s = re.search(r"(\d+) hr (\d+) min (\d+) sec", line).groups()
    return int(h) * 3600 + int(m) * 60 + int(s)


def speed():
    out = ["| Policy | Trace | Log valid | Warmup (s) | Sim phase (s) | Sim instr | Sim instr/s | ROI IPC | Wall (s) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for p in sorted(glob.glob(os.path.join(ROOT, "results/raw/speed_*_*.log"))):
        pol, t = re.search(r"speed_([a-z]+)_(.+)\.log$", p).groups()
        txt = open(p).read()
        ok, _ = check_log(p)
        wf = re.search(r"^Warmup finished.*$", txt, re.M).group(0)
        sf = re.search(r"^Simulation finished.*$", txt, re.M).group(0)
        n = int(re.search(r"instructions: (\d+)", sf).group(1))
        dt = tsec(sf) - tsec(wf)
        ipc = re.search(r"^CPU 0 cumulative IPC: (\S+)", txt, re.M).group(1)
        wall = re.search(r"^# wall_clock_s (\d+)", txt, re.M).group(1)
        out.append(f"| {pol} | {t} | {'VALID' if ok else 'INVALID'} | {tsec(wf)} | {dt} | {n:,} | {n / dt:,.0f} | {ipc} | {wall} |")
    return out


def main():
    logs = sorted(glob.glob(os.path.join(ROOT, "results/raw/calib_rac_*_w*_s*.log")))
    rows = sorted((parse(p) for p in logs), key=lambda r: (TRACES.index(r["trace"]), r["warmup"], r["sim"]))
    os.makedirs(os.path.join(ROOT, "results/tables"), exist_ok=True)
    with open(os.path.join(ROOT, "results/tables/calibration.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, FIELDS)
        wr.writeheader()
        for r in rows:
            wr.writerow({k: r.get(k, "") for k in FIELDS})
    bad = [r for r in rows if not r["valid"]]
    print(f"{len(rows)} logs, {len(rows) - len(bad)} valid, {len(bad)} INVALID")
    for r in bad:
        print(f"  INVALID {r['log']}: {r['invalid_reason']}")
    a = "\n".join(part_a(rows)) + "\n"
    open(os.path.join(ROOT, "results/tables/calib_partA.md"), "w").write(a)
    print("## Part A\n" + a)
    if "--partA" not in sys.argv:
        b = "\n".join(best(rows, "TOTAL") + [""] + best(rows, "LOAD")) + "\n"
        open(os.path.join(ROOT, "results/tables/calib_best.md"), "w").write(b)
        print(b)
        c = "\n".join(implied(rows, "TOTAL") + [""] + implied(rows, "LOAD")) + "\n"
        open(os.path.join(ROOT, "results/tables/calib_consistency.md"), "w").write(c)
        print(c)
        sp = "\n".join(speed()) + "\n"
        open(os.path.join(ROOT, "results/tables/speed_check.md"), "w").write(sp)
        print(sp)


if __name__ == "__main__":
    main()
