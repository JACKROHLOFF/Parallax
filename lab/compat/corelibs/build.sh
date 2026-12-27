#!/bin/bash
# build.sh ARCH TESTS OUT: Swift's open Foundation tests (github.com/swiftlang/swift-corelibs-foundation, Apache 2.0) as the Mac program
# OUT/DarwinCompatibilityTests.app. TESTS is a checkout; nothing of it is kept in this repository.
# Its authors ran the same files against Apple's Foundation (their DarwinCompatibilityTests.xcodeproj, -DDARWIN_COMPATIBILITY_TESTS):
# where macOS differs from the open Foundation, a test is left out or says so. A failure under Darling is a hint, not yet a proof.
# ONLY_FILES="TestURL TestDate ..." builds a part. FIT=1 leaves out, round after round, every file that doesn't compile: Darling's headers
# lack much of what Apple's say to Swift (names, nullability), which finished programs don't need. Needs the overlays of ARCH in devbuild/.
set -euo pipefail
source "${LAB:-/srv/lab}/cloud-env.sh"
arch=$1 tests=$(realpath "$2") out=$3 here=$(cd "$(dirname "$0")" && pwd -P)
swift=$LAB/src/darling-work/src/external/swift build=$LAB/devbuild frameworks=System/Library/Frameworks
sdk=$LAB/src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
root=$(readlink -f "${BUILD:-$LAB/builds/all95-lab}/darling")/opt/libexec/darling
ld=$(printf '%s\n' /nix/store/*-lld-2*/bin/ld64.lld | tail -n 1)
app=$out/DarwinCompatibilityTests.app/Contents
rm -rf "$out/DarwinCompatibilityTests.app"; mkdir -p "$app/MacOS" "$app/Resources" "$out/source"
skip=${SKIP_FILES:-}
while :; do
  SKIP_FILES=$skip python3 "$here/prepare.py" "$tests" "$out/source" ${ONLY_FILES:-}
  "$LAB/swift-compiler/usr/bin/swiftc" -c -whole-module-optimization -Onone -g -target "$arch-apple-macosx26.0" -sdk "$sdk" \
    -resource-dir "$build/swift-resource" -I "$swift/stdlib-modules" -I "$build/swift-overlay-modules/$arch" -module-cache-path "$build/swift-module-cache" \
    -Xcc -iframework -Xcc "$sdk/$frameworks/CoreServices.framework/Frameworks" -swift-version 5 -module-name DarwinCompatibilityTests \
    -DDEPLOYMENT_RUNTIME_OBJC -DDARWIN_COMPATIBILITY_TESTS -suppress-warnings -o "$out/tests.o" "$here/XCTestKit.swift" "$out"/source/*.swift 2> "$out/errors.txt" && break
  bad=$(sed -nE 's#^.*/source/([A-Za-z0-9]+)\.swift:[0-9]+:[0-9]+: error:.*#\1#p' "$out/errors.txt" | sort -u | tr '\n' ' ')
  if [[ -z ${FIT:-} || -z $bad || $bad == *main* ]]; then
    grep -A4 ' error:' "$out/errors.txt" | head -n "${ERRORS:-60}"; echo "$(grep -c ' error:' "$out/errors.txt") errors"; exit 1
  fi
  echo "left out: $bad"; skip+=" $bad"
done
"$ld" -w -arch "$arch" -platform_version macos 26.0 26.0 -syslibroot "$root" -F "$root/$frameworks" -L "$root/usr/lib/swift" -L "$root/usr/lib" \
  -undefined dynamic_lookup -lSystem -lobjc -lswiftCore -lswift_Concurrency -framework Foundation -framework CoreFoundation \
  "$out/tests.o" -o "$app/MacOS/DarwinCompatibilityTests"
cp -R "$tests"/Tests/Foundation/Resources/* "$app/Resources/"
cat > "$app/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>org.swift.DarwinCompatibilityTests</string>
<key>CFBundleName</key><string>DarwinCompatibilityTests</string>
<key>CFBundleExecutable</key><string>DarwinCompatibilityTests</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string><key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSUIElement</key><true/>
</dict></plist>
P
echo "built $app/MacOS/DarwinCompatibilityTests"
