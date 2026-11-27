"""Paper tables and figures (P6) -> results/paper/ (Markdown tables; figures as PDF + PNG, grayscale-readable).

Everything is computed from results/raw logs (rule 8 checked by logcheck.check_log); results/paper/README.md lists the
source logs of every item. Run with matplotlib: .venv/bin/python scripts/paper.py
  T1 Table I reproduction (paper vs ours, Config R)       T2 per-trace speedup over LRU, 14 traces
  T3 storage overhead (scripts/storage_table.py, analytic) T4 LLC WRITE misses LRU / RAC / RAC-RG K=4, 14 traces
  T5 multi-seed evidence (Phase A, P2, P6)
  T6 experimental effort (runs per phase, traces, policies, seeds, CPU-hours)
  T7 + F5 POST-HOC trace classification (rule fixed first in docs/TASKS.md P6 task 7)
  T8 POST-HOC per-trace oracle choice of K, and epoch2-noH (if its logs exist)
  F1 bar chart of T2   F2 synthetic loop hit rate   F3 W sweep geomean   F4 set vs epoch dueling on synth_hotset
Policies in Config C: seed 1 unless stated (Random/RAC/RAC-AD seed means are in T5).
"""
import math
import re
import statistics as stt
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from logcheck import check_log  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "results/raw"
OUT = ROOT / "results/paper"
C = (50_000_000, 100_000_000)
DEV = ["623.xalancbmk_s-165B", "429.mcf-217B", "462.libquantum-1343B", "459.GemsFDTD-765B", "433.milc-274B",
       "482.sphinx3-234B", "450.soplex-92B", "470.lbm-1274B", "473.astar-153B", "605.mcf_s-1536B"]
HELD = ["620.omnetpp_s-874B", "403.gcc-17B", "437.leslie3d-271B", "607.cactuBSSN_s-4248B"]
FROZEN = "rac_ad_epoch2_w65536"
T2POLS = [("Random", "random"), ("RAC", "rac"), ("V-Way", "vway"), ("RAC-RG K=4", "rac_rg_rank_k4"),
          ("RAC-AD", FROZEN)]
TABLE1 = {"444.namd-120B": (1.855, 15835, 9624, 6211, 60.82), "445.gobmk-17B": (0.787, 1541, 516, 1025, 33.51),
          "473.astar-153B": (0.677, 266407, 215328, 51079, 80.82),
          "605.mcf_s-1536B": (0.151, 4821138, 2060109, 2761029, 42.72)}
CONFIG_R = {"444.namd-120B": (50_000_000, 100_000_000), "445.gobmk-17B": (10_000_000, 3_000_000),
            "473.astar-153B": (1_000_000, 100_000_000), "605.mcf_s-1536B": (50_000_000, 66_000_000)}
# One fixed gray level + hatch per policy, the same in every figure (grayscale-readable)
STYLE = {"LRU": ("0.95", ""), "Random": ("0.15", ""), "RAC": ("0.45", "//"), "V-Way": ("0.7", ".."),
         "RAC-RG K=2": ("white", "--"), "RAC-RG K=4": ("0.88", "xx"), "RAC-AD": ("white", "\\\\"),
         "RAC-AD set": ("0.6", "++"), "RAC-AD epoch": ("white", "\\\\")}
MARK = ["o", "s", "^", "D", "v", "x"]


def bar(ax, x, y, w, name, **kw):
    c, h = STYLE[name]
    return ax.bar(x, y, w, color=c, hatch=h, edgecolor="black", linewidth=0.5, **kw)
sources = {}
problems = []


def short(t):
    n = t.split(".")[1].split("-")[0].split("_")[0]
    return {"429.mcf-217B": "mcf (429)", "605.mcf_s-1536B": "mcf_s (605)"}.get(t, n)


def logname(pol, seed, t, w, s):
    return RAW / f"run_{pol}_seed{seed}_{t}_w{w}_s{s}.log"


