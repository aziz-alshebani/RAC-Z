#!/usr/bin/env bash
# One-time setup on the user's machine (Ubuntu / Debian / WSL2).
# Clones ChampSim at the pinned commit, links our modules, builds LRU, RAC, Random and V-Way binaries.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
CHAMPSIM_COMMIT=2bba2bd44e32fdeeb030ceded02a97ce9273ff91   # release tag 2023-08 (AS7)

PKGS="build-essential git python3 xz-utils wget libfmt-dev libcli11-dev libbz2-dev liblzma-dev zlib1g-dev nlohmann-json3-dev"
MISSING=$(for p in $PKGS; do dpkg -s "$p" >/dev/null 2>&1 || echo "$p"; done)
if [ -n "$MISSING" ]; then
  # sudo needs a password, which Claude Code cannot type. The user installs these once.
  echo "Missing packages: $MISSING"
  echo "Ask the user to run:  sudo apt-get update && sudo apt-get install -y $PKGS"
  exit 1
fi

if [ ! -d champsim ]; then
  git clone https://github.com/ChampSim/ChampSim.git champsim
fi
cd champsim
git checkout -q "$CHAMPSIM_COMMIT"
ln -sfn ../../src/rac replacement/rac
ln -sfn ../../src/random_repl replacement/random_repl
ln -sfn ../../src/vway replacement/vway
ln -sfn ../../src/rac_ghost replacement/rac_ghost   # diagnostic only, NOT our RAC (ISSUE-1)
ln -sfn ../../src/rac_rg replacement/rac_rg   # Phase B P1: RAC-RG

for n in lru rac random vway rac_ghost rac_rg; do
  ./config.sh "$ROOT/configs/$n.json"
  make -j"$(nproc)"
done
ls -la bin/
echo "Setup done. ChampSim commit: $(git rev-parse HEAD)"
