#!/bin/bash
# faces.sh OUT: on a Mac with Xcode: the public Swift interfaces and the lists of exported names of its macOS SDK, for the factory: OUT/faces/MODULE.swiftinterface, OUT/tbd/LIBRARY.tbd.
# They are Apple's files: they stay out of the repository and are only read for names and types (face.py).
set -euo pipefail
OUT=${1:?where to}
SDK=${SDK:-$(xcrun --sdk macosx --show-sdk-path)}
mkdir -p "$OUT/faces" "$OUT/tbd"
find "$SDK/System/Library" "$SDK/usr/lib/swift" -path '*.swiftmodule/arm64e-apple-macos.swiftinterface' | while read -r f; do
  m=$(basename "$(dirname "$f")" .swiftmodule)
  cp "$f" "$OUT/faces/$m.swiftinterface"
done
find "$SDK/System/Library" "$SDK/usr/lib" -name '*.tbd' -not -type l | while read -r f; do cp "$f" "$OUT/tbd/$(basename "$f")"; done
echo "$(find "$OUT/faces" -name '*.swiftinterface' | wc -l) interfaces, $(find "$OUT/tbd" -name '*.tbd' | wc -l) lists of names, from $(basename "$SDK") $(plutil -extract Version raw "$SDK/SDKSettings.plist")"
