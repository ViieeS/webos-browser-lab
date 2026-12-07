#!/bin/bash
# One A/B round for upstream issue #43: reinstall com.viiees.cr151p from build/up43/<A|B>.ipk, record the installed
# size, then trim_run (2 x Speedometer + local Wikipedia, RSS) on it. Appends to build/up43/runs.txt. Run from browser/.
set -euo pipefail
T=$1
PY=${PY:-python3}
TV=${TV_HOST:?set TV_HOST}
TEL="$PY bench/tvtelnet.py $TV"
OUT=build/up43/runs.txt
echo "## $T $(date -u +%FT%TZ) $(tail -1 build/up43/$T.size)" >> $OUT
$PY host/tvstream.py $TV build/up43/$T.ipk /media/developer/temp/up43.ipk
$TEL 'luna-send -w 170000 -i luna://com.webos.appInstallService/dev/install "{\"id\":\"com.ares.defaultName\",\"ipkUrl\":\"/media/developer/temp/up43.ipk\",\"subscribe\":true}" | grep -o "\"statusValue\":[0-9]*\|installed\|FAILED[^,]*" | tail -3'
$TEL 'rm -f /media/developer/temp/up43.ipk; du -sk /media/developer/apps/usr/palm/applications/com.viiees.cr151p; md5sum /media/developer/apps/usr/palm/applications/com.viiees.cr151p/browser/chrome' | tee -a $OUT
TV_HOST=$TV TRIM_APP=cr151p TRIM_VARIANTS=base $PY bench/trim_run.py 2 speedometer load-wiki 2>&1 | tee -a $OUT
