#!/usr/bin/env bash
# devbuild.sh configure | build TARGET...: quick rebuilds of single parts from src/darling-work, with the package's own compilers.
L=$(cd "$(dirname "$0")" && pwd -P); export L  # the real path: another name for the same folder would build everything again
export SRC=$L/src/darling-work B=$L/devbuild
# LAB/build-shell.sh: a lab that was made by cloud/from-source.sh, on a machine that can't fetch the nightly, which the package's own shell begins with
in_shell() { [[ ! -x $L/build-shell.sh ]] || { nice -n 10 "$L/build-shell.sh" bash -euo pipefail "$@"; return; }; nice -n 10 nix develop --impure --file "$L/suite/darling.nix" --argstr src "$L/src/work" --argstr nixpkgs "${MACLAB_NIXPKGS:-$(jq -r .pinned_nixpkgs /etc/maclab-store/runtime.json)}" shell --command bash -euo pipefail "$@"; }
case $1 in
configure) if [[ -x $L/build-shell.sh ]]; then
    here=$L/src/work/lab; LAB=$L in_shell "$here/cloud/from-source-configure.sh"; LIGHT=${LIGHT-1} LAB=$L "$here/mac-suite/tools/compile-cache.sh" "$B.tools"; exit; fi
  macho=$(readlink -f "$L/builds/keep-downloads/macho"); export macho; in_shell "$L/devconfigure.sh" && { LAB=$L "${TOOLS:-$L/src/work/lab/mac-suite/tools}/compile-cache.sh" "$B.tools" || echo "no compile cache: builds work, but start from nothing"; } ;;  # out here, where Nix is
build) shift  # through lab.ninja (tools/stable.py): what links to a library is only linked again if the library's names changed; PLAIN_NINJA=1 without that
  export STABLE=${TOOLS:-$L/src/work/lab/mac-suite/tools}/stable.py PYTHON; PYTHON=$(readlink -f "$L/tools/bin/python3")
  if [[ -z ${PLAIN_NINJA:-} && -e $STABLE ]]; then
    in_shell -c 'export NIX_ENFORCE_PURITY=0; [[ -e $B/lab.ninja ]] || "$PYTHON" -I "$STABLE" ninja "$B"; ninja -j${JOBS:-3} -C "$B" -f lab.ninja "$@"' build "$@"
  else
    in_shell -c 'export NIX_ENFORCE_PURITY=0; ninja -j${JOBS:-3} -C "$B" "$@"' build "$@"
  fi ;;
esac
