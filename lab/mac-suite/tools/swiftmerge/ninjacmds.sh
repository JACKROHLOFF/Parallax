#!/usr/bin/env bash
# ninjacmds.sh build > $LAB/scratch/swiftui-cmds.txt: the commands that would build SwiftUI, which tc.py and tcc.py take their flags from. Again after each devbuild.sh configure that changed flags.
L=${LAB:-$HOME/maclab-darling-lab}; export L
export SRC=$L/src/darling-work B=$L/devbuild
in_shell() { nice -n 19 nix develop --impure --file "$L/suite/darling.nix" --argstr src "$L/src/work" --argstr nixpkgs "${MACLAB_NIXPKGS:-$(jq -r .pinned_nixpkgs /etc/maclab-store/runtime.json)}" parts --command bash -euo pipefail "$@"; }
case $1 in
configure) macho=$(readlink -f "$L/builds/keep-downloads/macho"); export macho; in_shell "$L/devconfigure.sh" ;;
build) shift; in_shell -c 'export NIX_ENFORCE_PURITY=0; ninja -C "$B" -t commands swiftSwiftUI' build "$@" ;;
esac
