#!/bin/bash
# tree.sh begin | GIT-ARGUMENTS...: git for LAB/src/darling-work, with its history outside the tree (LAB/src/darling-work.git): "tree.sh diff", "tree.sh commit -qam TEXT", "tree.sh log".
# tree.sh patch FILE [FROM]: what changed since FROM (default: the state that the lab began with, tag "begin") as one patch for "patch -p1" or "git apply"
export LAB=${LAB:-/srv/lab}; export GIT_DIR=$LAB/src/darling-work.git GIT_WORK_TREE=$LAB/src/darling-work
case ${1:-} in
begin) [[ -e $GIT_DIR/HEAD ]] || git init -q; git config core.excludesFile /dev/null; git config core.autocrlf false; git config gc.auto 0; git config user.name lab; git config user.email lab@localhost
  cd "$GIT_WORK_TREE" && git add -A -f . 2>/dev/null; git commit -q -m "as built by combined-tree.sh"; git tag -f begin ;;
patch) cd "$GIT_WORK_TREE" && git add -A -N -f . 2>/dev/null; git diff --no-color --no-ext-diff "${3:-begin}" > "$2"; git diff --stat "${3:-begin}" | tail -1 ;;
*) cd "$GIT_WORK_TREE" && exec git "$@" ;;
esac
