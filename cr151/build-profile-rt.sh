#!/bin/bash
# build-profile-rt.sh: compiler-rt's profile runtime (libclang_rt.profile.a) for ARMv7 softfp, for the instrumented
# PGO build (chrome_pgo_phase = 1 links it through -fprofile-generate). Same LLVM checkout and flags as upstream's
# build-builtins.sh, which builds only the builtins. Output: $W/builtins/libclang_rt.profile.a, which build.sh puts
# next to the builtins archive.
# usage (inside incontainer.sh): incontainer.sh /cr151/build-profile-rt.sh
. /opt/cn/container/lib.sh
need_sysroot
L=$W/llvm-project
[ -d "$L/compiler-rt/lib/profile" ] || die "no $L/compiler-rt (run the builtins step first)"
FL="-march=armv7-a -mfloat-abi=softfp -mfpu=neon -O2"
B=$W/profile-rt-build
rm -rf "$B"
cmake -G Ninja -S "$L/compiler-rt" -B "$B" \
	-DCMAKE_BUILD_TYPE=Release -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=arm \
	-DCMAKE_C_COMPILER="$LLVM/clang" -DCMAKE_CXX_COMPILER="$LLVM/clang++" -DCMAKE_ASM_COMPILER="$LLVM/clang" \
	-DCMAKE_AR="$LLVM/llvm-ar" -DCMAKE_RANLIB="$LLVM/llvm-ranlib" -DCMAKE_NM="$LLVM/llvm-nm" \
	-DCMAKE_C_COMPILER_TARGET=arm-linux-gnueabihf -DCMAKE_CXX_COMPILER_TARGET=arm-linux-gnueabihf \
	-DCMAKE_ASM_COMPILER_TARGET=arm-linux-gnueabihf \
	-DCMAKE_C_FLAGS="$FL" -DCMAKE_CXX_FLAGS="$FL" -DCMAKE_ASM_FLAGS="$FL" -DCMAKE_SYSROOT="$SYSROOT" \
	-DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY -DCOMPILER_RT_DEFAULT_TARGET_ONLY=ON \
	-DLLVM_ENABLE_PER_TARGET_RUNTIME_DIR=OFF -DCOMPILER_RT_BUILD_PROFILE=ON \
	-DCOMPILER_RT_BUILD_BUILTINS=OFF -DCOMPILER_RT_BUILD_SANITIZERS=OFF -DCOMPILER_RT_BUILD_XRAY=OFF \
	-DCOMPILER_RT_BUILD_LIBFUZZER=OFF -DCOMPILER_RT_BUILD_MEMPROF=OFF -DCOMPILER_RT_BUILD_ORC=OFF \
	-DCOMPILER_RT_BUILD_CTX_PROFILE=OFF -DCOMPILER_RT_BUILD_GWP_ASAN=OFF -DCOMPILER_RT_INCLUDE_TESTS=OFF \
	-DCOMPILER_RT_BUILD_STANDALONE_LIBATOMIC=OFF > "$W/profile-rt-cmake.txt" 2>&1 ||
	{ grep -A40 'CMake Error' "$W/profile-rt-cmake.txt" | head -60; die "cmake failed"; }
ninja -C "$B" clang_rt.profile-armhf > "$W/profile-rt-ninja.txt" 2>&1 ||
	ninja -C "$B" > "$W/profile-rt-ninja.txt" 2>&1 ||
	{ grep -B3 -A6 "error:" "$W/profile-rt-ninja.txt" | head -60; die "profile runtime compile failed"; }
A=$(find "$B" -name 'libclang_rt.profile*.a' | head -1)
[ -f "$A" ] || die "profile archive not built"
if "$LLVM/llvm-readelf" -A "$A" | grep -q 'Tag_ABI_VFP_args: VFP registers'; then die "profile runtime is hard-float"; fi
cp "$A" "$W/builtins/libclang_rt.profile.a"
log "profile runtime: $(basename "$A"), $(stat -c %s "$A") bytes"
