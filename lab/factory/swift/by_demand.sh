#!/bin/bash
# by_demand.sh MODULE...: writes Swift frameworks of macOS from nothing but the names that surveyed apps bind; no Mac and no SDK is needed. The compiler's words about one attempt are the hints for the next one.
#   DRY=1     nothing is laid into PARTS (default LAB/parts-dev)      TURNS=4   attempts for each at most      WORLD=NAME   builds in that world of cloud/world.sh
# Says for each module how many of the names that apps want it exports (demand_face.py missing). Logs: LAB/factory/MODULE/turn-N.log
source "${LAB:-/srv/lab}/cloud-env.sh"
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
export FACES=$LAB/factory/share/faces ALONE=1 SHOW=${SHOW:-12} EXAMPLES=${EXAMPLES:-1} ARCH=${ARCH:-$(uname -m)}
export PARTS=${PARTS:-$LAB/parts-dev}
within=(); [[ -z ${WORLD:-} ]] || within=(bash "$here/../../cloud/world.sh" in "$WORLD")

for module in "$@"; do
  mkdir -p "$LAB/factory/$module"
  python3 -B "$here/demand_face.py" learn "$module" > "$LAB/factory/$module/face.log" 2>&1 || python3 -B "$here/demand_face.py" "$module" > "$LAB/factory/$module/face.log" 2>&1
  for (( turn = 1; turn <= ${TURNS:-4}; turn++ )); do
    log=$LAB/factory/$module/turn-$turn.log
    "${within[@]}" env DRY=1 FRESH=1 timeout 600 python3 -B "$here/build.py" "$module" > "$log" 2>&1
    python3 -B "$here/demand_face.py" learn "$module" >> "$log" 2>&1 || break  # nothing new was learned
  done
  if [[ -z ${DRY:-} ]]; then "${within[@]}" env -u DRY timeout 600 python3 -B "$here/build.py" "$module" >> "$log" 2>&1; fi
  python3 -B "$here/demand_face.py" missing "$module"
done
