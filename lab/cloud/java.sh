#!/bin/bash
# java.sh WORD...: java_look with the parts of $MACLAB_PARTS
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
export BUILD=$LAB/builds/all95-lab LIMIT=${LIMIT:-60} MACLAB_PARTS=${MACLAB_PARTS:-$LAB/parts-t5} MACLAB_RUN=$LAB/runs/java
export MACLAB_PASS="${DEBUG:+DEBUG} ${NO_DESKTOP:+NO_DESKTOP} ${LOOK_SECONDS:+LOOK_SECONDS} ${LOOK_ENV:+LOOK_ENV} ${JAVA_TOOL:+JAVA_TOOL} ${LINES:+LINES}"
rm -rf "${MACLAB_RUN:?}"
timeout $((LIMIT + 40)) "$R/lab/cloud/as-lab.sh" env ${DEBUG:+DEBUG="$DEBUG"} ${NO_DESKTOP:+NO_DESKTOP="$NO_DESKTOP"} ${LOOK_SECONDS:+LOOK_SECONDS="$LOOK_SECONDS"} ${LOOK_ENV:+"LOOK_ENV=$LOOK_ENV"} ${JAVA_TOOL:+JAVA_TOOL="$JAVA_TOOL"} ${LINES:+LINES="$LINES"} suite/debug.sh java_look.sh "$@" 2>&1
