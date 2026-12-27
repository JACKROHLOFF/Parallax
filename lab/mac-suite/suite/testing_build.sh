#!/usr/bin/env bash
# testing_build.sh [ARCH...]: Swift's own test library (swift-testing, Apache 2.0, the version of our compiler, in upstream-watch/swift-testing) for Darling:
# probes/testing/ARCH/ gets its modules and Testing.o, which suite/swiftunit.sh links into the test programs.
set -euo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P); T=$L/upstream-watch/swift-testing; S=$L/src/darling-work/src/external/swift B=$L/devbuild; sdk=$L/src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
usr=$L/swift-compiler/usr
# Darling's SDK has no Clang module for <mach-o/...>, through which macOS hands on getsectiondata.
rm -rf "$L/probes/testing/source"; mkdir -p "$L/probes/testing"; cp -r "$T/Sources" "$L/probes/testing/source"; sed -n 's/.*AvailabilityMacro=\([^"]*\)".*/\1/p' "$T/Package.swift" | sort -u > "$L/probes/testing/source/availability"; T=$L/probes/testing/source
sed -i 's|^#include <mach-o/dyld.h>|&\n#include <mach-o/getsect.h>|' "$T/_TestingInternals/include/Includes.h"
printf 'internal import _TestingInternals\n// <time.h> gives these as macros that Swift does not take over here.\nlet CLOCK_UPTIME_RAW = clockid_t(rawValue: 8)\n' > "$T/Testing/Darling.swift"
settings=(-swift-version 6 -package-name org.swift.swift-testing -enable-library-evolution -DSWT_TARGET_OS_APPLE -DSWT_NO_IMAGE_ATTACHMENTS -DSWT_BUILDING_WITH_CMAKE -DSWT_NO_LIBRARY_MACRO_PLUGINS)
for f in ExistentialAny InternalImportsByDefault MemberImportVisibility InferIsolatedConformances; do settings+=(-enable-upcoming-feature $f); done
for f in AccessLevelOnImport Lifetimes; do settings+=(-enable-experimental-feature $f); done
while IFS= read -r macro; do settings+=(-Xfrontend -define-availability -Xfrontend "$macro"); done < "$T/availability"
for a in "${@:-arm64 x86_64}"; do for a in $a; do (
  out=$L/probes/testing/$a; rm -rf "$out"; mkdir -p "$out"
  for f in "$T"/_TestingInternals/*.cpp; do
    "$usr/bin/clang" -isysroot "$sdk" -target $a-apple-macosx26.0 -O2 -w -fno-exceptions -std=c++20 -nostdinc++ -isystem "$L/src/darling-work/src/external/libcxx/include" -I "$T/_TestingInternals/include" '-DSWT_TESTING_LIBRARY_VERSION="6.3.3"' -c "$f" -o "$out/$(basename "$f" .cpp).o"
  done
  module() {  # NAME ABI-NAME FILE...
    local name=$1 abi=$2; shift 2
    "$usr/bin/swiftc" -c -whole-module-optimization -O -parse-as-library -target $a-apple-macosx26.0 -sdk "$sdk" -resource-dir "$B/swift-resource" -I "$S/stdlib-modules" -I "$B/swift-overlay-modules/$a" -I "$out" -module-cache-path "$B/swift-module-cache" \
      -Xcc -iframework -Xcc "$sdk/System/Library/Frameworks/CoreServices.framework/Frameworks" -Xcc -I"$T/_TestingInternals/include" "${settings[@]}" -module-name "$name" -module-abi-name "$abi" -plugin-path "$usr/lib/swift/host/plugins" \
      -emit-module -emit-module-path "$out/$name.swiftmodule" -o "$out/$name.o" "$@" 2> "$out/$name.log" || { grep -A5 'error:' "$out/$name.log" | head -60; exit 1; }
  }
  module _TestDiscovery _TestDiscovery $(find "$T/_TestDiscovery" -name '*.swift')
  module _TestingInterop _TestingInterop $(find "$T/_TestingInterop" -name '*.swift')
  module Testing Testing $(find "$T/Testing" -name '*.swift')
  echo "Testing for $a: $(ls "$out"/*.o | wc -l) objects"
) & done; done; wait
