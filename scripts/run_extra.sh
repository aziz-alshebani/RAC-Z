#!/usr/bin/env bash
# Extra Config C runs, LOCAL (56): RAC-Z seeds 2,3 + DRRIP, SHiP seed 1 on 14 traces (scripts/extra_runs.py).
# Same binaries / run_policy.sh / log names as all other runs. Valid logs are skipped, so re-running resumes.
# Usage: scripts/run_extra.sh [--list]      (normally started via scripts/start_extra.sh inside tmux)
set -uo pipefail
cd "$(dirname "$0")/.."
mapfile -t q < <(python3 scripts/extra_runs.py --specs)
if [ "${1:-}" = --list ]; then printf '%s\n' "${q[@]}"; echo "TOTAL ${#q[@]}"; exit 0; fi
export MAX_SLOTS=${MAX_SLOTS:-7}
echo "$(date '+%F %T') start: ${#q[@]} runs, MAX_SLOTS=$MAX_SLOTS"
scripts/run_queue.sh "${q[@]}"
echo "$(date '+%F %T') launcher finished"
python3 scripts/extra_runs.py --progress
