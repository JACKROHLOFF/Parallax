#!/bin/bash
# matrix.sh [CONTAINER...]: the control matrix (every SwiftUI control in every kind of container, pressed with real events and asked whether the application heard of it), on ${PARTS:-$LAB/parts-dev}. Prints what works per container and what does not; about a minute for all of them.
# The test is Darling's own, src/external/swift/overlays/tests/swiftui_gui_control_matrix.swift; -v also prints its notes.
export LAB=${LAB:-/srv/lab}
source "$LAB/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab} ARCH=${ARCH:-$(uname -m | sed s/aarch64/arm64/)}
cd "$LAB" || exit 1
notes=0; [[ $1 == -v ]] && { notes=1; shift; }
src=src/darling-work/src/external/swift/overlays/tests/swiftui_gui_control_matrix.swift d=probes/tests-sw-mx out=$LAB/scratch/matrix.out
if [[ $src -nt $d/mx-$ARCH ]]; then
  mkdir -p "$d"
  bash suite/swiftbuild_one.sh $ARCH "$d/mx-$ARCH" "$src" 2>&1 | grep -A3 error:
  [[ $src -nt $d/mx-$ARCH ]] && { echo "the test was not built"; exit 1; }
fi
chown -R lab "$d"
export TEST_ARGS="$*"
MACLAB_PASS="TEST_LINES FULL TEST_LIMIT TEST_ARGS" MACLAB_PARTS=${PARTS:-$LAB/parts-dev} FULL=1 TEST_LINES=900 LINES_SHOWN=900 WIDTH_SHOWN=700 TEST_LIMIT=100 \
  timeout 118 "$R/lab/cloud/as-lab.sh" suite/debug.sh mactest_run.sh "/probes/tests-sw-mx" > "$out" 2>&1
python3 - "$out" "$notes" <<'P'
import collections, re, sys

table, total = collections.OrderedDict(), ""
for line in re.findall(r"(?:ok|FAIL|note): .*|[0-9]+ of [0-9]+ work", open(sys.argv[1], errors="replace").read()):
    if m := re.match(r"(ok|FAIL): (.*?) in (\w+)( \(.*\))?$", line.strip()):
        table.setdefault(m[3], {})[m[2]] = (m[1] == "ok", m[4] or "")
    elif line.endswith("work"):
        total = line
    elif not line.startswith("note") or sys.argv[2] == "1" or "ended" in line:
        print(line.strip()[:300])
for container, results in table.items():
    print(f"{container:12} {sum(ok for ok, _ in results.values()):3}/{len(results):<3}", ", ".join(name + why for name, (ok, why) in results.items() if not ok))
print(total or "no result: see " + sys.argv[1])
P
