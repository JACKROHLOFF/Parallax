# configure.sh: inside lab.sh's shell. The steps of nixos/darling/parts.nix, without Swift.
set -euo pipefail; mkdir -p "$B" "$B.shim"
for n in clang clang++; do cat > "$B.shim/$n" <<EOF
#!/bin/bash
for arg; do [[ \$arg =~ ^(--target=)?[a-z0-9_]+-apple-[a-z]+[0-9.]*$ ]] && exec $CLANG_UNWRAPPED/bin/$n "\$@"; done
exec $CLANG/bin/$n "\$@"
EOF
chmod +x "$B.shim/$n"; done
cd "$SRC"
# The ready-made Swift libraries are only pointers here (Git LFS), and the build stops at them: this lab goes without.
for d in src/external/swift/*.dylib; do if [[ $(head -c 7 "$d") == version ]]; then rm -f "$d"; fi; done
(set +u; source "$stdenv/setup"; patchShebangs --build src cmake tools > /dev/null)
sed -i "s#-E env /bin/chmod#-E env $COREUTILS/bin/chmod#" src/external/bootstrap_cmds/CMakeLists.txt
grep -q /nix/store src/external/bootstrap_cmds/migcom.tproj/mig.sh && grep -q "$COREUTILS/bin/rmdir" src/external/bootstrap_cmds/migcom.tproj/mig.sh || sed -i "s#^\#!/bin/bash#\#!$RBASH/bin/bash#; s#/bin/rmdir#$COREUTILS/bin/rmdir#" src/external/bootstrap_cmds/migcom.tproj/mig.sh
sed -i 's#message(FATAL_ERROR "src/external/swift is present#message(STATUS "src/external/swift is present#' cmake/swift_dylib_map.cmake
cmake -G Ninja -S . -B "$B" "-DCMAKE_INSTALL_PREFIX=$OUT" "-DDARLING_ARCHS=$(uname -m | sed s/aarch64/arm64/)" -DCMAKE_BUILD_TYPE=Release "-DCOMPONENTS=$COMPONENTS" -DCOMPILE_PY2_BYTECODE=OFF ${WEBKITLESS:-} \
  "-DCMAKE_C_COMPILER=$B.shim/clang" "-DCMAKE_CXX_COMPILER=$B.shim/clang++"
