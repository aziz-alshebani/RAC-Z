#!/usr/bin/env bash
# Download one DPC-3 trace (single resumable stream), check the size against
# Content-Length, and verify it with `xz -t`. Safe to re-run: resumes a partial file.
# (Parallel byte-range download was tried on 2026-11-13; it was slower: the
#  server is limited per client, ~15-35 KB/s.)
# Usage: scripts/fetch_trace.sh <trace-name>     e.g. 444.namd-120B
set -euo pipefail
cd "$(dirname "$0")/.."
NAME=$1
F=$NAME.champsimtrace.xz
URL=https://dpc3.compas.cs.stonybrook.edu/champsim-traces/speccpu/$F
OUT=traces/$F

SIZE=$(curl -sIL "$URL" | tr -d '\r' | awk 'tolower($1)=="content-length:"{v=$2} END{print v}')
[ -n "$SIZE" ] || { echo "no Content-Length for $URL"; exit 1; }

START=$(date +%s)
for try in $(seq 1 100); do
  [ -f "$OUT.part" ] && [ "$(stat -c%s "$OUT.part")" -eq "$SIZE" ] && break
  wget -q -c --timeout=60 --tries=3 "$URL" -O "$OUT.part" || sleep 10
done
GOT=$(stat -c%s "$OUT.part")
[ "$GOT" -eq "$SIZE" ] || { echo "size mismatch $GOT != $SIZE"; exit 1; }
xz -t "$OUT.part"
mv "$OUT.part" "$OUT"
echo "$F OK size=$SIZE download_s=$(( $(date +%s) - START ))"