def parse(pol, t, seed=1, ws=C, item=None):
    p = logname(pol, seed, t, *ws)
    if not p.exists():
        problems.append(f"{item}: missing {p.name}")
        return None
    ok, why = check_log(str(p))
    if not ok:
        problems.append(f"{item}: INVALID {p.name}")
        return None
    if item:
        sources.setdefault(item, set()).add(p.name)
    txt = p.read_text(errors="replace")
    roi = txt[txt.index("Region of Interest Statistics"):]
    m = re.search(r"^CPU 0 cumulative IPC: (\S+) instructions: (\d+)", roi, re.M)
    d = {"ipc": float(m.group(1)), "instr": int(m.group(2))}
    for ty in ["TOTAL", "LOAD", "RFO", "WRITE", "TRANSLATION"]:
        d[ty] = tuple(map(int, re.search(r"^LLC " + ty + r"\s+ACCESS:\s+(\d+) HIT:\s+(\d+) MISS:\s+(\d+)", roi, re.M).groups()))
    d["hr"] = 100 * d["TOTAL"][1] / d["TOTAL"][0] if d["TOTAL"][0] else 0.0
    a = re.search(r"RAC_AD_STATS .*? epochs (\d+) chose_k1 (\d+) chose_k4 (\d+) evict_k1_fraction (\S+) evict_k4_fraction (\S+)", txt)
    if a:
        d["epochs"], d["chose_k4"], d["ev_k4"] = int(a.group(1)), int(a.group(3)), float(a.group(5))
    return d


def gmean(v):
    return math.exp(sum(math.log(x) for x in v) / len(v))


def ms(v, f):
    return f"{stt.mean(v):{f}} ± {stt.stdev(v):{f}}" if len(v) > 1 else f"{v[0]:{f}}"


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def t1():
    md = ["# T1 — Table I reproduction (Config R)", "",
          "RAC: mean ± std over seeds 1-5; LRU: 1 run. Hit rate = LLC TOTAL hits / accesses (ROI). Diff = ours − paper (pp).", "",
          "| Trace | Source | IPC | LLC accesses | Hits | Misses | Hit rate | Diff (pp) |", "|---|---|---|---|---|---|---|---|"]
    for t, (ipc, a, h, m, hr) in TABLE1.items():
        md.append(f"| {short(t)} | Paper (Table I) | {ipc} | {a:,} | {h:,} | {m:,} | {hr:.2f}% | |")
        rs = [r for r in (parse("rac", t, k, CONFIG_R[t], "T1") for k in range(1, 6)) if r]
        md.append(f"| {short(t)} | RAC (ours, n={len(rs)}) | {ms([r['ipc'] for r in rs], '.4f')} | "
                  f"{stt.mean(r['TOTAL'][0] for r in rs):,.0f} | {stt.mean(r['TOTAL'][1] for r in rs):,.0f} | "
                  f"{stt.mean(r['TOTAL'][2] for r in rs):,.0f} | {ms([r['hr'] for r in rs], '.2f')}% | "
                  f"{stt.mean(r['hr'] for r in rs) - hr:+.2f} |")
        lru = parse("lru", t, 1, CONFIG_R[t], "T1")
        md.append(f"| {short(t)} | LRU (ours) | {lru['ipc']} | {lru['TOTAL'][0]:,} | {lru['TOTAL'][1]:,} | {lru['TOTAL'][2]:,} | "
                  f"{lru['hr']:.2f}% | {lru['hr'] - hr:+.2f} |")
    (OUT / "T1_tableI_reproduction.md").write_text("\n".join(md) + "\n")


