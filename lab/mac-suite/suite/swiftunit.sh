#!/usr/bin/env bash
# swiftunit.sh NAME FILE.swift...: tests written for Swift's own test library (@Test, #expect), as one program for each processor (ARCHS), run in the sandbox.
# Needs suite/testing_build.sh once. FLAGS: more compiler flags; TEST_ARGS: for the library, such as "--filter NAME".
set -uo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P); name=$1; shift; S=$L/src/darling-work/src/external/swift B=$L/devbuild; sdk=$L/src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk F=System/Library/Frameworks
root=$(readlink -f "$BUILD/darling")/opt/libexec/darling parts=${MACLAB_PARTS:-$L/devparts}/libexec/darling; ld=$(ls /nix/store/*-lld-2*/bin/ld64.lld | tail -1); out=$L/probes/tests-$name-$$; mkdir -p "$out"; trap 'rm -rf "$out"' EXIT
printf 'import Testing\n@main struct Runner { static func main() async { await Testing.__swiftPMEntryPoint() as Never } }\n' > "$out/Runner.swift"
for a in ${ARCHS:-arm64 x86_64}; do (
  t=$L/probes/testing/$a
  "$L/swift-compiler/usr/bin/swiftc" -c -whole-module-optimization -Onone -parse-as-library -target $a-apple-macosx26.0 -sdk "$sdk" -resource-dir "$B/swift-resource" -I "$t" -I "$S/stdlib-modules" -I "$B/swift-overlay-modules/$a" -module-cache-path "$B/swift-module-cache" \
    -plugin-path "$L/swift-compiler/usr/lib/swift/host/plugins" -Xcc -I"$L/probes/testing/source/_TestingInternals/include" -Xcc -iframework -Xcc "$sdk/$F/CoreServices.framework/Frameworks" -swift-version 5 -module-name "$name" "@$B/src/external/swift/openswiftui-test-flags.rsp" ${FLAGS:-} \
    -o "$out/$a.o" "$out/Runner.swift" "$@" 2> "$out/$a.log" || { echo "NOT BUILT $name $a"; grep -A${CONTEXT:-3} ' error:' "$out/$a.log" | grep -v '^--$' | head -${ERRORS:-60}; exit; }
  "$ld" -w -arch $a -platform_version macos 26.0 26.0 -syslibroot "$parts" -syslibroot "$root" -F "$parts/$F" -F "$root/$F" -L "$parts/usr/lib/swift" -L "$root/usr/lib/swift" -L "$parts/usr/lib" -L "$root/usr/lib" -undefined dynamic_lookup -lSystem -lobjc -lc++ -lswiftCore -lswift_Concurrency -lswiftFoundation -lswiftObservation -lswiftSynchronization \
    -lOpenAttributeGraph "$parts/$F/SwiftUI.framework/Versions/A/SwiftUI" -framework AppKit -framework Foundation -framework CoreFoundation -framework Combine -framework CoreGraphics -framework QuartzCore "$t"/*.o "$out/$a.o" -o "$out/$name-$a"
) & done; wait; rm -f "$out"/*.o "$out"/*.log "$out"/*.swift
export TEST_ARGS=${TEST_ARGS:-} TEST_LIMIT=${TEST_LIMIT:-60} TEST_LINES=${TEST_LINES:-40}
[[ -n $(ls "$out") ]] && LINES_SHOWN=${LINES_SHOWN:-90} MACLAB_PASS="TEST_ARGS TEST_LIMIT TEST_LINES ${MACLAB_PASS:-}" "$L/suite/debug.sh" mactest_run.sh "/probes/$(basename "$out")"
