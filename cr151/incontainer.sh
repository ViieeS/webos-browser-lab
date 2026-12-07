#!/bin/bash
# Runs one build step inside the cr151 image, with the paths upstream's container scripts expect:
#   /opt/cn = upstream/source + our patches (patches/) + args.gn with args.delta.gn and args.host.gn appended,
#   /work = volume cr151work (tree from fetch.sh, sysroot, builtins, out/), /vol = volume cr151vol (their snapshots).
# usage (from browser/): docker run --rm -v cr151work:/work -v cr151vol:/vol -v "$PWD/cr151:/cr151:ro" cr151 \
#          bash /cr151/incontainer.sh <step> [args]
#        step package also needs -v "$PWD/../.adblock:/adblock:ro" (the uBO Lite release zip and the autoconsent npm package, see package.sh)
# steps, in order: sysroot, sysroot-compat, prep, builtins, patch, gen, build [targets], collect
set -euo pipefail
rm -rf /opt/cn && cp -r /cr151/upstream/source /opt/cn
# CR151_UPSTREAM=1: their tree and their args as released, for measurements they asked for. Only the build-host patch
# 0102 and args.host.gn are added, so the browser itself is theirs. Its patch step leaves the shared tree without our
# patches: run patch without it before the next build of ours, or that build silently lacks them.
if [ -n "${CR151_UPSTREAM:-}" ]; then
	cp /cr151/patches/0102-*.patch /opt/cn/patches/
else
	cp /cr151/patches/*.patch /opt/cn/patches/
fi
# The instrumented PGO build adds its own patches: 0114 writes the profile before upstream's _exit(). patch.sh resets
# their files on the next run without them, so the shared tree goes back for the other builds.
case "${CR151_ARGS_EXTRA:-}" in pgo-gen/*) cp /cr151/pgo-gen/*.patch /opt/cn/patches/ ;; esac
if [ -n "${CR151_UPSTREAM:-}" ]; then cat /cr151/args.host.gn >> /opt/cn/args.gn
else cat /cr151/args.delta.gn /cr151/args.host.gn >> /opt/cn/args.gn; fi
# A variant build next to out/tv: CR151_OUT names its build directory under src/out, CR151_ARGS_EXTRA an args file
# (path inside /cr151) appended last, e.g. pgo-gen/args.gn for the instrumented PGO build.
if [ -n "${CR151_ARGS_EXTRA:-}" ]; then cat "/cr151/$CR151_ARGS_EXTRA" >> /opt/cn/args.gn; fi
# CR151_PGO_DATA: another profile in place of pgo_data_path (GN rejects a second assignment in args.gn).
if [ -n "${CR151_PGO_DATA:-}" ]; then sed -i "s|^pgo_data_path = .*|pgo_data_path = \"$CR151_PGO_DATA\"|" /opt/cn/args.gn; fi
if [ -n "${CR151_OUT:-}" ]; then sed -i "s|^OUT=\$SRC/out/tv |OUT=\$SRC/out/$CR151_OUT |" /opt/cn/container/lib.sh; fi
# arm64 build host: the compat sysroot step runs wayland-scanner 1.18 from an amd64 .deb; take the arm64 one.
sed -i 's|http://archive.ubuntu.com/ubuntu/pool/main/w/wayland/libwayland-bin_1.18.0-1ubuntu0.1_amd64.deb|http://ports.ubuntu.com/ubuntu-ports/pool/main/w/wayland/libwayland-bin_1.18.0-1ubuntu0.1_arm64.deb|' \
	/opt/cn/container/build-sysroot-compat.sh
# The tree lives in volume cr151work (fetch.sh), not in a Modal "src" snapshot.
sed -i 's|^need_src() {.*|need_src() { [ -d "$SRC/.." ] \&\& [ -f "$SRC/DEPS" ] \|\| die "no tree at $SRC: run fetch.sh first"; }|' \
	/opt/cn/container/lib.sh
# Builtins must match OUR compiler (clang 23 from apt.llvm.org, release/23.x), not Chromium's pinned llvmorg-23-init.
sed -i 's|^FULL=\$(curl.*|FULL=release/23.x|' /opt/cn/container/build-builtins.sh

# clang 23 at Chromium's default clang_base_path. Rust comes through args.host.gn (rust_sysroot_absolute).
if [ -d /work/c151/src ]; then
	mkdir -p /work/c151/src/third_party/llvm-build
	ln -sfn /usr/lib/llvm-23 "/work/c151/src/third_party/llvm-build/Release+Asserts"
	# some std rules name //third_party/rust-toolchain/bin/rustc directly, even with rust_sysroot_absolute
	ln -sfn /opt/rust-sysroot /work/c151/src/third_party/rust-toolchain
fi

case "$1" in
	sysroot) exec bash /opt/cn/container/build-sysroot.sh ;;
	sysroot-compat) exec bash /opt/cn/container/build-sysroot-compat.sh ;;
	builtins) exec bash /opt/cn/container/build-builtins.sh ;;
	prep) exec bash /cr151/prep.sh ;;
	patch) exec bash /cr151/patch.sh ;;
	gen) exec bash /cr151/build.sh gen ;;
	build) shift; exec bash /cr151/build.sh build "$@" ;;
	package) exec bash /cr151/package.sh ;;
	*) exec bash "$1" ;;
esac
