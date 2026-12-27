#!/bin/bash
# new.sh: from Darling's source to a process that runs its Foundation and AppKit, in about 2 minutes on 4 processors. No build of Darling, no container, no installation. TREE and WORK as in env.sh. Again after a change of the tree: a few seconds.
# Needs clang, cmake, g++ and python3, FreeType's headers, and the libraries of ICU 74, libxml2, libpng, zlib, SQLite and fontconfig as Ubuntu 24.04 has them.
set -euo pipefail; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"
[[ -s $WORK/cfg/compile_commands.json || -s $WORK/index.json ]] || { python3 "$here/mend.py"; "$here/configure.sh" "$TREE" "$WORK"; }
mkdir -p "$WORK/xinc"; for d in X11 GL EGL KHR; do [[ ! -d /usr/include/$d ]] || ln -sfn /usr/include/$d "$WORK/xinc/$d"; done
python3 "$here/lay.py"; python3 "$here/cc.py"
"$here/build.sh"
echo "ready: $here/run.sh TEST.m"
