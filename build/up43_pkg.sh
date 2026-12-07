#!/bin/bash
# Packages out/uprel (A) and out/uprelpgo (B) as the test app com.viiees.cr151p into build/up43/{A,B}.ipk, plus the
# stripped chrome size. Same package.sh for both, so the IPKs differ only in the binaries.
set -euo pipefail
mkdir -p build/up43
V=(-v cr151work:/work -v cr151vol:/vol -v "$PWD/cr151:/cr151:ro" -v "$PWD/../.adblock:/adblock:ro")
pkg() {
	docker run --rm -e CR151_UPSTREAM=1 -e CR151_OUT="$1" -e CR151_APP_ID=com.viiees.cr151p -e CR151_APP_TITLE="Chromium test" \
		"${V[@]}" cr151 bash /cr151/incontainer.sh package
	docker run --rm -v cr151work:/work -v "$PWD/build/up43:/out" cr151 bash -c \
		"cp /work/dist/com.viiees.cr151p_*_arm.ipk /out/$2.ipk && stat -c '%s chrome stripped' /work/dist/browser/chrome > /out/$2.size && md5sum /work/dist/browser/chrome >> /out/$2.size && rm /work/dist/com.viiees.cr151p_*_arm.ipk"
}
pkg uprel A
pkg uprelpgo B
ls -l build/up43
