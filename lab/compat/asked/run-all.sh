#!/bin/bash
# run-all.sh [NAME...]: on a Mac, runs every program here that macOS hasn't answered yet (or those named) and writes NAME.macos beside it. AGAIN=1: also those with an answer. Nothing needs administrator rights. A program that brings a window to the front is left out unless WINDOWS=1: such programs belong into the macOS machine (mac-host/mac), not onto the screen of whoever works here.
# The first comment line of a program with "clang" in it says how it is built. A program that takes longer than 120 seconds is ended and stands as failed.
set -uo pipefail
cd "$(dirname "$0")" || exit 1
[[ $(uname) == Darwin ]] || { echo "this needs macOS" >&2; exit 2; }
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
version=$(sw_vers -productVersion); names=("$@")
if (( ${#names[@]} == 0 )); then for f in *.m *.c; do names+=("${f%.*}"); done; fi

for name in "${names[@]}"; do
  source=$name.m; [[ -e $source ]] || source=$name.c
  if [[ -z ${AGAIN:-} ]] && [[ -e $name.macos || -e $name.macos.xz ]]; then continue; fi
  if [[ -z ${WINDOWS:-} ]] && grep -qE 'makeKeyAndOrderFront|orderFront|activateIgnoringOtherApps|runModal|WindowGroup' "$source"; then echo "$name: shows a window (WINDOWS=1 runs it here)"; continue; fi
  flags=$(grep -m1 -oE 'clang .*' "$source" | sed -E 's/^clang //; s/ -o .*//; s/[^ ]+\.(m|c)( |$)//g')
  [[ -n $flags ]] || flags="-framework Cocoa"
  # shellcheck disable=SC2086
  if ! clang -w $flags "$source" -o "$work/$name" 2> "$work/errors"; then echo "$name: doesn't compile: $(grep -m1 error: "$work/errors")"; continue; fi
  perl -e 'alarm 120; exec @ARGV' "$work/$name" > "$work/out" 2> "$work/errors"; code=$?
  if (( code != 0 )) && [[ ! -s $work/out ]]; then echo "$name: ended with $code: $(tail -1 "$work/errors")"; continue; fi
  { echo "# macOS $version, $(uname -m)"; sed "s|$HOME|~|g; s|/private/var/folders/[^/]*/[^/]*|TMP|g; s|/var/folders/[^/]*/[^/]*|TMP|g" "$work/out"; } > "$name.macos"
  echo "$name: $(wc -l < "$name.macos" | tr -d ' ') lines$( (( code == 0 )) || echo ", ended with $code")"
done
