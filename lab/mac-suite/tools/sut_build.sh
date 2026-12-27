#!/usr/bin/env bash
# sut_build.sh ARCH TARGET...: builds groups of SwiftUI's own tests side by side and counts what doesn't compile.
. "$(dirname "$0")/env.sh"; a=$1; shift
for t; do (ERRORS=400 systemd-run --user --scope --quiet -p MemoryMax=5G -p MemorySwapMax=256M tools/bin/python3 suite/swiftui_tests.py tests $t "$LAB/probes/sut-$t" $a > "$S/sut-$t-$a.txt" 2>&1) & done; wait
for t; do echo "== $t $a: $(ls "$LAB/probes/sut-$t")"; head -1 "$S/sut-$t-$a.txt" | cut -c1-200; grep -v '^NOT BUILT\|^ *#' "$S/sut-$t-$a.txt" | sed "s#.*/sources/##" | cut -c1-230 | head -${SHOW:-30}; done
