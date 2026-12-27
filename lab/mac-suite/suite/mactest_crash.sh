#!/bin/bash
# mactest_crash.sh FOLDER: where the folder's first program dies, on a desktop. RUNNER=mactest_crash.sh ARCHS=arm64 mactest.sh FILE. (By way of crash.sh.)
. /suite/plain.sh
exec python3 -B /suite/mactest_crash.py "$@"
