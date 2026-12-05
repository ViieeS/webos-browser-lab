#!/bin/sh
# pgo_tv.sh: TV side of recording a PGO profile with the instrumented build installed as com.viiees.cr151p
# (cr151/pgo-gen). busybox sh, run as root over telnet from /media/developer/temp.
#   prep   - profile folder with one child pool: Chromium hands each child one of child_pool-0..3.profraw at random,
#            each a full 160 MB counter image, and four of them written at once fill the flash and slow writing to
#            ~4 MB/s. Hard links make the four names one file (the runtime merges under flock).
#            Also points LLVM_PROFILE_FILE there in the installed run.sh: without it every process writes into the
#            current directory, which run.sh sets to /tmp/<app> (RAM). A reinstall drops the line, so prep again.
#   close  - SIGTERM to the browser and wait until it has written its own profile. SAM's closeByAppId kills the
#            browser ~15 s after the request, before the 160 MB write ends, which leaves a truncated file.
#   ls     - the profile files and free flash.
A=/media/developer/apps/usr/palm/applications/com.viiees.cr151p
P=$A/data/pgo
case "$1" in
prep)
	mkdir -p $P && chmod 1777 $P
	U=$(stat -c %u:%g $A/data/profile)
	[ -f $P/child_pool-0.profraw ] || { : > $P/child_pool-0.profraw; chown $U $P/child_pool-0.profraw; chmod 600 $P/child_pool-0.profraw; }
	for i in 1 2 3; do [ $P/child_pool-$i.profraw -ef $P/child_pool-0.profraw ] || ln -f $P/child_pool-0.profraw $P/child_pool-$i.profraw; done
	grep -q LLVM_PROFILE_FILE $A/bin/run.sh ||
		sed -i '/^export LANG=/a export LLVM_PROFILE_FILE=$D/data/pgo/cr-%m.profraw' $A/bin/run.sh
	grep -n LLVM_PROFILE_FILE $A/bin/run.sh || { echo "pgo_tv.sh: run.sh has no export LANG= line to anchor on"; exit 1; }
	ls -li $P
	;;
close)
	B=
	for p in $(pidof chrome); do
		case "$(readlink /proc/$p/exe)" in */com.viiees.cr151p/browser/chrome) grep -q -- '--type=' /proc/$p/cmdline || B=$p ;; esac
	done
	[ -n "$B" ] || { echo "no cr151p browser running"; exit 1; }
	kill -TERM $B
	i=0
	while [ -d /proc/$B ] && [ $i -lt 240 ]; do sleep 1; i=$((i+1)); done
	[ -d /proc/$B ] && echo "browser $B still alive after ${i}s" || echo "browser $B exited after ${i}s"
	;;
ls)
	ls -li $P
	df -h /media/developer | tail -1
	;;
*) echo "usage: pgo_tv.sh prep|close|ls"; exit 2 ;;
esac
