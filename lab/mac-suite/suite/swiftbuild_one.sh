#!/usr/bin/env bash
# swiftbuild_one.sh ARCH OUT FILE.swift...: a macOS program from Swift files, against the modules and the SwiftUI of devbuild/. FRAMEWORKS="WebKit ...": more to link with.
# A line "// FRAMEWORKS: WebKit" in the first file does the same.
# SWIFT_FLAGS=-O: optimized, as nearly every real application is (tests are not unless asked).
# TARGET=13.0, or a line "// TARGET: 13.0": built as an app that also runs on that macOS (it calls the older of two functions).
set -euo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P); a=$1 out=$2; shift 2; S=$L/src/darling-work/src/external/swift B=$L/devbuild; sdk=$L/src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
root=$(readlink -f "$BUILD/darling")/opt/libexec/darling F=System/Library/Frameworks; ld=$(ls /nix/store/*-lld-2*/bin/ld64.lld | tail -1)
TARGET=${TARGET:-$(sed -n 's|^// TARGET: ||p' "$1")}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; main=(); [[ $# -gt 1 ]] || grep -q '^@main' "$1" && main=(-parse-as-library)
modules=$B/swift-overlay-modules/$a
if [[ -n $TARGET ]]; then
  # Our modules are built for macOS 26 and refuse an older target; a copy says it is built for the older one (the name has the same length).
  modules=$tmp/modules; cp -rL "$B/swift-overlay-modules/$a" "$modules"
  # and SwiftUI's says truly which macOS each function came with, if cloud/true_versions.py has made it.
  [[ ! -e $L/scratch/true-modules/SwiftUI.swiftmodule ]] || cp "$L"/scratch/true-modules/SwiftUI.swift* "$modules/"
  grep -rlaF "$a-apple-macosx26.0" "$modules" | xargs -r sed -i "s/$a-apple-macosx26\.0/$a-apple-macosx$TARGET/g"
fi
# `// WRITTEN: SwiftUI`: the program is built against the module with the factory's part in it, which Darling's own of the same name would hide (applications get both at run time)
own=(); for w in $(sed -n 's|^// WRITTEN: ||p' "$1"); do mkdir -p "$tmp/written"; cp "$L/factory/modules/$a/$w.swiftmodule" "$tmp/written/"; own=(-I "$tmp/written" -Xcc "-fmodule-map-file=$MACLAB_DARLING_TREE/src/external/swift/overlays/shims/overlay-shims.modulemap"); done
cache=(); [[ -w $B/swift-module-cache ]] || { cache=(-module-cache-path "$HOME/.cache/swift-modules"); mkdir -p "$HOME/.cache/swift-modules"; }  # the test user can't write into the build's own
"$L/swift-compiler/usr/bin/swiftc" ${SWIFT_FLAGS:-} -c -whole-module-optimization "${main[@]}" -target $a-apple-macosx${TARGET:-26.0} -sdk "$sdk" -resource-dir "$B/swift-resource" "${own[@]}" -I "$S/stdlib-modules" ${NEW_SWIFTUI:+-I "$L/scratch/swbuild-$a/modules"} -I "$modules" -I "$L/factory/modules/$a" -F "$B/src/external/swift/webkit-sdk" -module-cache-path "$B/swift-module-cache" \
  -Xcc -iframework -Xcc "$sdk/$F/CoreServices.framework/Frameworks" -swift-version 5 -module-name Program "@$B/src/external/swift/openswiftui-test-flags.rsp" "${cache[@]}" -o "$tmp/p.o" "$@" 2> "$tmp/log" || { grep -A6 'error:' "$tmp/log" | head -${ERRORS:-60}; exit 1; }
parts=${MACLAB_PARTS:-$L/devparts}/libexec/darling; sw=$parts/$F/SwiftUI.framework/Versions/A/SwiftUI; [[ -f $sw ]] || sw=$root/$F/SwiftUI.framework/Versions/A/SwiftUI
FRAMEWORKS="${FRAMEWORKS:-} $(sed -n 's|^// FRAMEWORKS: ||p' "$1")"; libs=(); for w in AppKit Foundation CoreFoundation Combine CoreGraphics QuartzCore $FRAMEWORKS; do libs+=(-framework $w); done
"$ld" -w -arch $a -platform_version macos 26.0 26.0 -syslibroot "$parts" -syslibroot "$root" -F "$parts/$F" -F "$root/$F" -L "$parts/usr/lib/swift" -L "$root/usr/lib/swift" -L "$root/usr/lib" -undefined dynamic_lookup -lSystem -lobjc -lswiftCore -lswift_Concurrency -lswiftFoundation -lswiftObservation "$sw" "${libs[@]}" "$tmp/p.o" -o "$out"
