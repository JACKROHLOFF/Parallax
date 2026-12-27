#!/bin/bash
# add-module.sh TREE UPSTREAM-COMMIT NAME...: puts submodules of Darling into TREE/src/external that nixos/darling/get-source.sh leaves out, at the commit that Darling names. The main lab takes what they build from
# Darling's nightly; a build from source needs them: without Heimdal there is no Kerberos, no GSS and no printing.
set -euo pipefail
tree=$(cd "$1" && pwd -P) commit=$2; shift 2; export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
index=$(mktemp -d); trap 'rm -rf "$index"' EXIT
git init -q "$index"; git -C "$index" fetch -q --depth 1 --filter=blob:none https://github.com/darlinghq/darling.git "$commit"
for name; do
  at=$(git -C "$index" ls-tree FETCH_HEAD "src/external/$name" | awk '$2 == "commit" { print $3 }'); [[ -n $at ]] || { echo "$name is no submodule of Darling's"; exit 1; }
  to=$tree/src/external/$name; rm -rf "$to.new"; git init -q "$to.new"; git -C "$to.new" fetch -q --depth 1 "https://github.com/darlinghq/darling-$name.git" "$at"
  git -C "$to.new" checkout -q FETCH_HEAD; git -C "$to.new" submodule --quiet update --init --recursive --depth 1; find "$to.new" -name .git -prune -exec rm -rf {} +
  rm -rf "$to"; mv "$to.new" "$to"; echo "$name ${at:0:10}: $(find "$to" -type f | wc -l) files"
done
