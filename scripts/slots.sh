# Source me. wait_slot <max_total>: block until fewer than <max_total> ChampSim
# simulations are running on this machine (manager limit: 3 in total).
# Matches any process name starting with "champsim_" (names are truncated to 15 chars).
wait_slot() {
  local max=${1:-3}
  while [ "$(pgrep -c '^champsim_' || true)" -ge "$max" ]; do sleep 2; done
}