def t2_f1():
    data = {t: {p: parse(p, t, item="T2/F1") for _, p in [("LRU", "lru")] + T2POLS} for t in DEV + HELD}
    md = ["# T2 — Speedup over LRU (IPC ratio), Config C (50M + 100M), seed 1, 14 traces", "",
          f"RAC-AD = frozen design ({FROZEN}). Set: D = development (10), H = held-out (4, run once after the freeze). "
          "n/a = not run.", "", "| Trace | Set | " + " | ".join(l for l, _ in T2POLS) + " |", "|---|---|" + "---|" * len(T2POLS)]
    for t in DEV + HELD:
        lru = data[t]["lru"]
        md.append(f"| {short(t)} | {'H' if t in HELD else 'D'} | " + " | ".join(
            f"{data[t][p]['ipc'] / lru['ipc']:.4f}" if data[t][p] else "n/a" for _, p in T2POLS) + " |")
    md += ["", "| Geometric mean | " + " | ".join(l for l, _ in T2POLS) + " |", "|---|" + "---|" * len(T2POLS)]
    for name, ts in [("Development (10)", DEV), ("Held-out (4)", HELD), ("All 14", DEV + HELD)]:
        cells = []
        for _, p in T2POLS:
            v = [data[t][p]["ipc"] / data[t]["lru"]["ipc"] for t in ts if data[t][p]]
            cells.append(f"{gmean(v):.4f}" if len(v) == len(ts) else f"n/a ({len(v)}/{len(ts)})")
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    (OUT / "T2_speedup.md").write_text("\n".join(md) + "\n")
    # F1
    fig, ax = plt.subplots(figsize=(12, 4))
    ts = DEV + HELD
    n = len(T2POLS)
    wdt = 0.8 / n
    for i, (lbl, p) in enumerate(T2POLS):
        xs = [j + (i - (n - 1) / 2) * wdt for j in range(len(ts)) if data[ts[j]][p]]
        ys = [data[t][p]["ipc"] / data[t]["lru"]["ipc"] for t in ts if data[t][p]]
        bar(ax, xs, ys, wdt, lbl, label=lbl)
    ax.axhline(1.0, color="black", linewidth=0.8)
    ax.axvline(len(DEV) - 0.5, color="black", linestyle=":", linewidth=1)
    ax.text(len(DEV) - 0.4, 1.17, "held-out →", fontsize=9)
    ax.text(len(DEV) - 0.6, 1.17, "← development", fontsize=9, ha="right")
    ax.set_xticks(range(len(ts)))
    ax.set_xticklabels([short(t) for t in ts], rotation=30, ha="right")
    ax.set_ylabel("Speedup over LRU (IPC ratio)")
    ax.set_ylim(0.85, 1.32)
    ax.legend(ncol=n, fontsize=9, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False)
    ax.grid(axis="y", linewidth=0.3, color="0.8")
    ax.set_axisbelow(True)
    save(fig, "F1_speedup")


def t3():
    subprocess.run([sys.executable, str(ROOT / "scripts/storage_table.py"), "65536"], cwd=ROOT, check=True, capture_output=True)
    txt = (ROOT / "results/tables/storage_overhead.md").read_text()
    (OUT / "T3_storage.md").write_text(txt.replace("# Storage overhead", "# T3 — Storage overhead"))
    sources["T3"] = {"(analytic) scripts/storage_table.py 65536, assumptions ST1-ST9"}


def t4():
    md = ["# T4 — LLC WRITE misses (ROI), Config C, seed 1, 14 traces", "",
          "WRITE misses = writebacks from L2 that miss in the LLC (F8, F10). Reduction = 1 − RG/RAC.", "",
          "| Trace | Set | LRU | RAC | RAC-RG K=4 | RG vs RAC |", "|---|---|---|---|---|---|"]
    for t in DEV + HELD:
        d = {p: parse(p, t, item="T4") for p in ["lru", "rac", "rac_rg_rank_k4"]}
        w = {p: d[p]["WRITE"][2] for p in d}
        red = f"−{100 * (1 - w['rac_rg_rank_k4'] / w['rac']):.1f}%" if w["rac"] else "n/a"
        md.append(f"| {short(t)} | {'H' if t in HELD else 'D'} | {w['lru']:,} | {w['rac']:,} | {w['rac_rg_rank_k4']:,} | {red} |")
    (OUT / "T4_write_misses.md").write_text("\n".join(md) + "\n")


