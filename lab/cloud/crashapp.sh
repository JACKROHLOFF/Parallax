#!/bin/bash
# crashapp.sh PARTS APP: where an app of apps/new crashes
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
export BUILD=$LAB/builds/all95-lab MACLAB_PARTS=$1 LIMIT=${LIMIT:-100} LINES_SHOWN=${LINES_SHOWN:-120} WIDTH_SHOWN=300; shift
timeout $((LIMIT + 40)) "$R/lab/cloud/as-lab.sh" suite/debug.sh appcrash.sh "$@" 2>&1
