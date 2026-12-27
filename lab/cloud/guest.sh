#!/bin/bash
# guest.sh TO [NAME=VALUE...] PROGRAM [ARG...]: runs one program of ours (in LAB/probes, given as /probes/...) in Darling, on ${PARTS:-$LAB/parts-dev}, and puts what it said and wrote into the folder TO.
export LAB=${LAB:-/srv/lab}; source "$LAB/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab}
to=$(mkdir -p "$1" && cd "$1" && pwd); shift; run=$LAB/runs/guest-$$; cd "$LAB" || exit 1
MACLAB_PARTS=${PARTS-$LAB/parts-dev} LIMIT=${LIMIT:-110} "$R/lab/cloud/as-lab.sh" env MACLAB_RUN="$run" MACLAB_PASS="NO_DESKTOP SECONDS_MOST PHOTO SCREEN_SCALE ERRORS_APART" ERRORS_APART=${ERRORS_APART:-} NO_DESKTOP=${NO_DESKTOP:-} SECONDS_MOST=${SECONDS_MOST:-60} PHOTO=${PHOTO:-} SCREEN_SCALE=${SCREEN_SCALE:-1} suite/debug_keep.sh guest.sh "$@" > "$to/log.txt" 2>&1
cp -r "$run"/errors.txt "$run"/said.txt "$run"/out/. "$run"/*.png "$to/" 2>/dev/null; chmod -R u+w "$run"; rm -rf "$run" "$run.log"; tail -${SAID:-20} "$to/said.txt" 2>/dev/null || { echo "it never ran:"; tail -5 "$to/log.txt"; }