def t5():
    md = ["# T5 — Multi-seed evidence (mean ± sample std over seeds)", "",
          "Only randomized policies have seeds (LRU and V-Way are deterministic).", "",
          "| Study | Trace | Config | Policy | Seeds | IPC | LLC hit rate |", "|---|---|---|---|---|---|---|"]
    rows = []
    for t in TABLE1:
        rows.append(("Phase A (T6)", t, "R", CONFIG_R[t], "rac", range(1, 6)))
    for t in ["473.astar-153B", "605.mcf_s-1536B"]:
        for p, ks in [("random", range(1, 6)), ("rac", range(1, 6)), ("rac_rg_rank_k2", range(1, 4)),
                      ("rac_rg_rank_k4", range(1, 4)), ("rac_rg_rank_k8", range(1, 4)), ("rac_rg_ts_k4", range(1, 4)),
                      ("rac_rg_norm_k4", range(1, 4))]:
            rows.append(("P2", t, "C", C, p, ks))
    for t in HELD:
        for p in ["rac", FROZEN]:
            rows.append(("P6 (held-out)", t, "C", C, p, range(1, 4)))
    seedmean = {}
    for study, t, cfg, ws, p, ks in rows:
        rs = [r for r in (parse(p, t, k, ws, "T5") for k in ks) if r]
        if not rs:
            md.append(f"| {study} | {short(t)} | {cfg} | {p} | 0/{len(ks)} | n/a | n/a |")
            continue
        md.append(f"| {study} | {short(t)} | {cfg} | {p} | {len(rs)}/{len(ks)} | {ms([r['ipc'] for r in rs], '.4f')} | "
                  f"{ms([r['hr'] for r in rs], '.2f')}% |")
        if cfg == "C":
            seedmean[(p, t)] = (stt.mean(r["ipc"] for r in rs), len(rs))
    # geomeans with seed means (P6 task 1)
    md += ["", "## Geometric-mean speedup over LRU using seed means where several seeds exist", "",
           "Held-out: RAC and RAC-AD seeds 1-3. Development: seed means where they exist (RAC on astar and 605.mcf: "
           "seeds 1-5), otherwise seed 1.", "", "| Policy | Held-out (4) | All 14 |", "|---|---|---|"]
    for lbl, p in [("RAC", "rac"), ("RAC-AD", FROZEN)]:
        cells = []
        for ts in (HELD, DEV + HELD):
            v = []
            for t in ts:
                lru = parse("lru", t, item="T5")
                if (p, t) in seedmean:
                    v.append(seedmean[(p, t)][0] / lru["ipc"])
                else:
                    d = parse(p, t, item="T5")
                    if d:
                        v.append(d["ipc"] / lru["ipc"])
            cells.append(f"{gmean(v):.4f}" if len(v) == len(ts) else f"n/a ({len(v)}/{len(ts)})")
        md.append(f"| {lbl} | {cells[0]} | {cells[1]} |")
    (OUT / "T5_seeds.md").write_text("\n".join(md) + "\n")


def f2():
    t, ws = "synth_loop1p2", (1_000_000, 4_000_000)
    pols = [("LRU", "lru", [1]), ("V-Way", "vway", [1]), ("Random", "random", range(1, 6)), ("RAC", "rac", range(1, 6)),
            ("RAC-RG K=2", "rac_rg_rank_k2", [1]), ("RAC-RG K=4", "rac_rg_rank_k4", [1])]
    vals, errs = [], []
    for _, p, ks in pols:
        rs = [parse(p, t, k, ws, "F2")["hr"] for k in ks]
        vals.append(stt.mean(rs))
        errs.append(stt.stdev(rs) if len(rs) > 1 else 0)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    for i, (lbl, _, _) in enumerate(pols):
        bar(ax, i, vals[i], 0.65, lbl, yerr=errs[i], capsize=3)
        ax.text(i, vals[i] + 1.5, f"{vals[i]:.1f}%", ha="center", fontsize=8)
    ax.set_xticks(range(len(pols)))
    ax.set_xticklabels([l.replace("RAC-RG ", "RAC-RG\n") for l, _, _ in pols], fontsize=9)
    ax.set_ylabel("LLC hit rate (%)")
    ax.set_ylim(0, 80)
    ax.set_title("Read-only loop, working set 1.2 × LLC", fontsize=10)
    ax.grid(axis="y", linewidth=0.3, color="0.8")
    ax.set_axisbelow(True)
    save(fig, "F2_loop_hitrate")


def f3():
    W = [32768, 65536, 262144]
    pol = {32768: "rac_ad_epoch_w32768", 65536: "rac_ad_epoch_w65536", 262144: "rac_ad_epoch"}

    def g(p, ts):
        return gmean([parse(p, t, item="F3")["ipc"] / parse("lru", t, item="F3")["ipc"] for t in ts])
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    for i, (lbl, ts) in enumerate([("8 Phase B traces", DEV[:8]), ("10 development traces", DEV)]):
        ax.plot(range(3), [g(pol[w], ts) for w in W], marker=MARK[i], color=["0.15", "0.55"][i], linestyle=["-", "--"][i],
                label=f"epoch, {lbl}")
        ax.plot([1], [g(FROZEN, ts)], marker="*", markersize=11, color="black" if i == 0 else "0.5", linestyle="none",
                label=f"epoch2 W=65,536, {lbl}")
        ax.axhline(g("rac", ts), color="black" if i == 0 else "0.5", linestyle=":", linewidth=1)
        ax.text(2.88, g("rac", ts) + 0.0004, f"RAC, {lbl.split()[0]} traces", fontsize=7, ha="right", va="bottom")
    ax.set_xticks(range(3))
    ax.set_xticklabels([f"{w:,}" for w in W])
    ax.set_xlabel("W (demand accesses per sample window)")
    ax.set_ylabel("Geomean speedup over LRU")
    ax.set_xlim(-0.3, 2.9)
    ax.legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    ax.grid(axis="y", linewidth=0.3, color="0.8")
    save(fig, "F3_w_sweep")


