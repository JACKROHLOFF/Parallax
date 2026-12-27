#!/bin/bash
# new.sh [STEP...]: the whole lab on a fresh cloud machine (Intel or ARM Linux, root, Nix), from this repository and public downloads. Without STEP: all of them, in
# the background where they can run side by side; "new.sh status" says how far it is. Every step can be run again: what is there already is left alone.
#   env        folders, the settings file cloud-env.sh, scripts
#   tools      test tools, the test user, the graphics driver that draws with the processor
#   nightly    unmodified Darling (nightly)
#   swift      Swift's compiler
#   links      builds/all95-lab and builds/official, put together from these
#   source     Darling's source at the commit that our patches are for, and src/darling-work = that with the patches and our SwiftUI
#   configure  build files, for this computer's processor (BOTH=1: for both)
#   build      everything our patches change (cloud/targets.txt, targets-swiftui.txt)
#   parts      parts-new/: what was built, laid out to go over the unmodified Darling; parts-dev/: the same for the quick loops; the lab's tests run on that
#   shape      the interfaces of macOS 26 as facts (compat/shape)
#   data       what the surveyed apps need, the documented names, the last test results, app results and worklists
#   upstream   bare clones of Darling's repositories for upstream_index.py and watch.py
# On a Mac: ../mac-host/lab makes the machine first, then "lab sh .../cloud/new.sh" runs this in it. LAB (default /srv/lab) is the lab's folder. Logs: LAB/scratch/new-STEP.log.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); repo=$(cd "$here/../../.." && pwd -P); export LAB=${LAB:-/srv/lab}
pins=$repo/lab/unfinished; base=$(cd "$pins" && echo rebase-*); patches=$pins/$base/patches
nixpkgs=1d060086d60cb76a40cf37109f979d88a5bd6396
say() { echo "$(date -u +%T) $*"; }

step_env() {
  local host
  command -v nix >/dev/null || { echo "no Nix here. Anthropic's cloud machine had it in December 2026. Else, never tried: sh <(curl -fsSL https://releases.nixos.org/nix/nix-2.35.4/install) --daemon --yes"; exit 1; }
  # FROM_SOURCE=1 (from-source.sh) needs neither of the two: everything is built here
  for host in $([[ -n ${FROM_SOURCE:-} ]] || echo objectstorage.eu-frankfurt-1.oraclecloud.com download.swift.org); do  # Darling's nightly, Swift's compiler
    [[ $(curl -sS -m 20 -o /dev/null -w '%{http_code}' "https://$host/" 2>&1) =~ ^[1-5][0-9][0-9]$ ]] || { echo "https://$host can't be reached: the owner has to allow it in the environment's network settings, or take cloud/from-source.sh, which does without"; exit 1; }
  done
  mkdir -p "$LAB"/{src/work,suite,scratch,runs,photos,probes,builds,stack,upstream-watch,upstream-watch-git,apps/new,fixtures,cache,demand}
  mountpoint -q "$LAB/src/work" || mount --bind "$repo" "$LAB/src/work"
  # What was fetched before, on the Mac, needn't be fetched again: Nix knows a download by its name and sum
  if [[ -d /share/downloads ]]; then for f in /share/downloads/*.tar.*; do nix-store --add-fixed sha256 "$f" || true; done; fi
  local at; at=$(nix --extra-experimental-features "nix-command flakes" flake prefetch --json "github:NixOS/nixpkgs/$nixpkgs" | sed -E 's/.*"storePath":"([^"]+)".*/\1/')
  cat > "$LAB/cloud-env.sh" <<EOF
export LAB=$LAB
export MACLAB_NIXPKGS=$at
export ARCH=\${ARCH:-$(uname -m | sed s/aarch64/arm64/)}  # the kind of Mac programs that the loops build and run
export NIX_CONFIG="max-jobs = 1
cores = $(nproc)
extra-experimental-features = nix-command flakes"
export JOBS=\${JOBS:-$(($(nproc) + 1))}  # nobody works at this computer: all its processors for the build
[[ -r /etc/ssl/certs/ca-certificates.crt ]] && export NIX_SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt  # Nix's sealed builds can read this one, not one in /root
export R=\$LAB/src/work/desktop-config
[[ ! -d \$R/lab/mac-suite/suite ]] || cp -ru \$R/lab/mac-suite/suite/. \$LAB/suite/  # the tools that the tests run with are those of the repository
export DARLING_WEBKIT_HEADERS=$LAB/webkit-include  # the web engine itself is left out of the lab, its Swift part (overlays/webkit.cmake) is built
EOF
  # shellcheck disable=SC1091
  source "$LAB/cloud-env.sh"; local d=$R/lab s
  cp "$d"/mac-suite/{devbuild,devconfigure,swiftbuild,lay_now}.sh "$LAB/"
  for s in dev t put save cycle; do ln -sfn "$d/cloud/$s.sh" "$LAB/$s.sh"; done
  for s in "$d"/cloud/*.sh; do s=${s##*/}; [[ -e $LAB/$s ]] || ln -sfn "$d/cloud/$s" "$LAB/scratch/$s"; done
  LAB=$LAB "$d/mac-suite/tools/sync.sh" || true; cp -r --update=none "$d/mac-suite/suite/." "$LAB/suite/"
  cp --update=none "$d"/mac-suite/{lost,swiftgap}.py "$LAB/suite/" 2>/dev/null || true
}

