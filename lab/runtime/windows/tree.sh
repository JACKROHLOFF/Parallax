#!/bin/bash
# tree.sh: the source for a Darling with windows: LAB/src/darling-gui = darling-work (lab.sh source) with factory/source 13 to 18 of the bug report's branch on top. Links; patches write new files.
# UNFINISHED: configured on 25 December 2026, build stopped by the owner's word at step 6,983 of 29,148, no failure until then. Not in it: unfinished/in-work/merged.tar.xz, whose build lists name
# files that the repository lacks (bugs/runtime-saved-source-incomplete.md), the factory's generated frameworks (factory/objc/written), Swift, WebKit.
set -euo pipefail; LAB=${LAB:-/srv/lab}; dev=${DEV:-$(cd "$(dirname "$0")/../.." && pwd -P)}  # DEV: a checkout's lab that has patches 13 to 18
[[ ! -e $LAB/src/darling-gui ]] || { echo "there already"; exit 0; }
cp -al "$LAB/src/darling-work" "$LAB/src/darling-gui"
for p in "$dev"/factory/source/1[3-8]*.patch; do patch -d "$LAB/src/darling-gui" -p1 -s -f --no-backup-if-mismatch < "$p"; done