def f4():
    def stats(name):
        p = RAW / name
        sources.setdefault("F4", set()).add(name)
        txt = p.read_text(errors="replace")
        roi = txt[txt.index("Region of Interest Statistics"):]
        hits = int(re.search(r"^LLC TOTAL\s+ACCESS:\s+\d+ HIT:\s+(\d+)", roi, re.M).group(1))
        m = re.search(r"evict_k4_fraction (\S+)", txt)
        return hits, float(m.group(1)) if m else None
    rows = [("RAC", "run_rac_seed1_synth_hotset_w500000_s2000000.log"),
            ("RAC-RG K=4", "run_rac_rg_rank_k4_seed1_synth_hotset_w500000_s2000000.log"),
            ("RAC-AD set\n(spatial)", "adtest_adaptive_seed1_synth_hotset_w500000_s2000000.log"),
            ("RAC-AD epoch\n(temporal)", "adtest_epoch_seed1_synth_hotset_w500000_s2000000.log")]
    st = [stats(n) for _, n in rows]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2))
    keys = ["RAC", "RAC-RG K=4", "RAC-AD set", "RAC-AD epoch"]
    for i, ((lbl, _), (h, _)) in enumerate(zip(rows, st)):
        bar(a1, i, h, 0.6, keys[i])
        a1.text(i, h + 300, f"{h:,}", ha="center", fontsize=8)
    a1.set_xticks(range(len(rows)))
    a1.set_xticklabels(["RAC (K=1)"] + [l for l, _ in rows[1:]], fontsize=8)
    a1.set_ylabel("LLC hits (ROI)")
    a1.set_title("synth_hotset: LLC hits", fontsize=10)
    ad = [(rows[i][0], st[i][1]) for i in (2, 3)]
    for i, (lbl, f) in enumerate(ad):
        bar(a2, i, 100 * f, 0.5, keys[i + 2])
        a2.text(i, 100 * f + 2, f"{100 * f:.0f}%", ha="center", fontsize=8)
    a2.set_xticks(range(2))
    a2.set_xticklabels([l for l, _ in ad], fontsize=8)
    a2.set_ylim(0, 110)
    a2.set_ylabel("Evictions with K=4 (%)")
    a2.set_title("Dueling decision (K=1 is correct here)", fontsize=10)
    for a in (a1, a2):
        a.grid(axis="y", linewidth=0.3, color="0.8")
        a.set_axisbelow(True)
    save(fig, "F4_set_vs_epoch")


PHASE_A = {"444.namd-120B", "445.gobmk-17B", "473.astar-153B", "605.mcf_s-1536B"}
HELD_ALL = {"620.omnetpp_s-874B", "403.gcc-48B", "403.gcc-17B", "649.fotonik3d_s-1B", "654.roms_s-1021B",
            "603.bwaves_s-5359B", "454.calculix-104B", "607.cactuBSSN_s-4248B", "648.exchange2_s-1699B",
            "638.imagick_s-4128B", "453.povray-887B", "657.xz_s-56B", "437.leslie3d-271B"}


