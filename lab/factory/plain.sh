#!/bin/bash
# plain.sh TO [FRAMEWORK...]: a copy of the parts in which nothing (or not FRAMEWORK...) comes from the factory, to hold the two against each other: what does what we wrote break, and what does it repair?
export LAB=${LAB:-/srv/lab}; source "$LAB/cloud-env.sh"; export R
to=$1; shift; [[ -n $to && $to != "$LAB/parts-dev" ]] || { echo "plain.sh TO [FRAMEWORK...]"; exit 2; }
rm -rf "$to"; cp -a --reflink=auto "${PARTS:-$LAB/parts-dev}" "$to"
for f in "$LAB"/factory/objc/*/wrote.json; do
  n=$(basename "$(dirname "$f")"); [[ $# == 0 || " $* " == *" ${n%%.*} "* ]] || continue
  install=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["install"])' "$(dirname "$f")/about.json" 2>/dev/null) || install=$(cd "$to/libexec/darling" && ls -d System/Library/Frameworks/$n.framework/Versions/[A-Z]/$n 2>/dev/null | head -1)
  [[ -n $install ]] || continue
  rm -f "$to/libexec/darling/${install#/}"  # the nightly's own shows through, or what Darling's build makes is laid again below
done
PARTS=$to bash "$R/lab/cloud/lay.sh" > /dev/null
