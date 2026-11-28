#!/bin/sh
# Times the handwriting stage of the example in four situations, and the layout passes.
# Needs a private style and the Ductus environment:
#   MSF_STYLE=/path/to/style DUCTUS_SRC=/path/to/ductus/src MSF_PYTHON=/path/to/ductus/python ./scripts/bench.sh
set -e
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
CFG=${CONFIG:-examples/pss-bca-s114/config.yaml}
W=${BENCH_DIR:-/tmp/msf-bench}
rm -rf "$W"; mkdir -p "$W"
b() { # label, out, cache, extra args
  s=$(date +%s)
  $PY assemble/build.py "$CFG" --rerender --no-pdf --out "$W/$2" --cache "$W/$3" ${4:-} >"$W/$2.log" 2>&1 || { cat "$W/$2.log"; exit 1; }
  e=$(date +%s)
  printf '%-36s %5d s   %s\n' "$1" "$((e - s))" "$(grep '^composed' "$W/$2.log" | sed 's/.*\[//; s/\]//')"
}
b "cold cache, 1 worker (the old way)" a cacheA "--workers 1"
b "cold cache, parallel"               b cacheB ""
b "warm cache, pages composed again"   c cacheB ""
b "warm cache, same output folder"     c cacheB ""
