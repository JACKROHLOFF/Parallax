#!/bin/bash
# build.sh configure        prepare a build of the checkout (once)
# build.sh put TARGET...    build parts and lay them over the ones in the test Mac folder; Mac apps running there stop
#
# A TARGET is what ninja calls it, as in darling-upstream.json: src/external/cocotron/AppKit/AppKit. Changing one file and
# trying it takes seconds this way; the whole package takes a full build. MACDIR lies over DARLING. Delete MACDIR to be back
# at exactly that package.
. "$(dirname "$0")/env.sh"
inside() { # with the compilers and libraries of the package's own build
  "${NIX[@]}" --extra-experimental-features flakes develop --impure --file "$DEV/tools.nix" parts --command bash -euo pipefail "$@"
}
case ${1:-} in
  configure)
    macho=$("${NIX[@]}" build --impure --no-link --print-out-paths --file "$DEV/tools.nix" parts.macho) || exit 1
    export macho DEV
    inside "$DEV/configure.sh"
    ;;
  put)
    shift
    "$DARLING/bin/darling" shutdown > /dev/null 2>&1
    inside -c 'export NIX_ENFORCE_PURITY=0; ninja -C "$DARLING_BUILD" "$@"' build "$@" || exit 1
    for target; do
      place=$(python3 "$DEV/patches.py" place "$target") || exit 1
      mkdir -p "$(dirname "$MACDIR/$place")"
      cp --remove-destination "$DARLING_BUILD/$target" "$MACDIR/$place"
      echo "$place"
    done
    ;;
  *) sed -n '2,3s/^# //p' "$0" >&2; exit 2 ;;
esac
