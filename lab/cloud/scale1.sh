#!/bin/bash
# scale1.sh PARTS TSV OUT: the failed tests of a whole run once more, on an ordinary (not Retina) screen, in batches
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
export BUILD=$LAB/builds/all95-lab MACLAB_PARTS=$1 SCREEN_SCALE=1 TEST_LINES=3
mapfile -t names < <(awk -F'\t' '$2=="FAIL"{print $1}' "$2" | sed 's/-\(x86_64\|arm64\)$//; s/^[a-z]*--//' | while read -r n; do ls src/darling-work/src/external/{cocotron,foundation,corefoundation}/tests/"$n".{m,c,mm} src/darling-work/tests/src/"$n".{m,c,mm} 2>/dev/null | head -1; done)
: > "$3"
for ((i = 0; i < ${#names[@]}; i += 12)); do LIMIT=300 ./t.sh "${names[@]:i:12}" >> "$3" 2>&1; done
echo "ended" >> "$3"
