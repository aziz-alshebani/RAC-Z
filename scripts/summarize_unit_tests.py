"""T3/T4: build the unit-test tables from results/raw/unit_<policy>_<test>.log.

Every log is first checked with logcheck.check_log (rule 8: no trace loop,
exit code 0, simulation complete). An invalid log makes its test FAIL.

RAC (T3)   -> results/tables/unit_test_rac.md
  target case > 0, forbidden cases == 0, sum(cases) == LLC TOTAL MISS, valid_lines <= 32768
V-Way (T4) -> results/tables/unit_test_vway.md
  fills == LLC TOTAL MISS, valid_lines <= 32768, valid_lines == valid_tags,
  ptr_errors == 0, plus per-test expectations (see VWAY_SPEC);
  reuse test: LLC LOAD hits == 2048 (all re-touched lines kept by reuse replacement)
  sat test (2-bit saturation): ctr3 == 256, sat_hits > 0, ctr_overflow == 0,
    LLC TOTAL hits - sat_hits == sum of counter values
Random (T4) -> results/tables/unit_test_random.md
  fills == LLC TOTAL MISS, valid_lines <= 32768
Prints the tables. Exit code 1 if any check fails.
Usage: python3 scripts/summarize_unit_tests.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from logcheck import check_log  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAP = 32768
RAC_SPEC = {  # test -> (target case, cases that must be zero)
    "case1": (1, [2, 3, 4]),
    "case2": (2, [3, 4]),
    "case3": (3, [2, 4]),
    "case4": (4, []),
}
# test -> (fill kinds that must be > 0, fill kinds that must be 0)
VWAY_SPEC = {
    "case1": (["free"], ["local", "global"]),
    "case2": (["free", "local"], ["global"]),
    "case3": (["free", "global"], ["local"]),
    "case4": (["free", "local", "global"], []),
    "reuse": (["free", "global"], ["local"]),
    "sat": (["free"], ["local", "global"]),
}
SAT_LINES = 256
REUSE_LOAD_HITS = 2048


def yn(b):
    return "yes" if b else "NO"


def stats(txt, tag):
    m = re.search(r"LLC " + tag + r" (.*)", txt)
    f = m.group(1).split()
    return {f[i]: float(f[i + 1]) if "." in f[i + 1] else int(f[i + 1]) for i in range(0, len(f) - 1, 2)}


def llc(txt, row):
    m = re.search(r"LLC " + row + r"\s+ACCESS:\s+(\d+) HIT:\s+(\d+) MISS:\s+(\d+)", txt)
    return tuple(map(int, m.groups()))


def nloads(test):
    return int(open(os.path.join(ROOT, f"traces/unit/rac_{test}.nloads")).read())


def load_log(pol, test):
    path = os.path.join(ROOT, f"results/raw/unit_{pol}_{test}.log")
    ok, why = check_log(path)
    return open(path).read(), ok, why


def rac_table():
    rows = ["| Test | Trace loads | LLC acc | LLC miss | case1 | case2 | case3 | case4 | rand. evict | valid_lines "
            "| sum cases = miss | target > 0 | forbidden = 0 | valid <= 32768 | PASS |", "|" + "---|" * 15]
    ok_all = True
    for name, (target, zero) in RAC_SPEC.items():
        txt, valid_log, why = load_log("rac", name)
        s = stats(txt, "RAC_STATS")
        acc, _, miss = llc(txt, "TOTAL")
        c = [s["case1"], s["case2"], s["case3"], s["case4"]]
        chk = [sum(c) == miss, c[target - 1] > 0, all(c[z - 1] == 0 for z in zero), s["valid_lines"] <= CAP]
        ok = all(chk) and valid_log
        ok_all &= ok
        rows.append(f"| {name} | {nloads(name):,} | {acc:,} | {miss:,} | {c[0]:,} | {c[1]:,} | {c[2]:,} | {c[3]:,} "
                    f"| {s['random_evictions']:,} | {s['valid_lines']:,} | {yn(chk[0])} | {yn(chk[1])} | {yn(chk[2])} "
                    f"| {yn(chk[3])} | {'PASS' if ok else 'FAIL' + ('' if valid_log else ' (INVALID LOG: ' + '; '.join(why) + ')')} |")
    return rows, ok_all


def vway_table():
    rows = ["| Test | Trace loads | LLC acc | LLC miss | LOAD hits | fills | free | local | global | avg scan | max scan "
            "| ctr0/1/2/3 | sat hits | valid_lines | fills = miss | valid <= 32768 | ptrs consistent | expected kinds | PASS |",
            "|" + "---|" * 19]
    ok_all = True
    for name, (pos, zero) in VWAY_SPEC.items():
        txt, valid_log, why = load_log("vway", name)
        s = stats(txt, "VWAY_STATS")
        acc, thit, miss = llc(txt, "TOTAL")
        _, lhit, _ = llc(txt, "LOAD")
        k = {"free": s["fill_free"], "local": s["fill_local"], "global": s["fill_global"]}
        kinds = all(k[x] > 0 for x in pos) and all(k[x] == 0 for x in zero)
        if name == "reuse":
            kinds = kinds and lhit == REUSE_LOAD_HITS
        if name == "sat":
            ctr_sum = s["ctr1"] + 2 * s["ctr2"] + 3 * s["ctr3"]
            kinds = (kinds and s["ctr3"] == SAT_LINES and s["sat_hits"] > 0 and s["ctr_overflow"] == 0
                     and thit - s["sat_hits"] == ctr_sum)
        chk = [s["fills"] == miss, s["valid_lines"] <= CAP, s["ptr_errors"] == 0 and s["valid_lines"] == s["valid_tags"], kinds]
        ok = all(chk) and valid_log
        ok_all &= ok
        rows.append(f"| {name} | {nloads(name):,} | {acc:,} | {miss:,} | {lhit:,} | {s['fills']:,} | {k['free']:,} | {k['local']:,} "
                    f"| {k['global']:,} | {s['avg_scan']:.3f} | {s['max_scan']} "
                    f"| {s['ctr0']}/{s['ctr1']}/{s['ctr2']}/{s['ctr3']} | {s['sat_hits']:,} | {s['valid_lines']:,} | {yn(chk[0])} | {yn(chk[1])} "
                    f"| {yn(chk[2])} | {yn(chk[3])} | {'PASS' if ok else 'FAIL' + ('' if valid_log else ' (INVALID LOG: ' + '; '.join(why) + ')')} |")
    return rows, ok_all


def random_table():
    rows = ["| Test | Trace loads | LLC acc | LLC miss | LOAD hits | fills | victim calls | valid_lines | fills = miss "
            "| valid <= 32768 | PASS |", "|" + "---|" * 11]
    ok_all = True
    for name in ["case1", "case2", "case3", "case4", "reuse"]:
        txt, valid_log, why = load_log("random", name)
        s = stats(txt, "RANDOM_STATS")
        acc, _, miss = llc(txt, "TOTAL")
        _, lhit, _ = llc(txt, "LOAD")
        chk = [s["fills"] == miss, s["valid_lines"] <= CAP]
        ok = all(chk) and valid_log
        ok_all &= ok
        rows.append(f"| {name} | {nloads(name):,} | {acc:,} | {miss:,} | {lhit:,} | {s['fills']:,} | {s['victim_calls']:,} "
                    f"| {s['valid_lines']:,} | {yn(chk[0])} | {yn(chk[1])} "
                    f"| {'PASS' if ok else 'FAIL' + ('' if valid_log else ' (INVALID LOG: ' + '; '.join(why) + ')')} |")
    return rows, ok_all


def main():
    ok_all = True
    os.makedirs(os.path.join(ROOT, "results/tables"), exist_ok=True)
    for pol, fn in [("rac", rac_table), ("vway", vway_table), ("random", random_table)]:
        rows, ok = fn()
        ok_all &= ok
        out = "\n".join(rows) + "\n"
        open(os.path.join(ROOT, f"results/tables/unit_test_{pol}.md"), "w").write(out)
        print(f"## {pol}\n{out}")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
