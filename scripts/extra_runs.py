"""Extra Config C runs, run LOCALLY (replaces colab/run_extra.ipynb): 56 runs.
  (a) RAC-Z = rac_ad_epoch2noh_w65536, seeds 2 and 3, 14 traces  (28)
  (b) DRRIP, SHiP (configs/drrip.json, configs/ship.json), seed 1, 14 traces  (28)
Config C: warmup 50,000,000, sim 100,000,000. Logs: results/raw/run_<pol>_seed<s>_<trace>_w50000000_s100000000.log
(written by scripts/run_policy.sh, same as every other run).

Usage:
  python3 scripts/extra_runs.py --specs      queue specs for scripts/run_queue.sh, longest expected run first
  python3 scripts/extra_runs.py --progress   write + print results/extra_progress.txt once
  python3 scripts/extra_runs.py --watch      rewrite results/extra_progress.txt every 60 s until no run is left
ETA basis: local seed-1 wall clock (RAC-Z seed 1 for RAC-Z; min(LRU, V-Way) for DRRIP/SHiP), scaled by the
measured slowdown of runs finished in this batch (default 1.4 before any finishes).
"""
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from logcheck import check_log  # noqa: E402
from racz_hitrate import TRACES  # noqa: E402

W, S = 50000000, 100000000
RACZ = "rac_ad_epoch2noh_w65536"
RUNS = [(RACZ, s, t) for s in (2, 3) for _, t, _ in TRACES] + \
       [(p, 1, t) for p in ("drrip", "ship") for _, t, _ in TRACES]
PROGRESS = os.path.join(ROOT, "results/extra_progress.txt")
DEFAULT_SLOWDOWN = 1.4


def log_path(p, s, t):
    return os.path.join(ROOT, "results/raw", f"run_{p}_seed{s}_{t}_w{W}_s{S}.log")


def footer(path, key):
    m = re.search(rf"^# {key} (\S+)", open(path, errors="replace").read(), re.M)
    return m.group(1) if m else None


def expected(p, t):
    w = lambda pol: int(footer(log_path(pol, 1, t), "wall_clock_s"))  # noqa: E731
    return w(RACZ) if p == RACZ else min(w("lru"), w("vway"))


def slots():
    return int(os.environ.get("MAX_SLOTS", 7))


def status():
    n_cs = int(subprocess.run("pgrep -c '^champsim_' || true", shell=True, capture_output=True, text=True).stdout or 0)
    done, failed, running, todo, ratios = [], [], [], [], []
    for r in RUNS:
        f = log_path(*r)
        if not os.path.exists(f):
            todo.append(r)
            continue
        if footer(f, "exit_code") is None:   # no footer yet: in progress (or killed by a restart -> rerun)
            running.append((r, time.time() - os.path.getmtime(f), time.time() - os.path.getctime(f)))
            continue
        ok, why = check_log(f)
        if ok:
            done.append(r)
            ratios.append(int(footer(f, "wall_clock_s")) / expected(r[0], r[2]))
        else:
            failed.append((r, why))
    return n_cs, done, failed, running, todo, ratios


def report():
    n_cs, done, failed, running, todo, ratios = status()
    slow = sum(ratios) / len(ratios) if ratios else DEFAULT_SLOWDOWN
    rem = sum(expected(p, t) * slow for p, s, t in todo)
    rem += sum(max(expected(r[0], r[2]) * slow - age, 0) for r, _, age in running)
    par = max(1, min(slots(), len(todo) + len(running)))
    eta = rem / par
    lines = [f"updated {time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"finished (valid) {len(done)} / {len(RUNS)}",
             f"running {len(running)} (champsim processes: {n_cs})",
             f"failed {len(failed)}",
             f"not started {len(todo)}",
             f"slowdown vs seed-1 wall clock: {slow:.2f}" + ("" if ratios else " (default, no run finished yet)"),
             f"ETA ~{eta / 3600:.1f} h (parallel {par})"]
    if running and n_cs == 0:
        lines.append("WARNING: logs without footer but no champsim running -> incomplete, rerun scripts/start_extra.sh")
    for r, why in failed:
        lines.append(f"FAILED {r[0]} seed{r[1]} {r[2]}: {'; '.join(why)}")
    for r, idle, age in running:
        lines.append(f"running {r[0]} seed{r[1]} {r[2]} ({age / 60:.0f} min)")
    txt = "\n".join(lines) + "\n"
    with open(PROGRESS + ".tmp", "w") as fh:
        fh.write(txt)
    os.replace(PROGRESS + ".tmp", PROGRESS)
    return txt, len(done) + len(failed) == len(RUNS)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "--progress"
    if arg == "--specs":
        for p, s, t in sorted(RUNS, key=lambda r: -expected(r[0], r[2])):
            print(f"{p}:{s}:{t}:{W}:{S}")
    elif arg == "--progress":
        print(report()[0], end="")
    elif arg == "--watch":
        while True:
            txt, finished = report()
            launcher = subprocess.run("pgrep -f 'scripts/run_extra.sh'", shell=True, capture_output=True).returncode == 0
            if finished or not launcher:
                print(txt, end="")
                break
            time.sleep(60)
