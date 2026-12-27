# from-source-configure.sh: in build-shell.sh, called by devbuild.sh configure: the steps of nixos/darling/parts.nix for a machine without the nightly, so without Swift's ready-made libraries. SRC and B are set.
set -euo pipefail; mkdir -p "$B.tools/shim"
for n in clang clang++; do cat > "$B.tools/shim/$n" <<END
#!$RBASH/bin/bash
for arg; do [[ \$arg =~ ^(--target=)?[a-z0-9_]+-apple-[a-z]+[0-9.]*$ ]] && exec $CLANG_UNWRAPPED/bin/$n "\$@"; done
exec $CLANG/bin/$n "\$@"
END
chmod +x "$B.tools/shim/$n"; done
cd "$SRC"
# Git LFS only left pointers of the ready-made Swift libraries: the build stops at them
for d in src/external/swift/*.dylib; do if [[ -f $d && $(head -c 7 "$d") == version ]]; then rm -f "$d"; fi; done
# ICU's data is an LFS pointer too: the same data out of the Linux library of the same version (one symbol of it, whole)
packed=src/external/icu/darling/data/icudt78l.dat.xz
if [[ $(head -c 7 "$packed") == version ]]; then
  lib=$(readlink -f "$ICU/lib/libicudata.so.78"); read -r at size < <(readelf -sW --dyn-syms "$lib" | awk '$8 == "icudt78_dat" { print $2, $3; exit }')
  python3 -c 'import sys; lib, at, size = sys.argv[1:]; sys.stdout.buffer.write(open(lib, "rb").read()[int(at, 16):][:int(size, 0)])' "$lib" "$at" "$size" | xz -1 > "$packed.new"; mv "$packed.new" "$packed"
fi
sed -i 's#message(FATAL_ERROR "src/external/swift is present#message(STATUS "src/external/swift is present#' cmake/swift_dylib_map.cmake
(set +u; source "$stdenv/setup"; patchShebangs --build src cmake tools > /dev/null)
mig=src/external/bootstrap_cmds; sed -i "s#-E env /bin/chmod#-E env $COREUTILS/bin/chmod#" $mig/CMakeLists.txt
sed -i "1s#^\#!/bin/bash#\#!$RBASH/bin/bash#; s#^\([^/]*\)/bin/rmdir#\1$COREUTILS/bin/rmdir#" $mig/migcom.tproj/mig.sh
cmake -G Ninja -S . -B "$B" "-DCMAKE_INSTALL_PREFIX=$LAB/builds/source-darling/opt" "-DDARLING_ARCHS=${DEV_ARCHS:-$(uname -m | sed s/aarch64/arm64/)}" -DCMAKE_BUILD_TYPE=Release "-DCOMPONENTS=${COMPONENTS:-stock}" \
  -DCOMPILE_PY2_BYTECODE=OFF -DDARLING_NO_CCACHE=ON "-DCMAKE_C_COMPILER=$B.tools/shim/clang" "-DCMAKE_CXX_COMPILER=$B.tools/shim/clang++"
