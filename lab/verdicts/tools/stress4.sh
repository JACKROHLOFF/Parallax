#!/bin/bash
# stress4.sh RUNS NAME... : runtime/run.py stress with each installation LAB/rt/NAME, two side by side; results LAB/verd/stress-NAME.json
cd "$(dirname "$(readlink -f "$0")")/../../runtime"; export LAB=/srv/lab RT=/srv/lab/rt/comb SRC=/srv/lab/src/comb SECONDS_EACH=${SECONDS_EACH:-5}; n=$1; shift
one() { [[ $1 == comb ]] || export RT_LAY=$LAB/rt/$1; PREFIX=$LAB/prefix-s$1 PROBES=$LAB/verd/p-$1 python3 -B run.py stress ${ONLY:-} -n "$n" --out "$LAB/verd/stress-$1.json" > "$LAB/verd/stress-$1.log" 2>&1; }
while (($#)); do one "$1" & [[ -z ${2:-} ]] || one "$2" & wait; shift; shift 2>/dev/null; done
