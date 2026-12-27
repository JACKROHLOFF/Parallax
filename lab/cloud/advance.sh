#!/bin/bash
# advance.sh [STEP...]: moves our Darling to its authors' newest version and proves it, as far as no judgement is needed. Steps, each can be named to begin there:
#   move     forward.py --write: their changes into src/darling-work, three ways. Stops if a file needs a decision (scratch/forward-conflicts.txt); settle it and go on with "doubles"
#   doubles  what both sides added (doubles.py). Stops if there is anything
#   build    build files, list of what to build, the build itself. Stops if something fails, with the errors
#   parts    lays it out, runs the two first tests
#   arm      reads what we changed for the other processor (armcheck.py)
#   tests    Darling's guest tests that have to do with the changes (cycle.py)
#   farm     the sample of real apps, against the last run (FARM_SAMPLE, 60)
#   cut      our patches against the new version into unfinished/rebase-VERSION, and the fingerprint of its source
# LAB is the lab's folder. Everything that it says is in scratch/advance.log too.
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
set -euo pipefail
D=$R/lab PY=$LAB/tools/bin/python3 all=(move doubles build parts arm tests farm cut)
exec > >(tee -a scratch/advance.log) 2>&1
newest() { basename "$(ls -dt scratch/newsrc/darling-source-* | head -1)" | sed 's/darling-source-//'; }
before() { basename "$(ls -dt scratch/newsrc/darling-source-* | sed -n 2p)" | sed 's/darling-source-//'; }

step_move() { python3 "$D/cloud/forward.py" --write; [[ ! -s scratch/forward-conflicts.txt || $(grep -c . scratch/forward-conflicts.txt) == 0 ]] || { echo "settle these, then: advance.sh doubles"; cat scratch/forward-conflicts.txt; exit 3; }; }
step_doubles() { local said; said=$(python3 "$D/cloud/doubles.py" "scratch/newsrc/darling-source-$(before)" "scratch/newsrc/darling-source-$(newest)" src/darling-work); [[ -z $said ]] || { echo "$said"; echo "take one of each out, then: advance.sh build"; exit 3; }; }
step_build() {
  rm -f devbuild/build.ninja; "$D/cloud/new.sh" configure
  "$D/cloud/new.sh" build
  if grep -q '^FAILED' scratch/dev-new.log; then grep -A25 '^FAILED' scratch/dev-new.log | grep -E '^FAILED| error: |undefined|not found' | cut -c1-240 | head -40; exit 3; fi
}
step_parts() { "$D/cloud/new.sh" parts; tail -15 scratch/new-parts.log; }
step_arm() { "$PY" "$D/cloud/armcheck.py"; }
step_tests() { "$D/cloud/cycle.sh" parts-new; }
step_farm() {
  local tag last; tag=$(newest)-$(date -u +%d%H%M); last=$(ls -t farm/results | grep -v trial | head -1)
  python3 "$D/farm/farm.py" run "$tag" "$LAB/parts-new" --sample "${FARM_SAMPLE:-60}"; python3 "$D/farm/farm.py" report "$tag" "$last"
}
step_cut() {
  local new full to from hash; new=$(newest); full=$(git -C upstream-watch-git/darling rev-parse "$new"); from=$(ls -d "$D"/unfinished/rebase-* | head -1); to=$D/unfinished/rebase-$new
  "$D/cloud/swsave.sh"  # SwiftUI has a history of its own
  mkdir -p "$to"; python3 "$D/mac-suite/tools/recut.py" "scratch/newsrc/darling-source-$new" --like "$from/patches" --to "$to/patches" | tail -4
  if [[ ! -s $to/source.hash ]]; then
    # its fingerprint, from a download of its own: that also proves that the merged copy is right
    hash=$(nix build --impure --no-link --expr "(import $MACLAB_NIXPKGS { }).callPackage $R/nixos/darling/source.nix { source = { owner = \"darlinghq\"; repo = \"darling\"; sourceRev = \"$full\"; sourceHash = \"\"; }; }" 2>&1 | sed -nE 's/ *got: *(sha256-\S+)/\1/p')
    [[ $hash == sha256-* ]] || { echo "no fingerprint of $full"; exit 3; }
    echo "$hash" > "$to/source.hash"
  fi
  if [[ $from != "$to" ]]; then sed "s/${from##*rebase-}[0-9a-f]*/$full/g" "$from/README.md" > "$to/README.md"; mv "$from/swiftui-support.patch.xz" "$to/"; git -C "$R" rm -rq "$from"; rm -rf "$from"; fi
  python3 "$D/cloud/support.py" "$to"  # what SwiftUI's sister projects have of ours: attribute graph, drawing engine
  python3 "$D/cloud/restorecheck.py" "$to"  # would a fresh machine get the same source?
  echo "$to: look at its README.md, then commit"
}

begin=${1:-move}; on=
for s in "${all[@]}"; do
  [[ $s == "$begin" ]] && on=1
  [[ -n $on ]] || continue
  echo "== $(date -u +%T) $s"; "step_$s"
  [[ ${2:-} == only ]] && break
done