settings() { # shellcheck disable=SC1091
  source "$LAB/cloud-env.sh"; cd "$LAB"; expr=(--impure --file suite/darling.nix --argstr src "$LAB/src/work" --argstr nixpkgs "$MACLAB_NIXPKGS"); }

step_tools() {
  settings
  nix build "${expr[@]}" --out-link builds/lab-programs lab
  nix build --impure --file suite/tools.nix --argstr nixpkgs "$MACLAB_NIXPKGS" --out-link tools
  nix build --impure --expr "(import $MACLAB_NIXPKGS { }).llvmPackages_21.lld" --out-link lld  # links the test programs
  "$here/setup.sh" "$LAB"
}

step_swift() { settings; nix build --impure --expr "(import $MACLAB_NIXPKGS { }).callPackage $R/nixos/darling/swift-toolchain.nix { }" --out-link swift-compiler; }

step_nightly() {
  settings
  "$here/seeds.sh" || echo "seeds.sh failed: going on, the addresses in the recipes may do here"
  nix build "${expr[@]}" --out-link builds/keep-downloads downloads
  nix build "${expr[@]}" --out-link builds/official-darling official
}

# all scripts know the tested package as builds/all95-lab: here it is the unmodified nightly, everything of ours comes with the parts folder
step_links() { settings; local b; for b in all95-lab official; do mkdir -p "builds/$b"; ln -sfn "$(readlink -f builds/official-darling)" "builds/$b/darling"; ln -sfn "$(readlink -f builds/lab-programs)" "builds/$b/lab"; done; }

