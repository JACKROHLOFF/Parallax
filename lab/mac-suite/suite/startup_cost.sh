#!/bin/bash
# startup_cost.sh: time to start small and large Mac programs, 12 times each, after a warm-up. Milliseconds: median (lowest).
D=$MACLAB_DARLING/bin/darling; $D shell /usr/bin/true 2>/dev/null
for p in /usr/bin/true "/Volumes/SystemRoot/probes/metal-arm64"; do
  t=(); for i in $(seq 14); do a=$(date +%s%N); $D shell $p > /dev/null 2>&1; t+=($(( ($(date +%s%N) - a) / 10000 ))); done
  mapfile -t v < <(printf '%s\n' "${t[@]:2}" | sort -n); echo "$p median $(( (v[5]+v[6])/2 )) lowest ${v[0]} (hundredths of ms)"
done; timeout 9 $D shutdown; exit 0
