set +u; . "$stdenv/setup"; set -euo pipefail
export NIX_ENFORCE_PURITY=0
cd "$SRC"; mkdir -p "$B.tools/swift" "$B.tools/shim"
tar -xJf "$macho" -C "$B.tools/swift" --wildcards --strip-components=8 '*/libexec/darling/usr/lib/swift/libswift*.dylib'
for d in src/external/swift/*.dylib; do cp "$B.tools/swift/${d##*/}" "$d"; done
# parts.nix's own steps from after the patches, with the shim folder moved
eval "$(sed -n '/^ *patchShebangs --build/,$p' <<< "$postPatch" | sed 's#--replace-fail#--replace-quiet#g' | grep -v 'cmakeFlagsArray\|mkdir \.\./shim' | sed "s#\.\./shim#$B.tools/shim#g")"
cmake -G Ninja -S . -B "$B" $cmakeFlags "-DSWIFT_TOOLCHAIN=$L/swift-compiler" -DDARLING_BUILD_OPENSWIFTUI=ON -DDARLING_SWIFT_JOBS=3 "-DCMAKE_C_COMPILER=$B.tools/shim/clang" "-DCMAKE_CXX_COMPILER=$B.tools/shim/clang++" \
  ${DEV_ARCHS:+"-DDARLING_ARCHS=$DEV_ARCHS"}  # for example "arm64;x86_64" on an Intel computer: both can be built there, only Intel run
