# Stress tests: what fails under load, and why

25 December 2026, x86_64, 4 cores, Darling source `/srv/lab/src/darling-work` (unchanged). Paths below are relative to its `src/external/`;
`K` = `xnu/darling/src/libsystem_kernel/emulation/src`. "Patched" is the same runtime with the diff at the end, built in a private layer.

## How to run

    RT=... guest.sh build stress/NAME.c OUT          # or NAME.m
    GUEST_ENV="SECONDS_EACH=10" TIME=60 PREFIX=... guest.sh run OUT

`END` as the last line and no `BAD` is a pass. Exit 3: the watchdog saw a thread without progress for 20 s. 124: stopped by `TIME`. No `END`: crashed.
`HANG_STAY=1` stays at a hang for gdb, `LIMIT=n` another limit, `START_AFTER=n` waits before the work, `CRASH_TRACE=1` prints a call stack.
`queue_storm` and `objc_race` take `ONLY=0,2` to run some of their threads. No program was compared with a real Mac: each expectation comes from POSIX, Apple's documentation or XNU's source.

## Measured

Failed runs out of all runs, 10 s each; load is the 1-minute average at the start (other work ran on the machine at times).

| program | original | load | patched | what it shows |
|---|---|---|---|---|
| spawn_storm.c | 7/8 hang | 0.4-6.9 | 0/5 | 1 |
| kevent_beside_fork.c | 5/5 hang | 0.1-0.3 | 0/5 | 1, smallest form |
| exit_source_late.c | 5/5 | 2.9-5.5 | 0/5 | 2 |
| fork_group_signal.c | 6/6 hang | 0.6-1.1 | 0/5 | 3 |
| spawn_beside_fork.c | 5/5 | 1.0-1.9 | 0/5 | 4 |
| task_threads_signals.c | 5/5 | 2.0-2.4 | 0/5 | 5 |
| signal_storm.c | 8/8 | 3.2-4.1 | 0/7 (a) | 5 |
| objc_race.m | 3/5 crash (b) | 6.2-8.6 | 0/5 | 6 |
| thread_state_running.c | 5/5 | 1.9 | 5/5, not patched | 6 |
| thread_churn.c | 5/5 crash after 6 s | 0.7-3.8 | 0/7 | 7, 11 |
| thread_leftovers.c | 5/5 | 0.9-1.5 | 0/7 | 7 |
| thread_names.c | 5/5 | 0.8-0.9 | 0/5 | 8 |
| join_own_stack.c | 5/5 crash at once | 1.9 | 0/7 | 9 |
| queue_storm.m | 5/5 | 5.2-6.3 | 0/7 | 10 |
| suspended_sleep.c | 5/5 | 0.6-1.3 | 5/5, poll only patched | 12 |
| memory_storm.c | 5/5 | 7.1-9.1 | 5/5, not patched | 13 |
| port_storm.c | 0/5 | 2.2-3.0 | 0/7 | about 17,000 questions a run, all answered once |
| lock_torture.c | 0/5 | 2.3-4.7 | 0/5 | every counter exact, no lost wake-up |
| fork_in_threads.c | 0/5 | 5.2-7.1 | 0/5 | about 2,900 forks a run |

(a) Five more patched runs failed through mistakes of the test itself (a check of the handler's stack that raced with the handler's return; a feeder left at a full pipe), since corrected; the 7 counted here use the corrected program. The original fails with 0x1000440c in every run.
(b) 8 of 8 earlier on a quieter machine. Exit 138.

The three upstream tests that hung on Intel (nstask-stdio-handles, nstask-empty-argument, nstask-termination-signal), 6 runs each beside 6 busy loops: 0 of 18 hung, original and patched alike. **The noted 5 of 18 was not reproduced**, so causes 1 to 4 are proven faults of the code those tests go through, not proven to be what stopped them.

## Confirmed causes

**1. Deadlock between a kqueue and fork/posix_spawn.** `libkqueue/src/linux/proc.c:58`, `machport.c:466`, `write.c:91`, `fs.c:39` call `epoll_event_dump(ev)` and throw the text away, in release builds too. It formats with snprintf, which takes the locale's lock (`libc/locale/FreeBSD/localeconv.c:104`), while the kqueue's lock is held. A forking thread holds the locale's lock (`_libc_fork_prepare`) and waits for the kqueue's in `kqueue_prefork` (`libkqueue/src/common/kqueue.c:370`). Both stacks were seen in gdb. Every program with a dispatch source or run loop that starts another program can meet it; malloc and printf of all other threads then stop too.

**2. The end of a child that has already ended is never told.** `libkqueue/src/common/kevent.c:154` turns every failure of kn_create into EBADF. libdispatch makes the exit event itself only for ESRCH (`event_kevent.c:558`). A DISPATCH_SOURCE_TYPE_PROC made after the child ended never fires, and NSTask's waitUntilExit can wait for ever.

**3. fork() never returns if the child dies before it has checked in.** `K/xnu_syscall/bsd/impl/process/fork.c:93` lets signals through in the child before `dserver_rpc_checkin`. A signal to the process group ends it there, and the parent waits in `fork_wait_for_child` (`darlingserver/src/call.cpp:1637`), which has no case for a dead child.

