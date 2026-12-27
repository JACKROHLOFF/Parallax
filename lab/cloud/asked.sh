#!/bin/bash
# asked.sh [NAME...]: the questions that genuine macOS answered once (compat/asked, asked with mac-host/both), put to Darling again. Says which of them it answers otherwise. No Mac needed.
# asked.sh one FILE [ARG...]: builds LAB/probes/FILE for Darling, runs it and prints what it said
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd); D=$(dirname "$here"); export LAB=${LAB:-/srv/lab}; source "$LAB/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab}; cd "$LAB"
one() { # FILE ARG...: says what it said, then "ended N"
  local f=$1 n=${1%.*} out=$LAB/scratch/asked/${1%.*}; shift; rm -rf "$out"; mkdir -p "$out"
  if [[ $f == *.swift ]]; then "$here/swb.sh" "probes/$f" "probes/$n" > "$out/build.txt" 2>&1; else "$LAB/suite/guest_build.sh" "$ARCH" "probes/$n" 14.0 "probes/$f" > "$out/build.txt" 2>&1; fi || { echo "not built:"; grep -E "error|undefined" "$out/build.txt" | head -8; return 1; }
  chmod a+rx "probes/$n"; ERRORS_APART=1 SAID=0 bash "$here/guest.sh" "$out" "/probes/$n" "$@" > /dev/null 2>&1; [[ -e $out/said.txt ]] || { tail -5 "$out/log.txt"; return 1; }; sed "s/^ended with \(.*\) after .*/ended \1/" "$out/said.txt"; tail -5 "$out/errors.txt" 2>/dev/null | cut -c1-300 | sed "s/^/! /"
}
if [[ ${1:-} == one ]]; then shift; one "$@"; exit; fi
bad=0 all=0; names=("$@"); ((${#names[@]})) || for m in "$D"/compat/asked/*.macos; do names+=("$(basename "$m" .macos)"); done
for n in "${names[@]}"; do
  f=$(ls "$D/compat/asked/$n".{m,swift} 2>/dev/null | head -1); cp "$f" probes/; ((all++))
  if d=$(diff <(cat "$D/compat/asked/$n.macos") <(one "$(basename "$f")" | grep -v '^! ')); then echo "same  $n"; else ((bad++)); echo "OTHER $n"; grep '^[<>]' <<< "$d" | head -"${SHOWN:-12}" | sed 's/^</  macOS  /; s/^>/  Darling/' | cut -c1-220; fi
done
echo "$((all - bad)) of $all questions are answered as on macOS"; ((!bad))
