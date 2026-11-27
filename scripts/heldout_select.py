"""P5b held-out trace selection, applying the rule fixed in docs/TASKS.md (P5b) before downloading.

Input: results/raw/dpc3_speccpu_sizes_2026-11-19.txt ("<file> <Content-Length>", one line per trace in the DPC-3
SPEC CPU directory, from HTTP HEAD requests on 2026-11-19).
Family = trace name without the leading "<number>." and without a "_s"/"_r" suffix (e.g. 605.mcf_s -> mcf).
Rule: exclude families already used; omnetpp and gcc -> smallest file of each; the remaining families ranked by the
size of their smallest file (smallest first); the first 2 are selected, the following ones are the replacement order.
Usage: python3 scripts/heldout_select.py
"""
import re
from pathlib import Path

USED = {"namd", "gobmk", "astar", "mcf", "xalancbmk", "libquantum", "GemsFDTD", "milc", "sphinx3", "soplex", "lbm"}
SRC = Path("results/raw/dpc3_speccpu_sizes_2026-11-19.txt")


def family(name):
    return re.sub(r"_[sr]$", "", re.match(r"^\d+\.([^-]+)-", name).group(1))


def main():
    best = {}
    for line in SRC.read_text().splitlines():
        f, size = line.split()
        name = f.replace(".champsimtrace.xz", "")
        fam = family(name)
        if fam in USED:
            continue
        if fam not in best or int(size) < best[fam][1]:
            best[fam] = (name, int(size))
    print("Fixed families:")
    for fam in ["omnetpp", "gcc"]:
        print(f"  {fam}: {best[fam][0]} ({best[fam][1]:,} bytes)")
    rest = sorted(((v[1], fam, v[0]) for fam, v in best.items() if fam not in ("omnetpp", "gcc")))
    print("Other families by smallest file (first 2 selected, then replacement order):")
    for i, (size, fam, name) in enumerate(rest):
        print(f"  {i + 1:2d}. {fam}: {name} ({size:,} bytes){'  <- selected' if i < 2 else ''}")


if __name__ == "__main__":
    main()
