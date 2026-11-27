"""T8 figures (PNG + PDF) in results/figures/, generated from results/raw via scripts/parse_results.py.
  fig_hitrate_configC  : LLC hit rate per policy per trace, Config C (Random/RAC: mean, error bar = std)
  fig_tableI_vs_ours   : LLC hit rate, Table I vs RAC vs rac_ghost vs LRU, Config R
Colours follow the entity in both figures (reference categorical palette, fixed order); Table I is a
neutral reference grey. Needs matplotlib: run with .venv/bin/python scripts/make_figures.py
"""
import os
import statistics as stt
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_tables import SHORT, TABLE1  # noqa: E402
from parse_results import ROOT, TRACES, rows_for  # noqa: E402

OUT = os.path.join(ROOT, "results/figures")
COLOR = {"lru": "#2a78d6", "random": "#eb6834", "rac": "#1baf7a", "vway": "#eda100", "rac_ghost": "#e87ba4",
         "table1": "#8a8984"}
LABEL = {"lru": "LRU", "random": "Random", "rac": "RAC (ours)", "vway": "V-Way", "rac_ghost": "RAC with ghost hits",
         "table1": "Table I (paper)"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.set_ylabel("LLC hit rate (%)", color=MUTED)
    ax.set_ylim(0, 100)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.set_xticks(range(len(TRACES)))
    ax.set_xticklabels([t for t in TRACES], fontsize=9, color=INK)


def bars(ax, series):
    """series: list of (key, [value per trace], [std per trace or None])."""
    n = len(series)
    w = 0.8 / n
    for i, (k, vals, errs) in enumerate(series):
        xs = [j - 0.4 + w * (i + 0.5) for j in range(len(TRACES))]
        ax.bar(xs, vals, width=w * 0.9, color=COLOR[k], label=LABEL[k], edgecolor="white", linewidth=1,
               yerr=errs, error_kw={"ecolor": INK, "elinewidth": 1, "capsize": 2} if errs else None)
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.2, f"{v:.1f}", ha="center", va="bottom", fontsize=6.5, color=MUTED)
    ax.legend(frameon=False, fontsize=8, ncol=n, loc="upper left", bbox_to_anchor=(0, -0.08))


def hr(rows, c, p):
    m, s = [], []
    for t in TRACES:
        v = [float(r["hit_rate"]) * 100 for r in rows if r["config"] == c and r["policy"] == p and r["trace"] == t and r["valid"]]
        m.append(stt.mean(v))
        s.append(stt.stdev(v) if len(v) > 1 else 0.0)
    return m, s


def save(fig, name):
    for ext in ["png", "pdf"]:
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), dpi=200, bbox_inches="tight")
    print("wrote", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = rows_for(["rac", "rac_ghost", "lru", "random", "vway"])
    fig, ax = plt.subplots(figsize=(8, 4))
    ser = []
    for p in ["lru", "random", "rac", "vway"]:
        m, s = hr(rows, "C", p)
        ser.append((p, m, s if p in ("random", "rac") else None))
    bars(ax, ser)
    style(ax, "LLC hit rate by policy, Config C (warmup 50M, sim 100M)")
    save(fig, "fig_hitrate_configC")

    fig, ax = plt.subplots(figsize=(8, 4))
    ser = [("table1", [TABLE1[t][4] for t in TRACES], None)]
    for p in ["rac", "rac_ghost", "lru"]:
        m, s = hr(rows, "R", p)
        ser.append((p, m, s if p != "lru" else None))
    bars(ax, ser)
    style(ax, "LLC hit rate: Table I vs our runs, Config R (per-trace run length)")
    save(fig, "fig_tableI_vs_ours")


if __name__ == "__main__":
    main()
