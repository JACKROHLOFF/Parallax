#!/bin/bash
# build.sh TREE COMPONENTS [TARGET...]: configures (once for each set of components) and builds LAB/src/TREE; installs into LAB/rt/TREE (NO_INSTALL=1: not).
# Every tree is built at one and the same path (AS, default comb; bind mounts of this command alone): so ccache knows what two trees share, and each result runs in the place of LAB/rt/comb (guest.sh with RT=LAB/rt/comb RT_LAY=LAB/rt/TREE).
set -euo pipefail
export LAB=/srv/lab; TREE=$1; AS=${AS:-comb}
if [[ $TREE != "$AS" && -z ${LAID:-} ]]; then
  mkdir -p "$LAB"/{b,rt}/"$TREE"
  exec unshare -m bash -c 'export LAID=1; mount --make-rprivate /; for d in src b rt; do mount --bind "$LAB/$d/$1" "$LAB/$d/$0"; done; shift; exec bash "$@"' "$AS" "$TREE" "$(readlink -f "$0")" "$@"
fi
P=$(cd "$(dirname "$(readlink -f "$0")")/../../runtime" && pwd -P); export COMPONENTS=$2; shift 2; export SRC=$LAB/src/$AS B=$LAB/b/$AS OUT=$LAB/rt/$AS CCACHE_COMPILERCHECK=content CCACHE_BASEDIR=$LAB CCACHE_NOHASHDIR=1 CCACHE_MAXSIZE=12G CCACHE_SLOPPINESS=time_macros,include_file_mtime,include_file_ctime
mkdir -p "$B"; sh_() { nix-shell "$P/shell.nix" --argstr nixpkgs "$LAB/nixpkgs" --argstr nixpkgsOld "$LAB/nixpkgs-old" --run "$1"; }
[[ $(cat "$B/.components" 2>/dev/null) == "$COMPONENTS" ]] || { sh_ "bash '$P/configure.sh'"; echo "$COMPONENTS" > "$B/.components"; }
sh_ "export NIX_ENFORCE_PURITY=0; ninja -k0 -C '$B' ${NINJA:-} $* > '$LAB/scratch/b-$TREE.log' 2>&1; echo ninja \$?"
grep '^FAILED' "$LAB/scratch/b-$TREE.log" | grep -v MITKerberosShim | sed 's/.*] *//' | cut -c1-140 | sort | uniq -c | head -30 || true
[[ -n ${NO_INSTALL:-} ]] || { python3 "$P/install.py" "$B" "$B.install"; sh_ "cmake -DCMAKE_INSTALL_PREFIX='$OUT' -P '$B.install/cmake_install.cmake' > '$LAB/scratch/i-$TREE.log' 2>&1 && bash '$P/finish.sh' '$OUT'"; }
