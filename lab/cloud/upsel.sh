#!/bin/bash
# upsel.sh NAME... : is a method with this first part implemented in Darling's newest sources
cd "${LAB:-/srv/lab}"/upstream-watch-git || exit
for n in "$@"; do
  hit=
  for r in darling-cocotron darling-foundation darling-cfnetwork darling; do
    h=$(git -C "$r" grep -lE "^[-+] ?\([^)]*\)? ?\*?\)? ?\(?[^;]*\b$n\b[^;]*(\{|$)" refs/watch/main -- '*.m' '*.mm' ':!*tests*' 2>/dev/null | head -2 | sed 's/.*://' | tr '\n' ' ')
    [[ $h ]] && hit+="$r: $h"
  done
  echo "$n -> ${hit:-NONE}"
done
