# Repairs of the border to the system

What a program asks of macOS below the frameworks: files, sockets, processes, threads, memory, locks. Built on the combined tree and **run in a real Darling** (x86_64, `cloud/FROM-SOURCE.md`) on 25 December 2026. Not run: arm64.

    parallel/tools/lanes.sh TREE      # lays them, then the other lanes' patches; all fit

| Patch | What it is |
| --- | --- |
| `00a-factory-19` | `factory/source/19-19-gates-of-unfamiliar-apps`, fitted to the combined tree |
| `00b-runtime-stress`, `00c-runtime-soak` | the proposals of `runtime/stress` and `runtime/soak`, fitted to the combined tree (upstream has its own answer to two of their places) |
| `01-sockets-priorities-owners-locks` | Darwin's socket options (`TCP_NOPUSH`, `TCP_CONNECTION_INFO`, `LOCAL_PEERPID`, `SO_NOSIGPIPE` ...), nice values the right way round, background priority, `chown` that says when something is missing, `O_EXLOCK` and `O_SHLOCK` that lock |
| `02-system-values-and-exec` | ten `sysctl` values, writing to a read-only one no longer ends the program, `execve` refuses what isn't executable, `minherit` |
| `03-end-of-a-process-events-threads-host` | exit status in `EVFILT_PROC`, `waitid`'s signal numbers, a user event enabled after its trigger, thread policies and use of the processor, memory of the host and of the task |
| `04-pipes-and-interrupted-lock-waits` | `F_SETNOSIGPIPE` on pipes; **a thread that waits for a `pthread_rwlock` and gets a signal keeps its place in the queue** |
| `05-services-headers-in-appkit` | AppKit finds the headers of the services lane: without it nothing of that lane's AppKit part compiles |
| `06-error-types-for-swift` | `CNError` and `EKError` are error types again: Swift's own Contacts code didn't compile with the services lane's new header |

## Held back: `held/`

State of everything here: [`CONSOLIDATION.md`](CONSOLIDATION.md). `lanes.sh` lays every file of `patches/`. The one build is frozen, so what came after it lies in `held/` and is laid by nobody until the lead says so. The number 11 follows the 07 to 10 of `claude/repair-verdicts`.

| Patch | What it is |
| --- | --- |
| `held/11-stack-size-clock-events-threads-version` | What Apple's own tests found (`runtime/apple`): **a program gets the stack size it asks for** (`-stack_size`; it always got 8 MB), `CLOCK_MONOTONIC` in 273 ns instead of 983, **an event of a kqueue that is switched off stays off when it is added again** (a worker thread's file events came four to seven times as often as asked), `pthread_create_suspended_np` suspends, a program built for an old system reads 10.16 from `kern.osproductversion` too, `TASK_POWER_INFO_V2`, `TASK_AFFINITY_TAG_INFO`, `at_quick_exit`, `<os/collections.h>`, leader of a session in `proc_pidinfo` |
| `held/12-vouchers-double-click-bundle-unload` | **UNFINISHED, compiled only**: vouchers that carry a thread's priority, a double click within half a second, `-[NSBundle unload]` |
| `patches/09b-launchd-hears-the-user` | **Belongs with `01`**: since `getpeereid` tells the truth, launchd turned an ordinary user's `launchctl load` away. Full Darling: failed 3 of 3 times, passes 3 of 3 |

## Measured

| | before | after |
| --- | --- | --- |
| `runtime/run.py kernel`, wrong answers of 594 (`kernel-before.json`, `kernel-after.json`) | 95 | **29**, none new |
| `runtime/run.py stress`: how many of its 20 programs fail, two runs each | 16 | **3**, and `queue_storm` once |
| `rwlock_signals` (reader-writer locks while signals arrive): programs froze for ever | 5 of 5 runs | 0 of 5 |

What is left of the first: immutable files and access lists (9), purgeable memory (4), System V memory and queues (2), `minherit` and `vm_inherit` to share (3), and eleven single ones. Of the second: `memory_storm` (shared `mach_vm_remap` and fork), `suspended_sleep`, `thread_state_running`; all three are described in `runtime/stress/FINDINGS.md`. `queue_storm` ended with a crash in 1 of 36 runs while the machine was busy; not explained yet. `spawn_beside_fork` had a mistake of its own (it read a counter too late and then never ended): corrected, 0 of 12.
