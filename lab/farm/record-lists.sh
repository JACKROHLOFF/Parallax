#!/bin/bash
# record-lists.sh FROM TO: records the lists unseen-FROM to unseen-TO on genuine macOS, two machines at a time, packs, commits and pushes each; downloads are thrown
# away afterwards. On a Mac with the lab's machines (mac-host/lab for the downloads, mac-host/mac for macOS), from the worktree whose branch gets the recordings.
# Stops before a list when less than 35 GB are free, when the Mac runs on its battery (BATTERY=1: go on anyway), or when the file LAB_MAC/share/stop-recording exists.
# What is recorded already is left alone, so it can be started again.
set -euo pipefail
(($# == 2)) || { sed -n '2,5s/^# \{0,1\}//p' "$0"; exit 2; }
F=$(cd "$(dirname "$0")" && pwd -P) dev=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git -C "$F" rev-parse --show-toplevel)
export LAB_MAC=${LAB_MAC:-$HOME/parallax/darling-lab} MACHINES=${MACHINES:-2}
log=$LAB_MAC/share/record
mkdir -p "$log"
P='export LAB=/srv/lab; source $LAB/cloud-env.sh; export R; export D=$R/lab; '
lab() { "$dev/mac-host/lab" sh "$P$1"; }

for ((n = $1; n <= $2; n++)); do
  list=$F/unseen-$n.txt
  [[ -e $list ]] || { echo "there is no list $n"; exit 1; }
  free=$(df -g /System/Volumes/Data | awk 'NR == 2 { print $4 }')
  ((free >= 35)) || { echo "stopped before list $n: $free GB free"; exit 0; }
  [[ -n ${BATTERY:-} ]] || pmset -g batt | grep -q "'AC Power'" || { echo "stopped before list $n: on battery"; exit 0; }
  [[ ! -e $LAB_MAC/share/stop-recording ]] || { echo "stopped before list $n: asked to"; exit 0; }
  read -r -d '' -a apps < "$list" || true
  next=()
  [[ ! -e $F/unseen-$((n + 1)).txt ]] || read -r -d '' -a next < "$F/unseen-$((n + 1)).txt" || true
  # the downloads of this list and the next, while this one is recorded
  lab "cd \$LAB; export LIMIT_MB=700 FETCH_SECONDS=400 JOBS=4; timeout 2400 python3 \$D/farm/farm.py fetch ${apps[*]} ${next[*]:-}" > "$log/fetch-$n.log" 2>&1 &
  RUNS="BORDER=2 " PYTHONUNBUFFERED=1 python3 -B "$F/reference.py" run "unseen-$n" "${apps[@]}" >> "$log/unseen-$n.log" 2>&1
  # once more what wasn't fetched in time
  { grep -lE '"trouble": "not unpacked: (FileNotFound|RuntimeError: not fetched: curl)' "$LAB_MAC/reference/unseen-$n"/*.json 2> /dev/null || true; } | xargs rm -f
  RUNS="BORDER=2 " PYTHONUNBUFFERED=1 python3 -B "$F/reference.py" run "unseen-$n" "${apps[@]}" >> "$log/unseen-$n.log" 2>&1
  python3 -B "$F/record_pack.py" "unseen-$n"
  rm -f "$LAB_MAC/reference/unseen-$n"/*.png  # pictures are never pushed and take most of the room
  lab "cd \$LAB/farm/downloads && for t in ${apps[*]}; do rm -f \"\$t\".*; done"
  got=$(find "$F/reference/seam-unseen-$n" -name '*.txt.xz' | wc -l | tr -d ' ')
  git -C "$repo" add "$F/reference/unseen-$n.tar.xz" "$F/reference/seam-unseen-$n"
  git -C "$repo" commit -q -m "Recordings: list $n of unfamiliar apps on macOS, $got of ${#apps[@]} with a border recording" -- "$F/reference/unseen-$n.tar.xz" "$F/reference/seam-unseen-$n"
  git -C "$repo" push -q origin HEAD || echo "list $n is committed here but not pushed"
  echo "list $n done $(date +%T), $got recorded with the border recorder"
done
