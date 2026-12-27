#!/usr/bin/env bash
# hostcc.sh ARGS...: the package's own compiler, for programs that run on Linux.
L=$(cd "$(dirname "$0")/.." && pwd)
nix develop --impure --file "$L/suite/darling.nix" --argstr src "$L/src/work" --argstr nixpkgs "$(jq -r .pinned_nixpkgs /etc/maclab-store/runtime.json)" parts --command clang "$@" 2> >(grep -v 'search path entry' >&2)
