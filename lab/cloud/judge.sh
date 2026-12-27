#!/bin/bash
# judge.sh: what does a change to Darling really do? Builds it, runs everything on it and says what is better and what is worse than before. For any patch of any lane, in the lab of FROM-SOURCE.md.
#   judge.sh lay NAME [PATCH...]      the patches (git apply; each a commit of its own in LAB/src/darling-work, so that "tree.sh revert" takes one back), the build, and what came out as LAB/parts-NAME
#   judge.sh run NAME                 Darling's own tests (about 4,000), the questions to the system's border, the stress programs. 25 minutes on 4 processors
#   judge.sh verdict OLD NEW          LAB/verdicts/OLD-NEW.md: what only one of them passes. What differs runs twice more on both, so that a test that passes now and then isn't taken for a change
#   judge.sh bisect OLD NEW TEST...   which commit between two laid builds broke these tests (builds as often as it must: a few minutes each)
# NAME of the untouched build: base (LAB/parts-dev, empty: what from-source.sh installed).
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1; export LAB; set -uo pipefail
C=$R/lab/cloud RUN=$R/lab/runtime; what=${1:-help}; shift
parts() { [[ $1 == base ]] && echo "$LAB/parts-dev" || echo "$LAB/parts-$1"; }
tests() { BUILD=$LAB/builds/all95-lab MACLAB_PARTS=$1 "$C/as-lab.sh" python3 "$R/lab/mac-suite/tools/alltests.py" "${@:2}"; }
tree() { git --git-dir="$LAB/src/darling-work.git" --work-tree="$LAB/src/darling-work" -c user.name=lab -c user.email=lab@localhost "$@"; }
build() {  # NAME: what the tree is now
  "$C/dev.sh" "judge-$1" -k0 all; grep -a '^FAILED' "scratch/dev-judge-$1.log" | grep -v darlingserver/tests | cut -c1-200 && echo "the parts above were not built: their old versions stay"
  local p; p=$(parts "$1"); umount "$LAB/rt/$1" 2> /dev/null; mkdir -p "$p"
  PACKAGE=$(readlink -f builds/all95-lab/darling) tools/bin/python3 "$R/lab/mac-suite/tools/lay_built.py" "$LAB/devbuild" "$p" | tail -1; "$C/ours.sh" "$p" > /dev/null; "$C/links.sh" "$p" > /dev/null; chown -R lab "$p"; tree rev-parse HEAD > "$p.commit"
}
lower() {  # NAME: its own command-line Darling, for runtime/
  local dir=$LAB/rt/$1; [[ $1 == base ]] && { unset RT_LAY; export PREFIX=$LAB/prefix; return; }
  mkdir -p "$dir"; mountpoint -q "$dir" || mount -t overlay overlay -o "lowerdir=$(parts "$1"):$(readlink -f rt/cli)" "$dir"; export RT_LAY=$dir PREFIX=$LAB/prefix-$1
}
case $what in
lay) name=$1; shift
  for p; do tree -C "$LAB/src/darling-work" apply --index --whitespace=nowarn "$(realpath "$p")" && tree commit -qm "judge $(basename "$p")" || { echo "doesn't fit: $p"; exit 1; }; done; build "$name" ;;
run) name=$1; p=$(parts "$name")
  JOBS=2 tests "$p" run "t$name" cocotron foundation > "scratch/all-t$name.log" 2>&1 & one=$!
  { JOBS=2 tests "$p" run "m$name" main; JOBS=2 tests "$p" run "o$name" corefoundation libdispatch xnu cfnetwork libc libmalloc libpthread libnotify libkqueue iokitd IOKitUser dyld objc4 libplatform libtrace security tests; } > "scratch/all-m$name.log" 2>&1 & two=$!
  wait $one $two; lower "$name"  # these measure time: alone on the machine
  python3 -B "$RUN/run.py" kernel "scratch/kernel-$name.json" > "scratch/kernel-$name.txt" 2>&1; SECONDS_EACH=5 python3 -B "$RUN/run.py" stress -n 2 --out "scratch/stress-$name.json" > "scratch/stress-$name.txt" 2>&1
  tail -qn1 "scratch/all-t$name.log" "scratch/all-m$name.log" "scratch/kernel-$name.txt" "scratch/stress-$name.txt" ;;
verdict) old=$1 new=$2; mkdir -p verdicts
  for g in t m o; do [[ -s scratch/all-$g$old.tsv && -s scratch/all-$g$new.tsv ]] || continue
    for n in 1 2; do tests "$(parts "$old")" again "$g$old.$n" "$g$old" "$g$new"; tests "$(parts "$new")" again "$g$new.$n" "$g$old" "$g$new"; done > "scratch/verdict-$g.log" 2>&1; done
  python3 -B "$C/verdict.py" "$LAB/scratch" "$old" "$new" | tee "verdicts/$old-$new.md" ;;
bisect) old=$1 new=$2; shift 2; good=$(cat "$(parts "$old").commit") bad=$(cat "$(parts "$new").commit"); was=$(tree branch --show-current)
  mapfile -t steps < <(tree rev-list --reverse --first-parent "$good..$bad"); lo=-1 hi=$((${#steps[@]} - 1))
  while ((hi - lo > 1)); do mid=$(((lo + hi) / 2)); (cd src/darling-work && tree checkout -q "${steps[mid]}"); build bisect > /dev/null
    if MACLAB_PARTS=$LAB/parts-bisect "$C/t.sh" "$@" | grep -q '^FAIL'; then hi=$mid; else lo=$mid; fi; done
  (cd src/darling-work && tree checkout -q "$was"); tree log -1 --format='broken by %h %s' "${steps[hi]}" ;;
*) sed -n 2,8p "$0"; exit 2 ;;
esac
