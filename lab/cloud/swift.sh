#!/bin/bash
# swift.sh [STEP...]: Swift for the lab without swift.org and without Git LFS. The compiler comes from Docker Hub (the official image swift:6.3.3-bookworm holds swift.org's own build), and the
# libraries of the runtime, which Darling's source has only as LFS pointers, are built from Swift's source for macOS on x86_64, against Darling's SDK and system libraries.
#   compiler  LAB/swift-compiler, 1.1 GB to fetch
#   source    LAB/src/swift-src and what it needs beside it
#   root      LAB/swift-root: the libraries that LAB/devbuild has built, under the names that programs know them by (after "from-source.sh build")
#   core      libswiftCore, libswift_Concurrency, libswiftSwiftOnoneSupport: LAB/swiftbuild, 5 minutes
#   more      the other libraries: cloud/swift/more.sh, 4 minutes
#   put       LAB/swift-libs into src/darling-work/src/external/swift, and LAB/devbuild configured with the compiler: "dev.sh" then builds the overlays, Foundation, Combine and SwiftUI
# Not there: the x86_64 overlays of Swift 5.2.2 (old programs that carry no overlays of their own) and libswiftRuntime (backtraces).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); export LAB=${LAB:-/srv/lab}; L=$LAB version=6.3.3
layer=c1b4577a1c815d1ebfb360e74b001a98c1f128c86d8468fa7143a75045943837  # the image's one big layer, linux/amd64
swift=064859e41d68596f486c5d724401cb370f260409 strings=efe8986824694c53fd5e94a4c634f20b3682baeb  # the tags swift-6.3.3-RELEASE
at() { [[ -e $3/README.md ]] || { mkdir -p "$3"; git -C "$3" init -q; git -C "$3" fetch -q --depth 1 "https://github.com/$1.git" "$2"; git -C "$3" checkout -q FETCH_HEAD; }; }

step_compiler() {
  [[ ! -x $L/swift-compiler/usr/bin/swiftc ]] || return 0
  # shellcheck disable=SC1091
  source "$L/cloud-env.sh"; mkdir -p "$L/scratch/swift"; cd "$L/scratch/swift"
  local token; token=$(curl -fsS 'https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/swift:pull' | python3 -c 'import json, sys; print(json.load(sys.stdin)["token"])')
  curl -fsSL --retry 5 -H "Authorization: Bearer $token" -o layer.tar.gz "https://registry-1.docker.io/v2/library/swift/blobs/sha256:$layer"
  echo "$layer  layer.tar.gz" | sha256sum -c
  nix build --impure --out-link "$L/swift-compiler" --expr "((import $MACLAB_NIXPKGS { }).callPackage $R/nixos/darling/swift-toolchain.nix { }).overrideAttrs (_: { src = $PWD/layer.tar.gz; sourceRoot = \".\"; })"
  rm layer.tar.gz; "$L/swift-compiler/usr/bin/swiftc" --version 2>&1 | head -1
}
step_source() {
  at swiftlang/swift "$swift" "$L/src/swift-src"; at swiftlang/swift-experimental-string-processing "$strings" "$L/src/swift-experimental-string-processing"
  # Swift's build files are not ready for CMake 4 (they say so): an older one, only for them
  [[ -x $L/tools-cmake3/bin/cmake ]] || { python3 -m venv "$L/tools-cmake3"; "$L/tools-cmake3/bin/pip" install -q cmake==3.31.6; }
  "$L/tools-cmake3/bin/cmake" -P "$L/src/swift-src/Runtimes/Resync.cmake" > /dev/null
  [[ -e $L/swift-tools/os_version_check.c ]] || { mkdir -p "$L/swift-tools"; curl -fsSL -o "$L/swift-tools/os_version_check.c" https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-21.1.8/compiler-rt/lib/builtins/os_version_check.c; }
}
step_root() { rm -rf "$L/swift-root"; python3 -I "$here/swift/root.py" "$L/devbuild" "$L/swift-root"; }
step_core() {
  "$L/build-shell.sh" bash "$here/swift/core.sh"; "$L/build-shell.sh" ninja -C "$L/swiftbuild" -k0
  mkdir -p "$L/swift-libs"; find "$L/swiftbuild" -name 'libswift*.dylib' -not -path '*.dSYM/*' -exec cp -v {} "$L/swift-libs/" \;
}
step_more() { "$L/build-shell.sh" bash "$here/swift/more.sh"; }
step_put() {
  # A library built here is named after the folder it was built in, and hands that name on to everything linked with it: it is /usr/lib/swift for all
  local f old names nix=/nix/store
  for f in "$L"/swift-libs/*.dylib; do names=(-id "/usr/lib/swift/$(basename "$f")")
    for old in $("$(ls -d $nix/*-llvm-21*/bin/llvm-otool | head -1)" -L "$f" | grep -o "$L/[^ ]*\.dylib"); do names+=(-change "$old" "/usr/lib/swift/$(basename "$old")"); done
    "$(ls -d $nix/*-llvm-21*/bin/llvm-install-name-tool | head -1)" "${names[@]}" "$f"; done
  cp "$L"/swift-libs/*.dylib "$L/src/darling-work/src/external/swift/"; ln -sf libswiftCore.dylib "$L/src/darling-work/src/external/swift/libswiftCompatibilitySpan.dylib"
  "$L/build-shell.sh" cmake "-DSWIFT_TOOLCHAIN=$L/swift-compiler" -DDARLING_BUILD_OPENSWIFTUI=ON -DDARLING_SWIFT_JOBS=3 "$L/devbuild" > "$L/scratch/swift-configure.log" 2>&1 || { grep -A6 'CMake Error' "$L/scratch/swift-configure.log"; exit 1; }
}
(($#)) || set -- compiler source root core more put
for s; do echo "$(date -u +%T) $s"; "step_$s"; done
