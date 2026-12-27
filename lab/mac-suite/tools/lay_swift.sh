#!/usr/bin/env bash
# lay_swift.sh [PARTS]: Swift's overlays and frameworks as built in devbuild/, installed over PARTS (default devparts/), links and Info.plists included.
# An overlay that wasn't built is left out and named.
set -euo pipefail
. "$(dirname "$0")/env.sh"
parts=$(realpath "${1:-devparts}") B=$LAB/devbuild/src/external/swift; stage=$(mktemp -d "$S/swift-install.XXXXXX"); trap 'rm -rf "$stage"' EXIT
cmake=$(command -v cmake || ls /nix/store/*-cmake-[34]*/bin/cmake | tail -1)
tools/bin/python3 -I - "$B/cmake_install.cmake" "$stage/install.cmake" <<'P'
import os, re, sys
text = open(sys.argv[1]).read(); left = []
def keep(m):
    gone = [f for f in re.findall(r'"(/[^"$]+)"', m[0]) if not os.path.lexists(f)]
    left.extend(gone); return "" if gone else m[0]
open(sys.argv[2], "w").write(re.sub(r"  file\(INSTALL DESTINATION [^)]*\)\n", keep, text))
print("left out:", *(os.path.basename(f) for f in left)) if left else None
P
DESTDIR=$stage/to "$cmake" -P "$stage/install.cmake" > "$stage/log" 2>&1 || { tail -20 "$stage/log"; exit 1; }
cp -a --remove-destination "$stage/to/usr/local/libexec" "$parts/"
echo "$(find "$stage/to" -type f | wc -l) files laid over ${parts##*/}"
