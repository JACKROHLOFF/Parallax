#!/bin/sh
# An "Electron for Linux" for the tests: Node, with the fake in front, started in the folder layout of the real one
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$ELECTRON_RUN_AS_NODE" ] && exec node "$@"
main=$(node -p "require('$here/resources/app/package.json').main")
FAKE_EXEC="$here/$(basename "$0")" exec node --require "$here/fake-electron.js" "$here/resources/app/$main" "$@"
