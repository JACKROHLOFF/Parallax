#!/usr/bin/env bash
# sync.sh: the lab's working copies of the suite and the build scripts, from this checkout. Edit here, never there.
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); LAB=${LAB:-$HOME/maclab-darling-lab}
cp -p "$R"/suite/*.* "$LAB/suite/"; cp -p "$R"/{devbuild,devconfigure,lay_now,swiftbuild}.sh "$R/mkpatches.py" "$LAB/"; cp -p "$R"/{lost,swiftgap}.py "$LAB/suite/"
