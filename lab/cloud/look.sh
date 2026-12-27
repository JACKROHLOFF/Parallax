#!/bin/bash
# look.sh APP [STEP...]: opens a real app of the farm's list and looks inside: a photo, and every window with all its views, their places, colours and texts (mac-suite/suite/views.m).
# APP+FILE (or several, +FILE+FILE): opens the app with these files; what is in them afterwards lands there too, as after-NAME.
# STEP: see mac-suite/suite/drive.py; without any it waits and takes the photo. Everything lands in $LAB/scratch/look/APP. VIEWS_AT="6,12": when to write the views down.
# WATCH=pictures: how it makes its images, in APP.log, instead of the views. PARTS: which Darling (default parts-dev). KEEP=1 uses the unpacked app of the last time.
source "${LAB:-/srv/lab}/cloud-env.sh"; [[ -d /run/systemd/system ]] || export PATH=$R/lab/cloud/bin:$PATH; cd "$LAB" || exit 1
D=$R/lab; IFS=+ read -r app files <<< "$1"; shift; out=$LAB/scratch/look/$app run=$LAB/runs/look-$app-$$; mkdir -p "$out"; chmod a+rwx "$out"
steps=("$@"); ((${#steps[@]})) || steps=("wait 14" "sharp $app" windows)
"$D/cloud/probe.sh" "${WATCH:-views}" || exit 1
if [[ -z ${KEEP:-} || ! -d apps/new/$app/app ]]; then
  python3 - "$app" <<'P' || exit 1
import json, os, sys
sys.path.insert(0, os.environ["R"] + "/lab/farm"); import farm
farm.fetch(sys.argv[1], json.loads((farm.FARM / "list.json").read_text())[sys.argv[1]])
P
  chmod -R a+rX "apps/new/$app"
fi
rm -f "$out"/*.{png,txt} "$out/$app"-launch-*.log
with=$app; if [[ -n $files ]]; then IFS=+ read -ra each <<< "$files"; for f in "${each[@]}"; do install -m 644 "$f" "apps/new/$app/" || exit 1; with+="+/apps/new/$app/$(basename "$f")"; done; fi
export BUILD=${BUILD:-$LAB/builds/all95-lab} MACLAB_PARTS=${PARTS:-$LAB/parts-dev}
WATCH=${WATCH:-views} LIMIT=${LIMIT:-100} "$D/cloud/as-lab.sh" env MACLAB_RUN="$run" MACLAB_PASS="WATCH LOOK_ENV SAID" LOOK_ENV="VIEWS_AT=${VIEWS_AT:-6} ${VIEWS_CONSTRAINTS:+VIEWS_CONSTRAINTS=1} ${LOOK_ENV:-}" SAID="${SAID:-10}" suite/debug.sh drive.sh "$with" "${steps[@]}"
cp "$run"/after-* "$run"/views-*.txt "$run"/views-*.png "$run"/*.png "$run"/photos/*.png "$run/$app.log" "$run/$app"-launch-*.log "$out/" 2>/dev/null; ls "$out"
rm -rf "$run" "$run.log"
