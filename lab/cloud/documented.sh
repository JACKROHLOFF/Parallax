#!/bin/bash
# documented.sh PARTS OUT: asks the Darling with PARTS for everything in scratch/documented.tsv
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
export BUILD=$LAB/builds/all95-lab MACLAB_PARTS=$1 GUEST_ROOT=$(readlink -f builds/all95-lab/darling)/opt/libexec/darling
out=$LAB/probes/documented; mkdir -p "$out"
suite/guest_build.sh $ARCH "$out/documented-$ARCH" 11.0 "$R/lab/compat/documented/documented.m" || exit 1
cp scratch/documented.tsv "$out/list"; chown -R lab "$out"
LIMIT=${LIMIT:-100} LINES_SHOWN=70 MACLAB_PASS="TEST_ARGS TEST_LIMIT" TEST_LIMIT=80 TEST_ARGS="/Volumes/SystemRoot/probes/documented/list /Volumes/SystemRoot/run-folder/answers.tsv" "$R/lab/cloud/as-lab.sh" suite/debug.sh mactest_run.sh /probes/documented
cp "$(ls -t runs/debug-mactest_run-*/answers.tsv | head -1)" "$2"; wc -l "$2"
