"""LLC hit rate of the final RAC-Z (RAC-AD epoch2noh, W=65536) vs LRU, RAC, V-Way — from existing logs only.

Setup: Config C (warmup 50,000,000, sim 100,000,000), the setup of the paper IPC numbers (T8, run_p6_noh.sh).
All numbers are ROI-only (parsed after "Region of Interest Statistics"). Every log passes logcheck.py (rule 8);
missing/invalid logs are reported as "missing", never estimated.
LLC lines are not affected by the plain_printer.cc:88 bug (findings.md N1: DRAM WQ line only); no DRAM value is used.

Usage: python3 scripts/racz_hitrate.py   -> writes results/tables/racz_hitrate.md
"""
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(__file__))
from logcheck import check_log  # noqa: E402

RAW = "results/raw"
OUT = "results/tables/racz_hitrate.md"
W, S = 50000000, 100000000
RACZ = "rac_ad_epoch2noh_w65536"
POLICIES = ["lru", "rac", RACZ, "vway"]
TRACES = [  # (label, trace file stem, set D/H) — order and sets as in results/paper/T8_posthoc_oracle.md
    ("xalancbmk", "623.xalancbmk_s-165B", "D"), ("429.mcf", "429.mcf-217B", "D"),
    ("libquantum", "462.libquantum-1343B", "D"), ("GemsFDTD", "459.GemsFDTD-765B", "D"),
    ("milc", "433.milc-274B", "D"), ("sphinx3", "482.sphinx3-234B", "D"),
    ("soplex", "450.soplex-92B", "D"), ("lbm", "470.lbm-1274B", "D"),
    ("astar", "473.astar-153B", "D"), ("605.mcf", "605.mcf_s-1536B", "D"),
    ("omnetpp", "620.omnetpp_s-874B", "H"), ("gcc", "403.gcc-17B", "H"),
    ("leslie3d", "437.leslie3d-271B", "H"), ("cactuBSSN", "607.cactuBSSN_s-4248B", "H"),
]
PAPER_IPC = {"gcc": 0.705, "omnetpp": 0.567, "605.mcf": 0.321, "sphinx3": 1.165, "xalancbmk": 1.562,
             "soplex": 0.455, "429.mcf": 0.632, "leslie3d": 1.116}
GHOST_FIX_COMMIT_DATE = "2026-11-13 16:31"  # 7fa41c4 T4-fix (AS10)

LOG_RE = re.compile(r"^run_(.+)_seed(\d+)_(.+)_w(\d+)_s(\d+)\.log$")


def parse(path):
    txt = open(path, errors="replace").read()
    roi = txt.split("Region of Interest Statistics", 1)[1]
    ipc = float(re.search(r"CPU 0 cumulative IPC: ([\d.]+)", roi).group(1))
    tot = re.search(r"^LLC TOTAL\s+ACCESS:\s+(\d+) HIT:\s+(\d+) MISS:\s+(\d+)", roi, re.M)
    wr = re.search(r"^LLC WRITE\s+ACCESS:\s+(\d+) HIT:\s+(\d+) MISS:\s+(\d+)", roi, re.M)
    acc, hit, miss = map(int, tot.groups())
    assert hit + miss == acc, path
    return dict(ipc=ipc, acc=acc, hit=hit, miss=miss, hr=100.0 * hit / acc, wmiss=int(wr.group(3)),
                commit=re.search(r"^# champsim_commit (\w+)", txt, re.M).group(1),
                policy=re.search(r"^# policy (\S+)", txt, re.M).group(1))


def collect():
    runs, invalid = {}, []
    for f in sorted(os.listdir(RAW)):
        m = LOG_RE.match(f)
        if not m:
            continue
        pol, seed, trace, w, s = m.group(1), int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5))
        if pol not in POLICIES or (w, s) != (W, S):
            continue
        p = os.path.join(RAW, f)
        ok, why = check_log(p)
        if not ok:
            invalid.append(f"{f}: {'; '.join(why)}")
            continue
        r = parse(p)
        assert r["policy"] == pol, f
        runs.setdefault((pol, trace), {})[seed] = (f, r)
    return runs, invalid


def ms(vals, fmt):
    if not vals:
        return "missing"
    if len(vals) == 1:
        return fmt.format(vals[0])
    return f"{fmt.format(statistics.mean(vals))} ± {fmt.format(statistics.stdev(vals))}"


