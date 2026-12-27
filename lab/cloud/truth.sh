#!/bin/bash
# truth.sh GROUP CLASS[,CLASS...] [LIBRARY...]: builds the libraries that were changed (as try.sh does), asks Darling everything that genuine macOS was asked about these classes (compat/calls) and says what still differs. Seconds.
#   truth.sh GROUP all: every class; says also what has got worse since the last time that this was accepted (compat/calls/agree), ACCEPT=1 accepts the state of now
# The list of the calls is made from open sources (compat/calls/survey_open.py), so no Mac is needed; SURVEY=FILE: the one that compat/survey.py makes on a Mac.
#   SHEET=1: with the sources of what differs (compat/calls/sheet.py; its variables)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); D=$(dirname "$here"); C=$D/compat/calls
LAB=${LAB:-/srv/lab}; source "$LAB/cloud-env.sh"; export LAB; cd "$LAB"; group=$1 classes=$2; shift 2
export BUILD=${BUILD:-$LAB/builds/all95-lab} MACLAB_PARTS=${PARTS:-$LAB/parts-dev}; a=${ARCH:-x86_64}
if (($#)); then PARTS=$MACLAB_PARTS bash "$here/try.sh" "$(IFS=,; echo "$*")"; fi
if [[ -z ${SURVEY:-} ]]; then
  SURVEY=$LAB/scratch/survey-open.tsv; [[ -d $LAB/scratch/shape/generated ]] || "$D/compat/shape/get.sh" "$LAB/scratch/shape" > /dev/null
  if [[ ! -s $SURVEY || $C/survey_open.py -nt $SURVEY || $D/compat/shape/facts.py -nt $SURVEY ]]; then python3 -B "$C/survey_open.py" "$LAB/scratch/shape/generated" > "$SURVEY.new"; mv "$SURVEY.new" "$SURVEY"; fi
fi
place=$LAB/probes/calls-$group-$a; sum=$(cat "$C"/{generate.py,pools.py,runtime.m} "$SURVEY" | md5sum)
if [[ ! -x $place/$group-$a || $(cat "$place/sum" 2>/dev/null) != "$sum" ]]; then
  rm -rf "$place"; mkdir -p "$place"; python3 -B "$C/generate.py" "$SURVEY" "$group" "$place"
  # the answers of macOS are kept by the numbers of the calls: another list would compare apples with pears
  grep -qF "$(md5sum < "$place/$group.cases" | cut -d' ' -f1)" "$C/macos/$group.cases.md5" || echo "CAREFUL: these calls aren't numbered as the ones that macOS was asked; compat/calls/slips.py says where they differ" >&2
  "$LAB/suite/guest_build.sh" "$a" "$place/$group-$a" 11.0 "$place/$group.m"; echo "$sum" > "$place/sum"; chmod -R a+rX "$place"
fi
out=$LAB/scratch/truth; mkdir -p "$out"; run=$LAB/runs/truth-$$
[[ $classes == all ]] && unset CLASSES || export CLASSES=$classes
chown -R lab "$out" 2>/dev/null || true
MACLAB_PASS="PARTS FROM TO CLASSES" PARTS=${PARALLEL:-6} "$here/as-lab.sh" env ${CLASSES:+CLASSES="$CLASSES"} PARTS="${PARALLEL:-6}" LIMIT="${LIMIT:-600}" MACLAB_RUN="$run" MACLAB_PASS="PARTS FROM TO CLASSES" "$LAB/suite/debug_keep.sh" calls.sh "/probes/$(basename "$place")" "$group-$a" > "$out/$group.said" 2>&1 || { tail -5 "$out/$group.said"; exit 1; }
grep -h "cases," "$run".log "$out/$group.said" 2>/dev/null | tail -1
if [[ $classes == all ]]; then cat "$run/$group-$a.tsv" > "$out/$group-$a.tsv"; else  # the new answers take the place of the old ones
  python3 - "$out/$group-$a.tsv" "$run/$group-$a.tsv" <<'P'
import os, sys
old = dict(l.split("\t", 1) for l in open(sys.argv[1], encoding="utf-8", errors="replace")) if os.path.exists(sys.argv[1]) else {}
old |= dict(l.split("\t", 1) for l in open(sys.argv[2], encoding="utf-8", errors="replace"))
open(sys.argv[1], "w", encoding="utf-8").writelines(f"{k}\t{v}" for k, v in sorted(old.items(), key=lambda x: int(x[0])))
P
fi
python3 -B -c "import sys, pathlib; sys.path.insert(0, '$LAB/suite'); import maclab; maclab.clean(pathlib.Path('$run'))"; rm -f "$run".log
cp "$place/$group.cases" "$out/"
if [[ $classes == all ]]; then AGREE=$C/agree/$group-$a.txt TOP=${TOP:-0} python3 -B "$C/against.py" "$group" "$out/$group-$a.tsv"
elif [[ -n ${SHEET:-} ]]; then python3 -B "$C/sheet.py" "$group" "$out/$group-$a.tsv" "$classes"
else CLASS=$classes AGREE=$C/agree/$group-$a.txt TOP=${TOP:-60} SHOWN=${SHOWN:-2} python3 -B "$C/against.py" "$group" "$out/$group-$a.tsv"; fi