def phase(name):
    if not name.startswith("run_"):
        if name.startswith("calib_"):
            return "Phase A: run-length calibration (T5)"
        return "Unit tests, smoke, synthetic, verification"
    m = re.match(r"run_(.+)_seed(\d+)_(.+)_w(\d+)_s(\d+)\.log$", name)
    if not m:
        return "other"
    pol, seed, t, w, sm = m.group(1), int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5))
    if t.startswith("synth"):
        return "Unit tests, smoke, synthetic, verification"
    if t in HELD_ALL:
        if sm == 10_000_000:
            return "Held-out selection: fill checks"
        if pol == "rac_ad_epoch2noh_w65536":
            return "POST-HOC: epoch2-noH (14 traces)"
        if seed > 1 or pol in ("random", "vway"):
            return "P6: held-out seeds 2-3, Random/V-Way baselines"
        return "P5b: held-out evaluation (run once)"
    if t in PHASE_A and not pol.startswith("rac_rg") and not pol.startswith("rac_ad") and pol != "rac_nocap":
        return "Phase A: reproduction + baselines (T6-T8)"
    if pol.startswith("rac_rg") and t in PHASE_A:
        return "Phase B P1-P2: RAC-RG first evaluation" if pol not in ("rac_rg_rank_k16", "rac_rg_rank_k32") else "Phase B F9 controls (C1-C3)"
    if pol == "rac_nocap":
        return "Phase B F9 controls (C1-C3)"
    if sm == 10_000_000:
        return "Phase B P3: characterisation (50M + 10M)"
    if pol == "rac_ad_epoch2noh_w65536":
        return "POST-HOC: epoch2-noH (14 traces)"
    if pol == "rac_rg_rank_k2":
        return "Phase B P4b: RAC-RG K=2"
    if pol == "rac_ad_epoch":
        return "Phase B P5a: RAC-AD epoch"
    if pol.startswith("rac_ad_epoch_w"):
        return "Phase B P5b: W sweep"
    if pol.startswith("rac_ad_epoch2"):
        return "Phase B P5b: epoch2"
    return "Phase B P4: full evaluation (8 traces)"


def seedrange(k):
    if not k:
        return "-"
    return str(min(k)) if min(k) == max(k) else f"{min(k)}–{max(k)}"


def t6():
    agg = {}
    for p in sorted(RAW.glob("*.log")):
        txt = p.read_text(errors="replace")
        ts = re.findall(r"Simulation time: (\d+) hr (\d+) min (\d+) sec", txt)
        if not ts or "Simulation complete" not in txt:
            continue  # not a finished ChampSim run (runner/download logs, partial logs)
        h, mi, se = map(int, ts[-1])
        ph = phase(p.name)
        a = agg.setdefault(ph, {"runs": 0, "sec": 0, "traces": set(), "pols": set(), "seeds": set()})
        a["runs"] += 1
        a["sec"] += 3600 * h + 60 * mi + se
        m = re.match(r"run_(.+)_seed(\d+)_(.+)_w\d+_s\d+\.log$", p.name)
        if m:
            a["pols"].add(m.group(1))
            a["seeds"].add(int(m.group(2)))
            a["traces"].add(m.group(3))
    md = ["# T6 — Experimental effort", "",
          "Counted from every finished ChampSim log in `results/raw/` (logs with a final `Simulation time`; runner, download "
          "and interrupted logs excluded). CPU-hours = sum of ChampSim's own final `Simulation time` per run (one core per "
          "run; this excludes the time a run waited for a slot or the machine was asleep).", "",
          "| Phase | Runs | Traces | Policies | Seeds | CPU-hours |", "|---|---|---|---|---|---|"]
    tot_r = tot_s = 0
    for ph in sorted(agg):
        a = agg[ph]
        tot_r += a["runs"]
        tot_s += a["sec"]
        md.append(f"| {ph} | {a['runs']} | {len(a['traces']) or '-'} | {len(a['pols']) or '-'} | "
                  f"{seedrange(a['seeds'])} | {a['sec'] / 3600:.1f} |")
    md.append(f"| **Total** | **{tot_r}** | | | | **{tot_s / 3600:.1f}** |")
    (OUT / "T6_effort.md").write_text("\n".join(md) + "\n")
    sources["T6"] = {f"all finished ChampSim logs in results/raw ({tot_r})"}


def speed(p, t):
    d, l = parse(p, t, item="T7/T8/F5"), parse("lru", t, item="T7/T8/F5")
    return d["ipc"] / l["ipc"] if d and l else None


