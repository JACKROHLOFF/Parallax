#!/bin/bash
# check.sh: does the recorder do what it says, in the Darling of the lab (runtime/guest.sh)? The test program must say the same with it, be told nothing by its own answers, and take other answers where they are changed: a pair, a rectangle and a triple (which Intel gives back in three different ways).
set -uo pipefail
LAB=${LAB:-/srv/lab}; H=$(cd "$(dirname "$0")/.." && pwd); export LAB; to=$(mktemp -d "$LAB/scratch/seam-XXXX"); chmod 777 "$to"; trap 'rm -rf "$to"' EXIT; V=/Volumes/SystemRoot
bash "$H/cloud/probe.sh" seam > /dev/null; bash "$H/runtime/guest.sh" build "$H/seam/test_seam.m" "$LAB/probes/test_seam" || exit 1
run() { GUEST_ENV="$1" TIME=60 bash "$H/runtime/guest.sh" run "$LAB/probes/test_seam" 2>&1; }; bad=0
is() { if [[ $2 == "$3" ]]; then echo "ok $1"; else echo "WRONG $1: $2, should be $3"; bad=1; fi; }
ride="DYLD_INSERT_LIBRARIES=$V$LAB/probes/seam.dylib SEAM=$V$to"
run "" > "$to/plain"; run "$ride/a.txt" > "$to/said"; is "the same with the recorder" "$(< "$to/said")" "$(< "$to/plain")"
for how in lessons questions; do
  python3 -B "$H/seam/seam.py" $how "$to/a.txt" > "$to/right"; run "$ride/b.txt SEAM_TEACH=$V$to/right" > "$to/said"
  is "$how: the same when taught its own answers" "$(< "$to/said")" "$(< "$to/plain")"; is "$how: none was wrong" "$(grep -ac '^[!?]' "$to/b.txt")" 0
  python3 - "$to/right" "$to/wrong" <<'P'
import sys
s = open(sys.argv[1]).read()
for name, old, new in (("rangeOfString:", "{4,3}", "{5,3}"), ("rectValue", "{{1,2},{3,4}}", "{{10,2},{3,40}}"), ("operatingSystemVersion", "{26,", "{8,")):
    lines = s.split("\n")
    for i, l in enumerate(lines):
        head, _, answer = l.rpartition("\1")
        if name in head and answer.startswith(old):
            lines[i] = head + "\1" + new + answer[len(old):]
    s = "\n".join(lines)
open(sys.argv[2], "w").write(s)
P
  run "$ride/c.txt SEAM_TEACH=$V$to/wrong" > "$to/said"; is "$how: three answers were taught" "$(grep -a '^!' "$to/c.txt" | cut -f3 | sort -u | wc -l)" 3
  is "$how: the program took them" "$(sed -n 's/^sum \([0-9.]*\) .*/\1/p' "$to/said")" "$(sed -n 's/^sum \([0-9.]*\) .*/\1/p' "$to/plain" | awk '{ print $1 + 100 + 9 + 360 - 1 }')"
done
exit $bad
