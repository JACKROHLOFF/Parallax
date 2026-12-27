#!/bin/bash
# calls.sh foundation|appkit [CLASS,CLASS...]: asks Darling's own code the calls that genuine macOS answered (compat/calls: 15,554 and 17,664 of them) and says what differs, here, without a Darling: 14 s and 70 s for all on 4 processors,
# a second for a class. Shows each method that answers otherwise with macOS's answer and ours (TOP, SHOWN, ALL as in compat/calls/against.py). After a change: cc.py TARGET, then this again; "WORSE" lists what macOS's answer was before and no longer is.
set -euo pipefail; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"; group=$1; only=${2:-}; calls=$here/../../compat/calls; w=$WORK/calls; mkdir -p "$w"; export PYTHONPATH=
exec 9> "$w/lock"; flock 9  # one at a time: two share the program and the folder it writes to, and Foundation came out at 58 % instead of 81 % beside AppKit
[[ -s $w/$group.o && $w/$group.o -nt $calls/runtime.m && $w/$group.o -nt $calls/pools.py ]] || {
  g=$w/generated; [[ -d $g/.git ]] || { git init -q "$g"; git -C "$g" remote add origin https://github.com/madsmtm/objc2-generated; git -C "$g" fetch -q --depth 1 origin "$(sed -n 's/^at=//p' "$here/../../compat/shape/get.sh")"; git -C "$g" checkout -q FETCH_HEAD; }
  [[ -s $w/survey.tsv ]] || python3 "$calls/survey_open.py" "$g" > "$w/survey.tsv"; python3 "$calls/generate.py" "$w/survey.tsv" "$group" "$w"; echo "$(cut -c1-32 "$calls/macos/$group.cases.md5")  $w/$group.cases" | md5sum -c --quiet
  define=; [[ $group != appkit ]] || define=-DLAB_APPKIT; "$here/guest.sh" "$w/$group.m" "$w/$group.o" $define; }
libs=app; [[ $group != foundation ]] || libs=base
p=$(LIBS=$libs PYTHONPATH=$here python3 "$here/world.py" /Users/bare/work-calls/calls "$w/$group.o"); export HOME=/Users/bare
rm -rf "$WORK/calls/root"; cp -a "$WORK/root" "$WORK/calls/root"; sed -i "s|^root .*|root $WORK/calls/root|" "$p.list"  # the calls make files
out=$w/$group.tsv; [[ -z $only ]] || out=$w/$group-some.tsv
CLASSES=$only PARTS=${PARTS:-$(($(nproc) * 2))} python3 "$calls/drive.py" "$p" "$w/$group.cases" "$out"
CLASS=$only AGREE=$w/$group.agree python3 "$calls/against.py" "$group" "$out" "$w/$group.cases"