def t8_oracle():
    noh = "rac_ad_epoch2noh_w65536"
    have_noh = all(logname(noh, 1, t, *C).exists() for t in DEV + HELD)
    cols = [("RAC", "rac"), ("RAC-RG K=4", "rac_rg_rank_k4"), ("RAC-AD frozen", FROZEN)]
    md = ["# T8 — POST-HOC: per-trace oracle choice of K" + (" and epoch2-noH" if have_noh else ""), "",
          "**POST-HOC** analysis (chosen after the held-out result); the official result is the frozen RAC-AD (T2, F18).",
          "Oracle = max(RAC, RAC-RG K=4) speedup over LRU per trace, chosen with hindsight: an upper bound for any selector "
          "between K=1 and K=4.", ""]
    hdr = [l for l, _ in cols] + ["Oracle (POST-HOC)"] + (["epoch2-noH (POST-HOC)"] if have_noh else [])
    md += ["| Trace | Set | " + " | ".join(hdr) + " |", "|---|---|" + "---|" * len(hdr)]
    vals = {h: {} for h in hdr}
    for t in DEV + HELD:
        r = {l: speed(p, t) for l, p in cols}
        r["Oracle (POST-HOC)"] = max(r["RAC"], r["RAC-RG K=4"])
        if have_noh:
            r["epoch2-noH (POST-HOC)"] = speed(noh, t)
        for h in hdr:
            vals[h][t] = r[h]
        md.append(f"| {short(t)} | {'H' if t in HELD else 'D'} | " + " | ".join(f"{r[h]:.4f}" for h in hdr) + " |")
    md += ["", "| Geometric mean | LRU | " + " | ".join(hdr) + " |", "|---|---|" + "---|" * len(hdr)]
    for name, ts in [("Development (10)", DEV), ("Held-out (4)", HELD), ("All 14", DEV + HELD)]:
        md.append(f"| {name} | 1.0000 | " + " | ".join(f"{gmean([vals[h][t] for t in ts]):.4f}" for h in hdr) + " |")
    (OUT / "T8_posthoc_oracle.md").write_text("\n".join(md) + "\n")


CLASSES = ["insensitive", "streaming", "thrash-prone", "recency-friendly"]


def classify(t):
    lru, rnd = parse("lru", t, item="T7/F5"), parse("random", t, item="T7/F5")
    if not lru or not rnd:
        return None, None
    dmpki = 1000 * sum(lru[x][2] for x in ["LOAD", "RFO", "TRANSLATION"]) / lru["instr"]
    f = {"lru_hr": lru["hr"], "rnd_hr": rnd["hr"], "dmpki": dmpki, "wshare": 100 * lru["WRITE"][0] / lru["TOTAL"][0]}
    if dmpki < 1.0:
        c = "insensitive"
    elif f["lru_hr"] < 5.0:
        c = "streaming"
    elif f["rnd_hr"] > f["lru_hr"] + 10.0:
        c = "thrash-prone"
    else:
        c = "recency-friendly"
    return c, f


