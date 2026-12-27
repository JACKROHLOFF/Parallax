#!/bin/bash
# swiftone.sh FILE.swift [ARGUMENT...]: builds a Swift program against the lab's SwiftUI and AppKit and runs it on ${PARTS:-$LAB/parts-dev}.
# {out} in an argument is a folder that can be seen here afterwards: $LAB/cache/out/NAME
export LAB=${LAB:-/srv/lab}
source "$LAB/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab} ARCH=${ARCH:-$(uname -m | sed s/aarch64/arm64/)}
cd "$LAB" || exit 1
src=$1 name=$(basename "$1" .swift); shift
d=probes/tests-sw-one/$name
mkdir -p "$d" "cache/out/$name"
if [[ $src -nt $d/$name-$ARCH || -n $AGAIN ]]; then
  rm -f "$d/$name-$ARCH"
  bash suite/swiftbuild_one.sh "$ARCH" "$d/$name-$ARCH" "$src" 2>&1 | grep -A4 error: | cut -c1-300
  [[ -f $d/$name-$ARCH ]] || { echo "not built"; exit 1; }
fi
chown lab cache/out "cache/out/$name"; chown -R lab "$d"
args=$*
export TEST_ARGS=${args//\{out\}//Volumes/SystemRoot/cache/out/$name}
MACLAB_PASS="TEST_LINES FULL TEST_LIMIT TEST_ARGS" MACLAB_PARTS=${PARTS:-$LAB/parts-dev} FULL=1 TEST_LINES=900 LINES_SHOWN=900 WIDTH_SHOWN=700 TEST_LIMIT=${LIMIT:-60} \
  timeout 115 "$R/lab/cloud/as-lab.sh" suite/debug.sh mactest_run.sh "/probes/tests-sw-one/$name" 2>&1
