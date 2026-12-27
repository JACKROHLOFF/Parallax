#!/bin/bash
# lab.sh STEP...: a Darling of ours built from source, for the runtime tests, on a machine that can reach only github.com and cache.nixos.org
# (cloud/new.sh needs Darling's nightly server and swift.org as well; where those can be reached, use that lab and skip this).
#   source     Darling at the base of unfinished/rebase-*, with those patches and factory/source on top: LAB/src/darling-work (src/darling-base: untouched)
#   configure  build files. COMPONENTS=cli (default: the system, Foundation, the command line; no windows), or cli,gui_frameworks
#   build      everything of COMPONENTS that can be built, and installed into LAB/rt/COMPONENTS (a second Darling must not lie elsewhere: it knows its place by its path; see RT_LAY in guest.sh)
# No Swift in it: what needs Swift isn't tested here. TREE=darling-base builds the untouched one. LAB: default /srv/lab. Root and Nix needed.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); dev=$(dirname "$here"); LAB=${LAB:-/srv/lab}; TREE=${TREE:-darling-work}; COMPONENTS=${COMPONENTS:-cli}
name=${COMPONENTS//,/+}; [[ $TREE == darling-work ]] || name+=-$TREE
export SRC=$LAB/src/$TREE B=$LAB/build-$name OUT=$LAB/rt/$name COMPONENTS
pinned=1d060086d60cb76a40cf37109f979d88a5bd6396 old=ac62194c3917d5f474c1a844b6fd6da2db95077d  # the second only for FUSE 2
mkdir -p "$LAB"/{src,scratch,rt}
shell() { nix-shell "$here/shell.nix" --argstr nixpkgs "$LAB/nixpkgs" --argstr nixpkgsOld "$LAB/nixpkgs-old" --run "$1"; }
fetch() { [[ -e $2/default.nix ]] || { mkdir -p "$2"; git -C "$2" init -q; git -C "$2" fetch -q --depth 1 https://github.com/NixOS/nixpkgs "$1"; git -C "$2" checkout -q FETCH_HEAD; }; }
step_source() {
  fetch $pinned "$LAB/nixpkgs"; fetch $old "$LAB/nixpkgs-old"
  local pins; pins=$(echo "$dev"/unfinished/rebase-*); local full; full=$(sed -nE 's/.*`([0-9a-f]{40})`.*/\1/p' "$pins/README.md" | head -1)
  [[ -e $LAB/src/darling-base/CMakeLists.txt ]] || bash "$dev/../nixos/darling/get-source.sh" https://github.com/darlinghq/darling.git "$full" "$LAB/src/darling-base"
  [[ ! -e $LAB/src/darling-work ]] || return 0
  cp -al "$LAB/src/darling-base" "$LAB/src/darling-new"  # links: patches write new files and leave the old ones alone
  python3 "$dev/cloud/apply.py" "$pins" "$LAB/src/darling-new"
  for p in "$dev"/factory/source/*.patch; do patch -d "$LAB/src/darling-new" -p1 -s -f --no-backup-if-mismatch < "$p" || echo "doesn't fit: ${p##*/}"; done
  mv "$LAB/src/darling-new" "$LAB/src/darling-work"
}
step_configure() { shell "bash '$here/configure.sh'"; }
# Some parts can't be built here: Kerberos (its source is left out by get-source.sh) and what hangs on it, some of the server's own tests. ninja goes on past them.
step_build() {
  shell "export NIX_ENFORCE_PURITY=0; ninja -k0 -C '$B' ${NINJA:-} > '$LAB/scratch/build-$name.log' 2>&1; true"
  grep '^FAILED' "$LAB/scratch/build-$name.log" | sed 's/.*] *//' | cut -d/ -f1-3 | sort | uniq -c || true
  python3 "$here/install.py" "$B" "$B.install"
  shell "cmake -DCMAKE_INSTALL_PREFIX='$OUT' -P '$B.install/cmake_install.cmake' > '$LAB/scratch/install-$name.log' 2>&1 && bash '$here/finish.sh' '$OUT'"
}
for s; do "step_$s"; done
