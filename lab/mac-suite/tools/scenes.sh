#!/usr/bin/env bash
# scenes.sh TAG: clicks and types through tests/swiftui/scenes.swift on both processors: buttons, Return, hover, a shortcut, menus, a second window, a value's window, Settings, Command-Q.
. "$(dirname "$0")/env.sh"; tag=${1:-now}
steps=("until Counted" "wait 1" "at 210 140" click "wait 0.4" click "wait 0.4" click "wait 0.6" windows "photo clicked" "key Return" "wait 0.4" "at 210 209" click "wait 0.4" "at 210 238" click "wait 0.4" "at 210 328" "wait 0.6" "photo hover" "key cmd+r" "wait 0.4" "at 254 11" click "wait 1" "photo menu" "key Escape" "wait 0.4" "at 210 267" click "wait 1.2" windows "photo about" "key Escape" "wait 0.8" windows "at 210 299" click "wait 1.2" windows "photo number" "key cmd+w" "wait 0.6" windows "key cmd+comma" "wait 1.2" windows "photo settings" "key cmd+q" "end 5" alive)
want='launched menus=["scenes", "File", "Edit", "View", "Tools", "Window", "Help"]|phase active|chunky 1|chunky 2|chunky 3|default|prominent|plain|hover true|run|dismiss|'
for a in ${ARCHS:-arm64 x86_64}; do ( ARCHS=$a TAG=$tag SAID=80 LIMIT=80 timeout 150 ./suite/swiftapp.sh src/work/lab/tests/swiftui/scenes.swift "${steps[@]}" > "$S/scenes-$tag-$a.txt" 2>&1 ) & done; wait
for a in ${ARCHS:-arm64 x86_64}; do f=$S/scenes-$tag-$a.txt; said=$(sed -n 's/^ *SCENES //p' "$f" | tr '\n' '|'); titles=$(grep -o "'About Scenes'\|'scenes Settings'\|ended with 0" "$f" | LC_ALL=C sort -u | tr '\n' ' ')
  [[ $said == "$want" && $titles == "'About Scenes' 'scenes Settings' ended with 0 " ]] && echo "ok   scenes $a" || { echo "FAIL scenes $a: $titles"; echo "  $said"; }; done
