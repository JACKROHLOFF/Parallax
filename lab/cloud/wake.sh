#!/bin/bash
# wake.sh: a cloud machine that was stopped and comes back has its disk still, but no mounts and no programs. This brings the lab back as it was, in seconds:
# the repository's place in the lab, the memory groups of the sandboxes, and each Darling in rt/ whose parts are laid over the build (rt/NAME of parts-NAME). Does nothing where all is there.
# What was running and can go on where it stopped: whole.sh NAME (ONLY=rest), runtime/apple/run.py run OUT (the same command), farm.py run TAG (the apps that have no result yet), dev.sh.
set -euo pipefail
export LAB=${LAB:-/srv/lab}; repo=$(cd "$(dirname "$0")/../../.." && pwd -P)
mountpoint -q "$LAB/src/work" || mount --bind "$repo" "$LAB/src/work"
for at in "$LAB"/rt/*/; do
  at=${at%/}; name=${at##*/}
  [[ ! -L $at && -d $LAB/parts-$name ]] || continue
  mountpoint -q "$at" || mount -t overlay overlay -o "lowerdir=$LAB/parts-$name:$LAB/builds/source-darling/opt" "$at"
done
# The user of the sandboxes, the memory groups and the graphics driver of cloud/setup.sh
if [[ -r $LAB/cloud-env.sh && ! -d /run/systemd/system && ! -w /sys/fs/cgroup/memory/maclab/cgroup.procs ]]; then
  (source "$LAB/cloud-env.sh"; bash "$repo/lab/cloud/setup.sh" "$LAB" > "$LAB/scratch/setup.log" 2>&1) || { tail -3 "$LAB/scratch/setup.log" >&2; exit 1; }
fi
# Holders of user namespaces (runtime/guest.sh) and servers belonged to the time before
for f in "$LAB"/prefix*.users; do
  [[ -s $f ]] || continue
  read -r pid _ < "$f" || true
  [[ $pid =~ ^[0-9]+$ && -e /proc/$pid ]] || rm -f "$f"
done
for p in "$LAB"/prefix*/; do
  s=${p%/}/.init.pid
  if [[ -s $s ]] && ! kill -0 "$(< "$s")" 2>/dev/null; then rm -f "$s"; fi
done
findmnt -rno TARGET,FSTYPE | grep "^$LAB" || true
