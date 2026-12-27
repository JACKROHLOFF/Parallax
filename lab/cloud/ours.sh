#!/bin/bash
# ours.sh PARTS: puts what the factory wrote back into the libraries that Darling's own build has just laid down in PARTS. Only where the factory has been at work in this lab (factory/repair, or factory/objc/assemble.py again all), and only into parts-dev.
# FACTORY=0: not. Called by lay.sh and try.sh.
export LAB=${LAB:-/srv/lab}
[[ ${FACTORY:-1} != 0 && -d $LAB/factory/halves && $(readlink -f "$1") == $(readlink -f "$LAB/parts-dev") ]] || exit 0
source "$LAB/cloud-env.sh"
cd "$R/lab/factory/objc" || exit 1
JOBS=${JOBS:-4} python3 -B assemble.py again stale > "$LAB/scratch/ours.log" 2>&1 || grep -A3 STOPPED "$LAB/scratch/ours.log"
echo "$(grep -c 'laid down after\|linked with its parts' "$LAB/scratch/ours.log") libraries have what the factory wrote again"
