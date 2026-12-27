#!/bin/bash
# regress.sh TEST...: some of the regression programs of src/work, whatever commit BUILD is of. For debug.sh.
. /suite/plain.sh
export MACLAB_DARLING_SRC=/darling-src MACLAB_TESTS="$*"
python3 -B /suite/regress.py "${ARCH:-arm64}"; code=$?; cat /run-folder/regress.log; exit $code
