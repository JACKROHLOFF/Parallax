#!/bin/bash
# safe_toy.sh FOLDER: the explorer (witness.m, explore.h) in a real program with faults, in parallel/bare (TREE, WORK as there; the tree has to be compiled). Then farm/safe.py toy FOLDER
set -euo pipefail; out=$(mkdir -p "${1:?a folder}" && cd "$1" && pwd -P); cd "$(dirname "$0")/.."; BARE=$PWD/parallel/bare; . $BARE/env.sh
bash $BARE/guest.sh farm/safe_toy.m $WORK/t/toy.o; bash $BARE/guest.sh mac-suite/suite/witness.m $WORK/t/witness.o
mkdir -p $WORK/root/Users/bare/Applications/Toy.app/Contents/MacOS; p=$(python3 $BARE/world.py /Users/bare/Applications/Toy.app/Contents/MacOS/Toy $WORK/t/toy.o $WORK/t/witness.o); 
printf %s "<?xml version=\"1.0\"?><plist version=\"1.0\"><dict><key>CFBundleIdentifier</key><string>com.example.toy</string><key>CFBundleExecutable</key><string>Toy</string><key>CFBundlePackageType</key><string>APPL</string></dict></plist>" > $WORK/root/Users/bare/Applications/Toy.app/Contents/Info.plist
one() { d=$out/$1; mkdir -p $d; rm -f $d/*.ask $d/*.json*; echo '{"leave":"^$","leave name":"^$","most":40,"seconds":15,"undo":true}' > $d/explore.json; (sleep 0.5; printf 'explore explore.json' > $d/1.ask) & shift; HOME=/Users/bare env "$@" WITNESS=$d timeout 25 $p > $d/log 2>&1 & k=$!; for i in $(seq 100); do sleep 0.25; grep -qs '"end":' $d/explored.jsonl && break; done; kill $k 2>/dev/null || true; }
for f in "good X=1" "nosave FAULT=nosave" "wrong FAULT=wrong" "noundo FAULT=noundo" "badundo BADUNDO=1"; do one $f; done; wait; python3 farm/safe.py toy "$out"
