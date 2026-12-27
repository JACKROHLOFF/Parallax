---
title: Every ended thread leaves its signal stack and a dead port name behind
area: runtime
status: confirmed
certainty: measured
apps: 208
functions:
counted: upper bound, by imports of pthread_create or NSThread among the 219 surveyed apps
duplicates:
---

## Expected
A thread that ended and was joined leaves nothing in the process.

## Actual
Every ended thread leaves its signal stack and a dead port name behind. What a person meets: a program dies after about 32,000 threads.

Measured: 2,000 mappings and 1,000 port names for 1,000 threads; thread_churn dies after 6 s in 5 of 5; repaired 0 of 7.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/linux_premigration/signal/sigexc.c:1630; src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/bsdthread/bsdthread_terminate.c:25`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `soak/soak.m thread; stress/thread_leftovers.c, thread_names.c`, number 8 of `FINDINGS.md`, results in `baseline/`.

**The proposed repair was reviewed** (`claude/workflows-and-review`, `lab/workflows/review/REVIEW.md`): **don't take it as it stands on machines with 16 KB pages**: `sigexc_thread_exit` would unmap the main thread's static signal stack together with neighbouring data. Leave the unmapping out when the stack lies in the static array.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress thread_churn thread_leftovers thread_names -n 5` (30 to 60 s a run); `python3 soak/soak.py run OUT.json thread`. No windows, Swift, ARM or app needed.

## Affected
Apps that make a thread for each job; long sessions.

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress thread_churn thread_leftovers thread_names -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
thread_churn           5 of 5 failed  BAD  cancel a sleep join 0 value 0x7, cleaned 1 times, mutex held 0; BAD  cancel a sleep join 0 value 0x7, cleaned 1 times, mutex held 0
thread_leftovers       5 of 5 failed  BAD  joined-after-the-end 2000 threads left 3999 regions behind; BAD  joined-while-it-runs 2000 threads left 3998 regions behind
thread_names           5 of 5 failed  BAD  joined 300 threads left 300 names behind; BAD  detached 300 threads left 300 names behind
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Thread_churn: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08; thread_leftovers: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08; thread_names: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
