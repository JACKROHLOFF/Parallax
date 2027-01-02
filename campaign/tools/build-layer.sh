#!/bin/bash
# build-layer.sh NAME: all accepted repairs on a fresh layer, built by Darling's own build system
n=$1; cd /srv/camp; sudo rm -rf out/layers/$n
bash layer.sh $n 'date +%T; for s in java segues binding $(cat /out/extra.txt 2>/dev/null); do python3 /out/tools/$s.py || exit 1; done; python3 /out/tools/applyans.py /out/ans/b01.a3.md /out/ans/b03.a1n.md $(cat /out/list.txt); cp /out/applied.json /out/applied-'$n'.json; python3 /out/tools/quiet.py "NS_EXTRA\(NSTableView"; cd /srv/fresh/build; ninja -k0 -j14 src/startup/mldr/mldr $(cat /out/targets.txt) > /out/build-'$n'.log 2>&1; echo rc=$?; date +%T; grep -c "^FAILED" /out/build-'$n'.log'
