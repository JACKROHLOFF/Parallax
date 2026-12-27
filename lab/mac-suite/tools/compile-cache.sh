#!/bin/bash
# compile-cache.sh BUILD.tools: the build's compilers keep their results, so that a header that is touched, a restored tree or a patch taken back
# costs a look-up and not a compilation. devbuild.sh calls it after it wrote the compilers' wrappers; a second call changes nothing.
# With LIGHT=1, for a lab only, Objective-C is optimized less (-O1): a file of AppKit takes half the time then.
set -euo pipefail
shims=$1/shim
ccache=$(nix build --no-link --print-out-paths --impure --expr "(import ${MACLAB_NIXPKGS:-<nixpkgs>} {}).ccache.out" | head -1)/bin/ccache
for compiler in "$shims"/clang "$shims"/clang++; do
  [[ -e $compiler ]] || continue
  grep -q CCACHE_DIR "$compiler" && continue
  {
    head -1 "$compiler"
    # shellcheck disable=SC2016 # expanded when the compiler runs
    printf 'export CCACHE_DIR=${CCACHE_DIR:-%s/ccache} CCACHE_BASEDIR=%s CCACHE_NOHASHDIR=1 CCACHE_DEPEND=1 CCACHE_MAXSIZE=5G CCACHE_UMASK=000 CCACHE_COMPRESSLEVEL=3\n' "$LAB" "$LAB"
    # shellcheck disable=SC2016
    [[ -n ${LIGHT:-} ]] && printf 'case " $* " in *".m -"* | *".m "* | *".mm "*) for a; do shift; [[ $a == -O[23s] ]] && a=-O1; set -- "$@" "$a"; done ;; esac\n'
    tail -n +2 "$compiler" | sed -E "s#exec (/nix/store/[^ ]+/clang(\\+\\+)?) #CCACHE_COMPILERCHECK=string:\\1 exec $ccache \\1 #g"
  } > "$compiler.new"
  chmod +x "$compiler.new"
  mv "$compiler.new" "$compiler"
done
