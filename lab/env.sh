# Where everything is; every script here reads this. Set a name before running a script to change it.
DEV=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export DARLING_SRC=${DARLING_SRC:-$HOME/darling-src}              # Darling's source with our patches (patches.py checkout)
export DARLING_BUILD=${DARLING_BUILD:-$DARLING_SRC-build}         # what build.sh makes from it
export DEVDIR=${DEVDIR:-${XDG_CACHE_HOME:-$HOME/.cache}/lab} # everything else these scripts make
export MACDIR=${MACDIR:-$DEVDIR/mac}                              # the test Mac folder; never ~/.darling, which holds your apps
export DARLING=${DARLING:-$(readlink -f "${XDG_STATE_HOME:-$HOME/.local/state}/ourdesktop-darling/current")}
export DPREFIX=$MACDIR DARLING_ROOTLESS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$DEVDIR"
NIX=(nix --extra-experimental-features nix-command)
if [[ ! -x $DEVDIR/tools/bin/lab-input ]]; then
  "${NIX[@]}" build --impure --out-link "$DEVDIR/tools" --file "$DEV/tools.nix" tools || exit 1
fi
export PATH=$DEVDIR/tools/bin:$PATH
if [[ -f $DEVDIR/desktop.env ]]; then . "$DEVDIR/desktop.env"; fi # the hidden desktop, if desktop.sh started it
