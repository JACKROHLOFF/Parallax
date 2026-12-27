#!/bin/bash
# from-source.sh [STEP...]: the lab of new.sh on a machine that reaches neither Darling's nightly server nor swift.org, only github.com, cache.nixos.org and Ubuntu's or npm's usual servers
# (Anthropic's cloud containers with "trusted" network). Everything is built from the source of today (parallel/tools/combined-tree.sh), so what runs is what the main agents build, not a nightly
# with parts over it. The folders are those of new.sh: t.sh, try.sh, alltests.py, guest.sh and the farm run on it without a change. Without Swift: its ready-made libraries lie in Git LFS or in the
# nightly, both closed to such a machine; swift.sh builds them. Without the web engine too.
#   env tools   as in new.sh
#   source      LAB/src/darling-work, and beside it LAB/src/darling-work.git: its history, apart, because apply.py does nothing in a checkout. tree.sh is git for it
#   lanes       the repairs over it, each a commit: parallel/recipe.txt, then the lead's later ones (parallel/lead/patches from 12 on, which no recipe names; NEXT=no leaves them out). What doesn't fit stops it
#   configure   LAB/devbuild. COMPONENTS (default stock: everything but the web engine)
#   build       all that can be built; what can't is listed (five of Darling's own tests of the server for the host)
#   install     LAB/builds/source-darling, and the names all95-lab and official that the scripts use; an empty LAB/parts-dev to lay changes into
#   prove       a program, two tests of the system and one with a window
# Every step can be run again. Without STEP: all of them, about 60 minutes on 4 processors, 45 of them the build. "from-source.sh status" while it runs.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); dev=$(dirname "$here"); export LAB=${LAB:-/srv/lab} FROM_SOURCE=1; opt=$LAB/builds/source-darling/opt
pinned=1d060086d60cb76a40cf37109f979d88a5bd6396 old=ac62194c3917d5f474c1a844b6fd6da2db95077d  # the second only for FUSE 2
settings() { # shellcheck disable=SC1091
  source "$LAB/cloud-env.sh"; cd "$LAB"; }
