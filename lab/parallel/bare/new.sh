#!/bin/bash
# new.sh: from Darling's source to a process that runs its Foundation and AppKit, in about 2 minutes on 4 processors. No build of Darling, no container, no installation. TREE and WORK as in env.sh. Again after a change of the tree: a few seconds.
# Needs clang, cmake, g++ and python3, FreeType's headers, and the libraries of ICU 74, libxml2, libpng, zlib, SQLite and fontconfig as Ubuntu 24.04 has them.
set -euo pipefail; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"
# Darling's own list of files is asked for again when one of its build files is newer than the one we have: after a pull there are files that the old list doesn't know.
list=$WORK/cfg/compile_commands.json; [[ -s $list ]] || list=$WORK/index.json
if [[ ! -s $list || ( -s $WORK/cfg/compile_commands.json && -n $(find "$TREE/src" "$TREE/cmake" "$TREE/CMakeLists.txt" \( -name CMakeLists.txt -o -name '*.cmake' \) -newer "$list" -print -quit) ) ]]; then python3 "$here/mend.py"; "$here/configure.sh" "$TREE" "$WORK"; fi
mkdir -p "$WORK/xinc"; for d in X11 GL EGL KHR; do [[ ! -d /usr/include/$d ]] || ln -sfn /usr/include/$d "$WORK/xinc/$d"; done
python3 "$here/lay.py"; python3 "$here/cc.py"
"$here/build.sh"
echo "ready: $here/run.sh TEST.m"
