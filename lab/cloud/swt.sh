#!/bin/bash
# swt.sh FILE.swift: build and run one Swift program on ${PARTS:-parts-dev}, all of its lines
source "${LAB:-/srv/lab}/cloud-env.sh"; export R BUILD=$LAB/builds/all95-lab; cd "$LAB" || exit 1
n=$(basename "$1" .swift) d=probes/tests-sw-$n; rm -rf "$d"; mkdir -p "$d"
bash suite/swiftbuild_one.sh $ARCH "$d/$n-$ARCH" "$1" 2>&1 | tail -20; chown -R lab "$d"
MACLAB_PASS="TEST_LINES FULL TEST_LIMIT" MACLAB_PARTS=${PARTS:-$LAB/parts-dev} FULL=1 TEST_LINES=80 timeout 100 "$R/lab/cloud/as-lab.sh" suite/debug.sh mactest_run.sh "/probes/tests-sw-$n" 2>&1 | tail -${N:-40}