fetch() { [[ -e $2/default.nix ]] || { mkdir -p "$2"; git -C "$2" init -q; git -C "$2" fetch -q --depth 1 https://github.com/NixOS/nixpkgs "$1"; git -C "$2" checkout -q FETCH_HEAD; }; }

step_env() {
  bash "$here/new.sh" --alone env
  fetch $pinned "$LAB/nixpkgs"; fetch $old "$LAB/nixpkgs-old"
  # devbuild.sh works in this shell instead of the package's, whose recipe begins with fetching the nightly
  cat > "$LAB/build-shell.sh" <<END
#!/bin/bash
# build-shell.sh COMMAND...: runs it with the compilers and libraries that build Darling (runtime/shell.nix)
exec nix-shell '$dev/runtime/shell.nix' --argstr nixpkgs '$LAB/nixpkgs' --argstr nixpkgsOld '$LAB/nixpkgs-old' --run "\$(printf '%q ' "\$@")"
END
  chmod +x "$LAB/build-shell.sh"; cp "$dev/mac-suite/devbuild.sh" "$LAB/devbuild.sh"
  "$LAB/build-shell.sh" true
}
step_tools() { bash "$here/new.sh" --alone tools; }
step_source() {
  settings; ln -sfn "$here/tree.sh" "$LAB/tree.sh"; [[ ! -e src/darling-work/CMakeLists.txt ]] || { echo "src/darling-work is there already"; return 0; }
  [[ -e src/combined/CMakeLists.txt && ! -e src/combined.work ]] || { bash "$dev/parallel/tools/combined-tree.sh" "$LAB/src/combined"; }
  mv src/combined src/darling-work
  "$here/tree.sh" begin
}
step_lanes() {
  settings; [[ ! -e scratch/lanes.done ]] || return 0
  local lanes=$dev/parallel p name; export GIT_DIR=$LAB/src/darling-work.git GIT_WORK_TREE=$LAB/src/darling-work
  bash "$lanes/tools/lanes.sh" "$GIT_WORK_TREE" | tee scratch/lanes.txt; grep -q "^0 don't fit" scratch/lanes.txt
  cd "$GIT_WORK_TREE"
  if [[ ${NEXT:-} != no ]]; then
    for p in "$lanes"/lead/patches/*.patch; do
      name=lead/patches/${p##*/}; ((10#$(basename "$p" | cut -c1-2) >= 12)) || continue
      git log --format=%s | grep -qxF "lane $name" && continue
      # a new version of somebody else's source comes as a whole file, its patch changes what is around it
      case $name in */37-sqlite*) tar -xJf "$lanes/lead/files/sqlite-3.54.1.tar.xz"; git add -A -f -- $(tar -tJf "$lanes/lead/files/sqlite-3.54.1.tar.xz") ;; esac
      git apply --index --whitespace=nowarn "$p" || { echo "NO $name"; exit 1; }
      git commit -qm "lane $name"; echo "fits     $name"
    done
  fi
  git tag -f base; echo "the source: $(git rev-parse 'HEAD^{tree}')"; touch "$LAB/scratch/lanes.done"
}
# The public headers of the WebKit that this Darling names, 11 MB. Without them an empty library silently takes the place of WebKit's Swift part (overlays/webkit.cmake).
webkit_headers() {
  local pin; [[ ! -e $LAB/webkit-include/WebKit/WKWebView.h ]] || return 0
  pin=$(GIT_DIR=$LAB/src/darling-work.git git rev-parse -q --verify HEAD:src/external/WebKit 2>/dev/null) || pin=
  [[ $pin =~ ^[0-9a-f]{40}$ && $(GIT_DIR=$LAB/src/darling-work.git git cat-file -t "$pin" 2>/dev/null) != tree ]] || pin=30ac25c3dc8b3ddf0b06ae46f83d0097aa4becb1
  rm -rf "$LAB/src/webkit-headers"; git init -q "$LAB/src/webkit-headers"
  (cd "$LAB/src/webkit-headers" && git remote add origin https://github.com/darlinghq/darling-webkit && git sparse-checkout set --no-cone /darling/include '/Source/JavaScriptCore/API/*.h' \
    && git fetch -q --depth 1 --filter=blob:none origin "$pin" && git -c advice.detachedHead=false checkout -q FETCH_HEAD) && rm -rf "$LAB/webkit-include" && cp -rL "$LAB/src/webkit-headers/darling/include" "$LAB/webkit-include"  # -L: some are links into Source
}
step_configure() { bash "$0" --alone lanes; settings; webkit_headers; bash devbuild.sh configure; }  # a source without its repairs is never built
step_build() {
  settings; "$here/dev.sh" all -k0 all || true; tail -1 scratch/dev-all.log
  grep '^FAILED' scratch/dev-all.log | sed 's/.*] *//' | cut -d/ -f1-4 | sort | uniq -c | tee scratch/not-built.txt || true
}
step_install() {
  settings; python3 "$dev/runtime/install.py" devbuild scratch/install-scripts
  rm -rf "$opt/libexec/darling/usr/share/zoneinfo"  # laid below; Darling installs a link in its place
  ./build-shell.sh cmake "-DCMAKE_INSTALL_PREFIX=$opt" -P "$LAB/scratch/install-scripts/cmake_install.cmake" > scratch/install.log 2>&1 || { tail -5 scratch/install.log; exit 1; }
  ./build-shell.sh bash "$dev/runtime/finish.sh" "$opt"
  # shellcheck disable=SC2016
  local zones; zones=$(./build-shell.sh bash -c 'echo $TZDATA'); [[ -s $opt/libexec/darling/usr/share/zoneinfo/UTC ]] || bash "$dev/../nixos/darling/install-zoneinfo.sh" "$opt/libexec/darling" "$zones/share/zoneinfo"
  mkdir -p "$opt/../bin"; printf '#!%s\nexport DARLING_ROOTLESS=1\nexec %s/bin/darling "$@"\n' "$(readlink -f "$LAB/tools/bin/bash")" "$opt" > "$opt/../bin/darling"; chmod +x "$opt/../bin/darling"
  ln -sfn "$LAB/builds/source-darling" builds/official-darling  # the factory looks there for every name that Darling has (factory/names.py)
  for b in all95-lab official; do mkdir -p "builds/$b"; ln -sfn "$LAB/builds/source-darling" "builds/$b/darling"; ln -sfn "$(readlink -f builds/lab-programs)" "builds/$b/lab"; done
  mkdir -p rt probes; ln -sfn "$opt" rt/cli  # runtime/guest.sh looks there
  mkdir -p parts-dev/libexec/darling; chown -R lab parts-dev; chmod -R a+rX "$LAB/builds/source-darling"
  echo "installed: $(find "$opt" -type f | wc -l) files, $(du -sh "$opt" | cut -f1)"
}
step_prove() { settings; "$here/t.sh" boottime-monotonic nsstring-format-locale nsstring-is-like appkit-button-cell-highlights | tee scratch/prove.txt; (($(grep -c '^ok ' scratch/prove.txt) == 4)); }

[[ ${1:-} != --alone ]] || { "step_$2"; exit; }  # a process of its own: inside "if (...)" Bash would go on after an error
all=(env tools source lanes configure build install prove)
if [[ ${1:-} == status ]]; then
  for s in "${all[@]}"; do if [[ -e $LAB/scratch/fs-$s.done ]]; then echo "done    $s"; elif [[ -e $LAB/scratch/fs-$s.log ]]; then echo "at work $s"; else echo "waits   $s"; fi; done
  tail -c 300 "$LAB/scratch/dev-all.log" 2>/dev/null | tr '\r' '\n' | tail -1 | cut -c1-150; exit; fi
mkdir -p "$LAB/scratch"; (($#)) || set -- "${all[@]}"
for s; do
  echo "$(date -u +%T) $s begins"; t=$SECONDS; rm -f "$LAB/scratch/fs-$s.done"
  bash "$0" --alone "$s" > "$LAB/scratch/fs-$s.log" 2>&1 || { echo "$s FAILED after $((SECONDS - t)) s: $LAB/scratch/fs-$s.log"; tail -5 "$LAB/scratch/fs-$s.log"; exit 1; }
  [[ $(stat -c %a /dev/null) == 666 ]] || chmod 666 /dev/null  # a tool of the build that writes to it as root takes the others' right away
  echo "$s done after $((SECONDS - t)) s"; touch "$LAB/scratch/fs-$s.done"
done
