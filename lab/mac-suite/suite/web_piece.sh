#!/bin/bash
# web_piece.sh NAME OUT: one sandbox of webtests/webtests.py; keeps what the program said and its pictures in OUT, then clears the run's folder.
L=$(cd "$(dirname "$0")/.." && pwd -P)
export MACLAB_DARLING MACLAB_DEVTOOLS MACLAB_LAB MACLAB_INPUT SETPRIV
MACLAB_DARLING=$(readlink -f "$BUILD/darling") MACLAB_DEVTOOLS=$(realpath "$L/devtools") MACLAB_LAB=$(readlink -f "$BUILD/lab")
MACLAB_INPUT=$(tr '":' '\n\n' < "$MACLAB_LAB/bin/ourdesktop-darling-lab" | grep ourdesktop-lab-input | head -1)/lab-input SETPRIV=$(ls /nix/store/*util-linux*/bin/setpriv | head -1)
export MACLAB_PASS="MACLAB_DARLING MACLAB_DEVTOOLS SETPRIV MACLAB_LAB MACLAB_INPUT ${SCREEN_SCALE:+SCREEN_SCALE}"
"$L/suite/slot.sh" timeout "$LIMIT" "$L/suite/sandbox.sh" "$MACLAB_RUN" "$L/src/work" no bash /suite/web_run.sh "$1" > "$MACLAB_RUN.log" 2>&1
cp "$MACLAB_RUN/said.txt" "$2/$1.said"; cp "$MACLAB_RUN/errors.txt" "$2/$1.errors"; cp "$MACLAB_RUN.log" "$2/$1.log"
mkdir -p "$2/pictures"; find "$MACLAB_RUN/pictures" -name '*.png' -exec mv -t "$2/pictures" {} +
rm -rf "$MACLAB_RUN" "$MACLAB_RUN.log"
