#!/bin/bash
# apps.sh TAG PARTS APP...: first_look for each app by itself; log scratch/apps-TAG.log, pictures photos/TAG-*.png
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
tag=$1; export BUILD=$LAB/builds/all95-lab MACLAB_PARTS=$2 LIMIT=${LIMIT:-110}; shift 2
export MACLAB_PASS="${LOOK_SECONDS:+LOOK_SECONDS} ${LOOK_ENV:+LOOK_ENV}"
mkdir -p photos; : > "scratch/apps-$tag.log"
for a; do
  export MACLAB_RUN=$LAB/runs/look-$tag-$a; rm -rf "${MACLAB_RUN:?}"
  timeout $((LIMIT + 40)) "$R/lab/cloud/as-lab.sh" env ${LOOK_SECONDS:+LOOK_SECONDS="$LOOK_SECONDS"} ${LOOK_ENV:+"LOOK_ENV=$LOOK_ENV"} suite/debug.sh first_look.sh "$a" >> "scratch/apps-$tag.log" 2>&1
  for p in "$MACLAB_RUN"/{look,quit}-*.png; do [[ -e $p ]] && cp "$p" "photos/$tag-$(basename "$p")"; done
done
echo "apps ended" >> "scratch/apps-$tag.log"
