#!/usr/bin/env bash
# new_lab.sh STEP...: the lab from nothing, on a Linux computer with an ARM processor, Nix (flakes on) and about 60 GB free. First:
#   mkdir -p ~/maclab-darling-lab/src && git clone -b darling-mac REPOSITORY ~/maclab-darling-lab/src/work
# then the steps in this order, each by itself:
#   tools      test tools and Swift's compiler from Nix, the lab's folders and scripts
#   clones     the public repositories (history only) and our branches from the bundles
#   source     src/darling-patched and src/darling-work, made by restore_source.py (seen to give the lab's own source, 0 files different)
#   official   unmodified Darling, to compare with (a download)
#   package    the last package that was built and tested, f18d89ed (compiles for 15 minutes or more)
#   build      what our patches change, from src/darling-work, laid over that package as devparts/ (the first time takes long)
# Only "source" was run again after it was written; the others are the commands that the lab was made with. Where the computer isn't our Linux desktop, set
# MACLAB_NIXPKGS to the pinned nixpkgs:
#   export MACLAB_NIXPKGS=$(nix flake prefetch --json github:NixOS/nixpkgs/1d060086d60cb76a40cf37109f979d88a5bd6396 | jq -r .storePath)
set -euo pipefail
R=$(cd "$(dirname "$0")/../../.." && pwd); LAB=$(cd "$R/../../.." && pwd); export LAB; D=$R/lab; cd "$LAB"
N=${MACLAB_NIXPKGS:-$(jq -r .pinned_nixpkgs /etc/maclab-store/runtime.json)}; export MACLAB_NIXPKGS=$N
[[ -e $LAB/src/work/.git ]] || { echo "the checkout must be at LAB/src/work"; exit 1; }
one=(nice -n 19 nix build --impure --max-jobs 1 --cores 3)
clone() { [[ -d $2 ]] || git clone -q --no-checkout --filter=blob:none "https://github.com/$1" "$2"; }
for step; do echo "== $step"; case $step in
  tools)
    mkdir -p suite scratch runs photos probes builds stack upstream-watch; LAB=$LAB "$D/mac-suite/tools/sync.sh"; cp -rn "$D/mac-suite/suite/." suite/
    "${one[@]}" --file suite/tools.nix --argstr nixpkgs "$N" --out-link tools
    "${one[@]}" --expr "(import $N { }).callPackage $R/nixos/darling/swift-toolchain.nix { }" --out-link swift-compiler
    "${one[@]}" --file suite/darling.nix --argstr src "$LAB/src/work" --argstr nixpkgs "$N" --out-link builds/keep-downloads downloads ;;
  clones)
    clone darlinghq/darling upstream-watch/darling; clone darlinghq/darling-swift upstream-watch/swift; clone darlinghq/swift-atomics upstream-watch/swift-atomics
    clone darlinghq/OpenSwiftUI upstream-watch/ours
    git -C upstream-watch/ours fetch -q "$D/stack/bundles/OpenSwiftUI-merged.bundle" '+refs/heads/*:refs/heads/*'; git -C upstream-watch/ours checkout -q ours
    # the merge with the authors' newest work, unfinished: unfinished/swiftui-with-authors/README.md
    git -C upstream-watch/ours remote add authors https://github.com/OpenSwiftUIProject/OpenSwiftUI; git -C upstream-watch/ours fetch -q --refetch --no-filter origin; git -C upstream-watch/ours fetch -q --no-filter authors
    git -C upstream-watch/ours fetch -q "$D/stack/bundles/OpenSwiftUI-with-authors.bundle" with-authors:with-authors; git -C upstream-watch/ours worktree add ../with-authors with-authors
    cp "$D"/upstream-watch/* upstream-watch/; cp "$D"/stack/{setup,replay}.py stack/; tools/bin/python3 stack/setup.py ;;
  source) rm -rf scratch/made; tools/bin/python3 "$D/mac-suite/tools/restore_source.py" "$LAB/scratch/made"; mv scratch/made/darling-patched scratch/made/darling-work src/; tools/bin/python3 mkpatches.py --close first ;;
  official) ./suite/build.sh src/work builds/official official ;;
  package) git -C src/work worktree add --detach "$LAB/src/f18d89ed" f18d89ed; (setsid ./suite/build_guard.sh builds/f18d89ed &); ./suite/build.sh src/f18d89ed builds/f18d89ed ;;
  build)
    ./devbuild.sh configure
    mapfile -t parts < <(jq -r '.patches[].parts | keys[]' "$R/nixos/darling-upstream.json" | sort -u)
    ./swiftbuild.sh -k 0 "${parts[@]}" src/external/swift/libOpenAttributeGraph.dylib openswiftui; ./lay_now.sh ;;
  *) echo "no such step: $step"; exit 2 ;;
esac; done
