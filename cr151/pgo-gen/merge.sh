#!/bin/bash
# merge.sh: the profile Chromium TV builds with, from one recording session (pgo_record.py on the pgo-gen build).
# Our .profraw files merge into tv-own-<tag>.profdata, then into tv-mix-<tag>.profdata with Android's arm32 profile.
# Ours gets the weight that makes its total count equal Android's, as the 2026-11-29 mix did with weight 4 (FINDINGS.md,
# "Own TV profile"): a session's count depends on its length (2026-12-04: 3.2e9 against 17.6e9 on 11-29), and a fixed
# weight then lets Android's profile drown ours. The mix takes the .profraw files themselves: the installed
# /work/pgo/tv-mix.profdata is tv-own.profdata x4 + Android in edge counts (100 % overlap) but has more indirect-call
# and memop values (79 and 91 %), so it was not merged from tv-own.profdata.
# Build with the result: CR151_PGO_DATA=/work/pgo/tv-mix-<tag>.profdata.
# usage (from browser/): docker run --rm -v cr151work:/work -v "$PWD/cr151:/cr151:ro" cr151 \
#          bash /cr151/pgo-gen/merge.sh <tag> <.profraw in /work>...
set -euo pipefail
P=/usr/lib/llvm-23/bin/llvm-profdata
ANDROID=/work/pgo/android32.profdata
TAG=$1
shift
[ $# -gt 0 ] || { echo "merge.sh: no .profraw given" >&2; exit 2; }
OWN=/work/pgo/tv-own-$TAG.profdata MIX=/work/pgo/tv-mix-$TAG.profdata
for f in "$OWN" "$MIX"; do [ ! -e "$f" ] || { echo "merge.sh: $f exists" >&2; exit 1; }; done
total() { "$P" show "$1" | awk '/^Total count:/ {print $3}'; }
"$P" merge -o "$OWN" "$@"
OWN_TOTAL=$(total "$OWN") ANDROID_TOTAL=$(total "$ANDROID")
WEIGHT=$(( (ANDROID_TOTAL + OWN_TOTAL / 2) / OWN_TOTAL ))
[ "$WEIGHT" -ge 1 ] || WEIGHT=1
echo "own total $OWN_TOTAL, android total $ANDROID_TOTAL: own weight $WEIGHT"
W=()
for f in "$@"; do W+=(--weighted-input="$WEIGHT","$f"); done
"$P" merge -o "$MIX" "${W[@]}" "$ANDROID"
"$P" show "$MIX" | grep -E 'Total functions|Maximum function count|Total count'
ls -la "$OWN" "$MIX"
