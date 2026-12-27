#!/bin/bash
# metal_repeat.sh COUNT: the Metal program for both processors, again and again. ok, HANG (12 s) or the reason.
D=$MACLAB_DARLING/bin/darling; P=/Volumes/SystemRoot/probes
timeout 20 $D shell /usr/bin/true 2>/dev/null
for a in arm64 x86_64; do printf "$a:"; for ((i = 0; i < $1; i++)); do
  timeout -k 1 12 $D shell $P/metal-$a > one.log 2>&1; r=$?
  if grep -q "draw left 255,0,0 right 0,255,0" one.log; then printf " ok"; elif (( r == 124 || r == 137 )); then printf " HANG"; grep -aoh "Invalid instruction[^:]*" one.log | head -1 | tr '\n' ' '; else printf " exit$r"; fi
  cat one.log >> all.log; pkill -9 -f "metal-$a" 2>/dev/null
done; echo; done
timeout 10 $D shutdown; exit 0
