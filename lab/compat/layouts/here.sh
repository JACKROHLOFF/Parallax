#!/bin/bash
# here.sh find|tell PARTS: layout.swift on a Darling of the lab, answers on standard output.
#   find  which of LAB/scratch/layout-names.txt (candidates.py) make a type; becomes names.txt
#   tell  the layout of every type of names.txt; becomes here.tsv
source "${LAB:-/srv/lab}/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab}; cd "$LAB" || exit 1
here=$R/lab/compat/layouts d=probes/tests-sw-layout data=probes/layout-data
mkdir -p "$d" "$data"
[[ $d/layout-$ARCH -nt $here/layout.swift ]] || bash suite/swiftbuild_one.sh "$ARCH" "$d/layout-$ARCH" "$here/layout.swift" 2>&1 | grep -A3 error: >&2
word="" names=$here/names.txt
[[ $1 == find ]] && word="find " names=scratch/layout-names.txt
cp "$names" "$data/in.txt"
chown -R lab "$d" "$data"
export TEST_ARGS="${word}in=/Volumes/SystemRoot/$data/in.txt $(cat "$here/libraries.txt")"
MACLAB_PASS="TEST_LINES FULL TEST_LIMIT TEST_ARGS" MACLAB_PARTS=$2 FULL=1 TEST_LINES=9000 LINES_SHOWN=9000 WIDTH_SHOWN=2000 TEST_LIMIT=100 \
  timeout 118 "$R/lab/cloud/as-lab.sh" suite/debug.sh mactest_run.sh "/$d" 2>&1 > "$data/log.txt"
head -1 "$data/log.txt" | cut -c1-150 >&2
sed -E 's/^(ok|FAIL) +layout-\S+ \([^)]*\) //; s/^ +//' "$data/log.txt" | grep -P '^=?[0-9sS]\w*(\t|$)'