def main():
    runs, invalid = collect()
    used, rows, checks, detail = [], [], [], []
    for label, tr, st in TRACES:
        cell = {}
        for pol in POLICIES:
            d = runs.get((pol, tr), {})
            used += [f for f, _ in d.values()]
            cell[pol] = [r for _, r in sorted(d.values(), key=lambda x: x[0])]
            for f, r in sorted(d.values()):
                detail.append(f"| {label} | {pol} | {f.split('_seed')[1].split('_')[0]} | {r['ipc']:.4f} | {r['acc']:,} "
                              f"| {r['hit']:,} | {r['miss']:,} | {r['hr']:.2f}% | {r['wmiss']:,} |")
        z = cell[RACZ]
        seeds = f"LRU {len(cell['lru'])}, RAC {len(cell['rac'])}, RAC-Z {len(z)}, V-Way {len(cell['vway'])}"
        hr = {p: ms([r["hr"] for r in cell[p]], "{:.2f}%") for p in POLICIES}
        wm = {p: ms([r["wmiss"] for r in cell[p]], "{:,.0f}") for p in ("rac", RACZ)}
        rows.append(f"| {label} | {st} | {seeds} | {ms([r['ipc'] for r in z], '{:.4f}')} | {hr['lru']} | {hr['rac']} "
                    f"| {hr[RACZ]} | {hr['vway']} | {wm['rac']} | {wm[RACZ]} |")
        if label in PAPER_IPC:
            got = round(statistics.mean([r["ipc"] for r in z]), 3) if z else None
            checks.append(f"| {label} | {PAPER_IPC[label]:.3f} | {'missing' if got is None else f'{got:.3f}'} "
                          f"| {'MATCH' if got == PAPER_IPC[label] else 'MISMATCH'} |")
    commits = sorted({r['commit'] for d in runs.values() for _, r in d.values()})

    L = ["# RAC-Z LLC hit rate (ROI) vs LRU, RAC, V-Way — Config C (warmup 50M, sim 100M)", "",
         f"Generated by `scripts/racz_hitrate.py` from existing logs in `{RAW}/` only (no new simulation).",
         f"RAC-Z = final policy `{RACZ}` (RAC-AD epoch2, no hysteresis, W=65,536; POST-HOC column "
         "`epoch2-noH` of `results/paper/T8_posthoc_oracle.md`; runs from `scripts/run_p6_noh.sh`).",
         "Hit rate = LLC TOTAL HIT / LLC TOTAL ACCESS × 100 (ROI). WRITE miss = `LLC WRITE ... MISS` (ROI).",
         "Multiple seeds: mean ± sample std (n-1). LRU and V-Way are deterministic (seed 1 only).",
         f"ChampSim commit(s) in all used logs: {', '.join('`'+c+'`' for c in commits)}.",
         "plain_printer.cc:88 bug (findings.md N1) only affects the DRAM WQ line; no DRAM value is used here.", ""]
    if invalid:
        L += ["**Invalid logs excluded (rule 8):**", ""] + [f"- {x}" for x in invalid] + [""]
    L += ["## Table", "",
          "| Trace | Set (D/H) | Seeds | IPC RAC-Z | Hit LRU | Hit RAC | Hit RAC-Z | Hit V-Way | WRITE miss RAC | WRITE miss RAC-Z |",
          "|---|---|---|---|---|---|---|---|---|---|"] + rows
    L += ["", "## Check: RAC-Z IPC vs the paper (3 decimals)", "", "| Trace | Paper | Logs | Result |", "|---|---|---|---|"] + checks
    L += ["", "## Notes", "",
          "- Ghost-hit fix (AS10, commit 7fa41c4, 2026-11-13): `src/rac`, `src/rac_ad`, `src/vway` clear address/v_address "
          "with `valid` and `assert(valid)` on every hit; ChampSim is built without `-DNDEBUG`, so every used log "
          "(exit_code 0) ran with no hit on an invalidated block. All used logs were first committed 2026-11-14 or later.",
          "- RAC-Z has one seed (seed 1) per trace, so no std; RAC has 1 seed (8 dev traces), 3 (held-out) or 5 "
          "(astar, 605.mcf) at Config C.",
          "- V-Way 0.05% on xalancbmk is the confirmed global-FIFO behaviour (findings.md, 2026-11-18), not a parse error.",
          "- 444.namd and 445.gobmk are not among the 14 traces and are not listed."]
    L += ["", "## Per-run raw values (ROI)", "",
          "| Trace | Policy | Seed | IPC | LLC ACCESS | HIT | MISS | Hit rate | WRITE miss |",
          "|---|---|---|---|---|---|---|---|---|"] + detail
    L += ["", "## Log files used", ""] + [f"- `{RAW}/{f}`" for f in sorted(used)]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
