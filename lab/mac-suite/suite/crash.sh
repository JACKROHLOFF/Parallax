#!/bin/bash
# crash.sh PROGRAM...: where a Mac program (a path in the sandbox) crashes.
. /suite/plain.sh
$D shell /usr/bin/true 2>/dev/null
printf '#!/bin/bash\nsleep 4\nexec %s\n' "$(printf '%q ' "$@")" > /tmp/waiter.sh
timeout 60 $D shell /bin/bash /Volumes/SystemRoot/tmp/waiter.sh > /tmp/said.log 2>&1 &
sleep 2; pid=$(pgrep -f '^/bin/bash /Volumes/SystemRoot/tmp/waiter.sh' | tail -1)
printf 'set pagination off\nhandle all nostop noprint pass\nhandle SIGSEGV SIGBUS SIGILL SIGTRAP SIGABRT stop print nopass\ncontinue\n' > /tmp/go.gdb
[[ -n ${LAST:-} ]] && { printf 'set pagination off\nhandle all nostop noprint pass\nhandle SIGSEGV SIGBUS SIGILL SIGABRT stop print pass\n' > /tmp/go.gdb; echo 'source /suite/crash_last.gdb.py' >> /tmp/go.gdb; }
timeout 50 gdb -q -batch -p "$pid" -x /tmp/go.gdb $([[ -n ${LAST:-} ]] || [[ $(uname -m) == x86_64 ]] && echo -x /suite/fault_x86.gdb.py || echo -x /suite/fault.gdb.py -x /suite/stacks.gdb.py) 2>&1 | grep -v 'New LWP\|^warning\|^Reading'
echo "--- said"; tail -20 /tmp/said.log; timeout 9 $D shutdown; exit 0
