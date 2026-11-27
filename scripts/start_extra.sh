#!/usr/bin/env bash
# Start (or resume after a restart) the 56 extra runs in tmux session "extra" (survives closing the terminal).
#   window 0 "runs":     scripts/run_extra.sh  (output appended to results/extra_launcher.log)
#   window 1 "progress": scripts/extra_runs.py --watch -> results/extra_progress.txt every 60 s
# Usage: scripts/start_extra.sh       Watch: tmux attach -t extra      Progress: cat results/extra_progress.txt
set -euo pipefail
cd "$(dirname "$0")/.."
if tmux has-session -t extra 2>/dev/null; then echo "tmux session 'extra' already running"; exit 1; fi
export MAX_SLOTS=${MAX_SLOTS:-7}
tmux new-session -d -s extra -n runs -c "$PWD" "MAX_SLOTS=$MAX_SLOTS scripts/run_extra.sh 2>&1 | tee -a results/extra_launcher.log"
sleep 3
tmux new-window -t extra -n progress -c "$PWD" "MAX_SLOTS=$MAX_SLOTS python3 scripts/extra_runs.py --watch; sleep 86400"
echo "started tmux session 'extra' (MAX_SLOTS=$MAX_SLOTS)"
