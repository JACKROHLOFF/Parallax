#!/usr/bin/env bash
# ctest.sh BUILD OUT: run Indium's own tests on the real graphics chip, three at a time, each stopped after 20 seconds.
export VK_ICD_FILENAMES=/run/opengl-driver/share/vulkan/icd.d/asahi_icd.aarch64.json LD_LIBRARY_PATH=$LLVM_LIB INDIUM_PIPELINE_CACHE_DIR=off XDG_CACHE_HOME=$(mktemp -d)
ctest --test-dir "$1" -j3 --timeout 20 --output-on-failure > "$2.ctest" 2>&1
one() { b=$1; n=${b##*/}; ( cd "$(dirname "$b")" && timeout 20 "$b" > "$2.d/$n.log" 2>&1 ); echo "$? $n"; }; export -f one; mkdir -p "$2.d"
find "$1/test" -type f -perm -u+x -name 'indium-test-*' | grep -vE 'triangle|swapchain|surface|cube$|lighting|texturing|cubemap|present|bench|single-wait|layer' | sort | xargs -P3 -I{} bash -c 'one {} '"$2" > "$2.txt"
sort -k2 "$2.txt" | awk '{c[$1]++} END {for (k in c) printf "exit %s: %d  ", k, c[k]; print ""}'; grep -v '^0 ' "$2.txt" | sort -k2; tail -30 "$2.ctest" | grep -E "tests passed|Failed|Timeout"
