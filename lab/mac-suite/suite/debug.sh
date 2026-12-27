#!/usr/bin/env bash
# debug.sh SCRIPT...: run a diagnosis script from suite/ in the sandbox, with a debugger allowed. MACLAB_RUN names the run's folder.
L=$(cd "$(dirname "$0")/.." && pwd -P); run=${MACLAB_RUN:-$L/runs/debug-$(basename "$1" .sh)-$(date +%s)-$$}
grep -q plain.sh "$L/suite/$1" && export MACLAB_DEBUG=1  # only for scripts that keep the right from Darling
export MACLAB_DARLING=$(readlink -f "${BUILD:-$L/builds/99e24790}/darling") MACLAB_DEVTOOLS=$(realpath "$L/devtools")
lab=$(readlink -f "${BUILD:-$L/builds/99e24790}/lab"); export MACLAB_LAB=$lab MACLAB_INPUT=$(tr '":' '\n\n' < "$lab/bin/ourdesktop-darling-lab" | grep ourdesktop-lab-input | head -1)/lab-input
export SETPRIV=$(ls /nix/store/*util-linux*/bin/setpriv | head -1)
export MACLAB_PASS="MACLAB_DARLING MACLAB_DEVTOOLS SETPRIV MACLAB_LAB MACLAB_INPUT ${MACLAB_PASS:-}"
"$L/suite/slot.sh" timeout "${LIMIT:-110}" "$L/suite/sandbox.sh" "$run" "$L/src/work" no bash "/suite/$1" "${@:2}" > "$run.log" 2>&1
tail -"${LINES_SHOWN:-80}" "$run.log" | cut -c1-${WIDTH_SHOWN:-240}
python3 -B -c "import sys; sys.path.insert(0,'$L/suite'); import maclab, pathlib; maclab.clean(pathlib.Path('$run'))"
