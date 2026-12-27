#!/bin/bash
# get.sh [FOLDER]: fetches the open descriptions of macOS's interfaces (objc2-generated) and writes FOLDER/facts.json, in about 15 seconds. Default: $LAB/scratch/shape
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); to=${1:-${LAB:-/srv/lab}/scratch/shape}; mkdir -p "$to"
# One state of it, so that the calls of compat/calls keep their numbers. NEWEST=1: today's.
at=62451013037bab64a45f2a6ba4bc3253b5be3bc6
if [[ ! -d $to/generated ]]; then
  git init -q "$to/generated"; git -C "$to/generated" remote add origin https://github.com/madsmtm/objc2-generated
  if [[ -n ${NEWEST:-} ]]; then at=HEAD; fi
  git -C "$to/generated" fetch -q --depth 1 origin "$at"; git -C "$to/generated" checkout -q FETCH_HEAD
fi
python3 -I "$here/facts.py" "$to/generated" > "$to/facts.new"; mv "$to/facts.new" "$to/facts.json"
git -C "$to/generated" log -1 --format='from objc2-generated %h of %cs'
