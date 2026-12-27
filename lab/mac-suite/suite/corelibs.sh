#!/bin/bash
# corelibs.sh FOLDER: in the sandbox (debug.sh corelibs.sh ...): Swift's open Foundation tests, built by compat/corelibs/build.sh.
exec python3 -B /suite/corelibs_run.py "$@"
