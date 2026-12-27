#!/bin/bash
# from-source-whole.sh: from a source with Swift in it (from-source.sh, swift.sh) to one Darling with everything, LAB/parts-whole, in the order that works. About 40 minutes with 4 processors; can be run again.
# Three traps that cost an evening on 26 December 2026: the package is installed before Swift is built, so it has no libswiftCore; the factory looks for the installed Darling under builds/official-darling;
# some generated parts (AppKit!) stop because a framework that comes later brings their header. A Darling without them starts apps and does a part of what it should, and nothing says so.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); dev=$(dirname "$here"); export LAB=${LAB:-/srv/lab}; cd "$LAB" || exit 1; mkdir -p loop
say() { echo "$(date -u +%T) $*"; }
say build; "$here/dev.sh" whole -k0 all || true; grep -q '^build ended' scratch/dev-whole.log || exit 1
grep '^FAILED' scratch/dev-whole.log | sed 's/^FAILED: *//; s/^\[code=[0-9]*\] *//; s/ *$//' | sort -u > loop/never-built
if grep -v '^src/external/darlingserver/tests/' loop/never-built; then say "these don't build: stopped"; exit 1; fi
say install; "$here/from-source.sh" install || exit 1
say lay; PARTS=$LAB/parts-dev FACTORY=0 bash "$here/lay.sh" | tail -2; bash "$here/links.sh" "$LAB/parts-dev" || exit 1
# shellcheck disable=SC1091
source "$LAB/cloud-env.sh"; bash "$here/engines.sh" "$LAB/parts-dev" 2>&1 | tail -1
say whole; bash "$here/whole.sh" dev 2>&1 | cut -c1-240
mapfile -t stopped < <(sed -nE 's/^(\S+): STOPPED.*/\1/p' scratch/whole-objc.log | sort -u)
say "once more: ${stopped[*]}"; export PARTS=$LAB/parts-whole
((${#stopped[@]} == 0)) || (cd "$dev/factory/objc" && AT_ONCE=2 JOBS=2 ASK=0 python3 -B assemble.py again "${stopped[@]}") > scratch/again-objc.log 2>&1
grep -h -A2 'STOPPED' scratch/again-objc.log | cut -c1-240; bash "$here/links.sh" "$PARTS"; chown -R lab "$PARTS"
grep -q '^AppKit: laid down' scratch/whole-objc.log scratch/again-objc.log || { say "AppKit has no generated half: don't measure this"; exit 1; }
swift=$(grep -c 'names more' scratch/whole-swift.log); say "ready: $PARTS, $swift Swift frameworks"; ((swift >= 80))
