#!/bin/bash
# pure.sh FOLDER COMMIT BASEFOLDER BASECOMMIT: Darling's source at COMMIT; submodules whose commit is the base's are copied from BASEFOLDER, the others fetched
set -euo pipefail; to=$1 up=$2 old=$3 base=$4; export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null; umask 022
left=" WebKit openjdk perl ruby python python_modules pyobjc vim bind9 BerkeleyDB Heimdal "
i=$to.index; git init -q "$i"; for c in $base $up; do git -C "$i" fetch -q --depth 1 https://github.com/darlinghq/darling.git $c; git -C "$i" ls-tree -r $c | awk '$2=="commit"{print $4, $3}' | sort > "$to.$c"; done
mkdir "$to"; git -C "$i" archive $up | tar x -C "$to"; git -C "$i" show $up:.gitmodules > "$to.modules"
one() { p=$1 c=$2; d=$to/$p; rm -rf "$d"; url=$(git config -f "$to.modules" --get "$(git config -f "$to.modules" --get-regexp 'path$' | awk -v p="$p" '$2==p{sub(/path$/,"url",$1);print $1}')"); [[ $url == ../* ]] && url=https://github.com/darlinghq/${url#../}
  git init -q "$d"; for t in 1 2 3; do git -C "$d" fetch -q --depth 1 "$url" "$c" && break; sleep 3; done; git -C "$d" checkout -q FETCH_HEAD; git -C "$d" remote add origin "$url"; git -C "$d" submodule --quiet update --init --recursive --depth 1; find "$d" -name .git -prune -exec rm -rf {} +; echo "new $p $c"; }
while read -r p c; do n=${p#src/external/}
  if [[ $left == *" $n "* ]]; then rm -rf "$to/$p"; mkdir -p "$to/$p"; echo "# left out by our Linux desktop" > "$to/$p/CMakeLists.txt"
  elif grep -qx "$p $c" "$to.$base"; then rm -rf "$to/$p"; cp -a "$old/$p" "$to/$p"
  else one "$p" "$c" & fi; done < "$to.$up"; wait
cd "$to"; find framework-include framework-private-include basic-headers Developer -xtype l | while read -r link; do target=$(readlink -m "$link"); [[ $target != "$to"/src/external/* ]] || mkdir -p "$target"; done; echo done
