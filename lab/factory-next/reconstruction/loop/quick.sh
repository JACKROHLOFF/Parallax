#!/bin/bash
# quick.sh FILE.m [VERSION] [ARG...]: one small program built and run in Darling (VERSION: LAB/loop/newest), what it says in full. About 15 seconds. For a question that comes up while somebody reads a cause.
set -euo pipefail
export LAB=${LAB:-/srv/lab} FULL=1; here=$(dirname "$(readlink -f "$0")"); file=$(readlink -f "${1:?a file}"); version=${2:-$(cat "$LAB/loop/newest")}
mkdir -p "$LAB/scratch/quick"; to=$LAB/scratch/quick/$(basename "$file"); [[ $file == "$to" ]] || cp "$file" "$to"; chmod a+rX "$LAB/scratch/quick"; chmod a+r "$to"  # the program runs as somebody who may not look into our folders
MACLAB_PARTS=$LAB/loop/versions/$version exec bash "$here/../../../cloud/t.sh" "$to"
