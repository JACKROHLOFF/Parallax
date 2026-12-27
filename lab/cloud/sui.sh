#!/bin/bash
# sui.sh NAME...: builds scratch/sui/NAME.swift against the newest SwiftUI and runs it in Darling with $MACLAB_PARTS (all side by side).
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
export TEST_LINES=${TEST_LINES:-200} FULL=1 MACLAB_PASS="TEST_LINES FULL"
export BUILD=$LAB/builds/all95-lab MACLAB_PARTS=${MACLAB_PARTS:-$LAB/parts-t14} ARCHS=$ARCH NEW_SWIFTUI=1 LIMIT=${LIMIT:-60} ERRORS=${ERRORS:-40}
for n; do
  (
    out=$LAB/probes/sui-$n; rm -rf "$out"; mkdir -p "$out"
    suite/swiftbuild_one.sh $ARCH "$out/$n-$ARCH" "scratch/sui/$n.swift" > "scratch/sui/$n.log" 2>&1 || { echo "== $n: not built"; cat "scratch/sui/$n.log"; exit; }
    chown -R lab "$out"
    LINES_SHOWN=${LINES_SHOWN:-200} timeout $((LIMIT + 40)) "$R/lab/cloud/as-lab.sh" suite/debug.sh "${RUNNER:-mactest_run.sh}" "/probes/sui-$n" > "scratch/sui/$n.log" 2>&1
    echo "== $n"; cat "scratch/sui/$n.log"
  ) &
done
wait