def t7_f5():
    pols = [("Random", "random"), ("RAC", "rac"), ("V-Way", "vway"), ("RAC-RG K=4", "rac_rg_rank_k4"), ("RAC-AD", FROZEN)]
    md = ["# T7 — POST-HOC: trace classes (rule fixed before computing: docs/TASKS.md P6 task 7)", "",
          "**POST-HOC.** Features from Config C seed-1 logs (ROI): LRU and Random TOTAL hit rate, LRU demand MPKI, LLC WRITE "
          "share of LRU's LLC accesses. Priority: insensitive (LRU demand MPKI < 1.0) > streaming (LRU hit < 5%) > "
          "thrash-prone (Random hit > LRU hit + 10 pp) > recency-friendly.", "",
          "| Trace | Set | LRU hit | Random hit | Random − LRU (pp) | LRU demand MPKI | WRITE share | Class |",
          "|---|---|---|---|---|---|---|---|"]
    cls = {}
    for t in DEV + HELD:
        c, f = classify(t)
        cls[t] = c
        if not c:
            md.append(f"| {short(t)} | {'H' if t in HELD else 'D'} | n/a | n/a | n/a | n/a | n/a | n/a (missing logs) |")
            continue
        md.append(f"| {short(t)} | {'H' if t in HELD else 'D'} | {f['lru_hr']:.2f}% | {f['rnd_hr']:.2f}% | "
                  f"{f['rnd_hr'] - f['lru_hr']:+.2f} | {f['dmpki']:.3f} | {f['wshare']:.1f}% | {c} |")
    md += ["", "## Geometric-mean speedup over LRU per class", "",
           "| Class | Traces | " + " | ".join(l for l, _ in pols) + " | Winner |", "|---|---|" + "---|" * (len(pols) + 1)]
    gm = {}
    for c in CLASSES:
        ts = [t for t in DEV + HELD if cls[t] == c]
        if not ts:
            continue
        row = {}
        for l, p in pols:
            v = [speed(p, t) for t in ts]
            row[l] = gmean(v) if all(v) else None
        gm[c] = row
        ok = {l: v for l, v in row.items() if v}
        win = max(ok, key=ok.get) if len(ok) == len(row) else "n/a"
        win = win if (len(ok) == len(row) and ok[win] > 1.0) else ("LRU" if len(ok) == len(row) else "n/a")
        md.append(f"| {c} | {len(ts)} ({', '.join(short(t) for t in ts)}) | " +
                  " | ".join(f"{v:.4f}" if v else "n/a" for v in row.values()) + f" | {win} |")
    md += ["", "Winner = policy with the highest class geomean, or LRU if no policy exceeds 1.0."]
    (OUT / "T7_posthoc_classes.md").write_text("\n".join(md) + "\n")
    # F5
    fig, ax = plt.subplots(figsize=(8, 3.4))
    cs = [c for c in CLASSES if c in gm]
    n = len(pols)
    wdt = 0.8 / n
    for i, (l, _) in enumerate(pols):
        xs = [j + (i - (n - 1) / 2) * wdt for j, c in enumerate(cs) if gm[c][l]]
        ys = [gm[c][l] for c in cs if gm[c][l]]
        bar(ax, xs, ys, wdt, l, label=l)
    ax.axhline(1.0, color="black", linewidth=0.8)
    ax.set_xticks(range(len(cs)))
    ax.set_xticklabels([f"{c}\n({sum(1 for t in cls if cls[t] == c)} trace{'s' if sum(1 for t in cls if cls[t] == c) > 1 else ''})" for c in cs], fontsize=9)
    ax.set_ylabel("Geomean speedup over LRU")
    lo = min(v for c in cs for v in gm[c].values() if v)
    hi = max(v for c in cs for v in gm[c].values() if v)
    ax.set_ylim(min(0.95, lo - 0.02), hi + 0.03)
    ax.set_title("POST-HOC: speedup by trace class", fontsize=10)
    ax.legend(ncol=n, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.08), frameon=False)
    ax.grid(axis="y", linewidth=0.3, color="0.8")
    ax.set_axisbelow(True)
    save(fig, "F5_posthoc_classes")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t1()
    t2_f1()
    t3()
    t4()
    t5()
    f2()
    f3()
    f4()
    t6()
    t7_f5()
    t8_oracle()
    readme = ["# Paper tables and figures", "", "Generated by `.venv/bin/python scripts/paper.py` from `results/raw/` "
              "(every log checked by `scripts/logcheck.py`, rule 8). Figures: PDF + PNG, grayscale (gray levels + hatches).",
              "", "| Item | File(s) | Source logs |", "|---|---|---|"]
    files = {"T1": "T1_tableI_reproduction.md", "T2/F1": "T2_speedup.md, F1_speedup.pdf/.png", "T3": "T3_storage.md",
             "T4": "T4_write_misses.md", "T5": "T5_seeds.md", "F2": "F2_loop_hitrate.pdf/.png", "F3": "F3_w_sweep.pdf/.png",
             "F4": "F4_set_vs_epoch.pdf/.png", "T6": "T6_effort.md",
             "T7/F5": "T7_posthoc_classes.md, F5_posthoc_classes.pdf/.png (POST-HOC)",
             "T7/T8/F5": "T8_posthoc_oracle.md (POST-HOC; logs shared with T7/F5)"}
    for k, f in files.items():
        s = sorted(sources.get(k, []))
        readme.append(f"| {k} | {f} | {len(s)} logs: " + ", ".join(f"`{x}`" for x in s) + " |")
    readme += ["", "## Missing / invalid logs", ""] + (sorted(set(f"- {p}" for p in problems)) or ["- none"]) + [""]
    (OUT / "README.md").write_text("\n".join(readme))
    print("\n".join(sorted(set(problems))) or "no missing logs")


if __name__ == "__main__":
    main()
