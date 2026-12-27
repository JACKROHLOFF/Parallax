#!/usr/bin/env bash
# store-tests.sh [SEEDS]: the tests of the attribute store, on Linux itself: with the address checker and fast at the same time, then timings.
# It tests the engine in src/darling-work if there is one, or else the copy in the repository; ATTRIBUTE_ENGINE=FOLDER names another.
D=$(cd "$(dirname "$0")/../.." && pwd); W=$D/../../../darling-work/src/external/OpenAttributeGraph; [[ -d $W/Tests/AttributeStoreTests ]] || W=$D/unfinished/attribute-engine
A=${ATTRIBUTE_ENGINE:-$W}; out=$(mktemp -d); trap 'rm -rf "$out"' EXIT; seeds=${1:-3000}
CXX=${CXX:-$(ls -d /nix/store/*-gcc-wrapper-1[4-9]*/bin/g++ 2>/dev/null | tail -1)}; : "${CXX:=c++}"
make() { "$CXX" -std=c++17 -I "$A/Sources/OpenAttributeGraphCxx/include" "$@" "$A/Tests/AttributeStoreTests/main.cpp"; }
echo "testing $(realpath "$A")"
make -g -O1 -Wall -Wextra -fsanitize=address,undefined -o "$out/checked" & first=$!; make -O2 -o "$out/fast" & second=$!
wait $first && wait $second || exit 1
timeout 300 "$out/checked" "$seeds" > "$out/1" 2>&1 & first=$!; timeout 300 "$out/fast" $((seeds * 20)) > "$out/2" 2>&1 & second=$!
wait $first; a=$?; wait $second; b=$?; head -60 "$out/1" "$out/2"
(( a == 0 && b == 0 )) && timeout 60 "$out/fast" 0 speed