step_source() {
  settings; local rev=${base#rebase-} hash full out
  full=$(sed -nE 's/.*`([0-9a-f]{40})`.*/\1/p' "$pins/$base/README.md" | head -1); hash=$(cat "$pins/$base/source.hash")
  [[ $full == "$rev"* ]] || { echo "$base/README.md doesn't name the full commit"; exit 1; }
  out=$(nix build --impure --no-link --print-out-paths --expr "(import $MACLAB_NIXPKGS { }).callPackage $R/nixos/darling/source.nix { source = { owner = \"darlinghq\"; repo = \"darling\"; sourceRev = \"$full\"; sourceHash = \"$hash\"; }; }")
  [[ -d $out/src/external ]] || { echo "no source came: $out"; exit 1; }
  mkdir -p scratch/newsrc; [[ -e scratch/newsrc/darling-source-$rev ]] || ln -s "$out" "scratch/newsrc/darling-source-$rev"; ln -sfn "$out" nix-roots-source
  if ! git -C upstream-watch/with-authors rev-parse -q --verify with-authors >/dev/null 2>&1; then
    rm -rf upstream-watch/with-authors; git clone -q --no-checkout https://github.com/OpenSwiftUIProject/OpenSwiftUI upstream-watch/with-authors
    git -C upstream-watch/with-authors fetch -q https://github.com/darlinghq/OpenSwiftUI '+refs/heads/*:refs/remotes/darlinghq/*' '+refs/pull/*/head:refs/remotes/darlinghq-pr/*'
    git -C upstream-watch/with-authors fetch -q "$R/lab/stack/bundles/OpenSwiftUI-merged.bundle" ours:ours  # the next one builds on it
    git -C upstream-watch/with-authors fetch -q "$R/lab/stack/bundles/OpenSwiftUI-with-authors.bundle" with-authors:with-authors
  fi
  [[ $(git -C upstream-watch/with-authors branch --show-current) == with-authors && -d upstream-watch/with-authors/Sources ]] || git -C upstream-watch/with-authors checkout -q -f with-authors
  if [[ ! -e webkit-include/WebKit/WKWebView.h ]]; then  # WebKit's public headers, of the version that Darling ships (factory/swift/donors.sh has the same)
    rm -rf scratch/webkit.clone; git clone -q --filter=blob:none --no-checkout --sparse https://github.com/darlinghq/darling-webkit.git scratch/webkit.clone
    git -C scratch/webkit.clone sparse-checkout set --no-cone /darling/include/ '/Source/JavaScriptCore/API/*.h'; git -C scratch/webkit.clone checkout -q 79bbb2c3faadabff48f56340b804a162698c2ac4
    mkdir -p webkit-include; cp -rL scratch/webkit.clone/darling/include/. webkit-include/  # some are links into the source
  fi
  [[ -d src/darling-work ]] && { say "src/darling-work is there already"; return; }
  rm -rf src/darling-new; cp -r --no-preserve=mode,ownership "$out/." src/darling-new; (cd "$out" && find . -type f -perm -u+x -print0) | (cd src/darling-new && xargs -0 chmod +x)
  tools/bin/python3 "$here/apply.py" "$pins/$base" src/darling-new
  mv src/darling-new src/darling-work; "$here/swsync.sh"
}

# Only for this computer's processor, with light optimization, and what we don't change is taken from the nightly: that is a quarter of the work. BOTH=1 builds everything for
# both processors, as the package does; armcheck.py looks at our changes with the eyes of the other one.
step_configure() {
  settings; local archs; archs=$([[ -n ${BOTH:-} ]] && echo "arm64;x86_64" || uname -m | sed s/aarch64/arm64/)
  [[ -e devbuild/build.ninja ]] || LIGHT=$([[ -n ${BOTH:-} ]] || echo 1) DEV_ARCHS=$archs bash devbuild.sh configure
  [[ -n ${BOTH:-} ]] || tools/bin/python3 "$here/targets.py"
}
step_build() { settings; mapfile -t targets < <(cat "$here/targets.txt" "$here/targets-swiftui.txt" | sed "s/aarch64-apple-darwin20-ld$/$(uname -m)-apple-darwin20-ld/");  # the linker is named after the computer that it runs on
  # Two kinds of computer share this list, and ninja builds nothing at all if it doesn't know one of the names.
  mapfile -t known < <(printf '%s\n' "${targets[@]}" | sort | comm -12 - <(ninja -C devbuild -t targets all | cut -d: -f1 | sort -u))
  printf '%s\n' "${targets[@]}" | sort | comm -23 - <(printf '%s\n' "${known[@]}") | sed 's/^/not in this build: /'
  "$here/dev.sh" new -k0 "${known[@]}"; tail -1 scratch/dev-new.log
  grep -qx "build ended 0" scratch/dev-new.log  # else a build that did nothing counts as done, and tests run on the nightly alone
}
step_parts() {
  settings; mkdir -p parts-new; PACKAGE=$(readlink -f builds/all95-lab/darling) tools/bin/python3 "$R/lab/mac-suite/tools/lay_built.py" "$LAB/devbuild" "$LAB/parts-new"
  chown -R lab parts-new; [[ -e parts-dev ]] || cp -al parts-new parts-dev  # try.sh, swiftui.py, matrix.sh and lay.sh put the newest here, without copying the rest
  "$here/engines.sh" "$LAB/parts-new"; "$here/engines.sh" "$LAB/parts-dev"
  touch scratch/cycle-seeded; "$here/cycle.sh" parts-new --seed "$patches"; "$here/swbuild.sh" parts-new || true
  "$here/t.sh" appkit-everyday-additions appkit-control-events
}

step_shape() { settings; "$here/../compat/shape/get.sh" "$LAB/scratch/shape"; }

step_data() {
  settings; local d=$R/lab/compat
  local f farm=$R/lab/farm
  [[ -d demand/needs ]] || { mkdir -p demand/needs; tar xJf "$(ls "$d"/demand/needs-*.tar.xz | tail -1)" -C demand/needs; }
  mkdir -p farm/results; [[ -e scratch/needs-all ]] || ln -s ../demand/needs scratch/needs-all; [[ -d farm/needs ]] || cp -r demand/needs farm/needs
  [[ -d farm/nibkeys ]] || { mkdir -p farm/nibkeys; tar xJf "$(ls "$farm"/nibkeys-*.tar.xz | tail -1)" -C farm/nibkeys; }
  for f in "$farm"/results/*.tar.xz; do [[ -d farm/results/$(basename "$f" .tar.xz) ]] || tar xJf "$f" -C farm/results; done  # to compare the next run of the apps with
  for f in "$d"/worklists-*/*.tsv.xz; do [[ -e scratch/$(basename "$f" .xz) ]] || xz -dc "$f" > "scratch/$(basename "$f" .xz)"; done
  mkdir -p scratch/cycle; [[ -e scratch/cycle/results.tsv ]] || cp "$d/results-x86_64.tsv" scratch/cycle/results.tsv
  mkdir -p scratch/docindex; [[ -e scratch/docindex/frameworks ]] || cp "$d/documented/frameworks" scratch/docindex/
  # shellcheck disable=SC2046
  python3 "$d/documented/documented.py" index scratch/docindex $(cat scratch/docindex/frameworks)
  python3 "$d/documented/documented.py" list scratch/docindex $(cat scratch/docindex/frameworks) > scratch/documented.tsv
}

step_upstream() {
  settings; local name
  while read -r name; do
    [[ -d upstream-watch-git/$name ]] || { git clone -q --bare --filter=blob:none "https://github.com/darlinghq/$name" "upstream-watch-git/$name" || true; }
    git -C "upstream-watch-git/$name" fetch -q origin '+HEAD:refs/watch/main' '+refs/pull/*/head:refs/watch/pr*' || true
  done < "$here/upstream-repositories.txt"
}

run() { say "$1 begins"; local t=$SECONDS; if bash "$0" --alone "$1" > "$LAB/scratch/new-$1.log" 2>&1; then say "$1 done after $((SECONDS - t)) s"; touch "$LAB/scratch/new-$1.done"; else say "$1 FAILED after $((SECONDS - t)) s: $LAB/scratch/new-$1.log"; return 1; fi; }

if [[ ${1:-} == --alone ]]; then "step_$2"; exit; fi  # a process of its own: inside "if (...)" Bash would go on after an error
if [[ ${1:-} == status ]]; then
  for s in env tools nightly swift links source configure build parts shape data upstream; do if [[ -e $LAB/scratch/new-$s.done ]]; then echo "done    $s"; elif [[ -e $LAB/scratch/new-$s.log ]]; then echo "at work $s: $(tail -1 "$LAB/scratch/new-$s.log" | cut -c1-150)"; else echo "waits   $s"; fi; done; exit
fi
mkdir -p "$LAB/scratch"
if (($#)); then for s; do run "$s"; done; exit; fi
begin=$SECONDS; run env; run tools  # the others use its Python
jobs=(); for s in nightly swift source; do run "$s" & jobs+=($!); done; run upstream & run shape & run data & data=$!
for j in "${jobs[@]}"; do wait "$j"; done; run links; run configure; run build; wait "$data" || true; run parts
say "the lab is ready after $(((SECONDS - begin) / 60)) minutes"; wait
