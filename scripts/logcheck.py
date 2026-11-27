"""Rule 8 (CLAUDE.md): validity check for every ChampSim log.

A run is INVALID if:
  * the trace looped ("Reached end of trace" appears), or
  * the log has an exit code footer "# exit_code N" with N != 0, or
  * the simulation did not finish ("Simulation complete" missing).
Parse/summary scripts must call check_log() and exclude + report invalid runs.

CLI: python3 scripts/logcheck.py <log>...   (prints one line per log; exit 1 if any invalid)
"""
import re
import sys


def check_log(path):
    """Return (valid: bool, reasons: list[str])."""
    txt = open(path, errors="replace").read()
    reasons = []
    if "Reached end of trace" in txt:
        reasons.append("trace looped (Reached end of trace)")
    m = re.search(r"^# exit_code (\d+)", txt, re.M)
    if m and m.group(1) != "0":
        reasons.append(f"exit code {m.group(1)}")
    if "Simulation complete" not in txt:
        reasons.append("simulation did not complete")
    return (not reasons, reasons)


def main():
    bad = 0
    for p in sys.argv[1:]:
        ok, why = check_log(p)
        bad += not ok
        print(f"{'VALID  ' if ok else 'INVALID'} {p}" + ("" if ok else "  -> " + "; ".join(why)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
