#!/usr/bin/env bash
# apps.sh PARTS [CASES]: the real apps and the regression programs with these parts, one after another.
. ~/maclab-darling-lab/src/work/lab/mac-suite/tools/env.sh
export MACLAB_PARTS=$LAB/$1
tools/bin/python3 $T/recorder.py scratch/recorder-apps.txt 3600 & rec=$!
tools/bin/python3 -B suite/maclab.py smoke src/f18d89ed builds/f18d89ed --only ${2:-regress-arm64,regress-x86_64,vlc,vlc-intel,firefox-darling,lab-sublime} 2>&1 | tail -40
kill $rec; tools/bin/python3 $T/recorder.py --sum scratch/recorder-apps.txt
