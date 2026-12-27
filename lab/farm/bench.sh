#!/bin/bash
# bench.sh TAG [APPS] [PARTS]: the benchmark in the lab (as root): the apps named in the file APPS (default bench-78.txt), in the very versions that macOS
# recorded (pins.json), on the Darling parts PARTS (default parts-dev). Goes on where it stopped. Ends with the score and its interval (delta.py).
#   two runs of one Darling: bench.sh a1 && bench.sh a2 && delta.py a1 a2 --noise
#   a change:                bench.sh new && delta.py a1 new --flaky a1 a2
# the lab sees the repository through a mount that a restart of the machine takes away
mountpoint -q "${LAB:-/srv/lab}/src/work" || mount --bind "$(cd "$(dirname "$0")/../../.." && pwd -P)" "${LAB:-/srv/lab}/src/work"
source "${LAB:-/srv/lab}/cloud-env.sh"
cd "$LAB" || exit 1
set -euo pipefail
tag=${1:?a tag} F=$R/lab/farm py=$LAB/tools/bin/python3
apps=${2:-$F/bench-78.txt} parts=${3:-$LAB/parts-dev}
# a number from a Darling that was only half built would be read as a fault of Darling
[[ -n ${3:-} || -e $LAB/scratch/new-parts.done ]] || { echo "the lab's build has not finished (new.sh): no run" >&2; exit 1; }
mkdir -p "$LAB/farm"
"$py" -B "$F/pin.py" list x86_64 "$LAB/farm/pinned.json"
# six sandboxes is the lab's own limit (mac-suite/suite/slot.sh); downloads stay for the next run
export FARM_LIST=$LAB/farm/pinned.json LIMIT_MB=${LIMIT_MB:-700} FETCH_SECONDS=${FETCH_SECONDS:-400} JOBS=${JOBS:-6} KEEP_MB=${KEEP_MB:-60000}
read -r -d '' -a tokens <"$apps" || true
"$py" -B "$F/farm.py" run "$tag" "$parts" "${tokens[@]}"
"$py" -B "$F/functions.py" "$tag" >"$LAB/farm/results/$tag/functions.txt"
{ git -C "$R" log -1 --format='source %H %s'; git -C "$R" status --short; echo "parts $parts"; echo "apps $(basename "$apps"): ${#tokens[@]}"; } >"$LAB/farm/results/$tag/run.txt"
"$py" -B "$F/delta.py" "$tag" | tee -a "$LAB/farm/results/$tag/run.txt"
"$py" -B "$F/experience.py" "$tag" | tee -a "$LAB/farm/results/$tag/run.txt"
