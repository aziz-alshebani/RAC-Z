#!/usr/bin/env bash
# Phase B prep: list every trace in the DPC-3 speccpu index with its size (HTTP Content-Length).
# Writes docs/dpc3_index.md. Usage: scripts/list_dpc3.sh
set -euo pipefail
cd "$(dirname "$0")/.."
URL=https://dpc3.compas.cs.stonybrook.edu/champsim-traces/speccpu/
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
curl -s --max-time 120 "$URL" -o "$TMP/index.html"
grep -o 'href="\./[^"]*\.champsimtrace\.xz"' "$TMP/index.html" | sed 's/href="\.\///;s/\.champsimtrace\.xz"//' | sort -u > "$TMP/names"
{
  echo "# DPC-3 speccpu trace index"
  echo
  echo "Source: $URL, fetched $(date -u +%Y-%m-%d) by \`scripts/list_dpc3.sh\`. Size = HTTP Content-Length."
  echo
  echo "| Trace | Size (bytes) | Size (MB) |"
  echo "|---|---|---|"
  tot=0; n=0
  while read -r t; do
    s=$(curl -sIL --max-time 30 "$URL$t.champsimtrace.xz" | tr -d '\r' | awk 'tolower($1)=="content-length:"{v=$2} END{print v}')
    printf '| %s | %s | %s |\n' "$t" "$s" "$(( ${s:-0} / 1000000 ))"
    tot=$(( tot + ${s:-0} )); n=$(( n + 1 ))
  done < "$TMP/names"
  echo
  echo "$n traces, $(( tot / 1000000 )) MB in total."
} > docs/dpc3_index.md
tail -1 docs/dpc3_index.md
