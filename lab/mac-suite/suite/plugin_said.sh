#!/bin/bash
D=$MACLAB_DARLING/bin/darling; $D shell /usr/bin/true 2>/dev/null; cp -r "/apps/sublime/Sublime Text.app" $DPREFIX/Applications/; chmod -R u+wx "$DPREFIX/Applications/Sublime Text.app/Contents/MacOS"
A="/Applications/Sublime Text.app/Contents/MacOS/plugin_host-3.14"
for m in arm64 x86_64; do echo "== $m"; timeout 15 $D shell /usr/bin/arch -$m "$A" 2>&1 | tail -5; echo "exit ${PIPESTATUS[0]}"; done; timeout 9 $D shutdown; exit 0
