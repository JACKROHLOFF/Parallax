#!/bin/bash
# every_command.sh OUT: presses every command of TextEdit's menu bar, each in a process of its own (tests/textedit-every-command.m), JOBS=3 side by side. In env.sh's setting, as textedit.sh.
here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd -P); out=${1:?folder}; mkdir -p "$out"; rm -f "$out"/*
LIST=1 "$here/textedit.sh" "$here/../tests/textedit-every-command.m" 2>/dev/null | grep -P '^\d+\t' > "$out/list"
app=$WORK/root/Applications/TextEdit.app/Contents/MacOS/TextEdit
cut -f1 "$out/list" | HOME=/Users/bare xargs -P "${JOBS:-3}" -I{} sh -c "ONE={} timeout 12 '$app' > '$out/{}' 2>&1; echo \"\$?\" > '$out/{}.end'"
while IFS=$'\t' read -r n path grey; do
  r=$(grep -a '^RESULT' "$out/$n" | head -1); e=$(cat "$out/$n.end")
  case $e in 0) ;; 124) r="RESULT$path: HANGS ${r#RESULT*:}";; *) r="RESULT$path: ENDS THE APP ($e) $(grep -a -A3 signal "$out/$n" | tr '\n' ' ' | cut -c1-160)";; esac
  echo "${r#RESULT}"; grep -aE "^(UNDO|REDO|  (was|is ) )" "$out/$n" | grep -v ": asked$" | cut -c1-900
done < "$out/list" > "$out/all"
cat "$out/all"
