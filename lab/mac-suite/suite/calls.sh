#!/bin/bash
# calls.sh FOLDER GROUP...: in the sandbox (debug.sh calls.sh ...): the compatibility lab's generated calls (compat/calls), see run_calls.sh there.
exec python3 -B /suite/calls_run.py "$@"
