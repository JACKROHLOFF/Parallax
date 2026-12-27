#!/bin/bash
# save.sh: write everything the lab's source has beyond the patches into lab-changes.patch (save_lab.py)
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
T=$R/lab/mac-suite/tools PY=$LAB/tools/bin/python3
if [[ ! -d scratch/base/darling-work ]]; then
  WITHOUT_LAB=1 PINNED=/nix/store/4yy3bi0dk9bd4s03hx2vkn227q311s7g-darling-source-a187a99405 "$PY" "$T/restore_source.py" "$LAB/scratch/base"
  rm -rf scratch/base/darling-patched
fi
"$PY" "$T/save_lab.py" scratch/base "$@"
