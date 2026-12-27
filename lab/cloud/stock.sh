#!/bin/bash
# stock.sh TSV OUT SCALE: the tests that failed in TSV, on the official build without anything of ours
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
export BUILD=$LAB/builds/official SCREEN_SCALE=${3:-1} TEST_LINES=3 LIMIT=300; unset MACLAB_PARTS
mapfile -t files < <(awk -F'\t' '$2=="FAIL"{print $1}' "$1" | sed 's/-\(x86_64\|arm64\)$//; s/^[a-z]*--//' | while read -r n; do ls src/darling-work/src/external/{cocotron,foundation,corefoundation}/tests/"$n".{m,c,mm} src/darling-work/tests/src/"$n".{m,c,mm} 2>/dev/null | head -1; done)
: > "$2"
for ((i = 0; i < ${#files[@]}; i += 12)); do timeout 400 "$R/lab/cloud/as-lab.sh" suite/mactest.sh "${files[@]:i:12}" >> "$2" 2>&1; done
echo "ended" >> "$2"
