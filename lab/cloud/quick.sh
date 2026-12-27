#!/bin/bash
# quick.sh LIBRARY,...: builds and lays libraries of the merged world, shows errors; waits at most 55 s
cd "$LAB" || exit
(PARTS=$LAB/parts-merged setsid nohup nice -n 19 bash $D/cloud/world.sh in merged bash $D/cloud/try.sh "$1" > scratch/b1.log 2>&1 &)
for _ in $(seq "${2:-27}"); do
  sleep 2
  pgrep -f cloud/try.sh > /dev/null || break
done
tail -1 scratch/b1.log | cut -c1-160
grep -E ": (fatal )?error: |undefined symbol|Undefined symbol" scratch/dev-try.log | cut -c1-230 | sort -u | head -"${3:-20}"
