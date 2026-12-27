#!/bin/bash
# configure.sh: run by "build.sh configure" with the package's compilers. What parts.nix does before its build, in the checkout.
set +u
. "$stdenv/setup"
set -euo pipefail
export NIX_ENFORCE_PURITY=0 # what is built here is outside the Nix store, which NixOS's linker otherwise refuses
cd "$DARLING_SRC"
# The compiler that knows Mac and Linux code apart, and the files Darling's Git has only pointers to.
mkdir -p "$DARLING_BUILD.tools/swift"
tar -xJf "$macho" -C "$DARLING_BUILD.tools/swift" --wildcards --strip-components=8 '*/libexec/darling/usr/lib/swift/libswift*.dylib'
for dylib in src/external/swift/*.dylib; do cp "$DARLING_BUILD.tools/swift/${dylib##*/}" "$dylib"; done
patchShebangs --build src cmake tools > /dev/null
python3 "$DEV/patches.py" settle
eval "$(sed -n '/^ *# NixOS builds have no/,/^ *cmakeFlagsArray/p' <<< "$postPatch" | grep -v cmakeFlagsArray |
  sed "s#\.\./shim#$DARLING_BUILD.tools/shim#g; s#mkdir #mkdir -p #; s#--replace-fail#--replace-quiet#g")"
cmake -G Ninja -S . -B "$DARLING_BUILD" $cmakeFlags \
  "-DCMAKE_C_COMPILER=$DARLING_BUILD.tools/shim/clang" "-DCMAKE_CXX_COMPILER=$DARLING_BUILD.tools/shim/clang++"
echo "Ready: build.sh put TARGET..."
