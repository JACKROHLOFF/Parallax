#!/bin/bash
# run_calls.sh SURVEY OUT GROUP...: generate the calls, build them for Darling and run them in the lab's sandbox (ARCHS). Results: OUT/GROUP-ARCH.tsv.
# On a Mac: on_macos.sh does the same with the same list. LAB, BUILD, MACLAB_PARTS as for mactest.sh.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); survey=$1 out=$2; shift 2
place=$LAB/probes/calls-$$; mkdir -p "$place" "$out"; trap 'rm -rf "$place"' EXIT
programs=()
for group; do
  python3 -B "$here/generate.py" "$survey" "$group" "$place"
  for arch in ${ARCHS:-arm64 x86_64}; do "$LAB/suite/guest_build.sh" "$arch" "$place/$group-$arch" 11.0 "$place/$group.m"; programs+=("$group-$arch"); done
done
run=$LAB/runs/calls-$$; mkdir -p "$run"
for p in "${programs[@]}"; do
  LIMIT=${LIMIT:-600} MACLAB_RUN=$run-$p MACLAB_PASS="PARTS FROM TO" PARTS=${PARTS:-2} "$LAB/suite/debug_keep.sh" calls.sh "/probes/$(basename "$place")" "$p"
  cp "$run-$p/$p.tsv" "$run-$p/$p.tsv.said" "$out/"
  python3 -B -c "import sys, pathlib; sys.path.insert(0, '$LAB/suite'); import maclab; maclab.clean(pathlib.Path('$run-$p'))"
done
cp "$place"/*.cases "$out/"; rmdir "$run" 2>/dev/null || true