**4. posix_spawn() waits for children that other threads forked.** `K/xnu_syscall/bsd/impl/process/posix_spawn.c:304`: the write end of the exec pipe is inherited by a fork in another thread; posix_spawn returned after 8.0 s, the life of that child.

**5. `task_threads failed (result 0x1000440c)`.** `darlingserver/duct-tape/xnu/osfmk/ipc/mach_msg.c:862` allows a restart only for a pure receive. Every MIG call sends and receives in one mach_msg. If its reply carries memory, the server must map it in the calling thread; a signal meanwhile, and the call fails with 0x1000440c (receive, no VM space). task_threads, vm_read and others. A signal every 2 ms: 154 of 8,940 calls failed; every 0.3 ms: 856 of 6,638; every 0.04 ms: 2,097 of 2,333. Patched: none of 11,749. The patch adds a second code (513): the guest repeats the receive only. dyld has a copy of this code and must be built with it. Beside it, `darlingserver/src/thread.cpp:1826` compares the flags without MAP_NORESERVE, so mappings of interrupted calls are never used again.

**6. Objective-C frees method caches that another thread is reading.** thread_get_state answers without stopping a running thread (`darlingserver/duct-tape/src/thread.c:1744`), unlike XNU: 200 of 200 answers said pc 0x0. objc4 is built for Darling without restartable ranges (`objc4/runtime/objc-config.h:169`) and then uses exactly those program counters to decide whether a cache may be freed. objc_race crashed in objc_msgSend, which had jumped to an address of the heap. With the restartable ranges switched on, which this Darling implements: no crash. thread_get_state itself should hold the thread, wait until it stands, read, and release, as XNU's thread_act.c does; not patched here. It also misleads debuggers, crash reporters and garbage collectors.

**7. Every ended thread leaves its signal stack behind.** `K/linux_premigration/signal/sigexc.c:1630`, "Not called at the moment". 2,000 threads leave 4,000 mappings and 107 MB of address space. At about 32,000 threads in the life of a process the limit of Linux (vm.max_map_count, 65,530) is reached, munmap fails, and libpthread stops the program (SIGILL, exit 132).

**8. Every ended thread leaves a dead Mach port name behind.** `K/xnu_syscall/bsd/impl/bsdthread/bsdthread_terminate.c:25` ignores its `port` argument; XNU gives the name back (`libpthread/kern/kern_support.c:534`). 300 threads, 300 names. (That darlingserver grows with them is likely, not measured.) Long-running programs with short threads. The patch costs one more server call a thread.

**9. pthread_join() returns while the thread still stands on the program's own stack** (pthread_attr_setstack). The same file, line 38, wakes the joiner, then the thread makes server calls on that stack. A program that unmaps it crashes at once.

**10. performSelector:onThread: and onMainThread: run out of order.** `foundation/src/NSThread.m:501` makes one run loop source a call, all with order 0. Apple documents the order of the calls.

**11. A cancelled sleep(), usleep() or nanosleep() returns EINTR** and the thread goes on: `libc/gen/nanosleep.c:125`.

**12. A suspended thread waits its whole time again.** `K/xnu_syscall/bsd/impl/bsdthread/pthread_canceled.c:303` repeats the call with the first timeout: poll, kevent and recv with SO_RCVTIMEO; 30 ms became 1.3 to 2 s under regular suspensions. Patched for poll only.

**13. After mach_vm_remap(copy = FALSE) a fork's child writes into its parent's memory.** `darlingserver/duct-tape/src/memory.c:2314` turns the source into MAP_SHARED memory, which Linux's fork shares; XNU's VM_INHERIT_COPY copies it. No patch; proposal: remember such ranges in the guest and give the child a private copy after fork.

## Hypotheses, not shown

- DB Browser's exit 139 is cause 6. It fits (a rare crash in a busy Cocoa program); no trace of that run exists.
- The server can lose a child's end between the registry lookup and registerListeningKqchan (`darlingserver/src/kqchan.cpp`, Process::setup) against Process::notifyDead (`process.cpp`, about 1756 to 1806). Not hit in the tests.
- S2CPerform's wait for its exit semaphore, interrupted by a signal, leaves a count too many (`call.cpp:1963-1990`), so a later call could go on too early.
- The fork wait has one semaphore a process (`call.cpp:1637`): two forks at once can wake each other's parent early. fork_in_threads did not show it.
- There is one place for a held-back message (`pending_receive_kmsg`): a handler that itself receives while its thread's receive is held could take or lose it.

## Costs

Not taken apart further: making, running and joining a thread took about 0.2 ms with 6 makers, before and after the patch. A system call trace of one thread shows six server calls in the new thread and one in its creator, and a socket of its own (socket, F_DUPFD, bind, connect, close), beside three mappings: that is where the time goes. Answering several of them with the check-in is the obvious thing to try. The cost of a Mach message was not studied.

## Order proposed

1, 2, 5, 6 (one line in objc-config.h), 7 and 8 first: each can meet any larger program. Then 3, 4, 10, 9, 11, 12, 13. Still open after the patch: the dead child on the server's side of 3, thread_get_state (6), kevent and recv (12), 13.

## The patch

`proposed.patch`, beside this file (`patch -p1` in Darling's source, base c84a55145e with our patches). Tried as a whole, not part by part; a proposal, not reviewed by anyone else. On x86_64 only. Upstream repaired cause 2 itself since our base (`../FINDINGS.md`).
