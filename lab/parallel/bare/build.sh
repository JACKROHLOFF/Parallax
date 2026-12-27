#!/bin/bash
# build.sh: the loader and what stands in for libSystem, for this computer; new.sh calls it, and you after a change in bare.cpp, shim.c or headless.m.
set -euo pipefail; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"
g++ -std=c++17 -O1 -g -w -c "$here/bare.cpp" -o "$WORK/bare.o" & one=$!; gcc -O1 -g -w -c "$here/shim.c" -o "$WORK/shim.o"; wait $one; g++ -o "$WORK/bare" "$WORK/bare.o" "$WORK/shim.o" -ldl -lpthread -lm -rdynamic
"$here/guest.sh" "$here/headless.m" "$WORK/headless.o" -I"$TREE/src/external/cocotron/AppKit/private-include" -I"$TREE/src/external/cocotron/CoreGraphics/private-include"
ARC= "$here/guest.sh" "$here/objects.m" "$WORK/objects.o"
