#!/usr/bin/env bash
# server_compare.sh MODE [SECONDS] [LANES]: server_memory.py with the same work on three builds at once, each in a sandbox with a memory limit:
#   upstream   Darling's own source, none of our patches        patched    our package 548b0140
#   new        the same package with the parts in devparts/
# SERVER_MEMORY_FS=copy|overlayfs: how the Mac folder is made. Parts laid over the package only work with copy.
# BUILDS="patched new": only those. Prints one line for each build and way of ending.
set -u; L=$(cd "$(dirname "$0")/.." && pwd); export WIDTH_SHOWN=4000 LIMIT=${LIMIT:-100} MACLAB_MEMORY=${MACLAB_MEMORY:-3G} LINES_SHOWN=3000 SWOLLEN_MB=${SWOLLEN_MB:-400}
export MACLAB_PASS="SERVER_MEMORY_BUILD SERVER_MEMORY_APP SERVER_MEMORY_FS SERVER_MEMORY_WORK SWOLLEN_MB" SERVER_MEMORY_APP=${SERVER_MEMORY_APP:-} SERVER_MEMORY_FS=${SERVER_MEMORY_FS:-copy} SERVER_MEMORY_WORK=${SERVER_MEMORY_WORK:-}
out=$(mktemp -d "${TMPDIR:-/tmp}/compare.XXXXXX")
one() { # NAME PACKAGE PARTS
  export SERVER_MEMORY_BUILD=$1 BUILD=$L/builds/$2
  if [[ $3 == yes ]]; then export MACLAB_PARTS=$L/devparts; else unset MACLAB_PARTS; fi
  "$L/suite/debug.sh" server_memory.sh "${@:4}" > "$out/$1" 2>&1; }
for b in ${BUILDS:-upstream patched new}; do case $b in upstream) p=(official no);; patched) p=(548b0140 no);; new) p=(548b0140 yes);; esac; one "$b" "${p[@]}" "$@" & sleep 1; done; wait
for b in ${BUILDS:-upstream patched new}; do
  grep -a "SWOLLEN\|Traceback\|Error" "$out/$b"; grep -a '^{"build"' "$out/$b" | tail -1 || echo "$b: NO RESULT"; done
[[ -n ${KEEP:-} ]] && cp -r "$out" "$KEEP"; rm -rf "$out"
