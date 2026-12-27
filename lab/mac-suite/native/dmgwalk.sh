#!/usr/bin/env bash
# dmgwalk.sh SOURCE OUT IMAGE...: build darling-dmg for Linux with the address sanitizer, run its own tests, and read each image whole. Inside dmg.nix.
set -euo pipefail; S=$(realpath "$1") O=$2 H=$(cd "$(dirname "$0")" && pwd); shift 2; mkdir -p "$O"
cmake -G Ninja -S "$S" -B "$O" -DWITH_DMG_TESTS=ON -DCMAKE_CXX_STANDARD=17 -DCMAKE_CXX_FLAGS="-fsanitize=address,undefined -Wno-error -w" -DCMAKE_C_FLAGS="-fsanitize=address -w" > "$O/configure.log" 2>&1 || { tail -20 "$O/configure.log"; exit 1; }
ninja -C "$O" -j4 -k 0 > "$O/build.log" 2>&1 || true; [[ -e $O/libdmg.so ]] || { grep -m5 -A5 "error" "$O/build.log"; exit 1; }  # its FUSE program needs an older libfuse; not needed here
g++ -std=c++17 -w -fsanitize=address,undefined -D_FILE_OFFSET_BITS=64 -g -I "$S/src" "$H/walk.cpp" -L "$O" -ldmg -Wl,-rpath,"$O" -o "$O/walk"
export ASAN_OPTIONS=detect_leaks=0:halt_on_error=1; (cd "$O" && ctest 2>&1 | tail -12)
for i; do "$O/walk" "$i" 2>&1 | grep -v "^ *#[1-9][0-9]\|^$" | head -${SHOW:-14}; done
