#!/bin/bash
# Upstream issue #43 A/B builds: A = their tree and release args (out/uprel), B = the same + Android PGO (out/uprelpgo).
# Run from browser/. Each step is its own container, as in incontainer.sh's usage.
set -euo pipefail
run() { docker run --rm -e CR151_UPSTREAM=1 "$@"; }
V=(-v cr151work:/work -v cr151vol:/vol -v "$PWD/cr151:/cr151:ro")
date -u +"%FT%TZ patch"
run "${V[@]}" cr151 bash /cr151/incontainer.sh patch
date -u +"%FT%TZ A gen+build"
run -e CR151_OUT=uprel "${V[@]}" cr151 bash /cr151/incontainer.sh gen
run -e CR151_OUT=uprel "${V[@]}" cr151 bash /cr151/incontainer.sh build
date -u +"%FT%TZ B gen+build"
run -e CR151_OUT=uprelpgo -e CR151_ARGS_EXTRA=upstream-pgo.gn "${V[@]}" cr151 bash /cr151/incontainer.sh gen
run -e CR151_OUT=uprelpgo -e CR151_ARGS_EXTRA=upstream-pgo.gn "${V[@]}" cr151 bash /cr151/incontainer.sh build
date -u +"%FT%TZ done"
