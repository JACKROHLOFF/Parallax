#!/bin/bash
# dev.sh NAME TARGET...: one build at a time, in the background, log scratch/dev-NAME.log
source "${LAB:-/srv/lab}/cloud-env.sh"; [[ -d /run/systemd/system ]] || export PATH=$R/lab/cloud/bin:$PATH; cd "$LAB" || exit 1
n=$1; shift
exec 9>"$LAB/devbuild/.lab.lock"; flock 9 # one build at a time in a build folder (a world has its own)
./swiftbuild.sh "$@" >"scratch/dev-$n.log" 2>&1; echo "build ended $?" >>"scratch/dev-$n.log"
