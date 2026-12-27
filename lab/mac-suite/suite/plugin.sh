#!/bin/bash
# plugin.sh: Sublime Text's helper on its own, three times for each processor (exit 139: it crashed), then the loader's trace.
D=$MACLAB_DARLING/bin/darling; $D shell /usr/bin/true 2>/dev/null; cp -r "/apps/sublime/Sublime Text.app" $DPREFIX/Applications/; chmod -R u+wx "$DPREFIX/Applications/Sublime Text.app/Contents/MacOS"
A="/Applications/Sublime Text.app/Contents/MacOS/plugin_host-3.14"
for m in arm64 x86_64; do printf "$m:"; for i in 1 2 3; do timeout 15 $D shell /usr/bin/arch -$m "$A" >/dev/null 2>&1; printf " exit $?"; done; echo; done
printf '#!/bin/bash\nexport DYLD_PRINT_INITIALIZERS=1 DYLD_PRINT_LIBRARIES=1\nexec "%s"\n' "$A" > /tmp/t.sh; timeout 15 $D shell /bin/bash /Volumes/SystemRoot/tmp/t.sh 2>&1 | tail -6 | cut -c1-200; timeout 9 $D shutdown; exit 0
