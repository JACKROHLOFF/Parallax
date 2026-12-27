#!/usr/bin/env bash
# try.sh CASES TARGET...: test parts built in devbuild/ laid over the build in builds/99e24790. TARGET as in darling-upstream.json.
set -euo pipefail
L=$(cd "$(dirname "$0")/.." && pwd); cases=$1; shift
export MACLAB_PARTS=$L/devparts MACLAB_DARLING_TREE=$L/src/darling-work
rm -rf "$MACLAB_PARTS"; mkdir "$MACLAB_PARTS"
for t; do
  place=$(jq -r --arg t "$t" '[.patches[].parts[$t] // empty][0]' "$L/src/work/desktop-config/nixos/darling-upstream.json")
  [[ -n $place ]] || { echo "INVALID: no patch lists $t" >&2; exit 3; }
  install -D "$L/devbuild/$t" "$MACLAB_PARTS/$place"
  if [[ $(head -c 4 "$L/devbuild/$t") == $'\x7fELF' ]]; then  # as package.nix does: also the libraries it opens by name
    elf=$(ls -d /nix/store/*patchelf-0*/bin/patchelf | head -1) old=$(readlink -f "${BUILD:-$L/builds/99e24790}/darling")/opt/$place
    "$elf" --set-rpath "$("$elf" --print-rpath "$L/devbuild/$t"):$("$elf" --print-rpath "$old")" "$MACLAB_PARTS/$place"
    if [[ $place == */mldr ]]; then install -D "$MACLAB_PARTS/$place" "$MACLAB_PARTS/libexec/darling/bin/mldr"; fi
  fi
done
exec python3 -B "$L/suite/maclab.py" "${MODE:-smoke}" "${SOURCE:-$L/src/99e24790}" "${BUILD:-$L/builds/99e24790}" --only "$cases" ${PART:+--part "$PART"}
