#!/bin/bash
# gdbapp.sh WORD OUT SECONDS: waits like traceapp.sh and stops the program under gdb at a memory fault in a thread of the Linux side (the guest's own faults go on), then prints that thread, its registers and the memory around
for i in $(seq 1 1200); do
  for d in /proc/[0-9]*; do
    [[ $(readlink "$d/exe" 2>/dev/null) == *mldr* ]] || continue
    c=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null) || continue
    [[ $c == *$1* ]] || continue
    n=$(ls "$d/task" 2>/dev/null | wc -l)
    ((n > ${MIN:-4})) || continue
    p=${d##*/}; echo "$p $n threads: ${c:0:120}"
    cat > "$2.gdb" <<G
set pagination off
set confirm off
set auto-load no
set breakpoint pending off
set libthread-db-search-path /nonexistent
handle all nostop noprint pass
handle SIGSEGV stop print pass
handle SIGBUS stop print pass
handle SIGTRAP stop print nopass
python
import gdb, sys
def stop(e):
    if not isinstance(e, gdb.SignalEvent): return
    t = gdb.selected_thread(); a = int(gdb.parse_and_eval("\$_siginfo._sifields._sigfault.si_addr")); print("FAULT", t.name, hex(a), flush=True)
    if a & 0xfff == 0 or "$WORD_OF_THREAD" == "all":
        for c in ("info registers rip rsp rbp rax rbx rcx rdx rsi rdi r8 r9 r10 r11 r12 r13 r14 r15", "x/8i \$pc", "bt 14"):
            try: gdb.execute(c)
            except gdb.error as x: print(x)
        for l in open("/proc/%d/maps" % gdb.selected_inferior().pid):
            lo, hi = [int(x, 16) for x in l.split()[0].split("-")]
            if lo - 0x200000 <= a < hi + 0x200000 or lo <= int(gdb.parse_and_eval("(long)\$pc")) < hi: print("MAP", l.strip())
        sys.stdout.flush()
gdb.events.stop.connect(stop)
end
attach $p
python
for _ in range(400):
    try: gdb.execute("continue")
    except gdb.error as e: print(e); break
end
G
    timeout "$3" gdb -q -batch -x "$2.gdb" > "$2" 2>&1
    exit
  done
  sleep 0.05
done
echo "nothing found"
