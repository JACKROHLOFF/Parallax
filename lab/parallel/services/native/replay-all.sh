#!/bin/bash
# replay-all.sh [FRAMEWORK]...: replay.sh for what the factory has written (factory/objc/written/*.tar.xz), several frameworks at a time: the factory's whole score without a Mac and without Darling. For a changed rule, a changed
# writer or a new recording. One line each: framework, answers that are macOS's, answers of macOS, per cent, sources that couldn't be compiled here. ERRORS=file collects why those couldn't. WORK=folder is where it builds.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); export here DARLING=${DARLING:?} DBUS_INCLUDE=${DBUS_INCLUDE:-} JOBS=1 PARTS=${PARTS:-12} objc=${FACTORY:-$here/../../../factory/objc} work=${WORK:-$(mktemp -d)} ERRORS=${ERRORS:-/dev/null}; IMMUTABLE=$work/immutable.json; export IMMUTABLE COMMON=$work/common; mkdir -p "$work"
[[ $# -gt 0 ]] || set -- $(ls "$objc/written" | sed -n 's/\.tar\.xz$//p')
one() {
  local f=$1 w=$work/$1 said; rm -rf "$w"; mkdir -p "$w/from" "$w/build"; tar -xJf "$objc/written/$f.tar.xz" -C "$w/from"
  local d; d=$(dirname "$(find "$w/from" -maxdepth 3 -type d -name src | head -1)"); [[ -f $objc/learned/$f.jsonl.xz && -d $d/src ]] || { printf '%s\t-\n' "$f"; return; }
  said=$(WORK=$w/build timeout "${LIMIT:-300}" "$here/replay.sh" "$f" "$d" 2>&1 | tail -2)
  printf '%s\t%s\n' "$(tail -1 <<< "$said" | grep -P "^$f\t" || printf '%s\t0\t0\tfailed' "$f")" "$(grep -oE '[0-9]+ not' <<< "$said" | cut -d' ' -f1)"
  grep -hm1 'error:' "$w"/build/*.err 2> /dev/null | sed "s/.*error: //; s/^/$f\t/" >> "$ERRORS"; rm -rf "$w"
}
# every framework's headers, for those that speak of each other
if [[ ! -d $work/beside ]]; then for f in "$objc"/written/*.tar.xz; do n=$(basename "$f" .tar.xz); mkdir -p "$work/beside/$n"; tar -xJf "$f" -C "$work/beside/$n" --wildcards '*include*' 2> /dev/null; done; fi; export BESIDE=$work/beside
# the first one makes what the others share
first=$1; shift; one "$first"; [[ $# -gt 0 ]] || exit 0
export -f one; printf '%s\0' "$@" | xargs -0 -P "$(nproc)" -I{} bash -c 'one {}'
