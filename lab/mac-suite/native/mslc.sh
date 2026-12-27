#!/usr/bin/env bash
# mslc.sh SOURCE BUILD: build Darling's Metal shader compiler natively and run its own tests, six jobs, lowest priority. Run inside nix-shell native/shell.nix.
set -e; [ -f "$2/build.ninja" ] || cmake -G Ninja -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release ${INDIUM:+-DMSLC_INDIUM_DIR=$INDIUM} > "$2.configure.log" 2>&1 || { tail -20 "$2.configure.log"; exit 1; }
nice -n 19 ninja -C "$2" -j6 -k 0 > "$2.build.log" 2>&1 || { grep -E "error|FAILED" "$2.build.log" | head -20; exit 1; }
[ "${TESTS:-1}" = 1 ] && nice -n 19 ctest --test-dir "$2" -j8 --timeout 60 > "$2.ctest" 2>&1; tail -${SHOW:-15} "$2.ctest"
