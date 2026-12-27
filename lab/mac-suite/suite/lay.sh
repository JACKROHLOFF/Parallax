#!/usr/bin/env bash
# lay.sh TARGET...: lay parts built in devbuild/ into devparts/ (or PARTS_TO), for debug.sh (MACLAB_PARTS).
set -euo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P)
export MACLAB_PARTS=${PARTS_TO:-$L/devparts} MACLAB_DARLING_TREE=$L/src/darling-work
rm -rf "$MACLAB_PARTS"; mkdir "$MACLAB_PARTS"
for t; do  # TARGET, or TARGET=PLACE for a part no patch lists yet
  place=${t#*=}; [[ $t == *=* ]] && t=${t%%=*} || place=$(jq -r --arg t "$t" '[.patches[].parts[$t] // empty][0] // empty' "$L/src/work/desktop-config/nixos/darling-upstream.json")
  [[ -n $place ]] || { echo "INVALID: no patch lists $t" >&2; exit 3; }
  if [[ ! -e $L/devbuild/$t && -f $L/src/darling-work/$t ]]; then install -Dm644 "$L/src/darling-work/$t" "$MACLAB_PARTS/$place"; continue; fi  # a file from the source
  install -D "$L/devbuild/$t" "$MACLAB_PARTS/$place"
  if [[ $(head -c 4 "$L/devbuild/$t") == $'\x7fELF' ]]; then  # as package.nix does: also the libraries it opens by name
    elf=$(ls -d /nix/store/*patchelf-0*/bin/patchelf | head -1) old=$(readlink -f "${BUILD:-$L/builds/99e24790}/darling")/opt/$place
    "$elf" --set-rpath "$("$elf" --print-rpath "$L/devbuild/$t"):$("$elf" --print-rpath "$old")" "$MACLAB_PARTS/$place"
    if [[ $place == */mldr ]]; then install -D "$MACLAB_PARTS/$place" "$MACLAB_PARTS/libexec/darling/bin/mldr"; fi
  fi
done
"$L/tools/bin/python3" -I "$L/src/work/desktop-config/nixos/darling/framework-plists.py" "$L/devbuild" "$MACLAB_PARTS.new" >/dev/null  # new files, not in the package yet
OVER=$(readlink -f "${BUILD:-$L/builds/99e24790}/darling")/opt bash "$L/src/work/desktop-config/nixos/darling/add-files.sh" "$MACLAB_PARTS.new" "$MACLAB_PARTS"; rm -rf "$MACLAB_PARTS.new"
