#!/bin/bash
# run.sh TEST.m|TEST.o [ARGUMENT...]: compiles a program for the guest and runs it on Darling's own libraries, here, in a plain Linux process. FLAGS="..." for the compiler, LIBS=base without AppKit, LIMIT=20 seconds, BARE_VERBOSE=1 or 2 says what is missing,
# BARE_SDK=15 for an app of macOS 15's age, BARE_SCREEN=1440x900x2, BARE_PICTURES=folder writes each window that is drawn as a picture. FIRST compile what you changed: cc.py AppKit_obj (0.5 to 3 s).
set -euo pipefail; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"; s=$1; shift; n=$(basename "${s%.*}"); o=$WORK/t/$n.o
case $s in *.o) o=$s ;; *) "$here/guest.sh" "$s" "$o" ${FLAGS:-} ;; esac; case $s in *.o) ;; *) export SOURCE=$s ;; esac; p=$(python3 "$here/world.py" "/Users/bare/bin/$n" "$o")
XDG_CACHE_HOME=$WORK/cache HOME=/Users/bare exec timeout "${LIMIT:-20}" "$p" "$@"
