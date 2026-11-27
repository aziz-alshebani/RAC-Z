#!/usr/bin/env bash
# Build ChampSim at the pinned commit 2bba2bd with this repository's replacement modules (src/*).
# ChampSim's own sources are NOT modified: every module in src/ is linked into champsim/replacement/<name>.
# Asserts stay ON (no -DNDEBUG), as in all published runs.
# Usage: scripts/build_champsim.sh [config ...]     (default: every configs/*.json)
# Needs: build-essential git python3 xz-utils libfmt-dev libcli11-dev libbz2-dev liblzma-dev zlib1g-dev nlohmann-json3-dev
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
CHAMPSIM_COMMIT=2bba2bd44e32fdeeb030ceded02a97ce9273ff91
[ -d champsim/.git ] || git clone https://github.com/ChampSim/ChampSim.git champsim
git -C champsim checkout -q "$CHAMPSIM_COMMIT"
for m in src/*/; do
  m=$(basename "$m")
  ln -sfn "../../src/$m" "champsim/replacement/$m"
done
cd champsim
if [ $# -eq 0 ]; then set -- "$ROOT"/configs/*.json; fi
for c in "$@"; do
  ./config.sh "$(realpath "$c")"
  if grep -q NDEBUG _configuration.mk; then echo "NDEBUG found: asserts would be off"; exit 1; fi
  make -j"$(nproc)"
done
ls -la bin/
echo "ChampSim commit: $(git rev-parse HEAD)"
