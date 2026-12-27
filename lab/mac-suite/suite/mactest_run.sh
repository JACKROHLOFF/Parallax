#!/bin/bash
# mactest_run.sh FOLDER: see mactest.sh.
. /suite/plain.sh
exec python3 -B /suite/mactest_run.py "$@"
