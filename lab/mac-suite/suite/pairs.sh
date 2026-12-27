#!/usr/bin/env bash
# pairs.sh A-SOURCE A-BUILD B-SOURCE B-BUILD ROUNDS CASES [PART]: the same cases on both builds in turn, order swapped each round.
here=$(cd "$(dirname "$0")" && pwd); log=$here/../runs/pairs-$(date +%Y%m%d-%H%M%S).txt
one() { local out; out=$(python3 -B "$here/maclab.py" smoke "$1" "$2" --only "$4" ${5:+--part "$5"} | tail -1); echo "$3 $(basename "$(dirname "${out#*: }")") load=$(cut -d' ' -f1 /proc/loadavg)" | tee -a "$log"; }
for ((i = 1; i <= $5; i++)); do
  if (( i % 2 )); then one "$1" "$2" A "$6" "$7"; one "$3" "$4" B "$6" "$7"; else one "$3" "$4" B "$6" "$7"; one "$1" "$2" A "$6" "$7"; fi
done
python3 -B "$here/tally.py" "$log"
