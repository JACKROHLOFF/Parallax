#!/bin/bash
# plugin_crash.sh: where Sublime Text's helper crashes, with the project's own crash finder.
# Only the debugger keeps the right to attach; Darling refuses to start with it.
export PATH=$MACLAB_DEVTOOLS/bin:$PATH
P=/tmp/plain; mkdir -p $P/bin; ln -s $MACLAB_DARLING/opt $P/opt
printf '#!/bin/bash\nexec %s --ambient-caps -all --inh-caps -all %s/bin/darling "$@"\n' "$SETPRIV" "$MACLAB_DARLING" > $P/bin/darling; chmod +x $P/bin/darling
D=$P/bin/darling; $D shell /usr/bin/true
cp -r "/apps/sublime/Sublime Text.app" $DPREFIX/Applications/; chmod -R u+wx "$DPREFIX/Applications/Sublime Text.app/Contents/MacOS"
export DEVDIR=/tmp/dev MACDIR=$DPREFIX DARLING=$P DARLING_SRC=/darling-src; mkdir -p $DEVDIR; ln -s $MACLAB_DEVTOOLS $DEVDIR/tools
printf '#!/bin/bash\nsleep 4\nexec "/Applications/Sublime Text.app/Contents/MacOS/plugin_host-3.14"\n' > /tmp/waiter.sh
timeout 60 $D shell /bin/bash /Volumes/SystemRoot/tmp/waiter.sh > $DEVDIR/crash.log 2>&1 &
sleep 2
ps -eo pid,ppid,args | grep -v 'ps -eo' | cut -c1-150
pid=$(pgrep -f '^/bin/bash /Volumes/SystemRoot/tmp/waiter.sh' | tail -1); [[ -n $pid ]] || pid=$(pgrep -f 'waiter.sh' | tail -1); echo "attach to $pid"
timeout 50 gdb -q -batch -p "$pid" -x /source/lab/debug/crash.gdb -x /source/lab/debug/crash.py 2>&1 | grep -v "^\[New\|^warning\|^Reading"
echo "--- said"; tail -20 $DEVDIR/crash.log; timeout 9 $D shutdown; exit 0
