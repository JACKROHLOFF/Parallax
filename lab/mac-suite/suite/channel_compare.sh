#!/usr/bin/env bash
# channel_compare.sh ENDING [SECONDS] [LANES]: channel_ends.py on three builds at once, each in a sandbox with a memory limit; see server_compare.sh.
set -u; L=$(cd "$(dirname "$0")/.." && pwd); export LIMIT=${LIMIT:-80} MACLAB_MEMORY=${MACLAB_MEMORY:-3G} LINES_SHOWN=3000 WIDTH_SHOWN=4000 SWOLLEN_MB=${SWOLLEN_MB:-400} MACLAB_PASS="SERVER_MEMORY_BUILD SWOLLEN_MB"
out=${KEEP:-$(mktemp -d "${TMPDIR:-/tmp}/compare.XXXXXX")}; mkdir -p "$out"
for b in ${BUILDS:-upstream patched new}; do
  case $b in upstream) p=official parts=;; patched) p=548b0140 parts=;; new) p=548b0140 parts=$L/devparts;; fixed) p=548b0140 parts=$L/fixedparts;; esac
  ( export SERVER_MEMORY_BUILD=$b BUILD=$L/builds/$p; if [[ -n $parts ]]; then export MACLAB_PARTS=$parts; else unset MACLAB_PARTS; fi; [[ $1 == stopped ]] && export SWOLLEN_MB=120 MACLAB_PARTS=$("$L/suite/spy.sh" "$BUILD" "$parts"); "$L/suite/debug.sh" channel_ends.sh "$@" > "$out/$b" 2>&1 ) & done; wait
for b in ${BUILDS:-upstream patched new}; do grep -a "SWOLLEN\|^SPY\|Traceback\|Error" "$out/$b"; grep -a '^{"build"' "$out/$b" | tail -1 || echo "$b: NO RESULT"; done
