#!/bin/bash
# lanes.sh TREE: lays the bridges to the desktop's services and then every patch of ../recipe.txt, in its order, over TREE, a git checkout of the combined tree (a commit "as built by combined-tree.sh").
# Each becomes a commit of its own, so that one can be taken back. What does not fit is listed and left out. A minute.
set -euo pipefail
tree=${1:?a checkout}; lanes=$(cd "$(dirname "$0")/.." && pwd -P); said=$(mktemp); trap 'rm -f "$said"' EXIT; cd "$tree"
[[ -z $(git status --porcelain | head -1) ]] || { echo "$tree has changes that are not committed"; exit 1; }
# Darling's .gitignore hides tests/src and more: a commit made without "git add -A -f" gives another tree, and patches drop out
git ls-files --error-unmatch tests/src >/dev/null 2>&1 || { echo "tests/src is not in the commit: use 'git add -A -f' (BUILD.md)"; exit 1; }
there=$'\n'$(git log -500 --format=%s)$'\n'
# the bridges to the desktop's services are new files that no patch holds (services/install.sh)
rm -rf src/libdarlingservices; cp -r "$lanes/services/libdarlingservices" src/; git add -A src/libdarlingservices
git diff --cached --quiet || { git -c user.name=lab -c user.email=lab@localhost commit -qm "lane services/libdarlingservices"; echo "laid     services/libdarlingservices"; }
lay() {  # reads names of patches; those that don't fit yet go to $later: some change what a later lane brings
  while read -r p; do
  name=${p#"$lanes"/}; into=.; case $p in */shaders/* | */mslc/*) into=src/external/metal/deps/mslc ;; esac
  if [[ $there == *$'\n'"lane $name"$'\n'* ]]; then echo "there    $name"; continue; fi
  # whole files, too large for a patch (a new version of somebody else's source): unpacked over the tree
  if [[ $p == *.tar.xz ]]; then tar -xJf "$p" && git add -A -f -- $(tar -tJf "$p") && git -c user.name=lab -c user.email=lab@localhost commit -qm "lane $name"; echo "laid     $name"; continue; fi
  # Placed only where the lines around it are exactly right. This one alone may be laid roughly: read by hand on 25 December 2026, it adds to a list of imports.
  # (Rough placement for all had put a repair of NSCalendar into the wrong method.)
  rough=0; case $name in services/patches/03-speech-appkit.patch) rough=3 ;; esac
  where=(); [[ $into == . ]] || where=("--directory=$into")
  if git apply --index --whitespace=nowarn "${where[@]}" "$p" 2> "$said"; then how="fits    "
  elif patch -d "$into" -p1 -F"$rough" -N -s --dry-run -i "$p" > "$said" 2>&1; then patch -d "$into" -p1 -F"$rough" -N -s --no-backup-if-mismatch -i "$p"; git add -A -- "$into"; how="shifted "
  else echo "NO       $name: $(grep -im2 'fail\|error' "$said" | tr '\n' ' ' | cut -c1-200)"; echo "$p" >> "$later"; continue; fi
  git -c user.name=lab -c user.email=lab@localhost commit -qm "lane $name"; echo "$how $name"
  done
}
later=$(mktemp); sed "s/#.*//; /^ *$/d; s,^,$lanes/," "$lanes/recipe.txt" > "$said.all"; lay < "$said.all"
[[ ! -s $later ]] || { echo "once more, now that the others are in:"; mv "$later" "$later.now"; : > "$later"; lay < "$later.now"; rm -f "$later.now"; }
left=$(grep -c . "$later" || true); rm -f "$later" "$said.all"; echo "$left don't fit (of those, read what is already in the source: a patch whose lines are all there is no loss)"
same=$(sed -nE 's/^\*\*Fingerprint:\*\* `([0-9a-f]{40})`.*/\1/p' "$lanes/../BUILD.md"); now=$(git rev-parse 'HEAD^{tree}')
if [[ $now == "$same" ]]; then echo "the one build: $now"; else echo "NOT the one build: $now, BUILD.md says $same"; fi
